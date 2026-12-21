"""Bounded, extractive issue lists. Original indexed passages remain authority.

PDF geometry identifies the first column of explicit issue/cause/solution tables.
It never turns cause-column fragments into independent equipment problems.
"""
import re
import unicodedata
from maintidoc.ingestion.model import IngestionError, digest
from maintidoc.assistant.grounding import MAX_CLAIMS, normalized, validate_packet, safe_response, LIST_SCOPE, LIST_NO_TABLE

SCOPE = LIST_SCOPE
NO_TABLE = LIST_NO_TABLE
MAX_ROWS = 64


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))


def requested(question):
    q = fold(question)
    return bool(re.search(r'\b(liste|lister|list|enumer|enumerer|tous|toutes|all)\w*\b', q)
                and re.search(r'\b(problemes?|problems?|erreurs?|errors?|defauts?|faults?)\b', q))


def scan(raw, elements):
    import pymupdf
    entries = []
    pages = []
    pdf = pymupdf.open(stream=raw, filetype='pdf')
    try:
        for page in pdf:
            words = page.get_text('words', sort=True)
            headers = [w for w in words if fold(w[4]).strip(':') in {'erreur/probleme', 'error/problem'}]
            for header in headers:
                causes = [w for w in words if fold(w[4]) in {'causes', 'cause'}
                          and abs(w[1]-header[1]) < 3 and w[0] > header[0]]
                solutions = [w for w in words if fold(w[4]) in {'solution', 'solutions'}
                             and abs(w[1]-header[1]) < 3]
                if not causes or not solutions:
                    continue
                boundary = min(w[0] for w in causes)
                pages.append(page.number+1)
                for e in sorted(elements, key=lambda x: (x.get('bbox') or [0, 0])[1]):
                    box = e.get('bbox')
                    if (e.get('page') != page.number+1 or e.get('element_type') != 'paragraph'
                            or not box or abs(box[0]-header[0]) > 5
                            or box[1] <= header[3] or box[1] >= page.rect.height-45):
                        continue
                    chosen = [w for w in words if box[0]-1 <= w[0] < boundary-2
                              and box[1]-1 <= w[1] and w[3] <= box[3]+1]
                    label = normalized(' '.join(w[4] for w in chosen))
                    text = e.get('text', '')
                    if label and len(label) <= 220 and normalized(label) in normalized(text):
                        entries.append(dict(label=label, element_id=e['element_id'], page=e['page']))
    finally:
        pdf.close()
    # Repeated symptoms on different pages are a single entry with a real source.
    seen = set()
    unique = []
    for entry in entries:
        key = fold(entry['label'])
        if key not in seen:
            seen.add(key)
            unique.append(entry)
    return unique[:MAX_ROWS], sorted(set(pages)), len(unique) > MAX_ROWS


def plan(app, sources, question):
    # Explicit equipment/model tokens select a scope only among authorized sources.
    stop = set('liste listes lister list enumerate tous toutes all les le la des de du the a an of for can you me give possible connus connues known problems problemes probleme problem erreurs erreur errors error defauts defaut faults fault quels quelles sont please peux tu moi donne avec causes solutions et'.split())
    terms = {t for t in re.findall(r'[a-z0-9]+', fold(question)) if len(t) > 2 and t not in stop}
    matched = [s for s in sources if terms & set(re.findall(r'[a-z0-9]+', fold(
        s['profile']['title']+' '+' '.join(e['text'] for e in s['profile']['excerpts']))))]
    found = []
    # Examine every authorized source before applying any documentary scope.
    for source in sources:
        index = source['index']
        report = index.ingestion.report(app.SUBJECT, source['job']['generation_id'])
        raw = index.ingestion.source(app.SUBJECT, source['job']['generation_id'])
        if digest(raw) != source['document']['sha256']:
            raise IngestionError('CONSISTENCY_FAILED')
        items, pages, truncated = scan(raw, report['elements'])
        if items:
            found.append((source, items, pages, truncated))
    if terms:
        matched_ids={s['document']['sha256'] for s in matched}
        found=[entry for entry in found if entry[0]['document']['sha256'] in matched_ids]
    options = [s['profile']['title'] for s, _, _, _ in found]
    if len(found) != 1:
        return dict(reason=SCOPE if len(found) > 1 else NO_TABLE, options=options, evidence=[], items=[])
    source, items, pages, truncated = found[0]
    index = source['index']
    records = index.read(app.SUBJECT, source['job']['index_id'], 'text', [i['element_id'] for i in items])
    by_element = {r.payload['element_id']: r for r in records}
    evidence = []
    for i, item in enumerate(items):
        record = by_element.get(item['element_id'])
        if record is None:
            raise IngestionError('CONSISTENCY_FAILED')
        p = record.payload
        text = p['text'][:1000]
        if normalized(item['label']) not in normalized(text) or len(text) < 12:
            raise IngestionError('CONSISTENCY_FAILED')
        eid = 'S'+str(i+1)
        evidence.append(dict(evidence_id=eid, kind='text', element_id=p['element_id'], point_id=str(record.id),
            vector_sha256=p['vector_sha256'], page=p['page'], document_id=p['document_id'], version=p['version'],
            text=text, reranker_score=None, source_sha256=source['document']['sha256'],
            generation_id=source['job']['generation_id'], index_id=source['job']['index_id'], text_sha256=digest(text.encode())))
        item['source_id'] = eid
    value = dict(mode='extractive_issue_catalogue_v1', title=source['profile']['title'],
                 source_sha256=source['document']['sha256'], items=items, evidence=evidence,
                 pages=pages, truncated=truncated, coverage='identified_first_column_rows', reason='', options=options)
    validate(value)
    return value


def validate(value):
    if value.get('reason') in {SCOPE, NO_TABLE}:
        if value.get('items') or value.get('evidence'):
            raise IngestionError('CONSISTENCY_FAILED')
        return
    if value.get('mode') != 'extractive_issue_catalogue_v1' or not 1 <= len(value.get('items', [])) <= MAX_ROWS:
        raise IngestionError('CONSISTENCY_FAILED')
    validate_packet(value['evidence'], max_items=MAX_ROWS)
    sources = {e['evidence_id']: e for e in value['evidence']}
    if len(sources) != len(value['items']):
        raise IngestionError('CONSISTENCY_FAILED')
    seen = set()
    for item in value['items']:
        e = sources.get(item.get('source_id'))
        if (e is None or item['source_id'] in seen or not item.get('label')
                or item['page'] != e['page'] or item['element_id'] != e['element_id']
                or e['source_sha256'] != value['source_sha256']
                or normalized(item['label']) not in normalized(e['text'])):
            raise IngestionError('CONSISTENCY_FAILED')
        seen.add(item['source_id'])


def answer(value):
    validate(value)
    if value.get('reason'):
        return safe_response(value['reason'], False)
    result = safe_response('', False)
    result.update(decision='answer', clarification='', claims=[dict(
        statement='Entrée documentée : '+i['label'], source_id=i['source_id'],
        quote=value['evidence'][n]['text']) for n, i in enumerate(value['items'][:MAX_CLAIMS])])
    return result
