"""Combine verified text and visual evidence by provenance, never scalar scores."""
import math
import re
from maintidoc.ingestion.model import IngestionError


def page_key(record):
    p=record.payload
    try:
        key=tuple(p[k] for k in ('document_id','version','generation_id','page'))
        if any(not isinstance(v,str) or not v for v in key[:3]) or type(key[3]) is not int or key[3]<1:
            raise ValueError()
        return key
    except (KeyError,TypeError,ValueError):
        raise IngestionError('CONSISTENCY_FAILED') from None


def choose_generic_text(ranked, question, intent, pages, *, visual_pages=()):
    """Select scored seeds and bounded alternatives before authorized expansion."""
    from maintidoc.assistant.corpus import _is_header_banner
    from maintidoc.assistant.generic_ranking import terms
    from maintidoc.assistant.query_intent import identifier_matches
    from maintidoc.observability import track_passages

    relevant_visual = set(visual_pages)
    query = terms(question)
    refs = tuple(ref for ref in intent.identifiers if any(char.isdigit() for char in ref))
    direct_support = set()
    seen = set()
    eligible = []
    alternative = []
    headings = []
    duplicates = []
    best = max((score for _, score in ranked if score is not None), default=None)
    scored_pool = []
    for record, score in ranked:
        key = page_key(record)
        text = record.payload['text']
        identity = (*key[:3], ' '.join(text.casefold().split()))
        if identity in seen:
            duplicates.append(record.payload)
            continue
        seen.add(identity)
        if _is_header_banner(record.payload):
            headings.append(record.payload)
            continue
        match = identifier_matches(text, refs)
        visual = key in relevant_visual and (record.payload['element_type'] == 'ocr_text'
                  or bool(_CAPTION_LABEL.match(text)))
        pair = record, score
        if score is not None:
            scored_pool.append(pair)
        if visual or (match and len(query & terms(text)) > 1):
            alternative.append(pair)
            direct_support.add(str(record.id))
        if score is not None and (score == best or (
                best - score < 0.35 and (best <= 0.15 or score >= 0.25 * best))):
            eligible.append(pair)

    # Preserve complementary scored evidence that covers a query attribute
    # absent from the top scored passage (e.g. equipment in #1, attribute in #k).
    complementary_ids = set()
    if scored_pool and query:
        lead_terms = terms(scored_pool[0][0].payload['text'])
        missing_terms = query - lead_terms
        if missing_terms:
            eligible_ids = {str(r.id) for r, _ in eligible}
            complementary = [
                pair for pair in scored_pool[1:]
                if (terms(pair[0].payload['text']) & missing_terms)
                and '?' not in pair[0].payload['text']
            ]
            if complementary:
                complementary.sort(
                    key=lambda p: (-len(terms(p[0].payload['text']) & missing_terms), -(p[1] or 0.0))
                )
                top_comp = complementary[0]
                complementary_ids.add(str(top_comp[0].id))
                if str(top_comp[0].id) not in eligible_ids:
                    eligible.append(top_comp)

    # With no neural result, keep a small verified fusion head for the generator
    # and critic. A candidate in the neural tail needs a positive reason to enter.
    if not eligible:
        excluded = {id(p) for p in [*headings, *duplicates]}
        eligible = [pair for pair in ranked if id(pair[0].payload) not in excluded][:1]
    # Prefer factual rows over question-list/FAQ rows (e.g. "Q06 | ...?"), and for
    # explicit component lookups prefer passages containing a reference code over bare labels.
    factual_eligible = [p for p in eligible if not ('|' in p[0].payload['text'] and '?' in p[0].payload['text'])]
    if factual_eligible:
        qrow_eligible = [p for p in eligible if '|' in p[0].payload['text'] and '?' in p[0].payload['text']]
        eligible = [*factual_eligible, *qrow_eligible]
    if intent.kind == 'component' and eligible and not any(c.isdigit() for c in eligible[0][0].payload['text']):
        with_ref = [p for p in scored_pool if re.search(r'\d{4,}', p[0].payload['text'])]
        if with_ref:
            top_ref = with_ref[0]
            if not any(r is top_ref[0] for r, _ in eligible):
                eligible = [top_ref, *eligible]
            else:
                eligible = [top_ref, *(p for p in eligible if p[0] is not top_ref[0])]
    section_limit = 2 if intent.extended or intent.visual or relevant_visual else 1
    cap = 5 if intent.extended or relevant_visual else 3
    chosen = []
    if eligible:
        chosen.append(eligible[0])
    # Allow one directly matching identifier/caption outside the scored prefix.
    if alternative and not any(str(record.id) in direct_support for record, _ in chosen) and (
            not chosen or page_key(alternative[0][0]) == page_key(chosen[0][0]) or pages > 1):
        chosen.append(alternative[0])
    if intent.kind == 'comparison' and chosen:
        primary = page_key(chosen[0][0])[:3]
        competing = next((pair for pair in eligible if page_key(pair[0])[:3] != primary), None)
        if competing and competing not in chosen:
            chosen.append(competing)
    # Prioritize a complementary scored passage that supplies a missing query attribute,
    # even when it lives on the same page as the intro/equipment paragraph.
    for pair in eligible:
        if len(chosen) >= cap:
            break
        if str(pair[0].id) in complementary_ids and not any(record is pair[0] for record, _ in chosen):
            chosen.append(pair)
    for pair in eligible:
        if len(chosen) >= cap:
            break
        key = page_key(pair[0])
        keys = [page_key(record) for record, _ in chosen]
        if (any(record is pair[0] for record, _ in chosen) or keys.count(key) >= section_limit
                or (key not in keys and len(set(keys)) >= pages)):
            continue
        chosen.append(pair)
    selected = {str(record.id) for record, _ in chosen}
    track_passages('context.excluded_heading', headings)
    track_passages('context.excluded_duplicate', duplicates)
    track_passages('context.excluded_budget', (record.payload for record, _ in eligible
                                              if str(record.id) not in selected))
    return chosen


def matching_table_group(anchor, elements, question):
    """A bounded subset of one indexed table, distinguished by exact query terms."""
    from collections import Counter
    from maintidoc.assistant.generic_ranking import terms

    payload = anchor.payload
    series = payload.get('table_series_id')
    if not series:
        return []
    scope = page_key(anchor)
    rows = [
        row for row in elements()
        if row.get('table_series_id') == series
        and tuple(row.get(key) for key in ('document_id', 'version', 'generation_id', 'page')) == scope
        and row.get('element_type') == 'paragraph' and type(row.get('table_row')) is int
    ]
    parent = payload.get('table_parent_id') or payload['element_id']
    rows = [row for row in rows if row.get('table_parent_id') == parent]
    headers = [row for row in rows if row.get('table_header') and row.get('cells') == row['table_header']]
    if not headers and rows:
        headers = [min(rows, key=lambda row: row['table_row'])]
    body = [row for row in rows if row not in headers]
    if len(headers) != 1 or not body:
        return []
    # Skip FAQ / sample-question tables whose body rows are questions rather than data.
    if sum('?' in row.get('text', '') for row in body) * 2 >= len(body):
        return []
    query_terms = terms(question) - terms(headers[0]['text'])
    matches = [terms(row['text']) & query_terms for row in body]
    counts = Counter(term for hit in matches for term in hit)
    distinguishing = {term for term, count in counts.items() if count < len(body)}
    keep = [row for row, hit in zip(body, matches, strict=True) if hit & distinguishing]
    if not 1 <= len(keep) <= 4:
        return []
    if payload['element_id'] not in {row['element_id'] for row in keep} | {series, headers[0]['element_id']}:
        return []
    return [row['element_id'] for row in [headers[0], *sorted(keep, key=lambda row: row['table_row'])]]


_STEP = re.compile(r"(?:^|\s)(\d{1,2})[.)]\s+\S")
_PREREQUISITE = re.compile(r"\b(?:before|warning|prerequisite|caution|avant|avertissement|pr.requis)\b", re.I)


def procedure_anchor_order(chosen, question, identifiers):
    """Prefer the queried procedure title over a similarly worded neighboring list."""
    from maintidoc.assistant.candidate_ranking import bilingual_expansions
    from maintidoc.assistant.generic_ranking import terms
    from maintidoc.assistant.query_intent import identifier_matches

    query = terms(question + " " + " ".join(bilingual_expansions(question, generic=True)))
    refs = tuple(ref for ref in identifiers if any(char.isdigit() for char in ref))

    def priority(pair):
        payload = pair[0].payload
        section = payload.get("section_anchor") or {}
        title = section.get("text", "")
        return (
            -len(identifier_matches(title + " " + payload["text"], refs)),
            -len(query & terms(title)),
        )

    return sorted(chosen, key=priority)


def linked_procedure_ids(anchor, elements):
    """Recover a single verified list and its adjacent prerequisite, bounded to five passages."""
    payload = anchor.payload
    if 'reading_order' not in payload or payload.get('element_type') != 'paragraph':
        return []
    binding = page_key(anchor)[:3]
    available = {element['element_id']: element for element in elements()
                 if element.get('element_type') == 'paragraph'
                 and tuple(element.get(key) for key in ('document_id', 'version', 'generation_id')) == binding}
    start = available.get(payload['element_id'])
    if not start:
        return []

    def neighbor(item, side):
        return available.get(item.get(side + '_element_id'))

    def first_step(item):
        match = _STEP.match(item['text'].lstrip()) if item else None
        return int(match[1]) if match else None

    if first_step(start) is None and not _STEP.search(start['text']):
        start = neighbor(start, 'next')
    for _ in range(4):
        if not start or first_step(start) == 1:
            break
        start = neighbor(start, 'previous')
    if first_step(start) != 1:
        return []
    group = [start]
    distinct_steps = {1}
    for _ in range(4):
        previous = group[-1]
        item = neighbor(previous, 'next')
        if not item or item in group or item.get('chunk_kind') in {'heading', 'banner', 'caption'}:
            break
        numbers = {int(n) for n in _STEP.findall(item['text'])}
        number_only = re.search(r'(?:^|\s)(\d{1,2})[.)]\s*$', previous['text'])
        prior = max(distinct_steps)
        if number_only and int(number_only[1]) == prior + 1:
            prior += 1
        if numbers and min(numbers) > prior + 1:
            break
        if not numbers and not (item['text'].lstrip()[:1].islower()
                                or has_dangling_step(previous['text'])):
            break
        group.append(item)
        distinct_steps.update(numbers)
        # A step number may end a segment while its body starts the next one.
        distinct_steps.add(prior)
    if len(distinct_steps) < 2:
        return []
    before = neighbor(start, 'previous')
    if before and len(group) < 5 and _PREREQUISITE.search(before['text']):
        group.insert(0, before)
    return [item['element_id'] for item in group]


def select_context(ranked,visual_ranks,visual_records,pages=3,images=1,policy='page_linked'):
    if (type(pages) is not int or not 1<=pages<=5 or type(images) is not int or not 0<=images<=2
            or not isinstance(policy,str) or policy not in {'independent','page_linked'}):
        raise IngestionError('INVALID_REQUEST')
    chosen=[];keys=[];ids=set();scope=None
    for record,score in ranked:
        key=page_key(record)
        if scope is None:scope=key[:3]
        if key[:3]!=scope or str(record.id) in ids or type(score) not in (int,float) or not math.isfinite(score):
            raise IngestionError('CONSISTENCY_FAILED')
        ids.add(str(record.id))
        if key not in keys and len(keys)<pages:
            keys.append(key);chosen.append((record,score))
    selected={str(r.id) for r,_ in chosen}
    for record,score in ranked:
        if len(chosen)<5 and page_key(record) in keys and str(record.id) not in selected:
            chosen.append((record,score));selected.add(str(record.id))
    visual=[];links=[]
    candidates=[]
    for eid,score in visual_ranks.items():
        record=visual_records.get(eid)
        if (record is None or record.payload['element_id']!=eid
                or type(score) not in (int,float) or not math.isfinite(score)):
            raise IngestionError('CONSISTENCY_FAILED')
        key=page_key(record)
        if scope is None or key[:3]!=scope:raise IngestionError('CONSISTENCY_FAILED')
        candidates.append((record,score,key))
    candidates.sort(key=lambda p:((p[2] not in keys) if policy=='page_linked' else False,-p[1],p[0].payload['element_id']))
    seen_pages=set()
    for record,score,key in candidates:
        if len(visual)>=images:break
        if policy=='page_linked' and key in seen_pages:continue
        seen_pages.add(key);visual.append(record)
        links.append(dict(visual_element_id=record.payload['element_id'],page=key[3],
            text_element_ids=[r.payload['element_id'] for r,_ in chosen if page_key(r)==key],
            association='same_source_page' if key in keys else 'independent_visual_observation'))
    return dict(text=chosen,visual=visual,links=links,policy=policy)


def aligned_text_neighbors(anchor, elements):
    """Candidate text columns sharing the anchor's baseline; no semantic row claim.

    Each result remains a distinct, service-verified citation. Require two adjacent
    columns so an ordinary following paragraph is not expanded indiscriminately.
    """
    p=anchor.payload
    bbox=p.get('bbox')
    if p.get('element_type')!='paragraph' or not bbox or len(bbox)!=4:
        return []
    scope=page_key(anchor)
    candidates=[]
    # A caller may defer the authorized report read until it has a usable anchor.
    for e in elements() if callable(elements) else elements:
        if (tuple(e.get(k) for k in ('document_id','version','generation_id','page'))!=scope
            or e.get('element_type')!='paragraph' or len(e.get('text','').strip())<40):
            continue
        box=e.get('bbox')
        if box and len(box)==4 and abs(box[1]-bbox[1])<=2 and box[0]>=bbox[2]+2:
            candidates.append(e)
    candidates.sort(key=lambda e:(e['bbox'][0],e['element_id']))
    return [e['element_id'] for e in candidates[:4]] if len(candidates)>=2 else []


def split_table_context(anchor, elements, question):
    """Return source IDs for a likely split table, never synthesized cell facts.

    Require a contiguous geometric block of equal-width line-count rows, a
    nonnumeric first row and at least two numeric data rows. Use only explicit
    query overlap to add comparison rows. All IDs must subsequently pass the
    caller's normal authorized index read; do not merge or rewrite evidence.
    """
    import re
    from math import isfinite
    from maintidoc.assistant.generic_ranking import terms

    p = anchor.payload
    scope = page_key(anchor)
    def shape(e):
        if e.get('element_type') != 'paragraph' or e.get('source_char_start', 0) != 0:
            return None
        text = e.get('text', '')
        if not isinstance(text, str) or len(text) > 400:
            return None
        cells = [v.strip() for v in text.splitlines() if v.strip()]
        box = e.get('bbox')
        if (not 3 <= len(cells) <= 8 or any(len(v) > 80 for v in cells)
                or not isinstance(box, (list, tuple)) or len(box) != 4
                or any(type(v) not in (int, float) or not isfinite(v) for v in box)
                or box[2] <= box[0] or box[3] <= box[1]):
            return None
        # Numeric-looking whole cells, optionally followed by a unit; identifiers
        # with a textual prefix do not count as numeric data columns.
        nums = frozenset(i for i, v in enumerate(cells) if re.fullmatch(
            r'[+−-]?\d+(?:[.,]\d+)?(?:\s*(?:[^\W\d_]+|[%°/²³µ]+))?', v))
        return cells, tuple(box), nums

    a = shape(p)
    if a is None:
        return []
    rows = []
    for e in elements() if callable(elements) else elements:
        if tuple(e.get(k) for k in ('document_id', 'version', 'generation_id', 'page')) != scope:
            continue
        s = shape(e)
        if s is not None and len(s[0]) == len(a[0]):
            rows.append((e, *s))
    rows.sort(key=lambda r: (r[2][1], r[2][0], r[0]['element_id']))
    # Separate columns and distant blocks; never connect across pages or documents.
    def adjacent(left, right):
        l, r = left[2], right[2]
        height = max(l[3]-l[1], r[3]-r[1])
        overlap = min(l[2],r[2])-max(l[0],r[0])
        width = min(l[2]-l[0],r[2]-r[0])
        return (r[1] > l[1] and -0.2*height <= r[1]-l[3] <= 2*height
                and abs(l[0]-r[0]) <= 0.15*width and overlap >= 0.7*width)

    ids = [i for i, row in enumerate(rows) if row[0]['element_id'] == p['element_id']
           and row[0]['text'] == p['text']]
    if len(ids) != 1:
        return []
    at = ids[0]
    lo = hi = at
    while lo > 0 and adjacent(rows[lo-1], rows[lo]) and at-lo < 16:
        lo -= 1
    while hi+1 < len(rows) and adjacent(rows[hi], rows[hi+1]) and hi-at < 16:
        hi += 1
    group = rows[lo:hi+1]
    # Reject ambiguous layouts and headerless rows. At least two rows share
    # exactly the same numeric column positions, so ordinary prose is untouched.
    if len(group) < 3 or group[0][3] or not group[1][3] or any(
            row[3] != group[1][3] for row in group[1:]):
        return []
    q = terms(question)
    row_terms = [terms(row[0]['text']) for row in group[1:]]
    discriminating = q - set.intersection(*row_terms)
    matches = [row for row, vocab in zip(group[1:], row_terms) if vocab & discriminating]
    if not matches or len(matches) > 2:
        return []
    selected = {row[0]['element_id'] for row in matches}
    selected.add(p['element_id'])
    selected.add(group[0][0]['element_id'])
    if len(selected) > 4:
        return []
    return [row[0]['element_id'] for row in group if row[0]['element_id'] in selected]


_CAPTION_LABEL = re.compile(r"^\s*(?:fig(?:ure)?|table(?:au)?|diagram|sch.ma|illustration)\s*[. #:–-]*\d+", re.I)


def caption_companion_id(anchor, elements, question, selected_elements, *, include_headers=False):
    """One distinct, indexed prose candidate for a selected numeric caption."""
    from maintidoc.assistant.generic_ranking import terms

    caption = anchor.payload.get('text', '').strip()
    header = include_headers and len(caption) <= 110 and (
        len(caption.split()) <= 7 or caption.splitlines()[0].isupper())
    if (not _CAPTION_LABEL.match(caption) and not header) or len(caption) > 220:
        return None
    scope = page_key(anchor)
    # Only text tied to at least two query attributes already present in the
    # caption. The title alone never becomes evidence for a body-text fact.
    caption_terms = terms(caption)
    keywords = terms(question) & caption_terms
    if include_headers:
        # The repeated title mostly identifies the document; use the remaining
        # question words to find the missing fact inside that same page.
        requested = terms(question) - (caption_terms if not _CAPTION_LABEL.match(caption) else set())
        requested -= terms('manual manuel document guide locate situe situes location where ou')
        if len(requested) >= 2:
            keywords = requested
    keywords -= terms('figure diagram table tableau schema illustration') | {k for k in keywords if k.isdigit()}
    if len(keywords) < 2:
        return None
    candidates = []
    for element in elements() if callable(elements) else elements:
        if (tuple(element.get(k) for k in ('document_id','version','generation_id','page')) != scope
                or element.get('element_type') != 'paragraph'):
            continue
        text = element.get('text','').strip()
        eid = element.get('element_id')
        if not eid or len(text) < 72 or '.' not in text or _CAPTION_LABEL.match(text):
            continue
        words = terms(text)
        matched = words & keywords
        if len(matched) < max(2,(len(keywords) + 1)//2) or len(words - terms(caption)) < 5:
            continue
        # This explanation is already in the packet; do not take a second slot.
        if eid in selected_elements:
            return None
        candidates.append((-len(matched), len(text), eid))
    return min(candidates)[-1] if candidates else None


def has_dangling_step(text):
    return isinstance(text, str) and bool(re.search(r'(?:^|\s)\d+\.\s*$', text))


def continuation_text_neighbors(anchor, elements):
    """Adjacent same-page lead-in list or broken-sentence continuation IDs."""
    p = anchor.payload
    if p.get('element_type') != 'paragraph' or not isinstance(p.get('text'), str):
        return []
    scope = page_key(anchor)
    text = p['text'].strip()
    if not text:
        return []
    dangling_step = has_dangling_step(text)
    dangling_punct = text.endswith((':', ',', ';', '-', '–'))
    mid_sentence = text[-1] not in '.!?)]»"\''
    need_next = dangling_step or dangling_punct or mid_sentence
    need_prev = text[0].islower()
    if not (need_next or need_prev):
        return []
    page_items = [
        e for e in (elements() if callable(elements) else elements)
        if (tuple(e.get(k) for k in ('document_id', 'version', 'generation_id', 'page')) == scope
            and e.get('element_type') == 'paragraph'
            and isinstance(e.get('text'), str) and e.get('text', '').strip())
    ]
    idx = next(
        (i for i, e in enumerate(page_items)
         if e.get('element_id') == p.get('element_id') and e.get('text') == p.get('text')),
        None,
    )
    if idx is None:
        return []
    result = []
    if need_prev and idx > 0:
        prev_el = page_items[idx - 1]
        if prev_el['text'].strip()[-1] not in '.!?':
            result.append(prev_el['element_id'])
    if need_next and idx + 1 < len(page_items):
        nxt_el = page_items[idx + 1]
        nxt_text = nxt_el['text'].strip()
        if len(nxt_text) >= 5 and (
            dangling_punct
            or dangling_step
            or nxt_text[0].islower()
            or ('\n' not in text and '\n' not in nxt_text)
        ):
            result.append(nxt_el['element_id'])
    return result


ROW_PACKING_VARIABLE = 'MAINTIDOC_P02C_ROW_PACKING'


def row_packing_enabled(environ=None):
    """P02c (CHG-0474) opt-in flag: '0' (default) or '1'."""
    import os
    env = os.environ if environ is None else environ
    value = env.get(ROW_PACKING_VARIABLE, '0')
    if value not in {'0', '1'}:
        raise ValueError(f'Invalid setting: {ROW_PACKING_VARIABLE}')
    return value == '1'


def reserve_top_seed(ordered, top, *, limit=5):
    """Keep the top scored seed in the first ``limit`` unique passages.

    A restored row group of another page may otherwise fill every slot. Adds no
    passage that was not already in ``ordered``; order is otherwise unchanged.
    """
    unique = {}
    for pair in ordered:
        unique.setdefault(str(pair[0].id), pair)
    pairs = list(unique.values())
    if top is None or any(str(p[0].id) == str(top[0].id) for p in pairs[:limit]):
        return pairs[:limit]
    rest = [p for p in pairs if str(p[0].id) != str(top[0].id)]
    return [top, *rest][:limit]


# CHG-0475 (F3b): cross-encoder relevance floor for keeping the top seed's slot.
ROW_PACKING_MIN_SCORE = 0.5


def strong_top_seed(chosen):
    """The first selected passage if the reranker judges it relevant, else None."""
    if not chosen:
        return None
    score = chosen[0][1]
    return chosen[0] if score is not None and score >= ROW_PACKING_MIN_SCORE else None
