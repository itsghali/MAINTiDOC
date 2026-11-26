"""Local live-store RAG adapter with explicit evidence, support checks and CUDA phases."""
from maintidoc.observability import observed, span, ACTIVE, correlation_id, worker_environment
from maintidoc.security.artifacts import PRIVATE,write_text,write_bytes
import base64
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
import unicodedata
import urllib.request
import uuid
import atexit
import email
import queue
import threading
from contextlib import contextmanager, ExitStack
import psycopg

from manual_import import ROOT, ManualImportError
from manual_processing import SUBJECT, current_document, job_directory, process, ready_service, service, state
from image_import import read_registered_image, registered_images
from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.indexing.vectors import COLLECTIONS, selector
from maintidoc.indexing.model import vector_hash
from maintidoc.assistant.retrieval import search, rerank
from maintidoc.assistant.context import select_context, aligned_text_neighbors
from maintidoc.assistant.grounding import (NO_SUPPORT, PHOTO_UNKNOWN, CONFLICT, OUT_OF_ROLE, CLARIFICATIONS,
    normalized, validate_packet, validate_answer, safe_response, review_schema, apply_review,
    parse_message, receipt, check_receipt, authorize_packet, one_pixel_photo, physical_control_request, load_prompts)

OLLAMA = 'http://127.0.0.1:11435'
MODEL = 'qwen3.5:4b-q8_0'
PATHS = dict(bge='D:/models/embeddings/bge-m3', clip='D:/models/visual_encoders/clip-vit-base-patch32',
             clip_text='D:/models/huggingface/hub/models--sentence-transformers--clip-ViT-B-32-multilingual-v1/snapshots/58edf8cada9e398793dca955574a48cbb7f18be2',
             reranker='D:/models/huggingface/hub/models--BAAI--bge-reranker-v2-m3/snapshots/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e')


def worker_paths(configured_paths, versions):
    """Use the configured model-runtime libraries, excluding unrelated app packages.

    Keep D:/models library roots and the first configured distribution for each
    pinned runtime version. Libraries (e.g. torchvision) may live on C:, weights
    still use explicit D: paths. Do not rewrite historical environment metadata.
    """
    paths = list(dict.fromkeys(configured_paths.split(os.pathsep)))
    selected = {p for p in paths if Path(p).resolve().is_relative_to(Path('D:/models').resolve())}
    for name, expected in versions:
        found = False
        for root in paths:
            for metadata in Path(root).glob(name.replace('-', '_') + '-*.dist-info/METADATA'):
                info = email.message_from_bytes(metadata.read_bytes())
                if info['Name'].lower().replace('_', '-') != name.lower().replace('_', '-'):
                    continue
                if info['Version'] != expected:
                    raise IngestionError('MODEL_UNAVAILABLE')
                selected.add(root)
                found = True
                break
            if found:
                break
        if not found:
            raise IngestionError('MODEL_UNAVAILABLE')
    return [p for p in paths if p in selected]


class WorkerClient:
    """One local helper, CPU-resident cached weights and CUDA-only neural forwards."""
    def __init__(self,index,folder):
        self.lock=threading.Lock();self.lines=queue.Queue()
        paths=worker_paths(index.ingestion.config.worker_pythonpath,index.config.runtime_versions)
        env=worker_environment(dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT/'src'),*paths])))
        (folder/'worker-runtime.json').write_text(json.dumps(dict(python=index.ingestion.config.worker_python,
            library_paths=paths,versions=dict(index.config.runtime_versions)),indent=2),encoding='utf-8')
        self.log=open(os.devnull,'wb') if PRIVATE.get() else (folder/'worker-stderr.log').open('wb')
        self.process=subprocess.Popen([index.ingestion.config.worker_python,'-u','-m','maintidoc.assistant.worker','--serve'],
            env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.log,text=True,encoding='utf-8',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        def reader():
            for line in self.process.stdout:self.lines.put(line)
            self.lines.put(None)
        threading.Thread(target=reader,daemon=True).start();atexit.register(self.close)

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill();self.process.wait(timeout=5)
        self.log.close()

    def call(self,payload):
        with self.lock:
            if self.process.poll() is not None:raise IngestionError('ENCODING_FAILED')
            self.process.stdin.write(json.dumps(payload,ensure_ascii=True)+'\n');self.process.stdin.flush()
            try:line=self.lines.get(timeout=300)
            except queue.Empty:
                self.close();raise IngestionError('RESOURCE_LIMIT') from None
            if line is None:raise IngestionError('ENCODING_FAILED')
            return json.loads(line)


ENGINE=None
ENGINE_LOCK=threading.Lock()


def release_worker():
    global ENGINE
    with ENGINE_LOCK:
        if ENGINE is not None:ENGINE.close();ENGINE=None


@contextmanager
def gpu_session(index):
    # Retry only connection establishment before the body. Never replay inference
    # or bypass authorization/resource errors after acquiring the lock.
    with ExitStack() as stack:
        for attempt in range(3):
            try:
                stack.enter_context(index.ingestion.database.lock('gpu',timeout=60))
                break
            except psycopg.errors.ConnectionTimeout:
                if attempt == 2:
                    raise
                time.sleep(.25)
        try:yield
        finally:release_worker()


def api(base, path, body=None, timeout=240):
    from maintidoc.assistant.budget import charge
    if base == OLLAMA and (path == '/api/chat' or
            (path == '/api/generate' and body and (body.get('prompt') or body.get('images')))):
        charge('model', 'ollama' + path)
    try:
        request = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode('utf-8'),
                                         headers={'Content-Type':'application/json'})
        from maintidoc.security import outbound
        outbound.url(request.full_url)
        open_request=outbound.opener().open if outbound.enabled() else urllib.request.urlopen
        with open_request(request, timeout=timeout) as response:
            return json.load(response)
    except Exception:
        raise IngestionError('MODEL_UNAVAILABLE' if base == OLLAMA else 'STORAGE_UNAVAILABLE') from None


def ensure_ollama():
    try:
        api(OLLAMA, '/api/version', timeout=2)
    except IngestionError:
        executable = Path(os.environ.get('LOCALAPPDATA','')) / 'Programs/Ollama/ollama.exe'
        if not executable.is_file() or not Path('D:/models/vlm_ollama').is_dir():
            raise IngestionError('MODEL_UNAVAILABLE')
        logs = ROOT / 'data/presentation/ollama'; logs.mkdir(parents=True, exist_ok=True)
        env = dict(worker_environment(os.environ), OLLAMA_HOST='127.0.0.1:11435', OLLAMA_MODELS='D:/models/vlm_ollama',
                   OLLAMA_NO_CLOUD='1', OLLAMA_NUM_PARALLEL='1', OLLAMA_MAX_LOADED_MODELS='1', OLLAMA_FLASH_ATTENTION='1')
        with (logs / (uuid.uuid4().hex + '.log')).open('wb') as output:
            subprocess.Popen([str(executable), 'serve'], env=env, stdout=output, stderr=output,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for _ in range(40):
            try:
                api(OLLAMA, '/api/version', timeout=1); break
            except IngestionError:
                time.sleep(.25)
        else:
            raise IngestionError('MODEL_UNAVAILABLE')
    tags = api(OLLAMA, '/api/tags', timeout=30)
    if MODEL not in {m['name'] for m in tags['models']}:
        raise IngestionError('MODEL_UNAVAILABLE')
    return dict(model=MODEL, version=api(OLLAMA, '/api/version')['version'])


def worker(index, folder, phase, **values):
    with span('retrieval.encode' if phase == 'query' else 'retrieval.rerank') as observation:
        if phase == 'rerank': observation.count(candidate_count=len(values.get('texts', [])))
        return _observed_worker(index, folder, phase, **values)


def _observed_worker(index, folder, phase, **values):
    global ENGINE
    from maintidoc.assistant.budget import charge
    charge('model', 'cuda_' + phase, (1 + int(bool(values.get('visual_query'))) +
           int(bool(values.get('photo') or values.get('photo_base64')))) if phase == 'query' else 1)
    payload = dict(phase=phase, paths=PATHS, versions=dict(index.config.runtime_versions),
                   model_stamp=index._assistant_model_stamp, **values)
    request, output = folder / (phase+'-request.json'), folder / (phase+'-result.json')
    write_text(request,json.dumps(payload, ensure_ascii=False),encoding='utf-8')
    with ENGINE_LOCK:
        if ENGINE is None or ENGINE.process.poll() is not None:ENGINE=WorkerClient(index,folder)
        client=ENGINE
    result=client.call(payload)
    write_text(output,json.dumps(result),encoding='utf-8')
    if 'error' in result:raise IngestionError(result['error'])
    return result


def schema(evidence,has_photo=False):
    ids = [e['evidence_id'] for e in evidence if e.get('text')]
    return {'type':'object','properties':{
        'decision':{'type':'string','enum':['answer','clarify','abstain']},
        'claims':{'type':'array','maxItems':3,'items':{'type':'object','properties':{
            'statement':{'type':'string','maxLength':250},'source_id':{'type':'string','enum':ids},
            'quote':{'type':'string','maxLength':450}},'required':['statement','source_id','quote'],'additionalProperties':False}},
        'observations':{'type':'array','maxItems':3 if has_photo else 0,'items':{'type':'string','maxLength':250}},
        'hypotheses':{'type':'array','maxItems':3,'items':{'type':'string','maxLength':250}},
        'clarification':{'type':'string','enum':CLARIFICATIONS},
        'photo_status':{'type':'string','enum':['readable_identified','readable_unknown','unreadable'] if has_photo else ['not_provided']}},
        'required':['decision','claims','observations','hypotheses','clarification','photo_status'],'additionalProperties':False}


SYSTEM = load_prompts()[0]['answer_v1']


def resized(raw):
    from PIL import Image, ImageOps
    with Image.open(BytesIO(raw)) as image:
        image = ImageOps.exif_transpose(image).convert('RGB'); image.thumbnail((1024,1024))
        output = BytesIO(); image.save(output,format='PNG')
        return base64.b64encode(output.getvalue()).decode('ascii')


def gpu_residency():
    matching=[m for m in api(OLLAMA,'/api/ps')['models'] if m['name']==MODEL]
    if not matching or any(m['size_vram']<m['size'] for m in matching):
        raise IngestionError('CPU_FALLBACK_REFUSED')
    return [dict(name=m['name'],size=m['size'],size_vram=m['size_vram']) for m in matching]


def prompt_snapshot(trace,phase,hashes):
    if trace is None:return
    target=trace/(phase+'-prompts');target.mkdir(exist_ok=True)
    for name,expected in hashes.items():
        raw=(ROOT/'prompts'/(name+'.yaml')).read_bytes()
        if digest(raw)!=expected:raise IngestionError('CONSISTENCY_FAILED')
        write_bytes(target/(name+'.yaml'),raw)


@observed('answer.verify')
def review_value(question,value,evidence,attachments,context,has_photo,trace=None):
    validate_answer(value,evidence,has_photo)
    gpu_residency()
    prompts,hashes=load_prompts()
    prompt_snapshot(trace,'review',hashes)
    sources=[{k:e[k] for k in ['evidence_id','page','element_id','text','document_id','version']} for e in evidence]
    message=dict(role='user',content=json.dumps(dict(question=question,candidate=value,sources=sources,
                 image_order=[a[0] for a in attachments],has_user_photo=has_photo),ensure_ascii=False))
    if attachments:message['images']=[resized(raw) for _,raw in attachments]
    critic=api(OLLAMA,'/api/chat',dict(model=MODEL,stream=False,think=False,keep_alive='5m',
        format=review_schema(value,has_photo),messages=[dict(role='system',content=prompts['evidence_check_v1']),message],
        options=dict(temperature=0,seed=42,num_ctx=context,num_predict=384,num_gpu=99)))
    if trace:write_text(trace/'support-response.json',json.dumps(critic,ensure_ascii=False,indent=2),encoding='utf-8')
    critique=parse_message(critic)
    checked=apply_review(value,critique,has_photo)
    validate_answer(checked,evidence,has_photo)
    gpu_residency()
    return checked,dict(critique=critique,prompt_sha256=hashes,review_seconds=critic.get('total_duration',0)/1e9)


@observed('answer.generate')
def generate(question,evidence,attachments,context,has_photo,trace=None,candidate_only=False):
    validate_packet(evidence)
    if not evidence:
        return safe_response(PHOTO_UNKNOWN if has_photo else NO_SUPPORT,has_photo),dict(model_chat_calls=0,validation_refusal='NO_EVIDENCE')
    photos=[raw for label,raw in attachments if label=='PHOTO_UTILISATEUR']
    if has_photo != bool(photos) or len(photos)>1:raise IngestionError('INVALID_REQUEST')
    if photos and one_pixel_photo(photos[0]):
        return safe_response(PHOTO_UNKNOWN,True,True),dict(model_chat_calls=0,validation_refusal='UNREADABLE_PHOTO')
    prompts,hashes=load_prompts()
    prompt_snapshot(trace,'generation',hashes)
    system=prompts['answer_v1']+('\n\n'+prompts['visual_analysis_v1'] if has_photo else '')
    if trace:
        write_text(trace/'generation-prompt-policy.json',json.dumps(dict(
            visual_analysis_applied=has_photo,effective_system_sha256=digest(system.encode('utf-8')),
            prompt_assets_sha256=hashes),ensure_ascii=False,indent=2),encoding='utf-8')
    api(OLLAMA,'/api/generate',dict(model=MODEL,keep_alive='5m',options=dict(num_ctx=context,num_gpu=99)))
    gpu_residency()
    sources=[{k:e[k] for k in ['evidence_id','page','element_id','text']} for e in evidence]
    message=dict(role='user',content=json.dumps(dict(question=question,sources=sources,
                 image_order=[a[0] for a in attachments],has_user_photo=has_photo),ensure_ascii=False))
    if attachments:message['images']=[resized(raw) for _,raw in attachments]
    response=api(OLLAMA,'/api/chat',dict(model=MODEL,messages=[dict(role='system',content=system),message],
        format=schema(evidence,has_photo),stream=False,think=False,keep_alive='5m',
        options=dict(temperature=0,seed=42,num_ctx=context,num_predict=1100,num_gpu=99)))
    if trace:write_text(trace/'generation-response.json',json.dumps(response,ensure_ascii=False,indent=2),encoding='utf-8')
    value=validate_answer(parse_message(response),evidence,has_photo)
    if candidate_only:
        return value,dict(prompt_sha256=hashes,generation_seconds=response.get('total_duration',0)/1e9,
                          model_chat_calls=1,visual_analysis_applied=has_photo,residency=gpu_residency())
    checked,review=review_value(question,value,evidence,attachments,context,has_photo,trace)
    if review['prompt_sha256']!=hashes:raise IngestionError('CONSISTENCY_FAILED')
    from importlib.metadata import version
    review['validation_runtime']=dict(pydantic=version('pydantic'),PyYAML=version('PyYAML'))
    return checked,dict(**review,residency=gpu_residency(),generation_seconds=response.get('total_duration',0)/1e9,model_chat_calls=2)


def authorize_result(document,result,index=None):
    if 'corpus_sources' in result:
        from maintidoc.assistant.corpus import authorize
        import sys
        return authorize(sys.modules[__name__],result)
    document=current_document(document)
    job=state(document)
    if not job or job.get('status')!='INDEXED' or result['source_sha256']!=document['sha256'] or job['index_id']!=result['index_id']:
        raise IngestionError('ACCESS_DENIED')
    index=index or service(document)
    source=authorize_packet(index,SUBJECT,result['index_id'],result['policy_revision'],job['generation_id'],document['sha256'],result['evidence'])
    if result.get('photo_sha256'):
        photo=next((p for p in registered_images() if p['sha256']==result['photo_sha256']),None)
        if photo is None:raise IngestionError('ACCESS_DENIED')
        read_registered_image(photo)
    if 'answer' in result:
        validate_answer(result['answer'],result['evidence'],bool(result.get('photo_sha256')))
        check_receipt(result)
    final,_=index._active(SUBJECT,result['index_id'])
    if final['policy_revision']!=result['policy_revision']:raise IngestionError('ACCESS_DENIED')
    return source


@observed('request.legacy')
def ask(document, question, visual_query='', photo_sha=None, pages=3, images=1, context=4096, progress=lambda _:None,prepare_only=False):
    if (not isinstance(question,str) or not question.strip() or len(question)>2000 or len(visual_query)>500
        or type(pages) is not int or not 1<=pages<=5 or type(images) is not int or not 0<=images<=2
        or context not in {4096,6144,8192} or (photo_sha and images<1)):
        raise IngestionError('INVALID_REQUEST')
    document = current_document(document)
    folder = job_directory(document) / 'assistant_runs' / uuid.uuid4().hex; folder.mkdir(parents=True)
    import shutil
    code=folder/'code';code.mkdir()
    for source_file in [Path(__file__),ROOT/'src/maintidoc/assistant/worker.py',ROOT/'scripts/phase1/assistant_ui.py',ROOT/'src/maintidoc/assistant/retrieval.py',ROOT/'src/maintidoc/assistant/context.py',ROOT/'src/maintidoc/assistant/grounding.py']:
        shutil.copy2(source_file,code/source_file.name)
    start = time.monotonic()
    result = dict(question=question,source_sha256=document['sha256'],photo_sha256=photo_sha,
                  request=dict(visual_query=visual_query,pages=pages,images=images,context=context),status='RUNNING')
    def finish(index):
        result['verification']=receipt(result)
        authorize_result(document,result,index)
        result.update(elapsed_seconds=time.monotonic()-start,recorded_at=datetime.now(timezone.utc).isoformat())
        result['trace']=str(folder.relative_to(ROOT))
        (folder/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        return result

    try:
        job = state(document)
        if not job or job.get('status')!='INDEXED':
            progress('Ingestion et indexation du manuel actif…'); process(document,with_index=True); job=state(document)
        progress('Préparation des magasins locaux…')
        index = ready_service(document)
        row,principal = index._active(SUBJECT,job['index_id'])
        result.update(index_id=job['index_id'],policy_revision=row['policy_revision'])
        if physical_control_request(question):
            result.update(status='COMPLETE',evidence=[],answer=safe_response(OUT_OF_ROLE,bool(photo_sha)),
                          execution=dict(validation_refusal='OUT_OF_ROLE',model_chat_calls=0))
            return finish(index)

        progress('Vérification des modèles et d’Ollama local…'); runtime=ensure_ollama()
        model_manifest=index.config.manifest()['models']
        if model_manifest != row['manifest']['models']['models']:
            raise IngestionError('MODEL_UNAVAILABLE')
        index._assistant_model_stamp=digest(canonical(model_manifest).encode())
        photo = None
        if photo_sha:
            entry = next((e for e in registered_images() if e['sha256']==photo_sha),None)
            if entry is None: raise IngestionError('INVALID_REQUEST')
            photo = read_registered_image(entry)
            (folder/'photo-input.img').write_bytes(photo)
        # Serialize the entire pipeline against ingestion/index GPU operations.
        with gpu_session(index):
            api(OLLAMA,'/api/generate',dict(model=MODEL,keep_alive=0))
            progress('Encodage CUDA de la question et de l’image…')
            encoded=worker(index,folder,'query',question=question,visual_query=visual_query,
                           photo=str(folder/'photo-input.img') if photo else None)
            progress('Recherche hybride Qdrant et recherche visuelle préfiltrées…')
            retrieval=search(index,SUBJECT,job['index_id'],question,encoded,
                             lambda path,body:api(index.vectors.url,path,body))
            if retrieval['policy_revision'] != result['policy_revision']:
                raise IngestionError('ACCESS_DENIED')
            candidates=retrieval['candidates'];visual_ranks=retrieval['visual_ranks']
            retrieval_trace=retrieval['trace']
            (folder/'retrieval.json').write_text(json.dumps(retrieval_trace,ensure_ascii=False,indent=2),encoding='utf-8')
            if not candidates:
                result.update(evidence=[],answer=safe_response(PHOTO_UNKNOWN if photo else NO_SUPPORT,bool(photo)),status='COMPLETE')
            else:
                progress('Réordonnancement textuel BGE-reranker sur CUDA…')
                reranked=worker(index,folder,'rerank',question=question,texts=[r.payload['text'] for r in candidates])
                ranked=rerank(candidates,reranked['scores'])
                image_budget=max(0,images-int(bool(photo)))
                selected=select_context(ranked,visual_ranks,retrieval['visual_records'],
                                        pages=pages,images=image_budget,policy='page_linked')
                chosen=selected['text'];visual=selected['visual']
                result['context_selection']=dict(policy=selected['policy'],links=selected['links'])
                if not visual_ranks and image_budget:
                    report=index.ingestion.report(SUBJECT,job['generation_id'])
                    first_page=chosen[0][0].payload['page']
                    ids=[e['element_id'] for e in report['elements'] if e['element_type']=='page' and e['page']==first_page]
                    visual=index.read(SUBJECT,job['index_id'],'visual',ids)
                    result['context_selection']['links']=[dict(visual_element_id=r.payload['element_id'],
                        page=first_page,text_element_ids=[t.payload['element_id'] for t,_ in chosen if t.payload['page']==first_page],
                        association='same_source_page') for r in visual[:image_budget]]
                # A symptom often occupies the left column of a troubleshooting
                # table. Fetch aligned text columns as separate verified sources;
                # do not attach their contents to the symptom's citation ID.
                report=index.ingestion.report(SUBJECT,job['generation_id'])
                neighbor_ids=aligned_text_neighbors(chosen[0][0],report['elements']) if chosen else []
                if neighbor_ids:
                    neighbors=index.read(SUBJECT,job['index_id'],'text',neighbor_ids)
                    by_id={r.payload['element_id']:r for r in neighbors}
                    if set(by_id)!=set(neighbor_ids):raise IngestionError('CONSISTENCY_FAILED')
                    combined=[chosen[0]]+[(by_id[eid],None) for eid in neighbor_ids]+chosen[1:]
                    chosen=[];seen=set()
                    for record,score in combined:
                        if str(record.id) not in seen and len(chosen)<5:
                            chosen.append((record,score));seen.add(str(record.id))
                    result['context_selection']['aligned_text_neighbors']=neighbor_ids
                evidence=[]
                text_budget=max(1800,(context-2500-images*300)*2)
                for record,score in chosen:
                    p=record.payload
                    evidence.append(dict(evidence_id='S'+str(len(evidence)+1),kind='text',element_id=p['element_id'],
                        point_id=str(record.id),vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],
                        version=p['version'],text=p['text'][:min(1200,text_budget//len(chosen))],reranker_score=score))
                attachments=[('PHOTO_UTILISATEUR',photo)] if photo else []
                for record in visual[:max(0,images-len(attachments))]:
                    p=record.payload;eid='S'+str(len(evidence)+1)
                    raw=index.source(SUBJECT,job['index_id'],p['element_id'])
                    evidence.append(dict(evidence_id=eid,kind='visual',element_id=p['element_id'],point_id=str(record.id),
                        vector_sha256=p['vector_sha256'],page=p['page'],document_id=p['document_id'],version=p['version'],text=''))
                    attachments.append((eid,raw))
                for element in evidence:
                    element.update(generation_id=job['generation_id'],index_id=job['index_id'],source_sha256=document['sha256'],
                                   text_sha256=digest(element['text'].encode('utf-8')))
                result['evidence']=evidence
                authorize_result(document,result,index)
                if prepare_only:
                    result.update(status='RETRIEVED',execution=dict(query=encoded['execution'],rerank=reranked['execution'],runtime=runtime))
                    return finish(index), attachments
                progress('Réponse locale et contrôle du soutien des citations…')
                # .to(cpu)/empty_cache do not release the CUDA process context.
                # End our helper before the 8-GB VLM phase; never terminate user processes.
                release_worker()
                from filelock import FileLock
                with FileLock('D:/models/locks/maintidoc-gpu.lock',timeout=60):
                    try:
                        try:
                            answer,generation=generate(question,evidence,attachments,context,bool(photo),folder)
                        except IngestionError as error:
                            if error.code not in {'INVALID_RESPONSE','UNSUPPORTED_CITATION','PHOTO_CLARIFICATION_REQUIRED'}:
                                raise
                            answer=dict(decision='clarify',claims=[],observations=[],hypotheses=[],
                                clarification=PHOTO_UNKNOWN if photo else NO_SUPPORT,
                                photo_status='readable_unknown' if photo else 'not_provided')
                            generation={'validation_refusal':error.code}
                    finally:
                        api(OLLAMA,'/api/generate',dict(model=MODEL,keep_alive=0))
                result.update(answer=answer,execution=dict(query=encoded['execution'],rerank=reranked['execution'],vlm=generation,
                              runtime=runtime),status='COMPLETE')
        finished=finish(index)
        return (finished, []) if prepare_only else finished
    except Exception as error:
        import traceback
        (folder/'diagnostic.log').write_text(traceback.format_exc(),encoding='utf-8')
        code=(error.code if isinstance(error,IngestionError) else str(error) if isinstance(error,ManualImportError)
              else 'STORAGE_UNAVAILABLE' if isinstance(error,psycopg.Error) else 'ASSISTANT_FAILED')
        result.update(status='FAILED',error=code,elapsed_seconds=time.monotonic()-start)
        (folder/'failure.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        raise IngestionError(code) from None
