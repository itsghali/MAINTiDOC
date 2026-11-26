"""Authorized native retrieval; text and visual scores stay in separate spaces.

The defaults preserve CHG-0091's baseline, not an optimized production setting.
IndexService remains the authority for provenance and current permissions.
"""
from maintidoc.observability import observed, span, ACTIVE
from copy import deepcopy
from dataclasses import dataclass
import math
import time

from maintidoc.ingestion.model import IngestionError
from maintidoc.indexing.model import vector_hash
from maintidoc.indexing.vectors import COLLECTIONS, selector


@dataclass(frozen=True)
class RetrievalSettings:
    depth: int = 20
    rrf_k: int = 60
    text_mode: str = 'hybrid'

    def __post_init__(self):
        if (type(self.depth) is not int or not 1 <= self.depth <= 100
                or type(self.rrf_k) is not int or not 1 <= self.rrf_k <= 1000
                or not isinstance(self.text_mode,str) or self.text_mode not in {'hybrid','dense','lexical'}):
            raise IngestionError('INVALID_CONFIG')


def _authority(index, subject, index_id):
    row, principal = index._active(subject, index_id)
    return deepcopy({key: row[key] for key in (
        'document_id', 'version', 'extraction_generation', 'policy_revision',
        'authorized_groups', 'manifest')}), frozenset(principal.groups)


@observed('retrieval.hybrid')
def search(index, subject, index_id, question, encoded, query, settings=None):
    """Query(path, body) is the adapter's HTTP transport, never supplied by the UI.

    Every branch is prefiltered and reauthorized. Returned hits are matched to
    IndexService-verified records before callers may rerank or render them.
    """
    settings = settings or RetrievalSettings()
    if ACTIVE.get() is not None:
        ACTIVE.get().reference('index_ref',index_id)
        ACTIVE.get().count(depth=settings.depth, rrf_k=settings.rrf_k, timing_available=False)
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise IngestionError('INVALID_REQUEST')
    if not isinstance(encoded, dict) or 'text' not in encoded:
        raise IngestionError('CONSISTENCY_FAILED')
    for name, size in [('text', 1024), ('visual_text', 512), ('visual_photo', 512)]:
        if name in encoded:
            vector = encoded[name]
            if (not isinstance(vector, list)
                    or any(type(v) not in (int, float) for v in vector)):
                raise IngestionError('CONSISTENCY_FAILED')
            vector_hash(vector, size)
    authority, groups = _authority(index, subject, index_id)
    filt = selector(index_id, authority['document_id'], authority['version'],
                    authority['extraction_generation'], groups).model_dump(mode='json', exclude_none=True)
    trace = dict(filter=filt, settings=dict(depth=settings.depth, rrf_k=settings.rrf_k,
                 text_mode=settings.text_mode, exact=True), visual_branches={}, timings={})

    def current():
        if _authority(index, subject, index_id) != (authority, groups):
            raise IngestionError('ACCESS_DENIED')

    def branch(kind, body):
        current()
        start = time.monotonic()
        response = query('/collections/' + COLLECTIONS[kind][0] + '/points/query', body)
        current()
        try:
            hits = response['result']['points']
            if not isinstance(hits, list) or len(hits) > settings.depth:
                raise ValueError()
            ids = [str(h['id']) for h in hits]
            eids = [h['payload']['element_id'] for h in hits]
            if (len(set(ids)) != len(ids) or len(set(eids)) != len(eids)
                    or any(not isinstance(eid, str) for eid in eids)
                    or any(type(h['score']) not in (int, float)
                           or not math.isfinite(h['score']) for h in hits)):
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise IngestionError('CONSISTENCY_FAILED') from None
        records = index.read(subject, index_id, kind, eids) if hits else []
        by_id = {str(record.id): record for record in records}
        if len(records) != len(ids) or set(by_id) != set(ids):
            raise IngestionError('CONSISTENCY_FAILED')
        for hit in hits:
            record = by_id[str(hit['id'])]
            # Never trust search payloads in place of current verified source records.
            for key in ('element_id', 'document_id', 'version', 'generation_id', 'index_id',
                        'authorized_groups', 'vector_sha256', 'page', 'text'):
                if hit['payload'].get(key) != record.payload.get(key):
                    raise IngestionError('CONSISTENCY_FAILED')
        current()
        return [by_id[pid] for pid in ids], hits, time.monotonic() - start

    text_query = dict(prefetch=[
        dict(query=encoded['text'], filter=filt, limit=settings.depth, params={'exact': True}),
        dict(query={'text': {'query': question}}, using='text', filter=filt, limit=settings.depth)],
        query={'rrf': {'k': settings.rrf_k}}, filter=filt, limit=settings.depth, with_payload=True)
    if settings.text_mode!='hybrid':
        text_query=dict(text_query['prefetch'][0 if settings.text_mode=='dense' else 1],with_payload=True)
    candidates, hits, elapsed = branch('text', text_query)
    if ACTIVE.get() is not None: ACTIVE.get().count(candidate_count=len(candidates))
    trace.update(text_query=text_query, text_ranked=[dict(id=str(h['id']), score=h['score']) for h in hits])
    trace['timings']['text_search_and_verification_seconds'] = elapsed
    visual_ranks, visual_records = {}, {}
    for name in ('visual_text', 'visual_photo'):
        if name not in encoded:
            continue
        body = dict(query=encoded[name], filter=filt, limit=settings.depth,
                    params={'exact': True}, with_payload=True)
        with span('retrieval.visual'):
            records, hits, elapsed = branch('visual', body)
        trace['visual_branches'][name] = dict(filter=filt, query=body,
            ranked=[dict(id=str(h['id']), score=h['score']) for h in hits])
        trace['timings'][name + '_search_and_verification_seconds'] = elapsed
        for rank, record in enumerate(records, 1):
            eid = record.payload['element_id']
            visual_ranks[eid] = visual_ranks.get(eid, 0) + 1 / (settings.rrf_k + rank)
            visual_records[eid] = record
    current()
    return dict(candidates=candidates, visual_ranks=visual_ranks,
                visual_records=visual_records, trace=trace,
                policy_revision=authority['policy_revision'])


def rerank(candidates, scores):
    """Reject invalid scores and preserve retrieval order for tied scores."""
    if (not isinstance(scores, list) or len(scores) != len(candidates)
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in scores)):
        raise IngestionError('CONSISTENCY_FAILED')
    return sorted(zip(candidates, scores), key=lambda pair: -pair[1])
