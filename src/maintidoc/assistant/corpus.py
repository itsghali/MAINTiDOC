"""Authorized multi-document retrieval. Descriptions aid ranking, never citations."""
from maintidoc.observability import observed, span, track_passages, ACTIVE
from copy import deepcopy
from functools import wraps
import json
from pathlib import Path
import os
import re
import tempfile
import base64
import time
from maintidoc.assistant.request_router import query_placement
from maintidoc.assistant.runtime_manifest import request_models, verified_runtime_models
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes

from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.assistant.context import (
    page_key, aligned_text_neighbors, split_table_context,
    continuation_text_neighbors, has_dangling_step, linked_procedure_ids, matching_table_group,
    procedure_anchor_order,
)
from maintidoc.assistant.a3_quality import photo_page_seeds, photo_page_text_ids, prefer_photo_pages
from maintidoc.assistant import diagram_reading
from maintidoc.assistant.retrieval import RetrievalSettings, search, rerank
from maintidoc.assistant.candidate_ranking import (channel_preserving_order, documentary_focus, focused_candidates,
                                                   lexical_tokens, rerank_prefix, route_question, weighted_rrf)
from maintidoc.assistant.reference_guard import row_reference
from maintidoc.assistant.component_lookup import preferred_lookup
from maintidoc.assistant.rerank_representation import reranker_text
from maintidoc.assistant.context_packing import (
    contextual_manifest, pack_texts, section_fields
)
from maintidoc.assistant.grounding import (authorize_packet, validate_packet, validate_answer, check_receipt,
                                          verified_visual_bindings)

CORPUS_SHA = digest(b'maintidoc-authorized-corpus-v1')


def ordered_source_reads(app, fn, items):
    """Experimental bounded I/O overlap; every source is verified afresh.

    Each task gets its own copied context (including request identity, private
    execution and diagnostics). Join all tasks before leaving the guard; never
    return a partial result, cache authority, or run model calls here.
    """
    items = list(items)
    if getattr(app, 'CANDIDATE_PARALLEL_SOURCE_READS', False) is not True or len(items) < 2:
        return [fn(item) for item in items]
    from concurrent.futures import ThreadPoolExecutor
    from contextvars import copy_context
    with ThreadPoolExecutor(max_workers=min(4, len(items)), thread_name_prefix='maintidoc-source') as pool:
        futures = [pool.submit(copy_context().run, fn, item) for item in items]
        return [future.result() for future in futures]


def evidence_entry(number, record, source, kind, text='', score=None, adaptive=False):
    payload = record.payload
    return dict(evidence_id=f'S{number}', kind=kind, element_id=payload['element_id'],
                point_id=str(record.id), vector_sha256=payload['vector_sha256'],
                page=payload['page'], document_id=payload['document_id'], version=payload['version'],
                text=text, reranker_score=score, source_sha256=source['document']['sha256'],
                generation_id=source['job']['generation_id'], index_id=source['job']['index_id'],
                text_sha256=digest(text.encode('utf-8')), **section_fields(payload, adaptive and kind=='text'))


def profile(document, elements):
    """Extractive, source-addressed description; unknown equipment stays unknown."""
    excerpts=[];remaining=900
    for e in elements:
        if e['page']>2 or e['element_type'] not in {'paragraph','ocr_text'} or not e['text'].strip():continue
        text=e['text'][:remaining]
        excerpts.append(dict(page=e['page'],element_id=e['element_id'],text=text))
        remaining-=len(text)
        if remaining<=0:break
    description=' '.join(' '.join(e['text'].split()) for e in excerpts)[:360]
    return dict(title=document.get('original_filename') or Path(document['path']).name,
                method='extractive_pdf_description_v2',source_sha256=document['sha256'],excerpts=excerpts,
                description=description,description_pages=sorted({e['page'] for e in excerpts}))


@observed('request.sources')
def open_sources(app, *, start_stores=True):
    from maintidoc.security.documents import authorization_phase
    with authorization_phase(app):
        return _open_sources(app,start_stores=start_stores)


def _open_sources(app, *, start_stores):
    from manual_processing import documents
    sources=[];pending=0;denied=0
    entries=[]
    for document in (app.documents() if hasattr(app,'documents') else documents()):
        job=app.state(document)
        if not job or job.get('status')!='INDEXED':pending+=1;continue
        entries.append((document,job))

    def admit(entry, *, startup=False):
        document,job=entry
        index=app.ready_service(document) if startup else app.service(document)
        try:
            # All checks remain live; reuse a READ COMMITTED connection for
            # this source. The profile requires only the already supported
            # first-two-page projection, not a complete extraction report.
            with index.ingestion.database.read_transaction(), span('request.integrity'):
                row,principal=index._active(app.SUBJECT,job['index_id'])
                row=deepcopy(row)
                groups=frozenset(principal.groups)
                with span('request.integrity_local_pdf'):
                    document=app.current_document(document)
                with span('request.integrity_profile'):
                    elements=index.ingestion.profile_elements(app.SUBJECT,job['generation_id'],
                                                              policy_revision=row['policy_revision'])
                from maintidoc.assistant.grounding import verify_pdf
                verify_pdf(index,app.SUBJECT,job['index_id'],row['policy_revision'],
                           job['generation_id'],document['sha256'],allow_reuse=True)
                current, current_principal=index._active(app.SUBJECT,job['index_id'])
                if (current != row or frozenset(current_principal.groups) != groups):
                    raise IngestionError('ACCESS_DENIED')
        except IngestionError as error:
            if error.code=='ACCESS_DENIED':return None
            raise
        return dict(document=document,job=job,index=index,row=row,principal=principal,
                    profile=profile(document,elements))

    # Initialize stores once, before dispatching independent reads. Retain the
    # original retry/admission order if the first candidate is unauthorized.
    offset=0
    while start_stores and not sources and offset<len(entries):
        value=admit(entries[offset],startup=True)
        offset+=1
        if value is None:denied+=1
        else:sources.append(value)
    for value in ordered_source_reads(app,admit,entries[offset:]):
        if value is None:denied+=1
        else:sources.append(value)
    if not sources:raise IngestionError('DOCUMENT_NOT_INDEXED')
    return sources,dict(indexed=len(sources),pending=pending,excluded=denied)


def manifest(sources):
    return [dict(source_sha256=s['document']['sha256'],index_id=s['job']['index_id'],
                 generation_id=s['job']['generation_id'],policy_revision=s['row']['policy_revision'],
                 groups=sorted(s['principal'].groups),profile=s['profile']) for s in sources]


@observed('request.corpus_reauthorization')
def authorize(app,result):
    """Revalidate every searched source, and each selected passage, on every display."""
    from maintidoc.security.documents import authorization_phase
    with authorization_phase(app):
        return _authorize(app,result)


def coalesce_reauthorization_enabled():
    """P02b (CHG-0466, owner decision): in-turn graph re-checks use a revision query."""
    return os.environ.get('MAINTIDOC_COALESCE_REAUTHORIZATION', '1') == '1'


@observed('request.corpus_revision_check')
def revision_check(app,result):
    """Light in-turn authority check (owner decision CHG-0466, Phase 5 control changed).

    For every searched source: still catalogued, same INDEXED job/index/generation,
    and one live authority query (active index, policy revision, groups) equal to
    the turn snapshot. It does not re-read the PDF, profile or packet elements: the
    full ``authorize`` runs when sources are opened, inside retrieval (before
    ranking and on the packed evidence) and twice at the end of the job, before the
    result is persisted and displayed; display re-authorizes again. A revocation
    landing mid-turn is caught by the next check and never displayed.
    """
    from maintidoc.security.documents import authorization_phase
    from manual_processing import documents
    with authorization_phase(app):
        catalog={d['sha256']:d for d in (app.documents() if hasattr(app,'documents') else documents())}
        snapshots=result.get('corpus_sources')
        if result.get('source_sha256')!=CORPUS_SHA or not isinstance(snapshots,list) or not snapshots:
            raise IngestionError('CONSISTENCY_FAILED')
        seen=set()
        checks=[]
        for snap in snapshots:
            sha=snap['source_sha256']
            if sha in seen or sha not in catalog:raise IngestionError('ACCESS_DENIED')
            seen.add(sha)
            document=catalog[sha];job=app.state(document)
            if (not job or job.get('status')!='INDEXED' or job['index_id']!=snap['index_id']
                    or job['generation_id']!=snap['generation_id']):
                raise IngestionError('ACCESS_DENIED')
            checks.append((snap,app.service(document)))

        def verify(check):
            snap,index=check
            with index.ingestion.database.read_transaction(), span('request.revision_active'):
                row,principal=index._active(app.SUBJECT,snap['index_id'])
            if row['policy_revision']!=snap['policy_revision'] or sorted(principal.groups)!=snap['groups']:
                raise IngestionError('ACCESS_DENIED')
            return True
        ordered_source_reads(app,verify,checks)
        for e in result.get('evidence') or []:
            if e.get('source_sha256') not in seen:raise IngestionError('CONSISTENCY_FAILED')
    return True


def _authorize(app,result):
    from manual_processing import documents
    catalog={d['sha256']:d for d in (app.documents() if hasattr(app,'documents') else documents())}
    snapshots=result.get('corpus_sources')
    if result.get('source_sha256')!=CORPUS_SHA or not isinstance(snapshots,list) or not snapshots:
        raise IngestionError('CONSISTENCY_FAILED')
    validate_packet(result['evidence'])
    packet=list(result['evidence'])
    max_items=7
    if 'listing' in result:
        from maintidoc.assistant.issue_catalogue import validate
        validate(result['listing'])
        for e in result['listing']['evidence']:
            existing=next((p for p in packet if p['evidence_id']==e['evidence_id']),None)
            if existing is not None and existing!=e:raise IngestionError('CONSISTENCY_FAILED')
            if existing is None:packet.append(e)
        max_items=64
        validate_packet(packet,max_items=max_items)
    known={};sources={};checks=[]
    for snap in snapshots:
        sha=snap['source_sha256']
        if sha in known or sha not in catalog:raise IngestionError('ACCESS_DENIED')
        document=catalog[sha];job=app.state(document)
        if (not job or job.get('status')!='INDEXED' or job['index_id']!=snap['index_id']
            or job['generation_id']!=snap['generation_id']):raise IngestionError('ACCESS_DENIED')
        index=app.service(document)
        selected=[e for e in packet if e.get('source_sha256')==sha]
        checks.append((sha,snap,document,index,selected))
        known[sha]=snap

    def verify_source(check):
        sha,snap,document,index,selected=check
        with index.ingestion.database.read_transaction(), span('request.integrity'):
            _, principal = index._active(app.SUBJECT, snap['index_id'])
            if sorted(principal.groups) != snap['groups']:
                raise IngestionError('ACCESS_DENIED')
            raw=authorize_packet(index,app.SUBJECT,snap['index_id'],snap['policy_revision'],
                                         snap['generation_id'],sha,selected,max_items=max_items)
            with span('request.integrity_profile'):
                elements = index.ingestion.profile_elements(app.SUBJECT, snap['generation_id'],
                                                            policy_revision=snap['policy_revision'])
                if profile(document, elements) != snap['profile']:
                    raise IngestionError('CONSISTENCY_FAILED')
        return sha,raw

    sources=dict(ordered_source_reads(app,verify_source,checks))
    for e in packet:
        snap=known.get(e.get('source_sha256'))
        if not snap or e.get('index_id')!=snap['index_id'] or e.get('generation_id')!=snap['generation_id']:
            raise IngestionError('CONSISTENCY_FAILED')
    if result.get('photo_sha256'):
        photo=next((p for p in app.registered_images() if p['sha256']==result['photo_sha256']),None)
        if photo is None:raise IngestionError('ACCESS_DENIED')
        app.read_registered_image(photo)
    if 'answer' in result:
        allow_visual=(result.get('orchestration',{}).get('mode')=='documentary' and not result.get('photo_sha256'))
        validate_answer(result['answer'],result['evidence'],bool(result.get('photo_sha256')),
                        allow_visual=allow_visual,generic_documentary=allow_visual)
        check_receipt(result)
        answer = result['answer']
        if 'calculation' in answer or (answer['decision']=='clarify' and answer['claims']):
            from maintidoc.assistant.grounding import apply_review
            critique = result.get('execution',{}).get('review',{}).get('critique')
            if apply_review(answer,critique) != answer:
                raise IngestionError('UNSUPPORTED_CITATION')
        bindings=verified_visual_bindings(result)
        if bindings:
            indexes={sha:(index,snap) for sha,snap,_,index,_ in checks}
            for item in result['evidence']:
                if item['evidence_id'] not in bindings:continue
                index,snap=indexes[item['source_sha256']]
                with index.ingestion.database.read_transaction(), span('request.integrity_visual_citation'):
                    raw=index.source(app.SUBJECT,snap['index_id'],item['element_id'])
                    if digest(raw)!=bindings[item['evidence_id']]:raise IngestionError('CONSISTENCY_FAILED')
                    current,_=index._active(app.SUBJECT,snap['index_id'])
                    if current['policy_revision']!=snap['policy_revision']:raise IngestionError('ACCESS_DENIED')
    return sources


def bind_query_models(entries, *, consolidate=False):
    """Verify every index binding and check a shared locked inventory only once."""
    from maintidoc.context_index import ContextIndexConfig
    from maintidoc.indexing.model import IndexConfig

    first_index, first_expected = entries[0]
    if consolidate and any(expected != first_expected
                           or index.config.runtime_versions != first_index.config.runtime_versions
                           for index, expected in entries):
        raise IngestionError('MODEL_UNAVAILABLE')
    shared = (consolidate and os.name == 'nt'
              and type(first_index.config) in (IndexConfig, ContextIndexConfig)
              and all(type(index.config) is type(first_index.config) and index.config == first_index.config
                      for index, _ in entries))

    previous, versions, hits, checks = None, None, 0, 0
    scope = None
    try:
        from maintidoc.assistant.service_bindings import _SCOPE
        scope = _SCOPE.get()
    except Exception:
        scope = None
    for index, expected in entries:
        if checks == 0 or not shared:
            if scope is not None:
                models, enabled, hit = scope.verified_manifest(
                    index.config, expected, lambda idx=index, exp=expected: request_models(idx.config, exp)
                )
            else:
                models, enabled, hit = request_models(index.config, expected)
            checks += 1
            hits += int(hit)
            if previous is not None and (models != previous or index.config.runtime_versions != versions):
                raise IngestionError('MODEL_UNAVAILABLE')
            previous, versions = models, index.config.runtime_versions
            stamp = digest(canonical(models).encode())
        index._assistant_cached_models = models if enabled else None
        index._assistant_model_stamp = stamp
    return hits, checks, [first_index] if shared else [index for index, _ in entries]


def _is_header_banner(payload):
    """Identify single-line headers or bare ALL-CAPS model/section tags without factual body."""
    if payload.get('element_type', 'paragraph') != 'paragraph':
        return False
    text = payload.get('text', '').strip()
    if not text or len(text) > 80 or '\n' in text:
        return False
    if re.search(r'[.!?:;=,()]', text):
        return False
    if re.search(
        r'\d+(?:[.,]\d+)?\s*(?:%|°[CF]|mV|kV|V|mA|A|kW|W|kg|g|mm|cm|m|kPa|Pa|bar|ms|s|min|h)\b',
        text,
    ):
        return False
    if text.count(' | ') == 1 or text.count(' / ') == 1:
        return True
    words = text.split()
    return (
        len(text) <= 40
        and len(words) <= 4
        and text == text.upper()
        and any(ch.isalnum() for ch in text)
    )


def choose_text(ranked,pages,*,generic=False):
    # Section labels locate content but are not factual answer evidence.
    from maintidoc.assistant.issue_catalogue import fold
    useful=[];banners=[];texts=set()
    headings, duplicates = [], []
    for record,score in ranked:
        p=record.payload;text=' '.join(fold(p['text']).split())
        key=(*page_key(record)[:3],text)
        if not generic and (re.fullmatch(r'(?:\d+[.\d]*\s*)?(?:resolution des problemes|troubleshooting|depannage)',text)
            or text in {'erreur/probleme causes solution','error/problem causes solution'}
            or text.startswith(('reportez-vous aux tableaux de depannage','refer to the troubleshooting tables'))):
            headings.append(p)
            continue
        if key in texts:
            duplicates.append(p)
            continue
        texts.add(key)
        if generic and _is_header_banner(p):
            banners.append((record,score))
        else:
            useful.append((record,score))
    track_passages('context.excluded_heading', headings)
    track_passages('context.excluded_duplicate', duplicates)
    ranked=useful if (not generic or useful) else banners
    from maintidoc.assistant.a3_quality import compact_ocr_prefix
    chosen=compact_ocr_prefix(ranked) if generic else []
    keys=list(dict.fromkeys(page_key(record) for record, _ in chosen))
    seen={str(record.id) for record, _ in chosen}
    had_prefix = bool(chosen)
    page_cap = min(pages, 3) if generic else pages
    # Relative coherence guard: when the primary page already has a linked
    # group (>= 2 passages) and a scored tail page from the SAME document drops
    # sharply below top_score, do not let that weak tail page displace primary
    # same-page passages. Competing documents (different doc[:3]) are never skipped.
    primary_key = page_key(ranked[0][0]) if ranked else None
    primary_page_count = sum(1 for r, _ in ranked if page_key(r) == primary_key) if primary_key else 0
    scored_values = [s for _, s in ranked if s is not None]
    top_score = max(scored_values) if scored_values else None

    def _is_weak_same_doc_tail(record, score):
        if primary_key is None or primary_page_count < 2 or top_score is None or top_score <= 0 or score is None:
            return False
        key = page_key(record)
        return (
            key != primary_key
            and key[:3] == primary_key[:3]
            and score < 0.5 * top_score
            and (top_score - score) >= 0.35
        )

    def _is_irrelevant_foreign_doc(record, score):
        if primary_key is None or top_score is None or top_score <= 0 or score is None:
            return False
        key = page_key(record)
        return key[:3] != primary_key[:3] and score < 0.02 * top_score

    for record,score in ranked:
        key=page_key(record)
        if _is_weak_same_doc_tail(record, score) or _is_irrelevant_foreign_doc(record, score):
            continue
        if len(chosen)<5 and key not in keys and len(keys)<page_cap:
            keys.append(key);chosen.append((record,score));seen.add(str(record.id))
    for idx, (record, score) in enumerate(ranked[:5] if (generic and not had_prefix) else ranked):
        if _is_irrelevant_foreign_doc(record, score):
            continue
        if len(chosen)<5 and str(record.id) not in seen and (
            page_key(record) in keys
            or (generic and not had_prefix and idx == 4 and record.payload.get('element_type') == 'table')
        ):
            if page_key(record) not in keys:
                keys.append(page_key(record))
            chosen.append((record,score));seen.add(str(record.id))
    if len(chosen)<2:
        for record,score in ranked:
            key=page_key(record)
            if _is_irrelevant_foreign_doc(record, score):
                continue
            if len(chosen)<5 and key not in keys and len(keys)<page_cap and str(record.id) not in seen:
                keys.append(key);chosen.append((record,score));seen.add(str(record.id))
    if generic and len(chosen)<5 and page_cap<pages:
        for record,score in ranked:
            key=page_key(record)
            if len(chosen)<5 and key not in keys and len(keys)<pages and str(record.id) not in seen:
                keys.append(key);chosen.append((record,score));seen.add(str(record.id))
    if generic and len(chosen)<5:
        for record,score in ranked:
            if len(chosen)<5 and page_key(record) in keys and str(record.id) not in seen:
                chosen.append((record,score));seen.add(str(record.id))
    if generic and useful and banners:
        for record, score in banners:
            if len(chosen) < 5 and str(record.id) not in seen:
                chosen.append((record, score)); seen.add(str(record.id))
        ranked = useful + banners
    track_passages('context.excluded_budget', (record.payload for record, _ in ranked
                                              if str(record.id) not in seen))
    return chosen


def _page_banners_for(candidates, owners, context_reports=None, *, subject='assessor'):
    """Collect short non-numeric-only page banners per (index_id, page) for scoring only."""
    by_page = {}

    def _tag(payload):
        if not _is_header_banner(payload):
            return None
        t = ' '.join(payload.get('text', '').split())
        if len(t) < 2:
            return None
        if not (any(ch.isalpha() for ch in t) or len(t) >= 4):
            return None
        return t

    pages_seen = set()
    for r in candidates:
        p = r.payload
        iid, pg = p.get('index_id'), p.get('page')
        if iid and pg is not None:
            pages_seen.add((iid, pg, str(r.id)))
            tag = _tag(p)
            if tag:
                bucket = by_page.setdefault((iid, pg), [])
                if tag not in bucket and len(bucket) < 3:
                    bucket.append(tag)
    if context_reports is not None:
        source_by_iid = {}
        for _, _, rid in pages_seen:
            src = owners.get(rid)
            if src and src.get('job', {}).get('index_id'):
                source_by_iid.setdefault(src['job']['index_id'], src)
        needed_pages = {}
        for iid, pg, _ in pages_seen:
            needed_pages.setdefault(iid, set()).add(pg)
        for iid, pgs in needed_pages.items():
            src = source_by_iid.get(iid)
            if not src:
                continue
            if iid in context_reports:
                page_elements = context_reports[iid]
            else:
                ing = getattr(src.get('index'), 'ingestion', None)
                if not callable(getattr(ing, 'report', None)):
                    continue
                # Banners need only the candidate pages. A page-scoped read
                # passes the same authorization checks; it is not cached as
                # the full report used for neighbor lookup.
                with span('retrieval.element_report'):
                    page_elements = ing.report(subject, src['job']['generation_id'],
                                               pages=sorted(pgs))['elements']
            for el in page_elements:
                pg = el.get('page')
                if pg in pgs:
                    tag = _tag(el)
                    if tag:
                        bucket = by_page.setdefault((iid, pg), [])
                        if tag not in bucket and len(bucket) < 3:
                            bucket.append(tag)
    return {k: ' | '.join(v) for k, v in by_page.items()}


def rank_candidate_corpus(app, index, folder, question, candidates, texts, retrieved, owners, execution, *, context_reports=None, subject='assessor', scoped_rows=False, page_dedupe=False):
    """Rank the already authorized pool. Generation and citation checks are unchanged."""
    by_id = {str(record.id): record for record in candidates}
    r2_depth = os.environ.get('MAINTIDOC_R2_RERANK_DEPTH')
    if r2_depth and (r2_depth not in {'20', '40'}
                     or hasattr(app, 'CANDIDATE_RERANK_DEPTH')
                     or getattr(app, 'CANDIDATE_GENERIC_RANKING', False)
                     or getattr(app, 'CANDIDATE_ADAPTIVE_ROUTING', False)
                     or getattr(app, 'CANDIDATE_SCOPED_RANKING', False)
                     or scoped_rows):
        raise IngestionError('INVALID_CONFIG')
    if getattr(app, 'CANDIDATE_GENERIC_RANKING', False) is True:
        from maintidoc.assistant.generic_ranking import plan
        from maintidoc.assistant.worker import RerankerMemoryLimit
        if (hasattr(app, 'CANDIDATE_RERANK_DEPTH')
                or getattr(app, 'CANDIDATE_SCOPED_RANKING', False)
                or getattr(app, 'CANDIDATE_ADAPTIVE_ROUTING', False)):
            raise IngestionError('INVALID_CONFIG')
        banners = _page_banners_for(candidates, owners, context_reports, subject=subject)
        ids, depth, reason = plan(question, candidates, retrieved, owners, page_banners=banners)
        execution.update(candidate_route='generic', candidate_count=len(ids),
                         candidate_generic_route='fast' if depth == 0 else 'deep',
                         candidate_generic_reason=reason, candidate_rerank_depth=depth)
        track_passages('fusion.generic', (by_id[cid].payload for cid in ids))
        scores = {}
        query_execution = execution.get('query', {})
        if depth and (query_execution.get('reranker_evicted_for_visual_allocation')
                      or query_execution.get('reranker_evicted_for_memory')):
            # The reranker was released for memory in this request: do not reload it now.
            execution.update(candidate_generic_route='degraded', candidate_rerank_depth=0,
                             candidate_rerank_fallback='reranker_memory_limit',
                             ranking_mode='unscored_degraded')
            if ACTIVE.get() is not None:
                ACTIVE.get().count(reranker_degraded=1)
        elif depth:
            from maintidoc.assistant.rerank_representation import generic_reranker_text
            representations = {cid: generic_reranker_text(by_id[cid].payload, question, banners)
                               for cid in ids[:depth]}
            def score(batch):
                reply = app.worker(index, folder, 'rerank', question=question, texts=batch,
                                   worker_placement='cpu_fp32')
                execution['rerank_placement'] = reply['execution'].get('rerank_device', 'cpu_fp32')
                execution['rerank'] = reply['execution']
                return reply['scores']
            track_passages('candidate.shortlist', (by_id[cid].payload for cid in ids[:depth]))
            track_passages('rerank.input', (dict(by_id[cid].payload, text=representations[cid])
                                            for cid in ids[:depth]))
            try:
                ids = rerank_prefix(ids, representations, score, limit=depth, score_by_id=scores)
            except RerankerMemoryLimit:
                execution.update(candidate_generic_route='degraded', candidate_rerank_depth=0,
                                 candidate_rerank_fallback='reranker_memory_limit',
                                 ranking_mode='unscored_degraded')
                if ACTIVE.get() is not None:
                    ACTIVE.get().count(reranker_degraded=1)
            except (ValueError, TypeError, KeyError):
                raise IngestionError('CONSISTENCY_FAILED') from None
        if scores:
            execution['ranking_mode'] = 'cross_encoder'
        track_passages('rerank.output', (by_id[cid].payload for cid in ids if cid in scores),
                       scores=[scores[cid] for cid in ids if cid in scores])
        trace_label = 'ranking.unscored_tail' if scores else 'ranking.fallback'
        track_passages(trace_label, (by_id[cid].payload for cid in ids if cid not in scores))
        return [(by_id[cid], scores.get(cid)) for cid in ids]
    channels = {source['job']['index_id']: [str(record.id) for record in found['candidates']]
                for source, found in retrieved}
    if page_dedupe:
        # R2 (opt-in): one chunk per page leads each manual's list before the
        # cross-manual fusion, so several chunks of one page cannot push
        # another page of the same manual out of the rerank window.
        from maintidoc.assistant.candidate_ranking import page_first_order
        prefer_evidence = os.environ.get('MAINTIDOC_R2_PAGE_EVIDENCE') == '1'
        channels = {iid: page_first_order(ranking, by_id, question=question if prefer_evidence else None)
                    for iid, ranking in channels.items()}
        execution['r2_page_dedupe'] = 'question_evidence' if prefer_evidence else 'per_manual'
    with span('retrieval.fusion') as fusion:
        ids = weighted_rrf(channels, dict.fromkeys(channels, 1))
        fusion.count(candidate_count=len(ids), index_count=len(channels))
    track_passages('fusion.corpus', (by_id[cid].payload for cid in ids))
    # Preserve bilingual recall by default within candidate retrieval.
    bilingual_channels = [found.get('trace', {}).get('candidate', {}).get('channels', {}).get('bilingual', [])
                          for _, found in retrieved]
    focus_channels = [found.get('trace', {}).get('candidate', {}).get('channels', {}).get('focus', [])
                      for _, found in retrieved]
    shortlist_enabled = os.environ.get('MAINTIDOC_CANDIDATE_CHANNEL_SHORTLIST', '1') == '1'
    preserve_channels = shortlist_enabled and len(channels) > 1 and any(bilingual_channels)
    depth = int(r2_depth) if r2_depth else getattr(app, 'CANDIDATE_RERANK_DEPTH', 20 if preserve_channels else 10)
    if type(depth) is not int or depth not in ({20, 40} if r2_depth else {0, 3, 5, 10, 20}):
        raise IngestionError('INVALID_CONFIG')
    renderings = dict(zip(by_id, texts, strict=True))
    references, aliases, matches = {}, {}, {}
    for cid, record in by_id.items():
        if record.payload.get('chunk_kind') != 'catalogue_record':
            continue
        reference = row_reference(record.payload['text'])
        if not reference:
            continue
        code, *remainder = lexical_tokens(reference)
        if remainder:
            continue
        scope = owners[cid]['job']['index_id']
        heading = (record.payload.get('section_anchor') or {}).get('text')
        # The index and section distinguish variants even inside one manual.
        identity = (scope, heading or '')
        if heading:
            aliases.setdefault(heading, set()).add(identity)
        references.setdefault(code, set()).add(identity)
        matches.setdefault(code, set()).add(cid)

    route = route_question(question, references, aliases)
    if route == 'catalogue':
        code = next(iter(set(lexical_tokens(question)).intersection(matches)))
        exact = matches[code]
        if (not all((by_id[cid].payload.get('section_anchor') or {}).get('text') for cid in exact)
                or len({lexical_tokens(by_id[cid].payload['text']) for cid in exact}) != 1):
            route = 'fallback'
    execution['candidate_route'] = route
    execution['candidate_count'] = len(ids)
    if route != 'catalogue' and getattr(app, 'CANDIDATE_ADAPTIVE_ROUTING', False) is True:
        from maintidoc.assistant.evidence_router import evidence_route
        if hasattr(app, 'CANDIDATE_RERANK_DEPTH'):
            raise IngestionError('INVALID_CONFIG')
        path, reason = evidence_route(question, ids, retrieved, owners)
        execution['candidate_adaptive_route'] = path
        execution['candidate_adaptive_reason'] = reason
        if path == 'fast':
            depth = 0
    scoped_heads = []
    if route != 'catalogue' and getattr(app, 'CANDIDATE_SCOPED_RANKING', False) is True:
        from maintidoc.assistant.evidence_router import scoped_priority
        if hasattr(app, 'CANDIDATE_RERANK_DEPTH') or getattr(app, 'CANDIDATE_ADAPTIVE_ROUTING', False):
            raise IngestionError('INVALID_CONFIG')
        scoped_heads, reason = scoped_priority(question, ids, retrieved, owners)
        execution['candidate_scoped_route'] = 'fast' if scoped_heads else 'deep'
        execution['candidate_scoped_reason'] = reason
        if scoped_heads:
            depth = 0
            ids = scoped_heads + [cid for cid in ids if cid not in scoped_heads]
            track_passages('fusion.scoped_shortlist', (by_id[cid].payload for cid in scoped_heads))
    scores_by_text = {}
    # Explicit benchmark-only hypothesis: preserve the bilingual/focused
    # shortlist even when no cross-encoder is requested. Default ranking is
    # unchanged; this is not an evidence-confidence decision.
    fast_shortlist = depth == 0 and getattr(app, 'CANDIDATE_FAST_SHORTLIST', False) is True
    if route == 'catalogue':
        # Rank exact evidence first. This never bypasses evidence verification.
        ids = sorted(ids, key=lambda cid: cid not in exact)
    elif depth or fast_shortlist:
        def score(batch):
            reply = app.worker(index, folder, 'rerank', question=question, texts=batch,
                               worker_placement='cpu_fp32')
            execution['rerank_placement'] = 'cpu_fp32'
            execution['rerank'] = reply['execution']
            scores = reply['scores']
            scores_by_text.update(zip(batch, scores, strict=True))
            return scores

        try:
            preferred = (focused_candidates(question, documentary_focus(question), focus_channels, by_id)
                         if shortlist_enabled and any(focus_channels) else [])
            lookup_preferred, strong = (preferred_lookup(question, ids, by_id, owners)
                                        if shortlist_enabled and len(channels) > 1 else ([], []))
            preferred = list(dict.fromkeys([*lookup_preferred, *preferred]))
            if scoped_rows and depth and not preferred and len(channels) > 1:
                from maintidoc.assistant.candidate_ranking import scoped_attribute_rows
                rows = scoped_attribute_rows(question, ids, by_id, owners)
                if rows:
                    # Reserve room for two global leaders. Only the isolated
                    # experiment changes the default cross-encoder budget.
                    depth = min(depth, 5)
                    preferred = rows
                    execution['scoped_row_count'] = len(rows)
                    track_passages('fusion.scoped_rows', (by_id[cid].payload for cid in rows))
            shortlist_depth = depth or 5
            if preserve_channels or preferred:
                ids = channel_preserving_order(ids, bilingual_channels, limit=shortlist_depth, preferred=preferred)
                track_passages('fusion.channel_shortlist', (by_id[cid].payload for cid in ids[:shortlist_depth]))
            if fast_shortlist:
                execution['candidate_fast_shortlist'] = True
            else:
                from maintidoc.assistant.worker import RerankerMemoryLimit
                query_execution = execution.get('query', {})
                if (query_execution.get('reranker_evicted_for_memory')
                        or query_execution.get('reranker_evicted_for_visual_allocation')):
                    # R1-B: reranker released for memory in this request -> documented
                    # degraded route (fusion order kept, no neural scores attached).
                    execution['candidate_rerank_fallback'] = 'reranker_memory_limit'
                    execution['ranking_mode'] = 'unscored_degraded'
                    depth = 0
                    if ACTIVE.get() is not None:
                        ACTIVE.get().count(reranker_degraded=1)
                else:
                    track_passages('rerank.input', (by_id[cid].payload for cid in ids[:depth]))
                    try:
                        ids = rerank_prefix(ids, renderings, score, limit=depth)
                    except RerankerMemoryLimit:
                        execution['candidate_rerank_fallback'] = 'reranker_memory_limit'
                        execution['ranking_mode'] = 'unscored_degraded'
                        depth = 0
                        if ACTIVE.get() is not None:
                            ACTIVE.get().count(reranker_degraded=1)
            # For a uniquely matched explicit manual and component, retain one
            # scored direct reference passage at the front of the context. All
            # other candidates and neural scores remain available to review.
            direct = next((cid for cid in ids[:depth] if cid in strong), None)
            if direct is not None:
                ids = [direct] + [cid for cid in ids if cid != direct]
            if lookup_preferred:
                execution['component_lookup'] = dict(reserved=len(lookup_preferred), direct_match=direct is not None)
        except (ValueError, TypeError, KeyError):
            raise IngestionError('CONSISTENCY_FAILED') from None
    # Scores on the head are incomparable with candidates from the unscored tail.
    execution['candidate_rerank_depth'] = depth
    if depth and scores_by_text:
        execution['ranking_mode'] = 'cross_encoder'
    track_passages('rerank.output', (by_id[cid].payload for cid in ids),
                   scores=[scores_by_text.get(renderings[cid]) if rank < depth else None
                           for rank, cid in enumerate(ids)])
    return [(by_id[cid], scores_by_text.get(renderings[cid]) if rank < depth else None)
            for rank, cid in enumerate(ids)]


def _hash_passage_identities(stages):
    for stage in stages:
        for hit in stage['hits']:
            key = [hit.pop(k, None) for k in ('document_id', 'version', 'generation_id',
                                              'index_id', 'element_id')]
            hit['passage_ref'] = digest(canonical(key).encode())


def diagnostic_evidence_stage(app, question, stage, payloads):
    """Join prompt or verified quote to the opt-in retrieval trace by digest."""
    from maintidoc.observability import CAPTURE, RequestDiagnostics, correlation_id

    track_passages(stage, payloads)
    writer = getattr(app, '_quality_diagnostic', None)
    if (CAPTURE.get() is None and callable(writer) and
            os.environ.get('MAINTIDOC_QUALITY_DIAGNOSTICS_FILE') and
            os.environ.get('MAINTIDOC_RECOVERY_RANK_TRACE') == '1'):
        capture = RequestDiagnostics(all_passages=True)
        capture.track(stage, payloads)
        stages = capture.snapshot()['tracked_passages']
        _hash_passage_identities(stages)
        writer('evidence_stage', question_sha256=digest(question.encode()),
               correlation_id=correlation_id(), stages=stages)


def _capture_recovery_ranks(fn):
    """Record local, opt-in rank transitions without exporting passage text."""
    @wraps(fn)
    def wrapped(app, sources, result, question, *args, **kwargs):
        from maintidoc.observability import CAPTURE, capture_request_diagnostics, correlation_id
        writer = getattr(app, '_quality_diagnostic', None) if os.environ.get(
            'MAINTIDOC_QUALITY_DIAGNOSTICS_FILE') else None
        if (not callable(writer) or CAPTURE.get() is not None
                or os.environ.get('MAINTIDOC_RECOVERY_RANK_TRACE') != '1'):
            return fn(app, sources, result, question, *args, **kwargs)
        with capture_request_diagnostics(all_passages=True) as capture:
            output = fn(app, sources, result, question, *args, **kwargs)
            snap = capture.snapshot()
        stages = snap['tracked_passages']
        _hash_passage_identities(stages)
        submitted = result.get('question', question)
        writer('retrieval_ranks', question_sha256=digest(submitted.encode()),
               effective_query_sha256=digest(question.encode()), correlation_id=correlation_id(),
               stages=stages, dropped_stages=snap['dropped_passage_stages'],
               ranking=_ranking_summary(output))
        return output
    return wrapped


_RANKING_KEYS = ('candidate_route', 'candidate_count', 'candidate_rerank_depth',
                 'candidate_rerank_fallback', 'rerank_placement', 'scoped_row_count', 'r2_page_dedupe')


def _ranking_summary(output):
    """Counts and reranker timings only (R2 diagnostics); no text, no identifiers."""
    try:
        execution = output[0]['execution']
    except (TypeError, KeyError, IndexError):
        return {}
    if not isinstance(execution, dict):
        return {}
    summary = {k: execution[k] for k in _RANKING_KEYS
               if type(execution.get(k)) in (int, float, str)}
    rerank = execution.get('rerank')
    if isinstance(rerank, dict):
        summary['rerank'] = {k: v for k, v in rerank.items()
                             if type(v) in (int, float) and not isinstance(v, bool)}
    timings = execution.get('timings')
    if isinstance(timings, dict) and type(timings.get('retrieval_seconds')) in (int, float):
        summary['retrieval_seconds'] = timings['retrieval_seconds']
    return summary


@observed('retrieval.corpus')
@_capture_recovery_ranks
def prepare(app,sources,result,question,visual_query,photo_sha,pages,images,context,folder,progress,*,for_listing=False):
    """One query embedding and one shared reranker across all allowed indexes."""
    if ACTIVE.get() is not None: ACTIVE.get().count(index_count=len(sources))
    anchor=sources[0]['index'];attachments=[];by_index={s['job']['index_id']:s for s in sources}
    generic_mode = (not for_listing and result.get('request', {}).get('documentary_only') is True
                    and getattr(app, 'CANDIDATE_GENERIC_RANKING', False) is True)
    placement=query_placement(question,visual_query=visual_query,photo=photo_sha,
                              cpu_visual_text=generic_mode).value
    candidate_mode = generic_mode or (placement == 'cpu_fp32' and not for_listing
                                      and getattr(app, 'CANDIDATE_RETRIEVAL', False) is True)
    visual_query=visual_query.strip()
    timings={}
    image_budget=images-int(bool(photo_sha))
    photo=None
    if photo_sha:
        entry=next((p for p in app.registered_images() if p['sha256']==photo_sha),None)
        if entry is None:raise IngestionError('ACCESS_DENIED')
        photo=app.read_registered_image(entry)
        write_bytes(folder/'photo-input.img',photo);attachments=[('PHOTO_UTILISATEUR',photo)]
    with app.gpu_session(anchor):
        manifest_start=time.perf_counter()
        entries=[(s['index'],s['row']['manifest']['models']['models']) for s in sources]
        manifest_hits,manifest_checks,manifest_indexes=bind_query_models(entries,consolidate=generic_mode)
        timings['manifest_seconds']=time.perf_counter()-manifest_start
        if placement == 'cuda':
            app.cuda_handoff()
        elif candidate_mode and getattr(app, 'QWEN_FIRST', False):
            prime_started = time.perf_counter()
            progress('Vérification de la résidence du modèle de réponse.')
            app.prime_qwen_before_cpu(context, reauthorize=lambda: authorize(app, result))
            timings['qwen_admission_seconds'] = time.perf_counter() - prime_started
        progress('Encodage de la question pour le corpus autorisé…')
        visual_options = {'visual_text_cpu': True} if placement == 'cpu_fp32' and visual_query else {}
        encoded=app.worker(anchor,folder,'query',question=question,visual_query=visual_query,worker_placement=placement,
                           **visual_options,
                           **({'photo_base64':base64.b64encode(photo).decode()} if photo and PRIVATE.get() else
                              {'photo':str(folder/'photo-input.img') if photo else None}))
        candidates=[];owners={};retrievals=[]
        execution=dict(query=encoded['execution'],timings=timings,manifest_hits=manifest_hits,
                       manifest_checks=manifest_checks,placement=placement)
        retrieval_start=time.perf_counter()
        def retrieve_source(s):
            index=s['index'];iid=s['job']['index_id']
            transport = lambda path, body: app.api(index.vectors.url, path, body)
            if candidate_mode:
                # Each query/record/authority check is retained. Scope only
                # one index search, not a transaction spanning inference.
                with index.ingestion.database.read_transaction():
                    found = search(index, app.SUBJECT, iid, question, encoded, transport,
                                   RetrievalSettings(text_mode='candidate', expanded_bilingual=
                                                     getattr(app, 'CANDIDATE_EXPANDED_BILINGUAL', True),
                                                     generic_channels=generic_mode))
            else:
                found = search(index, app.SUBJECT, iid, question, encoded, transport)
            if found['policy_revision']!=s['row']['policy_revision']:raise IngestionError('ACCESS_DENIED')
            return s,found

        progress('Recherche dans les documents autorisés…')
        for s,found in ordered_source_reads(app,retrieve_source,sources):
            for record in found['candidates']:
                if str(record.id) in owners:raise IngestionError('CONSISTENCY_FAILED')
                owners[str(record.id)]=s;candidates.append(record)
            retrievals.append((s,found))
        timings['retrieval_seconds']=time.perf_counter()-retrieval_start
        key='text_search_and_verification_seconds'
        if all(key in found['trace'].get('timings',{}) for _,found in retrievals):
            # Per-index durations can overlap; their sum is cumulative work,
            # not the elapsed corpus retrieval time reported above.
            timings[key]=sum(found['trace']['timings'][key] for _,found in retrievals)
        with span('retrieval.artifacts'):
            write_text(folder/'corpus-retrieval.json',json.dumps([
                dict(index_id=s['job']['index_id'],trace=f['trace']) for s,f in retrievals],indent=2),encoding='utf-8')
        if (not generic_mode and photo and result.get('request', {}).get('documentary_only') is True
                and getattr(app, 'CANDIDATE_RETRIEVAL', False) is True and diagram_reading.requested(question)):
            match = diagram_reading.matching_page(app, retrievals, photo)
            reading = diagram_reading.verified_marking(app, match) if match else None
            if reading:
                marking, quote, supporting, visual, label = reading
                source = match[0]
                evidence = [evidence_entry(1, supporting, source, 'text', quote),
                            evidence_entry(2, visual, source, 'visual'),
                            evidence_entry(3, label, source, 'text', marking)]
                answer = dict(decision='answer', photo_status='readable_identified', clarification='',
                              claims=[dict(statement=f'Le manuel mentionne la série {marking} sur cette page.',
                                           source_id='S1', quote=quote)],
                              observations=[f'La série inscrite au-dessus du schéma est {marking}.'],
                              hypotheses=[])
                result['evidence'] = evidence
                authorize(app, result)
                app.release_cuda_worker()
                track_passages('context.packed', evidence)
                return dict(evidence=evidence, execution=execution, diagram_answer=answer), attachments
        # One authorized full report per index and request, shared by visual
        # recall, banners and context expansion. Authorization is re-checked
        # by every corpus reauthorization below, as before.
        context_reports = {}

        def elements_for(source):
            job = source['job']
            index_id = job['index_id']
            if index_id not in context_reports:
                with span('retrieval.element_report'):
                    context_reports[index_id] = source['index'].ingestion.report(
                        app.SUBJECT, job['generation_id'])['elements']
            return context_reports[index_id]

        visual_seeds = []
        if not for_listing and (photo_sha or (generic_mode and visual_query)):
            from maintidoc.indexing.model import modality
            from maintidoc.assistant.cpu_worker import GROUP_SIZE, MAX_GROUPS
            channel = 'visual_photo' if photo_sha else 'visual_text'
            visual_seeds = photo_page_seeds(retrievals, channel=channel)
            # Expand only on authorized pages, without a second encoder or reranker.
            room = max(0, GROUP_SIZE * MAX_GROUPS - len(candidates))
            added = []
            for source, visual in visual_seeds:
                if room <= 0:
                    break
                iid = source['job']['index_id']
                ids = photo_page_text_ids(elements_for(source), visual, question, modality, limit=min(2, room))
                if not ids:
                    continue
                records = source['index'].read(app.SUBJECT, iid, 'text', ids)
                if {r.payload['element_id'] for r in records} != set(ids):
                    raise IngestionError('CONSISTENCY_FAILED')
                for record in records:
                    if record.payload['index_id'] != iid or page_key(record) != page_key(visual):
                        raise IngestionError('CONSISTENCY_FAILED')
                    if str(record.id) not in owners:
                        owners[str(record.id)] = source
                        candidates.append(record)
                        added.append(record)
                        room -= 1
            track_passages('context.photo_recall' if photo_sha else 'context.visual_recall',
                           (record.payload for record in added))
        if not candidates and not (generic_mode and visual_seeds and image_budget > 0):
            result['evidence']=[];authorize(app,result)
            return dict(evidence=[],execution=execution),attachments
        # Search across another source must not let a cached earlier source
        # bypass a revocation before the shared model call.
        authorize(app,result)
        progress('Classement commun des passages de tous les documents…')
        # Source description is deliberately separate from original quoted text.
        texts=[]
        for record in candidates:
            owner = owners[str(record.id)]
            if generic_mode:
                texts.append(record.payload['text'])
                continue
            texts.append(reranker_text(
                record.payload,
                owner['row']['manifest']['models'],
                owner['profile']
            ))
        if candidate_mode:
            ranked = rank_candidate_corpus(app, anchor, folder, question, candidates, texts,
                                           retrievals, owners, execution,
                                           context_reports=context_reports, subject=app.SUBJECT,
                                           scoped_rows=(not photo_sha and not visual_query and
                                               os.environ.get('MAINTIDOC_RECOVERY_SCOPED_ROWS') == '1'),
                                           page_dedupe=os.environ.get('MAINTIDOC_R2_PAGE_DEDUPE') == '1')
        else:
            from maintidoc.assistant.cpu_worker import GROUP_SIZE, MAX_GROUPS
            ranking_placement=placement
            if photo_sha and len(texts) <= GROUP_SIZE * MAX_GROUPS:
                # Only the query encoding uses the image. Score these text
                # pairs without loading a second neural workload onto CUDA.
                ranking_placement = 'cpu_fp32'
            if placement=='cpu_fp32' and len(texts)>GROUP_SIZE*MAX_GROUPS:
                # Decide before inference. Never retry a failed call on another device.
                ranking_placement='cuda'
                execution['rerank_reason']='POOL_EXCEEDS_CPU_LIMIT'
                progress('Classement CUDA requis pour le volume de passages autorisés.')
                app.cuda_handoff()
                authorize(app,result)
            execution['rerank_placement']=ranking_placement
            track_passages('rerank.input', (record.payload for record in candidates))
            scores=app.worker(anchor,folder,'rerank',question=question,texts=texts,worker_placement=ranking_placement)
            execution['rerank']=scores['execution']
            ranked = rerank(candidates, scores['scores'])
            track_passages('rerank.output', (record.payload for record, _ in ranked),
                           scores=[score for _, score in ranked])
        for index in manifest_indexes:
            if index._assistant_cached_models is not None:
                verified_runtime_models(index.config,index._assistant_cached_models)
        with span('retrieval.artifacts'):
            write_text(folder/'global-ranking.json',json.dumps([dict(point_id=str(r.id),
                source_sha256=owners[str(r.id)]['document']['sha256'],score=score) for r,score in ranked],indent=2),encoding='utf-8')
            # Preserve original first-page text as descriptive assets, not invented summaries.
            write_text(folder/'document-profiles.json',json.dumps([s['profile'] for s in sources],ensure_ascii=False,indent=2),encoding='utf-8')
        if for_listing:
            # The catalogue will build its own packet from authorized table rows.
            authorize(app,result)
            return dict(evidence=[],context_selection=dict(candidate_count=len(candidates)),
                        execution=execution),[]
        context_start=time.perf_counter()
        with span('retrieval.context') as context_span:
            # Unlike a user photo, a search image alone must not displace the ranked text.
            context_ranked = prefer_photo_pages(ranked, visual_seeds, pages) if photo_sha and visual_seeds else ranked
            if candidate_mode and not generic_mode:
                from maintidoc.assistant.context_packing import prioritize_informative
                context_ranked = prioritize_informative(context_ranked, question)
            if generic_mode:
                from maintidoc.assistant.context import choose_generic_text
                from maintidoc.assistant.query_intent import understand
                intent = understand(question)
                from maintidoc.assistant.equipment_consistency import equipment_packing_enabled, scope_ranked
                if equipment_packing_enabled():
                    # P02c (CHG-0473): passages of other equipment leave the packet
                    # candidates when the question names an equipment; the answer-side
                    # equipment gate and every citation check stay unchanged.
                    scoped, scope_diag = scope_ranked(
                        question, context_ranked, result.get('corpus_sources'),
                        lambda record: owners[str(record.id)]['document']['sha256'])
                    kept_ids = {str(record.id) for record, _ in scoped}
                    track_passages('context.equipment_scoped_out', (record.payload for record, _ in context_ranked
                                                                    if str(record.id) not in kept_ids))
                    execution['p02c_equipment_packing'] = scope_diag
                    context_ranked = scoped
                chosen = choose_generic_text(context_ranked, question, intent, pages,
                                             visual_pages={page_key(record) for _, record in visual_seeds})
            else:
                chosen = choose_text(context_ranked, pages)
            seed_ids = {str(record.id) for record, _ in chosen}
            procedure_restored = False
            if generic_mode and intent.kind == 'procedure':
                for anchor_record, _ in procedure_anchor_order(chosen[:3], question, intent.identifiers):
                    source = owners[str(anchor_record.id)]
                    ids = linked_procedure_ids(anchor_record, lambda: elements_for(source))
                    if not ids:
                        continue
                    iid = source['job']['index_id']
                    nearby = source['index'].read(app.SUBJECT, iid, 'text', ids)
                    lookup = {record.payload['element_id']: record for record in nearby}
                    if (len(lookup) != len(nearby) or not set(lookup) <= set(ids)
                            or any(record.payload['index_id'] != iid
                                   or page_key(record)[:3] != page_key(anchor_record)[:3]
                                   for record in nearby)):
                        raise IngestionError('CONSISTENCY_FAILED')
                    if set(lookup) != set(ids):
                        continue
                    scores = {str(record.id): score for record, score in chosen}
                    for record in nearby:
                        owners[str(record.id)] = source
                    chosen = [(lookup[eid], scores.get(str(lookup[eid].id))) for eid in ids]
                    procedure_restored = True
                    break
            if not generic_mode:
                track_passages('context.selected', (record.payload for record, _ in chosen))

            if not procedure_restored and (generic_mode or candidate_mode
                                           or result.get('request', {}).get('documentary_only') is True):
                # Restore a bounded header/row group before unrelated pages fill
                # the five available text slots. Keep separate citable records.
                # Try only already-selected anchors; at most one group per request.
                for record, score in chosen:
                    source = owners[str(record.id)]
                    ids = (matching_table_group(record, lambda: elements_for(source), question)
                           if generic_mode and (intent.extended or intent.kind in {'component', 'numeric'}) else [])
                    ids = ids or split_table_context(record, lambda: elements_for(source), question)
                    if not ids:
                        continue
                    nearby = source['index'].read(app.SUBJECT, source['job']['index_id'], 'text', ids)
                    lookup = {r.payload['element_id']: r for r in nearby}
                    if (len(lookup) != len(nearby) or not set(lookup) <= set(ids)
                            or any(page_key(r) != page_key(record) or
                                   r.payload['index_id'] != source['job']['index_id'] for r in nearby)):
                        raise IngestionError('CONSISTENCY_FAILED')
                    if set(lookup) != set(ids):
                        # An extracted block need not have an indexed text point.
                        # Do not fabricate it or weaken the original evidence path.
                        continue
                    bundle = []
                    previously_scored = {str(r.id): sc for r, sc in context_ranked if sc is not None}
                    for eid in ids:
                        neighbor = lookup[eid]
                        owners[str(neighbor.id)] = source
                        bundle.append((neighbor, previously_scored.get(str(neighbor.id))))
                    # Preserve source context first, then ranked alternatives.
                    # Existing caps and downstream authorization remain unchanged.
                    local = [pair for pair in chosen if page_key(pair[0]) == page_key(record)]
                    other = [pair for pair in chosen if page_key(pair[0]) != page_key(record)]
                    # Keep competing documents represented in the text budget
                    # even when the primary document supplies several pages.
                    other.sort(key=lambda pair: page_key(pair[0])[:3] == page_key(record)[:3])
                    local_first = [pair for pair in local if str(pair[0].id) not in {str(r.id) for r, _ in bundle}]
                    ordered = bundle + (local_first[:1] if len(bundle) <= 3 else []) + other[:1] + local + chosen
                    from maintidoc.assistant.context import reserve_top_seed, row_packing_enabled, strong_top_seed
                    if row_packing_enabled():
                        # P02c (CHG-0474): the group of another page must not push
                        # the top scored seed (selected first) out of the packet.
                        top_seed = strong_top_seed(chosen)
                        chosen = reserve_top_seed(ordered, top_seed, limit=5)
                        break
                    unique = {}
                    for pair in ordered:
                        unique.setdefault(str(pair[0].id), pair)
                    chosen = list(unique.values())[:5]
                    break
                top_chosen_score = max((sc for _, sc in chosen if sc is not None), default=None)
                for idx_anchor, (rec_a, sc_a) in enumerate(chosen[:4]):
                    if idx_anchor >= 2 and not has_dangling_step(rec_a.payload["text"]):
                        continue
                    if (top_chosen_score is not None and top_chosen_score > 0
                            and sc_a is not None and sc_a < 0.25 * top_chosen_score):
                        continue
                    src_a = owners[str(rec_a.id)]
                    cont_ids = continuation_text_neighbors(rec_a, lambda src_a=src_a: elements_for(src_a))
                    if not cont_ids:
                        continue
                    present_eids = {r.payload['element_id'] for r, _ in chosen
                                    if page_key(r) == page_key(rec_a)}
                    missing_c = [eid for eid in cont_ids if eid not in present_eids]
                    if not missing_c:
                        continue
                    nearby = src_a['index'].read(app.SUBJECT, src_a['job']['index_id'], 'text', missing_c)
                    lookup = {r.payload['element_id']: r for r in nearby}
                    if (len(nearby) != len(lookup) or not set(lookup) <= set(missing_c)
                            or any(r.payload['index_id'] != src_a['job']['index_id']
                                   or page_key(r) != page_key(rec_a) for r in nearby)):
                        raise IngestionError('CONSISTENCY_FAILED')
                    if set(lookup) != set(missing_c):
                        continue
                    added = []
                    for eid in missing_c:
                        nb = lookup[eid]
                        owners[str(nb.id)] = src_a
                        added.append((nb, None))
                    head = chosen[:idx_anchor + 1] + added + chosen[idx_anchor + 1:]
                    uniq = {}
                    for pair in head:
                        uniq.setdefault(str(pair[0].id), pair)
                    chosen = list(uniq.values())[:5]
                    break

            # Fetch aligned cause/solution columns for any selected anchor, under its own ACL.
            # Focused questions need the chosen passages themselves. Neighboring
            # procedure columns may fill spare slots without displacing them.
            keep_chosen = generic_mode or bool(visual_seeds) or execution.get('candidate_scoped_route') == 'fast' or bool(execution.get('component_lookup', {}).get('direct_match')) or (candidate_mode and any(
                found['trace'].get('candidate', {}).get('channels', {}).get('focus')
                for _, found in retrievals))
            expanded = list(chosen) if keep_chosen else []
            seen = set()
            for record,score in chosen:
                if procedure_restored:
                    break
                if keep_chosen and len(chosen) >= 5:
                    break
                if not keep_chosen:
                    expanded.append((record,score))
                s=owners[str(record.id)]
                ids=aligned_text_neighbors(record,lambda: elements_for(s))
                if ids:
                    nearby=s['index'].read(app.SUBJECT,s['job']['index_id'],'text',ids)
                    lookup={r.payload['element_id']:r for r in nearby}
                    if set(lookup)!=set(ids):raise IngestionError('CONSISTENCY_FAILED')
                    for eid in ids:
                        neighbor=lookup[eid];owners[str(neighbor.id)]=s;expanded.append((neighbor,None))
            chosen=[]
            for record,score in expanded:
                if str(record.id) not in seen and len(chosen)<5:
                    chosen.append((record,score));seen.add(str(record.id))
            # The R5 graph is an extraction relationship. Re-read each linked
            # point through the same serving ACL and generation as its seed.
            from maintidoc.ingestion.structure import expand_context
            for record, _ in chosen[:2]:
                if procedure_restored:
                    break
                if "reading_order" not in record.payload:
                    continue
                if generic_mode and not (intent.extended or intent.kind == 'component'
                                         or record.payload.get('row_identity')):
                    continue
                source = owners[str(record.id)]
                present = {
                    r.payload["element_id"] for r, _ in chosen
                    if r.payload["index_id"] == record.payload["index_id"]
                }
                from maintidoc.indexing.model import modality
                ids = [
                    e["element_id"]
                    for e in expand_context(record.payload, elements_for(source),
                                            max_items=5, max_chars=3600)
                    if e["element_id"] not in present and modality(e) == "text"
                ][:2]
                if not ids:
                    continue
                nearby = source["index"].read(app.SUBJECT, source["job"]["index_id"], "text", ids)
                lookup = {r.payload["element_id"]: r for r in nearby}
                if (set(lookup) != set(ids) or len(lookup) != len(nearby)
                        or any(r.payload["index_id"] != record.payload["index_id"] for r in nearby)):
                    raise IngestionError("CONSISTENCY_FAILED")
                for eid in ids:
                    owners[str(lookup[eid].id)] = source
                neighbors = [(lookup[eid], None) for eid in ids]
                if generic_mode and intent.kind == 'procedure':
                    group = [(r, s) for r, s in [*chosen, *neighbors]
                             if page_key(r)[:3] == page_key(record)[:3]]
                    group.sort(key=lambda pair: (pair[0].payload['page'], pair[0].payload.get('reading_order', 0)))
                    chosen = group + [pair for pair in chosen if pair not in group]
                else:
                    chosen = chosen[:3] + neighbors + chosen[3:]
                chosen = chosen[:5]
                seen.update(str(r.id) for r, _ in chosen)
                break
            evidence_contract = (not photo_sha and not generic_mode
                    and result.get('request', {}).get('documentary_only') is True
                    and os.environ.get('MAINTIDOC_R2_EVIDENCE_CONTRACT') == '1')
            if (not photo_sha and not generic_mode and chosen
                    and result.get('request', {}).get('documentary_only') is True
                    and os.environ.get('MAINTIDOC_R2_CAPTION_COMPANION') == '1'):
                from maintidoc.assistant.context import caption_companion_id
                # A caption may be a same-page fill late in the packet. Check
                # all already selected anchors; still insert at most one unit.
                for i,(record,_) in enumerate(chosen if evidence_contract else chosen[:2]):
                    src = owners[str(record.id)]
                    selected_ids = {r.payload['element_id'] for r,_ in chosen if page_key(r)==page_key(record)}
                    eid = caption_companion_id(record, lambda: elements_for(src), question, selected_ids,
                                               include_headers=evidence_contract)
                    if not eid:
                        continue
                    chunks = src['index'].read(app.SUBJECT, src['job']['index_id'], 'text', [eid])
                    if not chunks:
                        continue
                    if len(chunks)!=1 or (chunks[0].payload['element_id']!=eid
                            or page_key(chunks[0])!=page_key(record)
                            or chunks[0].payload['index_id']!=src['job']['index_id']):
                        raise IngestionError('CONSISTENCY_FAILED')
                    companion = chunks[0]
                    if str(companion.id) in seen:
                        continue
                    owners[str(companion.id)] = src
                    # Prefer explanatory prose in the caption slot. Only keep
                    # the caption as additional context if a slot is spare.
                    if len(chosen) < 5:
                        chosen.insert(i, (companion, None))
                    else:
                        chosen[i] = (companion, None)
                    execution['r2_caption_companion'] = True
                    break
            if photo_sha and visual_seeds and chosen:
                from maintidoc.indexing.model import modality
                photo_source, photo_visual = visual_seeds[0]
                photo_key = (photo_source['job']['index_id'], page_key(photo_visual))
                if any((r.payload['index_id'], page_key(r)) == photo_key for r, _ in chosen):
                    heading_ids = photo_page_text_ids(
                        elements_for(photo_source), photo_visual, question, modality, limit=2
                    )
                    present_eids = {r.payload['element_id'] for r, _ in chosen
                                    if (r.payload['index_id'], page_key(r)) == photo_key}
                    missing = [eid for eid in heading_ids[:1] if eid not in present_eids]
                    if missing:
                        records = photo_source['index'].read(
                            app.SUBJECT, photo_source['job']['index_id'], 'text', missing
                        )
                        if records and str(records[0].id) not in seen:
                            heading_rec = records[0]
                            owners[str(heading_rec.id)] = photo_source
                            if len(chosen) >= 5:
                                drop = next(
                                    (i for i in range(len(chosen) - 1, -1, -1)
                                     if (chosen[i][0].payload['index_id'], page_key(chosen[i][0])) != photo_key),
                                    len(chosen) - 1,
                                )
                                chosen.pop(drop)
                            chosen.insert(1 if chosen else 0, (heading_rec, None))
                            seen.add(str(heading_rec.id))
            if generic_mode:
                track_passages('context.structural_neighbors', (r.payload for r, _ in chosen
                                                                 if str(r.id) not in seed_ids))
                track_passages('context.selected', (record.payload for record, _ in chosen))
            evidence=[]
            adaptive=all(contextual_manifest(s['row']['manifest']['models']) for s in sources)
            budget = max(1800,(context-2500-images*300)*2)
            if generic_mode and intent.kind == 'comparison':
                document_order = list(dict.fromkeys(page_key(r)[:3] for r, _ in chosen))
                chosen.sort(key=lambda pair: document_order.index(page_key(pair[0])[:3]))
            chosen,texts=pack_texts(chosen,budget,adaptive or candidate_mode,
                                    preserve_order=generic_mode and intent.kind in {'comparison', 'procedure'},
                                    question=question if (generic_mode or candidate_mode) else None)
            def pack(record,kind,score=None,text=''):
                return evidence_entry(len(evidence)+1, record, owners[str(record.id)], kind, text, score, adaptive)
            for (record,score),text in zip(chosen,texts):
                item = pack(record,'text',score,text)
                if evidence_contract and not images:
                    from maintidoc.assistant.r2_evidence_contract import verified_units
                    raw = record.payload['text']
                    item['r2_quote_units'] = verified_units(
                        raw,text,truncated_start=record.payload.get('source_char_start',0)>0,
                        truncated_end=len(raw)>=2500)
                evidence.append(item)
            # Visuals follow globally selected source/pages; never mix scalar modality scores.
            visual_by_page = {}
            if image_budget > 0:
                for _, found in retrievals:
                    ranks = found.get('visual_ranks', {})
                    records = found.get('visual_records', {})
                    for eid in sorted(ranks, key=lambda item: (-ranks[item], item)):
                        visual_record = records[eid]
                        visual_key = (visual_record.payload['index_id'], page_key(visual_record))
                        visual_by_page.setdefault(visual_key, visual_record)
            # If a comparison slot was explicitly requested, prefer a retrieved
            # photo match on an already selected page, without increasing the budget.
            if image_budget > 0:
                for source, visual_record in visual_seeds:
                    visual_by_page[(source['job']['index_id'], page_key(visual_record))] = visual_record
            visual_order = prefer_photo_pages(chosen, visual_seeds, pages) if visual_seeds else chosen
            if generic_mode and visual_seeds:
                # Keep a vetted image candidate even when its page has no text.
                # Its provenance is verified independently below.
                for source, visual_record in visual_seeds:
                    owners[str(visual_record.id)] = source
                if photo_sha:
                    visual_order = [(record, None) for _, record in visual_seeds] + visual_order
                else:
                    from maintidoc.assistant.a3_quality import documentary_visual_order
                    comparison = images >= 2 and bool(re.search(
                        r'\b(?:compar\w*|versus|difference\w*|différence\w*)\b',
                        question.casefold(),
                    ))
                    visual_order = documentary_visual_order(
                        chosen, visual_seeds, compare_sources=comparison
                    )
            seen_pages=set()
            for record,_ in visual_order:
                if len(attachments)>=images:break
                key=page_key(record)
                if key in seen_pages:continue
                seen_pages.add(key);s=owners[str(record.id)]
                visual_record = visual_by_page.get((s['job']['index_id'], key))
                if visual_record is None:
                    page_ids = [e['element_id'] for e in elements_for(s)
                                if e['page'] == key[3] and e['element_type'] == 'page']
                    visual = s['index'].read(app.SUBJECT, s['job']['index_id'], 'visual', page_ids)
                    if not visual:
                        continue
                    visual_record = visual[0]
                if visual_record.payload['index_id'] != s['job']['index_id'] or page_key(visual_record) != key:
                    raise IngestionError('CONSISTENCY_FAILED')
                owners[str(visual_record.id)] = s
                item = pack(visual_record, 'visual')
                evidence.append(item)
                attachments.append((item['evidence_id'], s['index'].source(
                    app.SUBJECT, s['job']['index_id'], visual_record.payload['element_id'])))
            result['evidence']=evidence
            context_span.count(result_count=len(evidence))
        timings['context_seconds']=time.perf_counter()-context_start
        authorize(app,result)
        track_passages('context.packed', evidence)
        return dict(evidence=evidence,context_selection=dict(policy='global_rerank_source_pages',
            candidate_count=len(candidates),selected_pages=len({page_key(r) for r,_ in chosen})),
            execution=execution),attachments
