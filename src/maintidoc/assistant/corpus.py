"""Authorized multi-document retrieval. Descriptions aid ranking, never citations."""
from maintidoc.observability import observed, span, track_passages, ACTIVE
from copy import deepcopy
import json
from pathlib import Path
import os
import tempfile
import base64
import time
from maintidoc.assistant.request_router import query_placement
from maintidoc.assistant.runtime_manifest import request_models, verified_runtime_models
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes

from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.assistant.context import page_key, aligned_text_neighbors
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
from maintidoc.assistant.grounding import authorize_packet, validate_packet, validate_answer, check_receipt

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
                with span('request.integrity_pdf'):
                    index.ingestion.source(app.SUBJECT,job['generation_id'])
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
        validate_answer(result['answer'],result['evidence'],bool(result.get('photo_sha256')))
        check_receipt(result)
    return sources


def choose_text(ranked,pages):
    # Section labels locate content but are not factual answer evidence.
    import re
    from maintidoc.assistant.issue_catalogue import fold
    useful=[];texts=set()
    headings, duplicates = [], []
    for record,score in ranked:
        p=record.payload;text=' '.join(fold(p['text']).split())
        key=(*page_key(record)[:3],text)
        if (re.fullmatch(r'(?:\d+[.\d]*\s*)?(?:resolution des problemes|troubleshooting|depannage)',text)
            or text in {'erreur/probleme causes solution','error/problem causes solution'}
            or text.startswith(('reportez-vous aux tableaux de depannage','refer to the troubleshooting tables'))):
            headings.append(p)
            continue
        if key in texts:
            duplicates.append(p)
            continue
        texts.add(key);useful.append((record,score))
    track_passages('context.excluded_heading', headings)
    track_passages('context.excluded_duplicate', duplicates)
    ranked=useful
    chosen=[];keys=[];seen=set()
    for record,score in ranked:
        key=page_key(record)
        if key not in keys and len(keys)<pages:
            keys.append(key);chosen.append((record,score));seen.add(str(record.id))
    for record,score in ranked:
        if len(chosen)<5 and page_key(record) in keys and str(record.id) not in seen:
            chosen.append((record,score));seen.add(str(record.id))
    track_passages('context.excluded_budget', (record.payload for record, _ in ranked
                                              if str(record.id) not in seen))
    return chosen


def rank_candidate_corpus(app, index, folder, question, candidates, texts, retrieved, owners, execution):
    """Rank the already authorized pool. Generation and citation checks are unchanged."""
    by_id = {str(record.id): record for record in candidates}
    if getattr(app, 'CANDIDATE_GENERIC_RANKING', False) is True:
        from maintidoc.assistant.generic_ranking import plan
        if (hasattr(app, 'CANDIDATE_RERANK_DEPTH')
                or getattr(app, 'CANDIDATE_SCOPED_RANKING', False)
                or getattr(app, 'CANDIDATE_ADAPTIVE_ROUTING', False)):
            raise IngestionError('INVALID_CONFIG')
        ids, depth, reason = plan(question, candidates, retrieved, owners)
        execution.update(candidate_route='generic', candidate_count=len(ids),
                         candidate_generic_route='fast' if depth == 0 else 'deep',
                         candidate_generic_reason=reason, candidate_rerank_depth=depth)
        track_passages('fusion.generic', (by_id[cid].payload for cid in ids))
        if depth:
            representations = {cid: by_id[cid].payload['text'] for cid in ids}
            def score(batch):
                reply = app.worker(index, folder, 'rerank', question=question, texts=batch,
                                   worker_placement='cpu_fp32')
                execution['rerank_placement'] = 'cpu_fp32'
                execution['rerank'] = reply['execution']
                return reply['scores']
            track_passages('rerank.input', (by_id[cid].payload for cid in ids[:depth]))
            try:
                ids = rerank_prefix(ids, representations, score, limit=depth)
            except (ValueError, TypeError, KeyError):
                raise IngestionError('CONSISTENCY_FAILED') from None
        track_passages('rerank.output', (by_id[cid].payload for cid in ids))
        return [(by_id[cid], None) for cid in ids]
    channels = {source['job']['index_id']: [str(record.id) for record in found['candidates']]
                for source, found in retrieved}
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
    depth = getattr(app, 'CANDIDATE_RERANK_DEPTH', 20 if preserve_channels else 10)
    if type(depth) is not int or depth not in {0, 3, 5, 10, 20}:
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
            shortlist_depth = depth or 5
            if preserve_channels or preferred:
                ids = channel_preserving_order(ids, bilingual_channels, limit=shortlist_depth, preferred=preferred)
                track_passages('fusion.channel_shortlist', (by_id[cid].payload for cid in ids[:shortlist_depth]))
            if fast_shortlist:
                execution['candidate_fast_shortlist'] = True
            else:
                track_passages('rerank.input', (by_id[cid].payload for cid in ids[:depth]))
                ids = rerank_prefix(ids, renderings, score, limit=depth)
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
    track_passages('rerank.output', (by_id[cid].payload for cid in ids),
                   scores=[scores_by_text.get(renderings[cid]) if rank < depth else None
                           for rank, cid in enumerate(ids)])
    return [(by_id[cid], None) for cid in ids]


@observed('retrieval.corpus')
def prepare(app,sources,result,question,visual_query,photo_sha,pages,images,context,folder,progress,*,for_listing=False):
    """One query embedding and one shared reranker across all allowed indexes."""
    if ACTIVE.get() is not None: ACTIVE.get().count(index_count=len(sources))
    anchor=sources[0]['index'];attachments=[];by_index={s['job']['index_id']:s for s in sources}
    placement=query_placement(question,visual_query=visual_query,photo=photo_sha).value
    candidate_mode = (placement == 'cpu_fp32' and not for_listing
                      and getattr(app, 'CANDIDATE_RETRIEVAL', False) is True)
    generic_mode = candidate_mode and getattr(app, 'CANDIDATE_GENERIC_RANKING', False) is True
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
        manifest_hits=0
        model_manifest=None;versions=None
        for s in sources:
            index=s['index']
            models,enabled,hit=request_models(index.config,s['row']['manifest']['models']['models'])
            index._assistant_cached_models=models if enabled else None
            manifest_hits+=int(hit)
            if model_manifest is not None and (models!=model_manifest or index.config.runtime_versions!=versions):
                raise IngestionError('MODEL_UNAVAILABLE')
            model_manifest=models;versions=index.config.runtime_versions
            index._assistant_model_stamp=digest(canonical(models).encode())
        timings['manifest_seconds']=time.perf_counter()-manifest_start
        if placement == 'cuda':
            app.cuda_handoff()
        elif candidate_mode and getattr(app, 'QWEN_FIRST', False):
            prime_started = time.perf_counter()
            progress('Vérification de la résidence du modèle de réponse.')
            app.prime_qwen_before_cpu(context, reauthorize=lambda: authorize(app, result))
            timings['qwen_admission_seconds'] = time.perf_counter() - prime_started
        progress('Encodage de la question pour le corpus autorisé…')
        encoded=app.worker(anchor,folder,'query',question=question,visual_query=visual_query,worker_placement=placement,
                           **({'photo_base64':base64.b64encode(photo).decode()} if photo and PRIVATE.get() else
                              {'photo':str(folder/'photo-input.img') if photo else None}))
        candidates=[];owners={};retrievals=[]
        execution=dict(query=encoded['execution'],timings=timings,manifest_hits=manifest_hits,
                       manifest_checks=len(sources),placement=placement)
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
        if (photo and result.get('request', {}).get('documentary_only') is True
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
        photo_seeds = []
        if photo_sha and not for_listing:
            from maintidoc.indexing.model import modality
            from maintidoc.assistant.cpu_worker import GROUP_SIZE, MAX_GROUPS
            photo_seeds = photo_page_seeds(retrievals)
            # Photo hits had no influence on textual context in the failed run.
            # Expand only on authorized pages, without a second encoder or reranker.
            room = max(0, GROUP_SIZE * MAX_GROUPS - len(candidates))
            reports = {}
            added = []
            for source, visual in photo_seeds:
                if room <= 0:
                    break
                iid = source['job']['index_id']
                if iid not in reports:
                    reports[iid] = source['index'].ingestion.report(app.SUBJECT, source['job']['generation_id'])['elements']
                ids = photo_page_text_ids(reports[iid], visual, question, modality, limit=min(2, room))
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
            track_passages('context.photo_recall', (record.payload for record in added))
        if not candidates:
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
                                           retrievals, owners, execution)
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
        for s in sources:
            index=s['index']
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
            context_ranked = prefer_photo_pages(ranked, photo_seeds, pages) if photo_sha else ranked
            chosen=choose_text(context_ranked,pages)
            track_passages('context.selected', (record.payload for record, _ in chosen))
            context_reports = {}

            def elements_for(source):
                job = source['job']
                index_id = job['index_id']
                if index_id not in context_reports:
                    context_reports[index_id] = source['index'].ingestion.report(
                        app.SUBJECT, job['generation_id'])['elements']
                return context_reports[index_id]

            # Fetch aligned cause/solution columns for any selected anchor, under its own ACL.
            # Focused questions need the chosen passages themselves. Neighboring
            # procedure columns may fill spare slots without displacing them.
            keep_chosen = bool(photo_seeds) or execution.get('candidate_generic_route') == 'fast' or execution.get('candidate_scoped_route') == 'fast' or bool(execution.get('component_lookup', {}).get('direct_match')) or (candidate_mode and any(
                found['trace'].get('candidate', {}).get('channels', {}).get('focus')
                for _, found in retrievals))
            expanded = list(chosen) if keep_chosen else []
            seen = set()
            for record,score in chosen:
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
            evidence=[]
            adaptive=all(contextual_manifest(s['row']['manifest']['models']) for s in sources)
            chosen,texts=pack_texts(chosen,max(1800,(context-2500-images*300)*2),adaptive or candidate_mode)
            def pack(record,kind,score=None,text=''):
                return evidence_entry(len(evidence)+1, record, owners[str(record.id)], kind, text, score, adaptive)
            for (record,score),text in zip(chosen,texts):
                evidence.append(pack(record,'text',score,text))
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
                for source, visual_record in photo_seeds:
                    visual_by_page[(source['job']['index_id'], page_key(visual_record))] = visual_record
            visual_order = prefer_photo_pages(chosen, photo_seeds, pages) if photo_sha else chosen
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
