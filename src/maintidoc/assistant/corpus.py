"""Authorized multi-document retrieval. Descriptions aid ranking, never citations."""
from maintidoc.observability import observed, ACTIVE
from copy import deepcopy
import json
from pathlib import Path
import os
import tempfile
import base64
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes

from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.assistant.context import page_key, aligned_text_neighbors
from maintidoc.assistant.retrieval import search, rerank
from maintidoc.assistant.grounding import authorize_packet, validate_packet, validate_answer, check_receipt

CORPUS_SHA = digest(b'maintidoc-authorized-corpus-v1')


def profile(document, report):
    """Extractive, source-addressed description; unknown equipment stays unknown."""
    excerpts=[];remaining=900
    for e in report['elements']:
        if e['page']>2 or e['element_type'] not in {'paragraph','ocr_text'} or not e['text'].strip():continue
        text=e['text'][:remaining]
        excerpts.append(dict(page=e['page'],element_id=e['element_id'],text=text))
        remaining-=len(text)
        if remaining<=0:break
    description=' '.join(' '.join(e['text'].split()) for e in excerpts)[:360]
    return dict(title=document.get('original_filename') or Path(document['path']).name,
                method='extractive_pdf_description_v2',source_sha256=document['sha256'],excerpts=excerpts,
                description=description,description_pages=sorted({e['page'] for e in excerpts}))


def open_sources(app):
    from manual_processing import documents
    sources=[];pending=0;denied=0
    for document in (app.documents() if hasattr(app,'documents') else documents()):
        job=app.state(document)
        if not job or job.get('status')!='INDEXED':pending+=1;continue
        index=app.ready_service(document) if not sources else app.service(document)
        try:
            row,principal=index._active(app.SUBJECT,job['index_id'])
            # Read original/description only after current server authorization.
            document=app.current_document(document)
            report=index.ingestion.report(app.SUBJECT,job['generation_id'])
            index.ingestion.source(app.SUBJECT,job['generation_id'])
        except IngestionError as error:
            if error.code=='ACCESS_DENIED':denied+=1;continue
            raise
        sources.append(dict(document=document,job=job,index=index,row=row,principal=principal,
                            profile=profile(document,report)))
    if not sources:raise IngestionError('DOCUMENT_NOT_INDEXED')
    return sources,dict(indexed=len(sources),pending=pending,excluded=denied)


def manifest(sources):
    return [dict(source_sha256=s['document']['sha256'],index_id=s['job']['index_id'],
                 generation_id=s['job']['generation_id'],policy_revision=s['row']['policy_revision'],
                 groups=sorted(s['principal'].groups),profile=s['profile']) for s in sources]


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
    known={};sources={}
    for snap in snapshots:
        sha=snap['source_sha256']
        if sha in known or sha not in catalog:raise IngestionError('ACCESS_DENIED')
        document=catalog[sha];job=app.state(document)
        if (not job or job.get('status')!='INDEXED' or job['index_id']!=snap['index_id']
            or job['generation_id']!=snap['generation_id']):raise IngestionError('ACCESS_DENIED')
        index=app.service(document)
        row,principal=index._active(app.SUBJECT,snap['index_id'])
        if sorted(principal.groups)!=snap['groups']:raise IngestionError('ACCESS_DENIED')
        selected=[e for e in packet if e.get('source_sha256')==sha]
        sources[sha]=authorize_packet(index,app.SUBJECT,snap['index_id'],snap['policy_revision'],
                                     snap['generation_id'],sha,selected,max_items=max_items)
        current_report=index.ingestion.report(app.SUBJECT,snap['generation_id'])
        if profile(document,current_report)!=snap['profile']:raise IngestionError('CONSISTENCY_FAILED')
        known[sha]=snap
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
    for record,score in ranked:
        p=record.payload;text=' '.join(fold(p['text']).split())
        key=(*page_key(record)[:3],text)
        if (re.fullmatch(r'(?:\d+[.\d]*\s*)?(?:resolution des problemes|troubleshooting|depannage)',text)
            or text in {'erreur/probleme causes solution','error/problem causes solution'}
            or text.startswith(('reportez-vous aux tableaux de depannage','refer to the troubleshooting tables'))
            or key in texts):continue
        texts.add(key);useful.append((record,score))
    ranked=useful
    chosen=[];keys=[];seen=set()
    for record,score in ranked:
        key=page_key(record)
        if key not in keys and len(keys)<pages:
            keys.append(key);chosen.append((record,score));seen.add(str(record.id))
    for record,score in ranked:
        if len(chosen)<5 and page_key(record) in keys and str(record.id) not in seen:
            chosen.append((record,score));seen.add(str(record.id))
    return chosen


@observed('retrieval.corpus')
def prepare(app,sources,result,question,visual_query,photo_sha,pages,images,context,folder,progress,*,for_listing=False):
    """One query embedding and one shared reranker across all allowed indexes."""
    if ACTIVE.get() is not None: ACTIVE.get().count(index_count=len(sources))
    anchor=sources[0]['index'];attachments=[];by_index={s['job']['index_id']:s for s in sources}
    image_budget=images-int(bool(photo_sha))
    photo=None
    if photo_sha:
        entry=next((p for p in app.registered_images() if p['sha256']==photo_sha),None)
        if entry is None:raise IngestionError('ACCESS_DENIED')
        photo=app.read_registered_image(entry)
        write_bytes(folder/'photo-input.img',photo);attachments=[('PHOTO_UTILISATEUR',photo)]
    try:
        with app.gpu_session(anchor):
            if not for_listing:
                app.ensure_ollama()
                app.api(app.OLLAMA,'/api/generate',dict(model=app.MODEL,keep_alive=0))
            model_manifest=None;versions=None
            for s in sources:
                index=s['index'];models=index.config.manifest()['models']
                if models!=s['row']['manifest']['models']['models']:raise IngestionError('MODEL_UNAVAILABLE')
                if model_manifest is not None and (models!=model_manifest or index.config.runtime_versions!=versions):
                    raise IngestionError('MODEL_UNAVAILABLE')
                model_manifest=models;versions=index.config.runtime_versions
                index._assistant_model_stamp=digest(canonical(models).encode())
            progress('Encodage de la question pour le corpus autorisé…')
            encoded=app.worker(anchor,folder,'query',question=question,visual_query=visual_query,
                               **({'photo_base64':base64.b64encode(photo).decode()} if photo and PRIVATE.get() else
                                  {'photo':str(folder/'photo-input.img') if photo else None}))
            candidates=[];owners={};retrievals=[]
            for s in sources:
                progress('Recherche dans les documents autorisés…')
                index=s['index'];iid=s['job']['index_id']
                found=search(index,app.SUBJECT,iid,question,encoded,lambda path,body:app.api(index.vectors.url,path,body))
                if found['policy_revision']!=s['row']['policy_revision']:raise IngestionError('ACCESS_DENIED')
                for record in found['candidates']:
                    if str(record.id) in owners:raise IngestionError('CONSISTENCY_FAILED')
                    owners[str(record.id)]=s;candidates.append(record)
                retrievals.append((s,found))
            write_text(folder/'corpus-retrieval.json',json.dumps([
                dict(index_id=s['job']['index_id'],trace=f['trace']) for s,f in retrievals],indent=2),encoding='utf-8')
            if not candidates:
                result['evidence']=[];authorize(app,result)
                return dict(evidence=[],execution=dict(query=encoded['execution'])),attachments
            # Search across another source must not let a cached earlier source
            # bypass a revocation before the shared model call.
            authorize(app,result)
            progress('Classement commun des passages de tous les documents…')
            # Source description is deliberately separate from original quoted text.
            texts=[]
            for record in candidates:
                p=owners[str(record.id)]['profile']
                description='\n'.join(e['text'] for e in p['excerpts'])
                texts.append(p['title']+'\n'+description+'\nPASSAGE ORIGINAL:\n'+record.payload['text'])
            scores=app.worker(anchor,folder,'rerank',question=question,texts=texts)
            ranked=rerank(candidates,scores['scores'])
            write_text(folder/'global-ranking.json',json.dumps([dict(point_id=str(r.id),
                source_sha256=owners[str(r.id)]['document']['sha256'],score=score) for r,score in ranked],indent=2),encoding='utf-8')
            # Preserve original first-page text as descriptive assets, not invented summaries.
            write_text(folder/'document-profiles.json',json.dumps([s['profile'] for s in sources],ensure_ascii=False,indent=2),encoding='utf-8')
            if for_listing:
                # The catalogue will build its own packet from authorized table rows.
                authorize(app,result)
                return dict(evidence=[],context_selection=dict(candidate_count=len(candidates)),
                            execution=dict(query=encoded['execution'],rerank=scores['execution'])),[]
            chosen=choose_text(ranked,pages)
            # Fetch aligned cause/solution columns for any selected anchor, under its own ACL.
            expanded=[];seen=set()
            for record,score in chosen:
                s=owners[str(record.id)];expanded.append((record,score))
                report=s['index'].ingestion.report(app.SUBJECT,s['job']['generation_id'])
                ids=aligned_text_neighbors(record,report['elements'])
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
            evidence=[];limit=min(1200,max(1800,(context-2500-images*300)*2)//max(1,len(chosen)))
            def pack(record,kind,score=None):
                s=owners[str(record.id)];p=record.payload
                text=p['text'][:limit] if kind=='text' else ''
                return dict(evidence_id='S'+str(len(evidence)+1),kind=kind,element_id=p['element_id'],
                    point_id=str(record.id),vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],
                    version=p['version'],text=text,reranker_score=score,source_sha256=s['document']['sha256'],
                    generation_id=s['job']['generation_id'],index_id=s['job']['index_id'],text_sha256=digest(text.encode('utf-8')))
            for record,score in chosen:evidence.append(pack(record,'text',score))
            # Visuals follow globally selected source/pages; never mix scalar modality scores.
            seen_pages=set()
            for record,_ in chosen:
                if len(attachments)>=images:break
                key=page_key(record)
                if key in seen_pages:continue
                seen_pages.add(key);s=owners[str(record.id)]
                report=s['index'].ingestion.report(app.SUBJECT,s['job']['generation_id'])
                page_ids=[e['element_id'] for e in report['elements'] if e['page']==key[3] and e['element_type']=='page']
                visual=s['index'].read(app.SUBJECT,s['job']['index_id'],'visual',page_ids)
                if visual:
                    vr=visual[0];owners[str(vr.id)]=s
                    item=pack(vr,'visual');evidence.append(item)
                    attachments.append((item['evidence_id'],s['index'].source(app.SUBJECT,s['job']['index_id'],vr.payload['element_id'])))
            result['evidence']=evidence
            authorize(app,result)
            return dict(evidence=evidence,context_selection=dict(policy='global_rerank_source_pages',
                candidate_count=len(candidates),selected_pages=len({page_key(r) for r,_ in chosen})),
                execution=dict(query=encoded['execution'],rerank=scores['execution'])),attachments
    finally:
        app.release_worker()
