"""Authorized native retrieval; text and visual scores stay in separate spaces.

The defaults preserve CHG-0091's baseline, not an optimized production setting.
IndexService remains the authority for provenance and current permissions.
"""
from maintidoc.observability import observed, span, track_passages, ACTIVE
from copy import deepcopy
from dataclasses import dataclass
import math
import time

from maintidoc.assistant.candidate_ranking import bilingual_expansions, discovery_pool, documentary_focus, lexical_tokens, weighted_rrf
from maintidoc.ingestion.model import IngestionError
from maintidoc.indexing.model import vector_hash
from maintidoc.indexing.vectors import COLLECTIONS, selector


@dataclass(frozen=True)
class RetrievalSettings:
    depth: int = 20
    rrf_k: int = 60
    text_mode: str = 'hybrid'
    expanded_bilingual: bool = True
    generic_channels: bool = False

    def __post_init__(self):
        if (type(self.depth) is not int or not 1 <= self.depth <= 100
                or type(self.rrf_k) is not int or not 1 <= self.rrf_k <= 1000
                or not isinstance(self.text_mode,str) or self.text_mode not in {'hybrid','dense','lexical','protected','candidate'}
                or type(self.expanded_bilingual) is not bool
                or type(self.generic_channels) is not bool
                or (self.generic_channels and self.text_mode != 'candidate')):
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
    if settings.text_mode in {'protected','candidate'} and settings.depth > 20:
        raise IngestionError('INVALID_CONFIG')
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

    def fetch_hits(kind, body):
        current()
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
        return hits

    def verify_hits(kind, hits):
        current()
        ids = {str(hit['id']) for hit in hits}
        eids = list(dict.fromkeys(hit['payload']['element_id'] for hit in hits))
        records = index.read(subject, index_id, kind, eids) if hits else []
        by_id = {str(record.id): record for record in records}
        if len(records) != len(ids) or set(by_id) != ids:
            raise IngestionError('CONSISTENCY_FAILED')
        for hit in hits:
            record = by_id[str(hit['id'])]
            # Never trust search payloads in place of current verified source records.
            for key in ('element_id', 'document_id', 'version', 'generation_id', 'index_id',
                        'authorized_groups', 'vector_sha256', 'page', 'text'):
                if hit['payload'].get(key) != record.payload.get(key):
                    raise IngestionError('CONSISTENCY_FAILED')
        current()
        return by_id

    def branch(kind, body):
        start = time.monotonic()
        hits = fetch_hits(kind, body)
        by_id = verify_hits(kind, hits)
        return [by_id[str(hit['id'])] for hit in hits], hits, time.monotonic() - start

    def text_branch(name, body):
        with span('retrieval.qdrant.' + name) as query_span:
            records, found, elapsed = branch('text', body)
            query_span.count(candidate_count=len(records))
            track_passages('channel.' + name, (record.payload for record in records),
                           scores=[hit['score'] for hit in found])
            return records, found, elapsed

    text_query = dict(prefetch=[
        dict(query=encoded['text'], filter=filt, limit=settings.depth, params={'exact': True}),
        dict(query={'text': {'query': question}}, using='text', filter=filt, limit=settings.depth)],
        query={'rrf': {'k': settings.rrf_k}}, filter=filt, limit=settings.depth, with_payload=True)
    if settings.text_mode in {'dense','lexical'}:
        text_query=dict(text_query['prefetch'][0 if settings.text_mode=='dense' else 1],with_payload=True)
    if settings.text_mode == 'candidate':
        start = time.monotonic()
        channels, weights, raw_hits = {}, {}, {}
        normalized = ' '.join(lexical_tokens(question))
        if settings.generic_channels:
            from maintidoc.assistant.generic_ranking import _STOP
            raw_toks = [t for t in lexical_tokens(question) if t not in _STOP]
            if raw_toks:
                normalized = ' '.join(dict.fromkeys(raw_toks))
        expansion = (bilingual_expansions(question, expanded=settings.expanded_bilingual,
                                          generic=settings.generic_channels)
                     if settings.expanded_bilingual or not settings.generic_channels else [])
        focus = documentary_focus(question) if settings.expanded_bilingual and not settings.generic_channels else ()
        variants = [('hybrid', text_query, 1),
                    ('dense', text_query['prefetch'][0], 1),
                    ('raw', text_query['prefetch'][1], 1)]
        if normalized and normalized != question:
            variants.append(('normalized', dict(text_query['prefetch'][1],
                query={'text': {'query': normalized}}), 2))
        if focus:
            variants.append(('focus', dict(text_query['prefetch'][1],
                query={'text': {'query': ' '.join(focus)}}), 2))
        elif expansion:
            if settings.generic_channels:
                # Keep bilingual targets + shared identifiers/cognates without diluting
                # BM25 with untranslated French/English query scaffolding.
                from maintidoc.assistant.candidate_ranking import TERMS, EXTENDED_TERMS, GENERIC_TERMS
                translated_src = set()
                exp_set = {t for phrase in expansion for t in lexical_tokens(phrase)}
                for left, right in (TERMS + EXTENDED_TERMS + GENERIC_TERMS):
                    l_toks, r_toks = lexical_tokens(left), lexical_tokens(right)
                    if set(r_toks) <= exp_set:
                        translated_src.update(l_toks)
                    if set(l_toks) <= exp_set:
                        translated_src.update(r_toks)
                shared = [t for t in lexical_tokens(normalized)
                          if t not in translated_src and len(t) >= 2
                          and t not in {'reference', 'references', 'numero', 'piece', 'pieces', 'part', 'number'}]
                bi_query = ' '.join(dict.fromkeys([*expansion, *shared])) or ' '.join([normalized, *expansion])
            else:
                bi_query = ' '.join([normalized, *expansion])
            variants.append(('bilingual', dict(text_query['prefetch'][1],
                query={'text': {'query': bi_query}}), 2))
        if settings.generic_channels:
            from maintidoc.assistant.query_intent import understand
            intent = understand(question)
            anchors = (*intent.identifiers, *intent.quantities)
            if anchors:
                variants.append(('identifiers', dict(text_query['prefetch'][1],
                    query={'text': {'query': ' '.join(anchors[:8])}}), 2))
        for name, body, weight in variants:
            branch_started = time.monotonic()
            with span('retrieval.qdrant.' + name) as query_span:
                raw_hits[name] = fetch_hits('text', dict(body, with_payload=True))
                query_span.count(candidate_count=len(raw_hits[name]))
            trace['timings'][name + '_search_seconds'] = time.monotonic() - branch_started
            channels[name] = [str(hit['id']) for hit in raw_hits[name]]
            weights[name] = weight
        # Every channel remains scoped and reauthorized, and every returned
        # hit is compared with the verified records before fusion. Reuse one
        # authoritative read of the union within this search only.
        verify_started = time.monotonic()
        with span('retrieval.qdrant.verify') as verification:
            records = verify_hits('text', [hit for group in raw_hits.values() for hit in group])
            verification.count(candidate_count=len(records))
        for name, ids in channels.items():
            track_passages('channel.' + name, (records[cid].payload for cid in ids),
                           scores=[hit['score'] for hit in raw_hits[name]])
        trace['timings']['candidate_verification_seconds'] = time.monotonic() - verify_started
        with span('retrieval.fusion') as fusion:
            ordered = weighted_rrf(channels, weights, constant=settings.rrf_k)
            pool = discovery_pool(ordered, *channels.values())
            fusion.count(candidate_count=len(pool))
        track_passages('fusion.per_index_ranked', (records[cid].payload for cid in ordered))
        candidates = [records[cid] for cid in pool]
        track_passages('fusion.per_index', (record.payload for record in candidates))
        hits = raw_hits['hybrid']
        elapsed = time.monotonic() - start
        trace['candidate'] = dict(channels=channels, weights=weights, candidate_count=len(pool),
                                  expanded_bilingual=settings.expanded_bilingual)
        if settings.generic_channels:
            trace['candidate']['dense_ranked'] = [dict(id=str(h['id']), score=h['score']) for h in raw_hits['dense']]
            trace['candidate']['generic_channels'] = True
    else:
        channel = {'dense': 'dense', 'lexical': 'raw'}.get(settings.text_mode, 'hybrid')
        candidates, hits, elapsed = text_branch(channel, text_query)
    if settings.text_mode == 'protected':
        dense_query = dict(
            text_query['prefetch'][0],
            with_payload=True
        )

        dense_records, dense_hits, dense_elapsed = text_branch('dense', dense_query)

        merged = {}

        for record in candidates[:5] + dense_records:
            merged.setdefault(str(record.id), record)

        candidates = list(merged.values())

        if not {str(r.id) for r in dense_records} <= set(merged):
            raise IngestionError('CONSISTENCY_FAILED')

        if len(candidates) > settings.depth + 5:
            raise IngestionError('CONSISTENCY_FAILED')

        trace['protected'] = dict(
            dense_query=dense_query,
            dense_ranked=[
                dict(id=str(h['id']), score=h['score'])
                for h in dense_hits
            ],
            candidate_ids=list(merged),
            dense_count=len(dense_records),
            candidate_count=len(candidates),
            candidate_limit=settings.depth + 5
        )

        elapsed += dense_elapsed
        current()
        track_passages('fusion.per_index', (record.payload for record in candidates))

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
        track_passages('channel.' + name, (record.payload for record in records),
                       scores=[hit['score'] for hit in hits])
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
