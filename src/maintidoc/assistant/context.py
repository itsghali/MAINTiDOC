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
