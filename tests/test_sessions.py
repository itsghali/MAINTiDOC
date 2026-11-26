"""Real SQLite/checkpoints and subprocess recovery; fictional service boundaries."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from test_live_workflow import runtime,history
import assistant_service as app
from maintidoc.assistant.live_workflow import ask_workflow,load_session,edit_session,approve_session,runtime_stamp,session_store
from maintidoc.assistant.sessions import SessionStore,draft_digest
from maintidoc.assistant.budget import Budget
from maintidoc.ingestion.model import IngestionError


@pytest.fixture
def durable(runtime,monkeypatch):
    index=app.ready_service(runtime)
    monkeypatch.setattr(app,'service',lambda d:index)
    policy={'revision':1,'groups':{'test'}}
    def active(*args):
        from types import SimpleNamespace
        return dict(policy_revision=policy['revision']),SimpleNamespace(groups=policy['groups'])
    index._active=active
    def authorize(document,result,index=None):
        if result['policy_revision']!=policy['revision']:raise IngestionError('ACCESS_DENIED')
        if 'answer' in result:app.check_receipt(result)
        return b'original'
    monkeypatch.setattr(app,'authorize_result',authorize)
    result=ask_workflow(runtime,'Quelle tension ?',equipment_id='TEST-E1',history_provider=history,history_mode='TEST_ONLY')
    return runtime,result,policy


def test_pause_survives_new_store_and_approval_resumes_without_models(durable,monkeypatch):
    document,result,_=durable;state=result['orchestration'];sid=state['session_id']
    monkeypatch.setattr(app,'generate',lambda *a,**k:pytest.fail('no inference on resume'))
    loaded=load_session(document,sid)
    assert loaded==result and loaded['execution']['budget']['model']==5
    approved=approve_session(document,sid,0,draft_digest(app.SUBJECT,loaded))
    assert approved['orchestration']['status']=='approved_pending_mcp'
    assert approved['orchestration']['approved_user_id']==app.SUBJECT
    assert approved['orchestration']['pending']==[]
    assert approved['execution']['budget']==loaded['execution']['budget']
    assert load_session(document,sid)==approved
    assert approve_session(document,sid,0,draft_digest(app.SUBJECT,approved))==approved


def test_edit_after_approval_requires_fresh_revision_and_explicit_reapproval(durable):
    document,result,_=durable;sid=result['orchestration']['session_id']
    old_digest=draft_digest(app.SUBJECT,result)
    approved=approve_session(document,sid,0,old_digest)
    draft=dict(approved['orchestration']['ticket_draft'],description='Contenu modifié par utilisateur TEST_ONLY.')
    edited=edit_session(document,sid,0,draft)
    state=edited['orchestration']
    assert state['draft_revision']==1 and state['approval_status']=='pending'
    assert state['approved_user_id']=='' and state['approved_draft_sha256']==''
    assert state['pending']==['interruption_approbation_humaine']
    with pytest.raises(IngestionError,match='SESSION_CONFLICT'):
        approve_session(document,sid,0,old_digest)
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        approve_session(document,sid,1,old_digest)
    final=approve_session(document,sid,1,draft_digest(app.SUBJECT,edited))
    assert final['orchestration']['approval_status']=='approved'
    assert final['orchestration']['ticket_draft']==draft


@pytest.mark.parametrize('action',['load','approve','edit'])
def test_revoke_and_restore_does_not_reauthorize_old_policy_revision(durable,action):
    document,result,policy=durable;sid=result['orchestration']['session_id']
    policy['revision']=2
    def attempt():
        if action=='load':return load_session(document,sid)
        if action=='approve':return approve_session(document,sid,0,draft_digest(app.SUBJECT,result))
        return edit_session(document,sid,0,dict(result['orchestration']['ticket_draft'],title='Changed'))
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):attempt()
    policy['revision']=3 # restored same groups, different policy epoch
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):attempt()


def test_group_membership_change_requires_regeneration(durable):
    document,result,policy=durable;policy['groups']={'other'}
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        load_session(document,result['orchestration']['session_id'])


def test_foreign_owner_cannot_read_or_approve_and_is_checked_before_payload(durable):
    _,result,_=durable;sid=result['orchestration']['session_id'];store=session_store(app)
    assert store.list('OTHER',result['source_sha256'])==[]
    with store.transaction() as conn:conn.execute('UPDATE sessions SET payload=? WHERE id=?',('broken json',sid))
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        store.load('OTHER',sid,lambda r:pytest.fail('must not expose payload'),runtime_stamp(app))
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        store.change('OTHER',sid,0,lambda r:pytest.fail('must not expose payload'),runtime_stamp(app),approve_digest='x')


@pytest.mark.parametrize('session_id',['../outside','A'*32,'a'*31,'a'*33,'a'*32+'.sqlite',None])
def test_session_id_cannot_choose_files(durable,session_id):
    document,_,_=durable
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):load_session(document,session_id)


def test_prompt_change_blocks_persisted_session(durable):
    document,result,_=durable
    path=app.ROOT/'prompts/ticket_draft_v1.yaml';path.write_bytes(path.read_bytes()+b'\n# changed\n')
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):
        load_session(document,result['orchestration']['session_id'])


def test_wrong_equipment_edit_is_not_approved_against_old_history(durable):
    document,result,_=durable
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        edit_session(document,result['orchestration']['session_id'],0,
                     dict(result['orchestration']['ticket_draft'],equipment_id='OTHER'))


def test_stale_second_editor_cannot_overwrite_first_revision(durable):
    document,result,_=durable;sid=result['orchestration']['session_id']
    edit_session(document,sid,0,dict(result['orchestration']['ticket_draft'],title='First editor'))
    with pytest.raises(IngestionError,match='SESSION_CONFLICT'):
        edit_session(document,sid,0,dict(result['orchestration']['ticket_draft'],title='Stale editor'))
    assert load_session(document,sid)['orchestration']['ticket_draft']['title']=='First editor'


def test_payload_tampering_is_rejected(durable):
    document,result,_=durable;store=session_store(app);sid=result['orchestration']['session_id']
    changed=deepcopy(result);changed['orchestration']['ticket_draft']['title']='tampered'
    with store.transaction() as conn:conn.execute('UPDATE sessions SET payload=? WHERE id=?',(json.dumps(changed),sid))
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):load_session(document,sid)


def test_budget_reservation_survives_process_exit_and_incomplete_session_cannot_resume(tmp_path):
    code='''
import os,sys
from maintidoc.assistant.sessions import SessionStore
from maintidoc.assistant.budget import Budget
with SessionStore(sys.argv[1]).start('TEST_USER','a'*64,'stamp') as h:
    b=Budget(on_charge=h.charge);b.charge('model','attempt',2)
    print(h.id,flush=True)
    os._exit(0)
'''
    process=subprocess.run([sys.executable,'-c',code,str(tmp_path)],capture_output=True,text=True,timeout=20)
    assert process.returncode==0,process.stderr
    sid=process.stdout.strip();store=SessionStore(tmp_path)
    with store.transaction() as conn:
        row=conn.execute('SELECT * FROM sessions WHERE id=?',(sid,)).fetchone()
        assert row['model_calls']==2 and row['status']=='RUNNING'
    with pytest.raises(IngestionError,match='SESSION_INCOMPLETE'):
        store.load('TEST_USER',sid,lambda r:None,'stamp')


def test_new_process_restores_checkpoint_and_approves_without_service_ports(durable):
    _,result,_=durable;sid=result['orchestration']['session_id']
    code='''
import json,sys
from maintidoc.assistant.sessions import SessionStore,draft_digest
from maintidoc.assistant.grounding import check_receipt
s=SessionStore(sys.argv[1]);r=s.load(sys.argv[2],sys.argv[3],check_receipt,sys.argv[4])
r=s.change(sys.argv[2],sys.argv[3],0,check_receipt,sys.argv[4],approve_digest=draft_digest(sys.argv[2],r))
print(json.dumps(dict(status=r['orchestration']['status'],model=r['execution']['budget']['model'])))
'''
    proc=subprocess.run([sys.executable,'-c',code,str(session_store(app).root),app.SUBJECT,sid,runtime_stamp(app)],
                        capture_output=True,text=True,timeout=20)
    assert proc.returncode==0,proc.stderr
    assert json.loads(proc.stdout)==dict(status='approved_pending_mcp',model=5)


def test_cross_process_session_lock_prevents_competing_operation(durable):
    _,result,_=durable;sid=result['orchestration']['session_id'];store=session_store(app)
    code='''
import sys
from maintidoc.assistant.sessions import SessionStore
from maintidoc.ingestion.model import IngestionError
try:
    SessionStore(sys.argv[1]).load(sys.argv[2],sys.argv[3],lambda r:None,sys.argv[4])
except IngestionError as e:print(e.code)
'''
    with store.lock(sid):
        proc=subprocess.run([sys.executable,'-c',code,str(store.root),app.SUBJECT,sid,runtime_stamp(app)],capture_output=True,text=True,timeout=20)
    assert proc.returncode==0 and proc.stdout.strip()=='RESOURCE_LIMIT',proc.stderr


@pytest.mark.parametrize('fault',['empty','unknown_field','wrong_type'])
def test_invalid_edit_is_sanitized_and_does_not_change_revision(durable,fault):
    document,result,_=durable;sid=result['orchestration']['session_id'];draft=deepcopy(result['orchestration']['ticket_draft'])
    if fault=='empty':draft['title']=''
    elif fault=='unknown_field':draft['approval_token']='forged'
    else:draft['description']=12
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):edit_session(document,sid,0,draft)
    assert load_session(document,sid)['orchestration']['draft_revision']==0


def test_approval_commit_failure_does_not_allow_replayed_approval(durable,monkeypatch):
    document,result,_=durable;sid=result['orchestration']['session_id'];original=SessionStore.event
    def fail_commit(conn,session_id,name,revision,value):
        if name=='draft_approved':raise sqlite3.OperationalError('TEST_ONLY disk error before commit')
        return original(conn,session_id,name,revision,value)
    monkeypatch.setattr(SessionStore,'event',staticmethod(fail_commit))
    with pytest.raises(IngestionError,match='STORAGE_UNAVAILABLE'):
        approve_session(document,sid,0,draft_digest(app.SUBJECT,result))
    with session_store(app).transaction() as conn:
        row=conn.execute('SELECT status FROM sessions WHERE id=?',(sid,)).fetchone();assert row['status']=='PAUSED'
    # Checkpoint/control commit disagreement fails closed, never silently resumes.
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):load_session(document,sid)


def test_budget_storage_failure_prevents_transport(monkeypatch):
    from maintidoc.assistant.budget import scope
    def failure(*a):raise IngestionError('STORAGE_UNAVAILABLE')
    budget=Budget(on_charge=failure)
    monkeypatch.setattr(app.urllib.request,'urlopen',lambda *a,**k:pytest.fail('no transport before durable reservation'))
    with scope(budget),pytest.raises(IngestionError,match='STORAGE_UNAVAILABLE'):
        app.api(app.OLLAMA,'/api/chat',dict(messages=[]))
    assert budget.model==0


def test_corrupt_database_is_not_silently_replaced(tmp_path):
    path=tmp_path/'sessions.sqlite';path.write_bytes(b'TEST_ONLY invalid sqlite fixture')
    original=path.read_bytes()
    with pytest.raises(IngestionError,match='STORAGE_UNAVAILABLE'):SessionStore(tmp_path)
    assert path.read_bytes()==original


def test_ui_changed_content_requires_second_explicit_approval_and_survives_reload(durable,monkeypatch):
    import assistant_ui
    from streamlit.testing.v1 import AppTest
    from PIL import Image
    document,result,_=durable;sid=result['orchestration']['session_id']
    monkeypatch.setattr(assistant_ui,'authorize_result',lambda d,r:app.check_receipt(r) or b'original')
    monkeypatch.setattr(assistant_ui,'registered_images',lambda:[])
    monkeypatch.setattr(assistant_ui,'render_page',lambda *a:Image.new('RGB',(2,2)))
    import maintidoc.assistant.live_workflow as live
    monkeypatch.setattr(live,'saved_sessions',lambda d,corpus_mode=False:session_store(app).list(app.SUBJECT,d['sha256']))
    code="from assistant_ui import panel\npanel({'sha256':'"+document['sha256']+"'})"
    at=AppTest.from_string(code,default_timeout=30).run()
    at.selectbox(key='assistant_saved_session').set_value(sid).run()
    next(b for b in at.button if b.label=='Reprendre la session').click().run()
    assert not at.exception
    next(i for i in at.text_input if i.label=='Titre du brouillon').set_value('Titre édité dans UI TEST_ONLY')
    next(b for b in at.button if b.label=='Approuver ce contenu exact').click().run()
    assert not at.exception
    state=at.session_state['assistant_result']['orchestration']
    assert state['approval_status']=='pending' and state['draft_revision']==1
    next(b for b in at.button if b.label=='Approuver ce contenu exact').click().run()
    assert not at.exception and at.session_state['assistant_result']['orchestration']['approval_status']=='approved'
    fresh=AppTest.from_string(code,default_timeout=30).run()
    fresh.selectbox(key='assistant_saved_session').set_value(sid).run()
    next(b for b in fresh.button if b.label=='Reprendre la session').click().run()
    assert not fresh.exception
    assert fresh.session_state['assistant_result']['orchestration']['approval_status']=='approved'


@pytest.mark.parametrize('change',['owner','prompt','revision'])
def test_cached_ui_session_rechecks_owner_versions_and_latest_revision(durable,monkeypatch,change):
    import assistant_ui
    from streamlit.testing.v1 import AppTest
    from PIL import Image
    document,result,_=durable;sid=result['orchestration']['session_id']
    monkeypatch.setattr(assistant_ui,'authorize_result',lambda d,r:app.check_receipt(r) or b'original')
    monkeypatch.setattr(assistant_ui,'registered_images',lambda:[])
    monkeypatch.setattr(assistant_ui,'render_page',lambda *a:Image.new('RGB',(2,2)))
    import maintidoc.assistant.live_workflow as live
    monkeypatch.setattr(live,'saved_sessions',lambda d,corpus_mode=False:session_store(app).list(app.SUBJECT,d['sha256']))
    code="from assistant_ui import panel\npanel({'sha256':'"+document['sha256']+"'})"
    at=AppTest.from_string(code,default_timeout=30)
    at.session_state['assistant_result']=deepcopy(result);at.run();assert not at.exception
    if change=='owner':monkeypatch.setattr(app,'SUBJECT','OTHER')
    elif change=='prompt':
        p=app.ROOT/'prompts/ticket_draft_v1.yaml';p.write_bytes(p.read_bytes()+b'\n# new version\n')
    else:
        edit_session(document,sid,0,dict(result['orchestration']['ticket_draft'],title='Newer committed revision'))
    at.run();assert not at.exception
    if change=='revision':
        assert at.session_state['assistant_result']['orchestration']['draft_revision']==1
        assert any('Newer committed revision' in t.value for t in at.text)
    else:
        assert not any('Réponse documentaire' in m.value for m in at.markdown)
        assert at.error
