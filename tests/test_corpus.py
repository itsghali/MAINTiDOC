"""Multi-source authorization, common ranking, namespaces and durable workflow."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import contextlib
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
import manual_processing
from maintidoc.assistant import corpus
from maintidoc.ingestion.model import IngestionError,digest
from maintidoc.assistant.budget import Budget,scope,charge

@pytest.fixture
def world(tmp_path,monkeypatch):
    docs=[];states={};indexes={};controls={};events=[]
    for n,text in enumerate(['Instructions de nettoyage du respirateur.','RTC Fault : régler la date et vérifier son maintien.']):
        raw=('original'+str(n)).encode();sha=digest(raw);iid='i'+str(n);gen='g'+str(n)
        d=dict(sha256=sha,path='manual'+str(n)+'.pdf',pages=1);docs.append(d)
        state=dict(status='INDEXED',index_id=iid,generation_id=gen);states[sha]=state
        control=dict(denied=False,revision=1);controls[sha]=control
        payload=dict(element_id='p1-paragraph-1',page=1,document_id='doc'+str(n),version='v1',generation_id=gen,
                     index_id=iid,source_sha256=sha,element_type='paragraph',text=text,bbox=[0,0,100,10],vector_sha256='a'*64)
        rec=SimpleNamespace(id='point'+str(n),payload=payload)
        row=dict(policy_revision=1,manifest=dict(models=dict(models={})))
        principal=SimpleNamespace(groups={'owner'})
        def active(subject,index_id,c=control,r=row):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            r['policy_revision']=c['revision'];return r,principal
        def read(subject,index_id,kind,ids,r=rec,c=control):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            return [r] if kind=='text' and r.payload['element_id'] in ids else []
        def source(subject,generation,r=raw,c=control):
            if c['denied']:raise IngestionError('ACCESS_DENIED')
            return r
        index=SimpleNamespace(_active=active,read=read,config=SimpleNamespace(manifest=lambda:dict(models={}),runtime_versions=()),
            ingestion=SimpleNamespace(report=lambda *a,e=payload:dict(elements=[deepcopy(e)]),source=source),record=rec)
        indexes[sha]=index
    monkeypatch.setattr(manual_processing,'documents',lambda:docs)
    monkeypatch.setattr(app,'current_document',lambda d:d)
    monkeypatch.setattr(app,'state',lambda d:states[d['sha256']])
    monkeypatch.setattr(app,'ready_service',lambda d:indexes[d['sha256']])
    monkeypatch.setattr(app,'service',lambda d:indexes[d['sha256']])
    monkeypatch.setattr(app,'ROOT',tmp_path)
    monkeypatch.setattr(app,'gpu_session',lambda *a:contextlib.nullcontext())
    monkeypatch.setattr(app,'ensure_ollama',lambda:{})
    monkeypatch.setattr(app,'api',lambda *a,**k:{})
    monkeypatch.setattr(app,'release_worker',lambda:events.append('release'))
    def search(index,subject,iid,q,encoded,transport):
        events.append('search:'+iid)
        return dict(candidates=[index.record],policy_revision=index._active(subject,iid)[0]['policy_revision'],trace={})
    monkeypatch.setattr(corpus,'search',search)
    def worker(index,folder,phase,**kw):
        events.append(phase);charge('model',phase)
        if phase=='query':return dict(execution={})
        return dict(scores=[.9 if 'RTC Fault' in t else .1 for t in kw['texts']],execution={})
    monkeypatch.setattr(app,'worker',worker)
    (tmp_path/'prompts').mkdir()
    root=Path(__file__).resolve().parents[1]
    (tmp_path/'prompts/ticket_draft_v1.yaml').write_bytes((root/'prompts/ticket_draft_v1.yaml').read_bytes())
    return SimpleNamespace(docs=docs,states=states,indexes=indexes,controls=controls,events=events,root=tmp_path)


def initial(world):
    sources,status=corpus.open_sources(app)
    return sources,dict(source_sha256=corpus.CORPUS_SHA,corpus_sources=corpus.manifest(sources),
                        corpus_status=status,evidence=[],photo_sha256=None,index_id=sources[0]['job']['index_id'],policy_revision=1)


def test_searches_all_then_common_rerank_with_distinct_duplicate_element_ids(world):
    sources,result=initial(world);budget=Budget()
    with scope(budget):prepared,images=corpus.prepare(app,sources,result,'RTC Fault','',None,3,0,4096,world.root,lambda _:None)
    assert world.events==['query','search:i0','search:i1','rerank','release']
    assert prepared['evidence'][0]['source_sha256']==world.docs[1]['sha256']
    assert len({e['source_sha256'] for e in prepared['evidence']})==2
    assert len(corpus.authorize(app,result))==2
    assert budget.model==2 and images==[]
    assert all(e['text'] in world.indexes[e['source_sha256']].record.payload['text'] for e in prepared['evidence'])


def test_denied_document_excluded_before_retrieval_or_profile(world):
    world.controls[world.docs[0]['sha256']]['denied']=True
    sources,result=initial(world)
    assert len(sources)==1 and result['corpus_status']['excluded']==1
    assert result['corpus_sources'][0]['source_sha256']==world.docs[1]['sha256']

@pytest.mark.parametrize('change',['revoked','restored_policy','index','generation','description','short_description','foreign_evidence'])
def test_all_searched_sources_rechecked_even_if_only_other_doc_cited(world,change):
    sources,result=initial(world)
    corpus.prepare(app,sources,result,'RTC Fault','',None,1,0,4096,world.root,lambda _:None)
    sha=world.docs[0]['sha256']
    if change=='revoked':world.controls[sha]['denied']=True
    elif change=='restored_policy':world.controls[sha]['revision']=3
    elif change=='index':world.states[sha]['index_id']='new-index'
    elif change=='generation':world.states[sha]['generation_id']='new-gen'
    elif change=='description':result['corpus_sources'][0]['profile']['excerpts'][0]['text']='invented'
    elif change=='short_description':result['corpus_sources'][0]['profile']['description']='invented product'
    else:result['evidence'][0]['source_sha256']='b'*64
    with pytest.raises(IngestionError):corpus.authorize(app,result)


def test_pdf_description_is_bounded_extract_and_unauthorized_source_is_absent(world):
    sources,result=initial(world)
    for source in sources:
        p=source['profile']
        assert len(p['description'])<=360 and p['description_pages']==[1]
        assert p['description']==' '.join(' '.join(e['text'].split()) for e in p['excerpts'])[:360]
    world.controls[world.docs[0]['sha256']]['denied']=True
    authorized,_=corpus.open_sources(app)
    assert [s['document']['sha256'] for s in authorized]==[world.docs[1]['sha256']]


def test_pending_documents_not_presented_as_searched(world):
    world.states[world.docs[0]['sha256']]['status']='FAILED'
    sources,status=corpus.open_sources(app)
    assert len(sources)==1 and status==dict(indexed=1,pending=1,excluded=0)
    world.states[world.docs[1]['sha256']]['status']='FAILED'
    with pytest.raises(IngestionError,match='DOCUMENT_NOT_INDEXED'):corpus.open_sources(app)


def test_model_mismatch_fails_before_encoding(world):
    sources,result=initial(world)
    sources[1]['index'].config.manifest=lambda:dict(models={'other':'weights'})
    with pytest.raises(IngestionError,match='MODEL_UNAVAILABLE'):
        corpus.prepare(app,sources,result,'Q','',None,1,0,4096,world.root,lambda _:None)
    assert world.events==['release']


def test_global_graph_and_session_recovery_ignore_explorer_selection(world,monkeypatch):
    from maintidoc.assistant.live_workflow import ask_workflow,load_session,saved_sessions
    def generate(question,evidence,*a,**k):
        charge('model','generate');e=next(e for e in evidence if 'RTC Fault' in e['text'])
        value=dict(decision='answer',claims=[dict(statement='La notice documente le défaut RTC.',source_id=e['evidence_id'],quote=e['text'])],
                   observations=[],hypotheses=[],clarification='',photo_status='not_provided')
        return value,dict(prompt_sha256={'a':'1'})
    def review(*a,**k):
        charge('model','review')
        return {},dict(prompt_sha256={'a':'1'},critique=dict(supported=[True],contradiction=False,observations_supported=[],hypotheses_safe=[],outside_documentary_role=False,photo_status='not_provided'))
    monkeypatch.setattr(app,'generate',generate);monkeypatch.setattr(app,'review_value',review)
    import filelock
    original=filelock.FileLock
    monkeypatch.setattr(filelock,'FileLock',lambda *a,**k:original(world.root/'gpu.lock',thread_local=k.get('thread_local',True)))
    result=ask_workflow(world.docs[0],'RTC Fault',images=0,documentary_only=True,corpus_mode=True)
    assert result['answer']['decision']=='answer'
    assert result['execution']['budget']['model']==4 and result['execution']['budget']['mcp']==0
    assert result['source_sha256']==corpus.CORPUS_SHA and not result['orchestration']['ticket_draft']
    sid=result['orchestration']['session_id'];events=list(world.events)
    assert any(s['id']==sid for s in saved_sessions(world.docs[1],corpus_mode=True))
    assert load_session(world.docs[1],sid)['answer']==result['answer']
    assert world.events==events
    world.controls[world.docs[0]['sha256']]['revision']=2
    with pytest.raises(IngestionError):load_session(world.docs[1],sid)


def test_physical_control_never_encodes(world):
    from maintidoc.assistant.live_workflow import ask_workflow
    result=ask_workflow(world.docs[0],'Démarre la machine maintenant',images=0,documentary_only=True,corpus_mode=True)
    assert not result['answer']['claims'] and world.events==[]
    assert result['execution']['budget']['model']==0


def test_revocation_after_one_index_search_blocks_common_reranker(world,monkeypatch):
    sources,result=initial(world);original=corpus.search
    def search_then_revoke(index,subject,iid,*args):
        value=original(index,subject,iid,*args)
        if iid=='i1':world.controls[world.docs[0]['sha256']]['denied']=True
        return value
    monkeypatch.setattr(corpus,'search',search_then_revoke)
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        corpus.prepare(app,sources,result,'RTC Fault','',None,3,0,4096,world.root,lambda _:None)
    assert 'rerank' not in world.events
