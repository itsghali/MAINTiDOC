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


def photo_page_seeds(retrievals, limit=4):
    """Rank verified photo hits within the photo channel only, by unique page."""
    hits = []
    for source, found in retrievals:
        records = {str(r.id): r for r in found.get('visual_records', {}).values()}
        ranked = found.get('trace', {}).get('visual_branches', {}).get('visual_photo', {}).get('ranked', [])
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
    candidates = []
    for e in elements:
        if (tuple(e.get(k) for k in ('document_id', 'version', 'generation_id', 'page')) != scope
                or modality(e) != 'text' or not e.get('text', '').strip()):
            continue
        text = e['text']
        tokens = set(lexical_tokens(text))
        # Match the query when it is specific; otherwise favor substantive captions/paragraphs.
        coverage = len(q & tokens)
        candidates.append(((-coverage, -min(len(text.strip()), 500), e['element_id']), e['element_id']))
    return [eid for _, eid in sorted(candidates)[:limit]]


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


def exact_quote_choices(evidence, cap=450):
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
        add(text)
        for match in re.finditer(r'[^\n]+', text):
            line = match.group()
            add(line)
            for sentence in re.split(r'(?<=[.!?])\s+', line):
                add(sentence)
        # Contiguous windows also cover line-wrapped ranges and long tables.
        words = list(re.finditer(r'\S+', text))
        start = 0
        while start < len(words) and len(choices) < 16:
            end = start
            while end + 1 < len(words) and words[end + 1].end() - words[start].start() <= cap:
                end += 1
            add(text[words[start].start():words[end].end()])
            if end == len(words) - 1:
                break
            start = max(start + 1, end - 8)
        result.extend(choices[:16])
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
