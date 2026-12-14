"""Read-only local-owner diagnostic of a term from PDF through prior retrieval.

Run with the existing local app environment. No models, writes, OCR, or reindex.
Only explicitly selected registered PDFs are opened; display excerpts locally.
"""
import argparse
import json
from pathlib import Path
import re

import pymupdf
from manual_processing import documents, current_document, state, service, SUBJECT, ROOT
from maintidoc.indexing.model import modality
from maintidoc.ingestion.model import IngestionError, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--document', required=True, help='Exact registered original filename')
    parser.add_argument('--term', required=True, help='Literal term to inspect')
    parser.add_argument('--question', required=True, help='Substring of an existing question')
    args = parser.parse_args()
    if not args.term.strip() or not args.question.strip():
        parser.error('A nonempty term and question are required')
    matches = [d for d in documents() if d.get('original_filename') == args.document
               or Path(d['path']).name == args.document]
    if len(matches) != 1:
        raise IngestionError('ACCESS_DENIED')
    doc = current_document(matches[0])
    job = state(doc)
    if not job or job.get('status') != 'INDEXED':
        raise IngestionError('DOCUMENT_NOT_INDEXED')
    index = service(doc)
    iid = job['index_id']
    row, principal = index._active(SUBJECT, iid)
    raw = index.ingestion.source(SUBJECT, job['generation_id'])
    if digest(raw) != doc['sha256']:
        raise IngestionError('CONSISTENCY_FAILED')
    report = index.ingestion.report(SUBJECT, job['generation_id'])
    pattern = re.compile(re.escape(args.term), re.IGNORECASE)
    source_hits = []
    with pymupdf.open(stream=raw, filetype='pdf') as pdf:
        for page in pdf:
            text = page.get_text()
            for hit in pattern.finditer(text):
                source_hits.append(dict(page=page.number+1,
                    excerpt=text[max(0,hit.start()-100):hit.end()+160]))
    elements = [e for e in report['elements'] if modality(e) == 'text'
                and pattern.search(e['text'])]
    ids = [e['element_id'] for e in elements]
    records = index.read(SUBJECT, iid, 'text', ids) if ids else []
    points = {r.payload['element_id']: str(r.id) for r in records}
    if set(points) != set(ids):
        raise IngestionError('CONSISTENCY_FAILED')

    prior = None
    root = ROOT / 'data/presentation/corpus_runs'
    for path in sorted(root.glob('*/result.json'), key=lambda p:p.stat().st_mtime, reverse=True):
        result = json.loads(path.read_bytes())
        if (args.question.casefold() in result.get('question','').casefold()
                and any(s['index_id']==iid and s['source_sha256']==doc['sha256']
                        for s in result.get('corpus_sources',[]))):
            prior = path
            break
    channels, ranks, selected = {}, {}, set()
    if prior:
        trace = json.loads((prior.parent/'corpus-retrieval.json').read_bytes())
        match = next((item for item in trace if item['index_id']==iid), {})
        channels = match.get('trace',{}).get('candidate',{}).get('channels',{})
        ranking = json.loads((prior.parent/'global-ranking.json').read_bytes())
        ranks = {item['point_id']: n for n,item in enumerate(ranking,1)}
        selected = {e['element_id'] for e in json.loads(prior.read_bytes()).get('evidence',[])
                    if e.get('index_id')==iid}
    current, current_principal = index._active(SUBJECT, iid)
    if current != row or current_principal.groups != principal.groups:
        raise IngestionError('ACCESS_DENIED')
    print(json.dumps(dict(
        document=args.document, term=args.term, pdf_text_match_count=len(source_hits),
        pdf_text_matches=source_hits[:40], extracted_text_match_count=len(elements),
        indexed_text_match_count=len(points), prior_run=prior.parent.name if prior else None,
        extracted_matches=[dict(page=e['page'],element=e['element_id'],text=e['text'][:600],
            global_rank=ranks.get(points[e['element_id']]),
            channel_ranks={name: values.index(points[e['element_id']])+1
                           for name,values in channels.items() if points[e['element_id']] in values},
            selected=e['element_id'] in selected) for e in elements[:40]],
        limitation='Literal text matches only; absence does not exclude an image-only or differently worded fact.'
    ),ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
