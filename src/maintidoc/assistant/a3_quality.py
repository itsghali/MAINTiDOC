"""Bounded source-linked photo recall and exact-quotation repair candidates.

Retrieval scores are only discovery hints, never proof of identification.
These helpers do not generate facts or change citation/authorization rules.
"""
import math
import re
from maintidoc.assistant.context import page_key
from maintidoc.assistant.candidate_ranking import documentary_focus, lexical_tokens
from maintidoc.assistant.grounding import normalized
from maintidoc.ingestion.model import IngestionError


_DISTANCE_RANGE = re.compile(
    r"(?<!\w)(\d+(?:[,.]\d+)?)\s*(?:à|to|[-–—])\s*"
    r"(\d+(?:[,.]\d+)?)\s*(m|pieds?|ft|feet)(?!\w)",
    re.IGNORECASE,
)
_FREQUENCY_QUESTION = re.compile(r'\b(?:a quelle frequence|how often|at what frequency)\b')
_FREQUENCY_VALUE = re.compile(
    r'\b(?:\d+(?:[,.]\d+)?\s*(?:hz|khz|mhz|rpm|tr/min)'
    r'|(?:chaque|tous les|toutes les|par|every|per)\s+'
    r'(?:(?:\d+|un|une|deux|trois|one|two|three)\s+)?'
    r'(?:millisecondes?|secondes?|minutes?|heures?|jours?|semaines?|mois|ans?'
    r'|milliseconds?|seconds?|hours?|days?|weeks?|months?|years?)'
    r'|en continu|continuously|constamment|ne clignote jamais|does not flash)\b'
)


def distance_range_question(question):
    """Use the existing focus for transmitter-to-receiver distance questions."""
    return documentary_focus(question)[:3] == ('distance', 'émetteur', 'récepteur')


def _distance_ranges(text):
    return {
        (low.replace(',', '.'), high.replace(',', '.'), 'm' if unit.lower() == 'm' else 'ft')
        for low, high, unit in _DISTANCE_RANGE.findall(normalized(text))
    }


def validate_distance_citations(answer):
    for claim in answer['claims']:
        claimed = _distance_ranges(claim['statement'])
        if claimed and not claimed <= _distance_ranges(claim['quote']):
            raise IngestionError('UNSUPPORTED_CITATION')


def frequency_question(question):
    return bool(_FREQUENCY_QUESTION.search(' '.join(lexical_tokens(question))))


def validate_frequency_answer(answer):
    if answer['decision'] == 'answer' and not any(
        _FREQUENCY_VALUE.search(' '.join(lexical_tokens(claim['statement'])))
        for claim in answer['claims']
    ):
        raise IngestionError('INVALID_RESPONSE')


def photo_page_seeds(retrievals, limit=4, *, channel='visual_photo'):
    """Rank verified hits within one visual channel, by unique page."""
    hits = []
    for source, found in retrievals:
        records = {str(r.id): r for r in found.get('visual_records', {}).values()}
        ranked = found.get('trace', {}).get('visual_branches', {}).get(channel, {}).get('ranked', [])
        for hit in ranked:
            record = records.get(str(hit['id']))
            score = hit['score']
            if (record is None or record.payload['index_id'] != source['job']['index_id']
                    or type(score) not in (int, float) or not math.isfinite(score)):
                raise IngestionError('CONSISTENCY_FAILED')
            hits.append((score, source, record))
    hits.sort(key=lambda item: (-item[0], item[1]['job']['index_id'], str(item[2].id)))
    # Avoid duplicate images from a page monopolizing the candidate pool.
    # Keep at most two pages per index; competing documents remain eligible.
    seen, counts, seeds = set(), {}, []
    for _, source, record in hits:
        key = (source['job']['index_id'], page_key(record))
        if key in seen or counts.get(key[0], 0) >= 2:
            continue
        seen.add(key)
        counts[key[0]] = counts.get(key[0], 0) + 1
        seeds.append((source, record))
        if len(seeds) >= limit:
            break
    return seeds


def photo_page_text_ids(elements, visual, question, modality, limit=2):
    """Select bounded original text elements from the exact visual source page."""
    scope = page_key(visual)
    q = set(lexical_tokens(question))
    page_items = []
    candidates = []
    for e in elements:
        if (tuple(e.get(k) for k in ('document_id', 'version', 'generation_id', 'page')) != scope
                or modality(e) != 'text' or not e.get('text', '').strip()):
            continue
        text = e['text'].strip()
        page_items.append((len(text), e['element_id'], text))
        tokens = set(lexical_tokens(text))
        # Match the query when it is specific; otherwise favor substantive captions/paragraphs.
        coverage = len(q & tokens)
        candidates.append(((-coverage, -min(len(text), 500), e['element_id']), e['element_id']))
    selected = [eid for _, eid in sorted(candidates)[:limit]]
    if limit >= 2 and page_items:
        # Preserve the earliest concise non-trivial heading (e.g. model banner) on the page.
        heading = next((eid for length, eid, _ in page_items if 8 <= length <= 120), None)
        if heading is not None and heading not in selected:
            selected = [heading, *selected[:limit - 1]]
    return selected


def prefer_photo_pages(ranked, seeds, pages):
    """Reserve up to two linked pages, keeping a textual slot when possible."""
    if not seeds or not ranked:
        return ranked
    leaders = []
    used_indices = set()
    # One page per index first, to avoid treating visual similarity as identity.
    for source, visual in seeds:
        iid = source['job']['index_id']
        if iid in used_indices:
            continue
        match = next((pair for pair in ranked if pair[0].payload['index_id'] == iid
                      and page_key(pair[0]) == page_key(visual)), None)
        if match is not None:
            leaders.append(match)
            used_indices.add(iid)
        if len(leaders) >= min(2, max(1, pages - 1)):
            break
    ids = {str(record.id) for record, _ in leaders}
    return leaders + [pair for pair in ranked if str(pair[0].id) not in ids]


def documentary_visual_order(chosen, seeds, *, compare_sources=False):
    """Order visual attachments by OCR/document rank first, preserving visual rank within each document."""
    doc_rank = {}
    chosen_rank = {}
    ocr_pages = set()
    chosen_by_key = {}
    for pos, (record, score) in enumerate(chosen):
        iid = record.payload['index_id']
        key = (iid, page_key(record))
        doc_rank.setdefault(iid, pos)
        chosen_rank.setdefault(key, pos)
        chosen_by_key.setdefault(key, (record, score))
        if record.payload.get('element_type') == 'ocr_text':
            ocr_pages.add(key)

    seed_by_key = {}
    seed_rank = {}
    unlinked = []
    for spos, (source, record) in enumerate(seeds):
        key = (source['job']['index_id'], page_key(record))
        if key in chosen_rank:
            if key not in seed_by_key:
                seed_by_key[key] = (record, None)
                seed_rank[key] = spos
        else:
            unlinked.append((record, None))

    ocr_keys = sorted(
        ocr_pages,
        key=lambda k: (doc_rank[k[0]], seed_rank.get(k, chosen_rank[k])),
    )
    linked_keys = sorted(
        [k for k in seed_by_key if k not in ocr_pages],
        key=lambda k: (doc_rank[k[0]], seed_rank[k]),
    )
    rest_keys = [
        k for k in chosen_rank
        if k not in ocr_pages and k not in seed_by_key
    ]
    ordered = (
        [seed_by_key.get(k, chosen_by_key[k]) for k in ocr_keys]
        + [seed_by_key[k] for k in linked_keys]
        + [chosen_by_key[k] for k in rest_keys]
        + unlinked
    )
    if compare_sources and ordered:
        first_index = ordered[0][0].payload["index_id"]
        # Only promote a second document when both its text and retrieved
        # figure are present. An unlinked CLIP hit is insufficient.
        for position, (record, _) in enumerate(ordered[1:], 1):
            index_id = record.payload["index_id"]
            if index_id != first_index and (index_id, page_key(record)) in seed_by_key:
                ordered.insert(1, ordered.pop(position))
                break
    return ordered


def compact_ocr_prefix(ranked):
    """Preserve four short OCR blocks when the top three share a source page."""
    if len(ranked) < 3:
        return []
    key = page_key(ranked[0][0])
    def local(pair):
        record = pair[0]
        return (page_key(record) == key and record.payload.get('element_type') == 'ocr_text'
                and 0 < len(record.payload['text'].strip()) <= 350)
    if not all(local(pair) for pair in ranked[:3]):
        return []
    return [pair for pair in ranked if local(pair)][:4]


def exact_quote_choices(evidence, cap=450, *, max_per_source=16):
    """Bounded verbatim spans, used only after a generated citation fails.

    Never derive quotations from generated answers, headings or images.
    """
    result = []
    for item in evidence:
        if item.get('kind') != 'text':
            continue
        text = item['text']
        choices = []
        def add(value):
            value = value.strip()
            if 12 <= len(value) <= cap and value not in choices:
                choices.append(value)
            clean = re.sub(r'^[ \t\x07\u2022•*-]+', '', value).strip()
            if clean != value and 12 <= len(clean) <= cap and clean not in choices:
                choices.append(clean)
        add(text)
        for match in re.finditer(r'[^\n]+', text):
            line = match.group()
            add(line)
            for sentence in re.split(r'(?<=[.!?;])\s+', line):
                add(sentence)
        # Contiguous windows also cover line-wrapped ranges and long tables.
        words = list(re.finditer(r'\S+', text))
        start = 0
        while start < len(words) and len(choices) < max_per_source:
            end = start
            while end + 1 < len(words) and words[end + 1].end() - words[start].start() <= cap:
                end += 1
            add(text[words[start].start():words[end].end()])
            if end == len(words) - 1:
                break
            start = max(start + 1, end - 8)
        result.extend(choices[:max_per_source])
    return list(dict.fromkeys(result))


def distance_quote_choices(evidence):
    # Evidence validation already compares normalized whitespace. Include those
    # forms so wrapped PDF rows can be copied directly by the model.
    flattened = [dict(item, text=normalized(item['text'])) for item in evidence]
    choices = exact_quote_choices(evidence) + exact_quote_choices(flattened)
    return list(dict.fromkeys(quote for quote in choices if _distance_ranges(quote)))


def may_retry_generation(error, budget, *, has_quotes):
    """At most one retry; reserve one remaining call for independent review."""
    return (isinstance(error, IngestionError)
            and error.code in {'UNSUPPORTED_CITATION', 'INVALID_RESPONSE'}
            and has_quotes and (budget is None or budget.model <= 4))
