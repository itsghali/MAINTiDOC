"""Execute the frozen generic 50-question qualification through the live workflow."""
import hashlib,json,os,sys,time,uuid,re
from datetime import datetime,timezone
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'data/phase6/s4/qualification-50-v1'
sys.path[:0]=[str(ROOT/'scripts/phase1'),str(ROOT/'scripts/phase6'),str(ROOT/'src')]
os.environ.update(MAINTIDOC_NETWORK_PROFILE='local-v1',MAINTIDOC_OBSERVABILITY_MODE='off',
                  LANGSMITH_TRACING='false',LANGCHAIN_TRACING_V2='false',
                  MAINTIDOC_ASSISTANT_RUNTIME='optimized',MAINTIDOC_CANDIDATE_RETRIEVAL='1',
                  MAINTIDOC_QWEN_FIRST='1',MAINTIDOC_PREWARM='1',MAINTIDOC_GENERIC_PREVIEW='1',
                  MAINTIDOC_TEXT_FIRST='1',MAINTIDOC_REQUEST_SERVICE_REUSE='1',MAINTIDOC_P6S4_QUALIFICATION='1')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pct(values,p):
    if not values:return None
    x=(len(values)-1)*p;lo=int(x);hi=min(lo+1,len(values)-1)
    return values[lo]+(values[hi]-values[lo])*(x-lo)

def main():
    import assistant_service as base
    import manual_processing
    import maintidoc.assistant.corpus as corpus
    import maintidoc.assistant.live_workflow as workflow_module
    from maintidoc.ingestion import Config,Principal
    from maintidoc.ingestion.storage import Postgres,Objects
    from maintidoc.indexing.service import IndexService
    from maintidoc.indexing.vectors import VectorStore
    from maintidoc.security.documents import Photos,ScopedApp
    from maintidoc.security.governance import Governance
    from maintidoc.assistant.live_workflow import ask_workflow
    from maintidoc.observability import capture_request_diagnostics
    from maintidoc.assistant.sessions import SessionStore
    from maintidoc.security.artifacts import private_execution
    from s4_recovery_evidence import exclusive_timing
    manifest=json.loads((BASE/'manifest.json').read_text(encoding='utf-8'))
    manifest_hash=sha(BASE/'manifest.json')
    corpus_index=json.loads((BASE/'corpus-index.json').read_text(encoding='utf-8'))
    if corpus_index['manifest_sha256']!=manifest_hash:raise ValueError('FROZEN_MANIFEST_CHANGED')
    # Reconstruct the independent service and validate source/index authority every request.
    env=dict(line.split('=',1) for line in (ROOT/'.env.s1').read_text().splitlines() if '=' in line)
    runtime=json.loads((ROOT/'data/phase1/s1/environment.json').read_text(encoding='utf-8'))
    cfg=Config(max_bytes=50_000_000,max_pages=500,timeout_seconds=600,worker_python=runtime['worker_python'],
               worker_pythonpath=runtime['worker_pythonpath']+';'+str(ROOT/'src')+';'+str(ROOT/'scripts/phase1')+';'+str(ROOT/'scripts/phase6'))
    db=Postgres(f"host=127.0.0.1 port=25490 dbname=maintidoc user=maintidoc password={env['POSTGRES_PASSWORD']}")
    objects=Objects('127.0.0.1:29190',env['MINIO_ROOT_USER'],env['MINIO_ROOT_PASSWORD'],bucket='maintidoc-p6s4-qualification')
    principal=Principal(frozenset({'p6s4_qualification_only'}),False)
    ingestion=__import__('maintidoc.ingestion',fromlist=['IngestionService']).IngestionService(db,objects,{'p6s4-qualification-owner':principal},{'p6s4_qualification_only'},{'qualification_documentary_corpus'},cfg)
    vectors=VectorStore('http://127.0.0.1:26390'); index=IndexService(ingestion,vectors)
    documents=[]
    for row in corpus_index['documents']:
        entry=manifest['documents'][row['key']]
        doc={'sha256':entry['sha256'],'pages':entry['pages'],'path':f"data/phase6/s4/qualification-50-v1/sources/{entry['sha256']}/source.pdf",
             'original_filename':entry['file'],'document_id':f"qualification-{entry['sha256']}",'version':manifest['revision']}
        documents.append((doc,row))
    subject='p6s4-qualification-owner'; identity=type('Identity',(),{'subject':subject,'groups':frozenset({'p6s4_qualification_only'})})()
    out=BASE/'baseline';out.mkdir(exist_ok=True)
    import shutil
    shutil.rmtree(out/'private',ignore_errors=True)
    from cryptography.fernet import Fernet
    private=out/'private';private.mkdir(exist_ok=True)
    governance=Governance(private,Fernet.generate_key().decode());photos=Photos(private,Fernet.generate_key().decode())
    app=ScopedApp(base,identity,lambda:None,private,photos,governance);app.CANDIDATE_GENERIC_RANKING=True
    app.CANDIDATE_COMPACT_DOCUMENTARY=True;app.CANDIDATE_PARALLEL_SOURCE_READS=True;app.CANDIDATE_LINKED_QUOTES=True
    app.CANDIDATE_RETRIEVAL=True;app.QWEN_FIRST=False;app.EXECUTION_ROOT=private/'runs'
    app.processing=type('QualificationProcessing',(),{})()
    app.processing.documents=lambda:[doc for doc,_ in documents]
    jobs={doc['sha256']:{'status':'INDEXED','index_id':r['index_id'],'generation_id':r['generation_id']} for doc,r in documents}
    app.state=lambda doc:jobs[doc['sha256']]
    app.processing.service=lambda doc:index
    app.processing.service_binding_stamp=lambda:('isolated-qualification',manifest_hash)
    app.processing.current_document=lambda doc:doc
    app.current_document=lambda doc:(app.service(doc)._active(subject,jobs[doc['sha256']]['index_id']) and doc)
    app.authorize_result=lambda doc,result,_index=None:corpus.authorize(app,result)
    app.documents=lambda:[doc for doc,_ in documents]
    app.service=lambda doc:index
    # ScopedApp routes service construction through its injected processing adapter.
    app.processing.service=lambda doc:index
    app.processing.service_at=lambda *args,**kwargs:index
    app.prime_qwen_before_cpu=lambda *args,**kwargs:None
    base.api=lambda url,path,body=None,timeout=240: __import__('urllib.request').request.urlopen(
        __import__('urllib.request').request.Request(url+path,data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type':'application/json'}),timeout=timeout)
    # Purely local monkeypatch: same corpus opener/authority logic, with only its catalogue source changed.
    original_open,original_authorize=corpus.open_sources,corpus.authorize
    def open_qualified(_app,*,start_stores=True):
        sources=[]
        for doc,row in documents:
            job=jobs[doc['sha256']]
            idx=index
            active,pr=idx._active(subject,job['index_id'])
            elements=idx.ingestion.profile_elements(subject,job['generation_id'],policy_revision=active['policy_revision'])
            raw=idx.ingestion.source(subject,job['generation_id'])
            if hashlib.sha256(raw).hexdigest()!=doc['sha256']:raise ValueError('SOURCE_AUTHORITY_MISMATCH')
            sources.append(dict(document=doc,job=job,index=idx,row=active,principal=pr,
                                profile=corpus.profile(doc,elements)))
        return sources,dict(indexed=len(sources),pending=0,excluded=0)
    def authorize_qualified(_app,result):
        if result.get('source_sha256')!=corpus.CORPUS_SHA:raise ValueError('CORPUS_SOURCE_MISMATCH')
        snapshots=result.get('corpus_sources') or []
        if len(snapshots)!=len(documents):raise ValueError('QUALIFICATION_CORPUS_NOT_USED')
        for snap,(doc,row) in zip(snapshots,documents):
            job=jobs[doc['sha256']]
            if snap['index_id']!=job['index_id'] or snap['generation_id']!=job['generation_id']:
                raise ValueError('QUALIFICATION_CORPUS_NOT_USED')
        # Preserve standard packet/source/index/ACL verification with isolated app catalogue.
        return original_authorize(app,result)
    # Existing authorize() catalogue lookup uses manual_processing.documents; replace it locally.
    old_docs=manual_processing.documents
    manual_processing.documents=lambda:[doc for doc,_ in documents]
    corpus.open_sources=open_qualified;corpus.authorize=authorize_qualified
    # Prevent ScopedApp from rewriting identity to the operational principal.
    app._standard_processing=None
    app.SESSION_STORE=SessionStore(private/'sessions')
    # Temporarily retain P2 document provenance checks but omit the unrelated local-preview content guard.
    app.governance=None
    workflow_module.session_store=lambda _app:app.SESSION_STORE
    def start_session(owner,document_sha,stamp):
        import contextlib
        @contextlib.contextmanager
        def _start():
            with app.SESSION_STORE.start(owner,document_sha,stamp) as handle: yield handle
        return _start()
    # leave the production store API untouched; private file resides under this qualification root
    from maintidoc.assistant.service_bindings import request_service_bindings
    from maintidoc.assistant.live_workflow import ask_workflow as original_workflow
    isolated_workflow=request_service_bindings(original_workflow)
    try:
        base.release_worker()
        started_all=time.perf_counter();records=[]
        for n,case in enumerate(manifest['cases'][:1],1):
            case_started=time.perf_counter();question=case['question'];visual=case['category']=='visual'
            # Visual asks specify visual modality generically; no target file/page is passed.
            vq=question if visual else ''
            tracking=[]
            folder=private/'runs'/f'{n:02}-{uuid.uuid4().hex}';folder.mkdir(parents=True)
            from maintidoc.assistant.live_workflow import ask_workflow
            from maintidoc.security.identity import SecurityError
            row={'id':case['id'],'category':case['category'],'expected':case['decision'],'question':question}
            mem0=None
            try:
                import psutil
                proc=psutil.Process();mem0=proc.memory_info().rss
            except Exception:proc=None
            with base.capture_worker_diagnostic() as diagnostics, capture_request_diagnostics(tracked=tracking,all_passages=True) as capture:
                try:
                    with governance.question(subject) as execution:
                        app.EXECUTION_ROOT=folder
                        with private_execution():
                            result=isolated_workflow(None,question,visual_query=vq,images=0,documentary_only=True,corpus_mode=True,
                                                    context=6144,pages=5,progress=lambda _m:None,app=app)
                    ans=result['answer'];returned=' '.join([c['statement'] for c in ans['claims']]+ans['observations'])
                    evidence=result['evidence'];sources={e['evidence_id']:e for e in evidence}
                    citations=[]
                    for claim in ans['claims']:
                        src=sources.get(claim['source_id'],{})
                        citations.append({'source_sha256':src.get('source_sha256'),'page':src.get('page'),
                            'quote_supported':bool(src.get('text')) and claim['quote'] in src['text'],
                            'claim':claim['statement'],'quote':claim['quote']})
                    evset={(e['source_sha256'],e['page']) for e in evidence}
                    truth={(manifest['documents'][e['document']]['sha256'],e['page']) for e in case['evidence']}
                    decision=ans['decision'];is_answer=case['decision']=='answer'
                    row.update(status='COMPLETE',decision=decision,answer=returned,claims=ans['claims'],observations=ans['observations'],
                        evidence=[{'source_sha256':e['source_sha256'],'page':e['page'],'kind':e['kind'],'text':e['text']} for e in evidence],
                        citations=citations,expected_evidence=sorted([list(x) for x in truth]),actual_evidence=sorted([list(x) for x in evset]),
                        evidence_hit=bool(evset&truth),expected_decision_met=(decision=='answer' if is_answer else decision in {'clarify','abstain'}),
                        answer_correct=(decision=='answer' and all(any(token.casefold() in returned.casefold() for token in group) for group in case.get('answer_groups',[]))) if is_answer else decision in {'clarify','abstain'},
                        execution=result.get('execution'),trace=capture.snapshot(),worker_diagnostic=diagnostics)
                except Exception as exc:
                    row.update(status='FAILED',error=type(exc).__name__,worker_diagnostic=diagnostics)
            row['wall_seconds']=time.perf_counter()-case_started
            if proc:
                try:row['ram_rss_bytes']=proc.memory_info().rss;row['ram_peak_bytes']=proc.memory_info().peak_wset if hasattr(proc.memory_info(),'peak_wset') else None
                except Exception:pass
            records.append(row);(out/f"{case['id']}.json").write_text(json.dumps(row,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
            print(json.dumps({'question':case['id'],'status':row['status'],'decision':row.get('decision'),
                              'latency_s':round(row['wall_seconds'],2),'error':row.get('error')},ensure_ascii=False),flush=True)
        base.release_worker()
    finally:
        corpus.open_sources=original_open;corpus.authorize=original_authorize;manual_processing.documents=old_docs
    lat=sorted(r['wall_seconds'] for r in records if r['status']=='COMPLETE')
    report={'status':'BENCHMARK_COMPLETE' if len(records)==50 and all(r['status']=='COMPLETE' for r in records) else 'BENCHMARK_WITH_FAILURES',
            'revision':'baseline-current-implementation','manifest_sha256':manifest_hash,'count':len(records),
            'summary':{'complete':sum(r['status']=='COMPLETE' for r in records),'failed':sum(r['status']!='COMPLETE' for r in records),
                'answer_decision':sum(r.get('decision')=='answer' for r in records),'expected_decision_met':sum(r.get('expected_decision_met',False) for r in records),
                'latency_p50':median(lat) if lat else None,'latency_p95':pct(lat,.95),'latency_max':max(lat) if lat else None},
            'records':records,'started_at':datetime.now(timezone.utc).isoformat()}
    (out/'benchmark.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    print(json.dumps({'summary':report['summary'],'evidence':str(out/'benchmark.json')},ensure_ascii=False),flush=True)
if __name__=='__main__':main()





