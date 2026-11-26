"""S3 durable pause/recovery plus real isolated ACL revocation.

History and approval gestures are TEST_ONLY. No real ticket consent or creation.
"""
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import traceback
from uuid import uuid4

os.environ['LANGSMITH_TRACING']='false';os.environ['LANGCHAIN_TRACING_V2']='false'
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT/'scripts/phase1'));sys.path.insert(0,str(ROOT/'scripts/phase3'))
import assistant_service as app
from manual_processing import documents
from maintidoc.assistant.live_workflow import ask_workflow,load_session,edit_session,approve_session,runtime_stamp
from maintidoc.assistant.sessions import SessionStore,draft_digest
from maintidoc.assistant.orchestration import Ports,build_graph
from maintidoc.assistant.budget import Budget,scope
from maintidoc.assistant.grounding import authorize_packet,check_receipt
from maintidoc.ingestion.model import IngestionError,digest


def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def recover(args):
    # New process with model entry points deliberately forbidden.
    def forbidden(*a,**k):raise AssertionError('No model call permitted during recovery')
    app.generate=app.review_value=app.worker=forbidden
    original=app.api
    def api(base,*a,**k):
        if base==app.OLLAMA:return forbidden()
        return original(base,*a,**k)
    app.api=api
    sid,document_sha,operation=args
    manual=next(d for d in documents() if d['sha256']==document_sha)
    result=load_session(manual,sid)
    if operation=='approve':
        result=approve_session(manual,sid,result['orchestration']['draft_revision'],draft_digest(app.SUBJECT,result))
    state=result['orchestration']
    print(json.dumps(dict(status=state['status'],revision=state['draft_revision'],approval=state['approval_status'],
        budget=result['execution']['budget'],digest=draft_digest(app.SUBJECT,result),new_model_calls=0)))


def child(folder,label,sid,manual,operation):
    proc=subprocess.run([sys.executable,str(Path(__file__)), '--recover',sid,manual['sha256'],operation],
                        cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=90)
    write(folder/(label+'.json'),dict(returncode=proc.returncode,stdout=proc.stdout,stderr=proc.stderr))
    assert proc.returncode==0,proc.stderr
    return json.loads(proc.stdout)


def primary(folder,reuse=None):
    manual=next(d for d in documents() if '11065' in d['path'])
    history=lambda request:dict(equipment_id=request.equipment_id,records=['TEST_ONLY history; no industrial record.'])
    if reuse is None:
        print('REAL CUDA WORKFLOW TO DURABLE PAUSE',flush=True)
        result=ask_workflow(manual,'Quelle est la plage de tension d’alimentation du Searchline Excel ?',
            visual_query='Searchline Excel gas detector power supply',images=1,equipment_id='TEST_ONLY-Searchline-S3',
            history_provider=history,history_mode='TEST_ONLY',progress=lambda s:print(s,flush=True))
    else:
        # Recover the real pause from the failed UI harness, without rerunning
        # inference. Normal owner/ACL/runtime/checkpoint checks remain active.
        original=json.loads((reuse/'result.json').read_text(encoding='utf-8'))
        app.authorize_result(manual,original)
        result=load_session(manual,original['orchestration']['session_id'])
        assert result==original,'Only the untouched original pause can be used here'
        print('RECOVERING REAL DURABLE PAUSE; NO NEW INFERENCE',flush=True)
    assert result['answer']['decision']=='answer',result['answer']
    assert any('18' in c['statement'] and '32' in c['statement'] for c in result['answer']['claims'])
    state=result['orchestration'];sid=state['session_id'];budget=deepcopy(result['execution']['budget'])
    assert state['pending']==['interruption_approbation_humaine'] and budget['model']==5 and budget['mcp']==1
    first=child(folder,'fresh-process-load',sid,manual,'load')
    assert first['approval']=='pending' and first['budget']==budget
    print('NEW PROCESS RESTORED PAUSE; TEST_ONLY UI EDIT',flush=True)
    from streamlit.testing.v1 import AppTest
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
    at.session_state['active_manual']=manual['sha256'];at.run()
    at.selectbox(key='assistant_saved_session').set_value(sid).run()
    next(b for b in at.button if b.label=='Reprendre la session').click().run()
    assert not at.exception,list(at.exception)
    assert any('Brouillon de ticket' in m.value for m in at.markdown)
    title='TEST_ONLY — revue documentaire Searchline'
    next(x for x in at.text_input if x.label=='Titre du brouillon').set_value(title)
    # Changed content cannot be approved in the same gesture: it saves revision1.
    next(b for b in at.button if b.label=='Approuver ce contenu exact').click().run()
    assert not at.exception,list(at.exception)
    edited=at.session_state['assistant_result'];assert edited['orchestration']['draft_revision']==1
    assert edited['orchestration']['approval_status']=='pending' and edited['orchestration']['ticket_draft']['title']==title
    assert any(title in t.value for t in at.text)
    approved=child(folder,'fresh-process-approval',sid,manual,'approve')
    assert approved['approval']=='approved' and approved['revision']==1 and approved['budget']==budget
    current=load_session(manual,sid)
    final_draft=dict(current['orchestration']['ticket_draft'],description=current['orchestration']['ticket_draft']['description']+'\nRevue complémentaire TEST_ONLY.')
    revised=edit_session(manual,sid,1,final_draft)
    assert revised['orchestration']['draft_revision']==2 and revised['orchestration']['approval_status']=='pending'
    try:approve_session(manual,sid,1,approved['digest'])
    except IngestionError as error:assert error.code=='SESSION_CONFLICT'
    else:raise AssertionError('Old approved revision accepted')
    second=child(folder,'fresh-process-reapproval',sid,manual,'approve')
    assert second['approval']=='approved' and second['revision']==2 and second['budget']==budget
    fresh=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=60)
    fresh.session_state['active_manual']=manual['sha256'];fresh.run()
    fresh.selectbox(key='assistant_saved_session').set_value(sid).run()
    next(b for b in fresh.button if b.label=='Reprendre la session').click().run()
    assert not fresh.exception,list(fresh.exception)
    assert any('approuvé localement' in s.value for s in fresh.success)
    app.authorize_result(manual,load_session(manual,sid))
    return dict(status='PASS',trace=result['trace'],session_id=sid,initial_budget=budget,
        recover=first,approve=approved,reapprove=second,current_ui_render_verified=True,
        modified_content_requires_new_approval=True,new_model_calls_during_recovery=0,
        new_inference_in_this_suite=reuse is None,initial_real_inference_trace=result['trace'],
        approval_classification='TEST_ONLY programmatic gestures over displayed fictional-equipment ticket; no human consent for real ticket')


def real_acl(folder):
    from s3_runtime import ready,GROUP,SUBJECT
    from maintidoc.ingestion import Request
    print('REAL DEDICATED S3 OCR/INDEX AND ACL CHECKS',flush=True)
    index=ready()
    source_path=ROOT/'data/phase1/s4/final02/honeywell-mixed.pdf'
    provenance=json.loads((ROOT/'data/phase1/s4/final02/derived-view-provenance.json').read_text())['mixed']
    assert sha(source_path)==provenance['derived_sha256']
    request=Request('p3-s3-durable-acl-mixed','source-v1','honeywell_ffm_validation',(GROUP,),
                    'Owner-authorized S3 isolation over exact real Honeywell mixed view')
    extraction=index.ingestion.ingest(SUBJECT,request,source_path.read_bytes())
    manifest=index.build(SUBJECT,extraction['generation_id'])
    write(folder/'acl-extraction.json',extraction);write(folder/'acl-index.json',manifest)
    index_id=manifest['index_id'];generation=extraction['generation_id']
    record=next(r for r in index.read(SUBJECT,index_id,'text') if len(r.payload['text'])>=40)
    p=record.payload;text=p['text'][:1200]
    evidence=[dict(evidence_id='S1',kind='text',element_id=p['element_id'],point_id=str(record.id),vector_sha256=p['vector_sha256'],
        page=p['page'],document_id=p['document_id'],version=p['version'],text=text,text_sha256=digest(text.encode('utf-8')),
        source_sha256=manifest['source_sha256'],index_id=index_id,generation_id=generation)]
    policy=index._active(SUBJECT,index_id)[0]['policy_revision']
    def guard(result):
        check_receipt(result)
        authorize_packet(index,SUBJECT,index_id,policy,generation,manifest['source_sha256'],evidence)
    def authorized(r):
        authorize_packet(index,SUBJECT,index_id,policy,generation,manifest['source_sha256'],evidence);return True
    answer=dict(decision='answer',claims=[dict(statement=text[:120],source_id='S1',quote=text[:120])],
                observations=[],hypotheses=[],clarification='',photo_status='not_provided')
    review=dict(supported=[True],contradiction=False,observations_supported=[],hypotheses_safe=[],
                outside_documentary_role=False,photo_status='not_provided')
    store=SessionStore(folder/'acl-sessions');stamp=runtime_stamp(app)
    with store.start(SUBJECT,manifest['source_sha256'],stamp) as handle:
        budget=Budget(on_charge=handle.charge)
        def generate(*args):budget.charge('model','TEST_ONLY_GENERATE');return deepcopy(answer)
        def critique(*args):budget.charge('model','TEST_ONLY_REVIEW');return deepcopy(review)
        graph=build_graph(Ports(authorized,lambda r:'ready',lambda r:evidence,
            lambda r:dict(equipment_id=r.equipment_id,records=[]),generate,critique),budget=budget,checkpointer=handle.checkpointer)
        with scope(budget):
            final=graph.invoke(dict(request=dict(user_id=SUBJECT,groups=[GROUP],query='TEST_ONLY source excerpt',equipment_id='TEST_ONLY-Honeywell')),
                               handle.config,durability='sync')
        assert final['status']=='awaiting_approval'
        result=dict(question='TEST_ONLY source excerpt',source_sha256=manifest['source_sha256'],photo_sha256=None,
            index_id=index_id,policy_revision=policy,evidence=evidence,answer=answer,
            execution=dict(budget=dict(model=budget.model,mcp=budget.mcp,events=budget.events)),
            orchestration=dict(status=final['status'],ticket_draft=final['ticket_draft'],pending=['interruption_approbation_humaine']))
        handle.finish(result);sid=handle.id
    store.load(SUBJECT,sid,guard,stamp)
    index.change_access(SUBJECT,request.document_id,[])
    denials=[]
    try:
        for action in ['load','approve','edit']:
            try:
                if action=='load':store.load(SUBJECT,sid,guard,stamp)
                elif action=='approve':store.change(SUBJECT,sid,0,guard,stamp,approve_digest=draft_digest(SUBJECT,result))
                else:store.change(SUBJECT,sid,0,guard,stamp,draft=dict(result['orchestration']['ticket_draft'],title='TEST_ONLY changed'))
            except IngestionError as error:assert error.code=='ACCESS_DENIED';denials.append(action)
            else:raise AssertionError('Revoked session operation accepted')
    finally:index.change_access(SUBJECT,request.document_id,[GROUP])
    try:store.load(SUBJECT,sid,guard,stamp)
    except IngestionError as error:assert error.code=='ACCESS_DENIED'
    else:raise AssertionError('Reinstated groups resurrected old policy revision')
    assert index.ingestion.source(SUBJECT,generation)==source_path.read_bytes()
    return dict(status='PASS',index_id=index_id,generation_id=generation,source_provenance=provenance,
                real_revoked_operations=denials,old_policy_after_restoration_refused=True,source_unchanged=True,
                classification='Real dedicated OCR/index/ACL/storage; generation/review ports TEST_ONLY, no new VLM claim')


def main(reuse=None):
    folder=ROOT/'data/phase3/s3'/('real-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]);folder.mkdir(parents=True)
    files=list((ROOT/'src/maintidoc/assistant').glob('*.py'))+list((ROOT/'prompts').glob('*.yaml'))+[
        ROOT/'scripts/phase1/assistant_service.py',ROOT/'scripts/phase1/assistant_ui.py',Path(__file__),ROOT/'scripts/phase3/s3_runtime.py',ROOT/'pyproject.toml']
    hashes={str(p.relative_to(ROOT)):sha(p) for p in files}
    report=dict(status='RUNNING',files_sha256=hashes,real_mcp=False,real_ticket_created=False,
                scope='REAL_DURABLE_WORKFLOW_AND_ISOLATED_ACL_TEST_ONLY_HISTORY_APPROVAL_GESTURES')
    write(folder/'summary.json',report)
    try:
        app.ensure_ollama();report['model_catalogue_before']=app.api(app.OLLAMA,'/api/tags')
        report['workflow']=primary(folder,reuse);write(folder/'summary.json',report)
        report['acl']=real_acl(folder);write(folder/'summary.json',report)
        report['model_catalogue_after']=app.api(app.OLLAMA,'/api/tags')
        assert report['model_catalogue_before']==report['model_catalogue_after']
        assert hashes=={str(p.relative_to(ROOT)):sha(p) for p in files}
        report.update(status='PASS',code_unchanged=True,model_catalogue_unchanged=True)
    except Exception:
        report.update(status='FAILED',diagnostic=traceback.format_exc());raise
    finally:
        app.release_worker();report['finished_at']=datetime.now(timezone.utc).isoformat();write(folder/'summary.json',report)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--recover':recover(sys.argv[2:])
    elif len(sys.argv)>1 and sys.argv[1]=='--resume-trace':main(Path(sys.argv[2]))
    else:main()
