"""S3 real stdio MCP and UI, TEST_ONLY source/model boundaries declared."""
from contextlib import closing
from copy import deepcopy
import json
import sqlite3
from uuid import uuid4

import pytest
from streamlit.testing.v1 import AppTest
from test_corpus import world
import assistant_service as app
from maintidoc.assistant.budget import charge
from maintidoc.assistant.live_workflow import ask_workflow,load_session,runtime_stamp
from maintidoc.ingestion.model import IngestionError
from maintidoc.maintenance.workflow import Bridge,WorkflowService,initialize_workflow_demo


@pytest.fixture
def maintenance(world,monkeypatch):
    path=world.root/'maintenance.sqlite3';initialize_workflow_demo(path)
    monkeypatch.setenv('MAINTIDOC_MCP_DATABASE',str(path))
    def generate(question,evidence,*a,**k):
        charge('model','generate');e=next(e for e in evidence if 'RTC Fault' in e['text'])
        return dict(decision='answer',claims=[dict(statement='La notice documente le défaut RTC.',source_id=e['evidence_id'],quote=e['text'])],
                    observations=[],hypotheses=[],clarification='',photo_status='not_provided'),dict(prompt_sha256={'a':'1'})
    def review(*a,**k):
        charge('model','review')
        return {},dict(prompt_sha256={'a':'1'},critique=dict(supported=[True],contradiction=False,observations_supported=[],
            hypotheses_safe=[],outside_documentary_role=False,photo_status='not_provided'))
    monkeypatch.setattr(app,'generate',generate);monkeypatch.setattr(app,'review_value',review)
    import filelock
    original=filelock.FileLock
    monkeypatch.setattr(filelock,'FileLock',lambda *a,**k:original(world.root/'gpu.lock',thread_local=k.get('thread_local',True)))
    return dict(path=path,world=world,bridge=lambda:Bridge(path,app.SUBJECT))


def query(m,*,ticket=True,equipment='DEMO-E1',question='RTC Fault'):
    return ask_workflow(None,question,images=0,equipment_id=equipment,maintenance_bridge=m['bridge'](),
                        documentary_only=False,corpus_mode=True,ticket_requested=ticket)


def coordinator(m,loader=None):
    return WorkflowService(m['bridge'](),loader or (lambda sid:load_session(None,sid)),runtime_stamp(app))


def sql(m,statement,args=()):
    with closing(sqlite3.connect(m['path'])) as db:db.execute(statement,args);db.commit()


def new_ticket_count(m):
    with closing(sqlite3.connect(m['path'])) as db:
        return db.execute("SELECT COUNT(*) FROM tickets WHERE ticket_id LIKE 'DEMO-C-%'").fetchone()[0]


def test_global_graph_reads_real_mcp_then_waits_without_creating(maintenance):
    m=maintenance;result=query(m);state=result['orchestration']
    assert state['status']=='awaiting_approval' and state['history_mode']=='REAL_MCP_DEMO'
    assert state['history']['records'] and len(state['open_tickets'])==1
    assert result['execution']['budget']['mcp']==2 and result['execution']['budget']['model']==4
    assert state['events'].index('appel_mcp_historique')<state['events'].index('synthese_reponse')
    assert len([e for e in m['world'].events if e.startswith('search:')])==2
    assert not any('FICTIF' in c['statement'] for c in result['answer']['claims'])
    assert new_ticket_count(m)==0


def test_no_ticket_requested_has_no_draft_or_approval_pause(maintenance):
    result=query(maintenance,ticket=False)
    assert not result['orchestration']['ticket_draft'] and not result['orchestration']['pending']
    assert result['execution']['budget']['mcp']==2


def test_documentary_mode_never_contacts_missing_mcp(maintenance,monkeypatch):
    monkeypatch.setenv('MAINTIDOC_MCP_DATABASE',str(maintenance['path'].with_name('absent.sqlite')))
    result=ask_workflow(None,'RTC Fault',images=0,documentary_only=True,corpus_mode=True)
    assert result['execution']['budget']['mcp']==0 and result['answer']['claims']


def test_approval_creates_once_and_recovery_rechecks_sources(maintenance):
    m=maintenance;result=query(m);sid=result['orchestration']['session_id'];service=coordinator(m)
    before=deepcopy(result);displayed=service.view(sid)['preview']
    created=service.approve_and_create(sid,displayed,confirmed=True)
    assert not created['replayed'] and new_ticket_count(m)==1
    recovered=coordinator(m).view(sid)
    assert recovered['receipt']['ticket']==created['ticket'] and recovered['mcp_calls']==3
    assert load_session(None,sid)==before  # Documentary source record stays immutable.
    assert coordinator(m).approve_and_create(sid,displayed,confirmed=True)['replayed']
    assert new_ticket_count(m)==1
    m['world'].controls[m['world'].docs[0]['sha256']]['revision']=2
    with pytest.raises(IngestionError):coordinator(m).view(sid)


def test_no_human_gesture_has_no_effect(maintenance):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    with pytest.raises(IngestionError,match='APPROVAL_REQUIRED'):s.approve_and_create(sid,p,confirmed=False)
    assert new_ticket_count(m)==0 and s.view(sid)['mcp_calls']==2


def test_edited_ticket_needs_new_preview_and_user_cannot_change_equipment(maintenance):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    with pytest.raises(IngestionError,match='INVALID_ARGUMENTS'):s.edit(sid,p,p['ticket']|{'equipment_id':'DEMO-EMPTY'})
    edited=s.edit(sid,p,p['ticket']|{'title':'Titre modifié humain TEST_ONLY'})
    with pytest.raises(IngestionError,match='DRAFT_CONFLICT'):s.approve_and_create(sid,p,confirmed=True)
    assert new_ticket_count(m)==0
    value=s.approve_and_create(sid,edited['preview'],confirmed=True)
    assert value['ticket']['title']=='Titre modifié humain TEST_ONLY'


def test_revoked_document_or_maintenance_rights_block_creation(maintenance):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    sql(m,"DELETE FROM permissions WHERE user_id='local_owner' AND tool='create_ticket'")
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):s.approve_and_create(sid,p,confirmed=True)
    assert new_ticket_count(m)==0


def test_another_session_or_owner_cannot_use_displayed_preview(maintenance):
    m=maintenance;s=coordinator(m);one=query(m)['orchestration']['session_id'];p=s.view(one)['preview']
    two=query(m)['orchestration']['session_id']
    with pytest.raises(IngestionError,match='DRAFT_CONFLICT'):s.approve_and_create(two,p,confirmed=True)
    wrong=WorkflowService(Bridge(m['path'],'demo-tech'),lambda sid:load_session(None,sid),runtime_stamp(app))
    # Production loader is bound to the same trusted identity. A mismatched bridge
    # must never be constructed by that adapter; foreign previews still fail.
    with pytest.raises(IngestionError):wrong.approve_and_create(one,p,confirmed=True)
    assert new_ticket_count(m)==0


def test_source_receipt_or_runtime_divergence_blocks(maintenance):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);s.view(sid)
    bad=WorkflowService(m['bridge'](),lambda sid:load_session(None,sid),'different-runtime')
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):bad.view(sid)
    sql(m,'UPDATE workflow_bindings SET source_receipt=? WHERE session_id=?',('forged',sid))
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):s.view(sid)


def test_failed_transport_attempt_stays_paid_no_automatic_retry(maintenance,monkeypatch):
    import maintidoc.maintenance.workflow as module
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    def fail(*a,**k):raise RuntimeError('TEST_ONLY transport outage')
    monkeypatch.setattr(module,'connect',fail)
    with pytest.raises(IngestionError,match='MAINTENANCE_UNAVAILABLE'):s.approve_and_create(sid,p,confirmed=True)
    view=s.view(sid);assert view['uncertain'] and view['mcp_calls']==3
    with pytest.raises(IngestionError,match='RESOURCE_LIMIT'):s.approve_and_create(sid,p,confirmed=True)
    assert new_ticket_count(m)==0


def test_history_failure_or_physical_control_never_produces_draft(maintenance):
    m=maintenance
    result=query(m,question='Démarre la machine maintenant')
    assert not result['answer']['claims'] and not result['orchestration']['ticket_draft']
    assert result['execution']['budget']['mcp']==0
    sql(m,"DELETE FROM permissions WHERE user_id='local_owner' AND tool='get_open_tickets'")
    with pytest.raises(IngestionError):query(m)
    assert new_ticket_count(m)==0


def test_ui_exact_preview_edit_then_separate_click_creates(maintenance,monkeypatch):
    import maintidoc.maintenance.workflow as module
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m)
    monkeypatch.setattr(module,'application',lambda:s)
    code='from maintenance_ui import ticket_panel\nticket_panel('+repr(sid)+')'
    at=AppTest.from_string(code,default_timeout=30).run()
    assert not at.exception
    assert any('Demande de revue' in x.value for x in at.text),[x.value for x in at.error]
    next(x for x in at.text_input if x.label=='Titre du ticket').set_value('Titre révisé TEST_ONLY')
    next(b for b in at.button if b.label=='Approuver et créer ce ticket fictif').click().run()
    assert not at.exception and new_ticket_count(m)==0
    assert s.view(sid)['preview']['revision']==1
    next(b for b in at.button if b.label=='Approuver et créer ce ticket fictif').click().run()
    assert not at.exception and new_ticket_count(m)==1
    assert any('Ticket fictif créé' in x.value for x in at.success)
    at.run();assert new_ticket_count(m)==1


def test_document_revoked_after_human_approval_before_mcp_effect(maintenance,monkeypatch):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    approve=s.service.approve
    def approve_then_revoke(*a,**k):
        token=approve(*a,**k)
        m['world'].controls[m['world'].docs[0]['sha256']]['revision']=2
        return token
    monkeypatch.setattr(s.service,'approve',approve_then_revoke)
    with pytest.raises(IngestionError):s.approve_and_create(sid,p,confirmed=True)
    assert new_ticket_count(m)==0
    with closing(sqlite3.connect(m['path'])) as db:
        assert db.execute('SELECT mcp_attempts FROM workflow_bindings WHERE session_id=?',(sid,)).fetchone()[0]==0


def test_successful_commit_lost_response_recovers_without_another_mcp_call(maintenance,monkeypatch):
    import maintidoc.maintenance.workflow as module
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    create=module.create_ticket
    async def commit_then_lose(*a,**k):
        await create(*a,**k)
        raise RuntimeError('TEST_ONLY response loss after commit')
    monkeypatch.setattr(module,'create_ticket',commit_then_lose)
    with pytest.raises(IngestionError):s.approve_and_create(sid,p,confirmed=True)
    assert new_ticket_count(m)==1
    def forbidden(*a,**k):pytest.fail('Recovery must not make another MCP call')
    monkeypatch.setattr(module,'connect',forbidden)
    view=coordinator(m).view(sid)
    assert view['receipt'] and view['mcp_calls']==3 and not view['uncertain']


def test_service_failure_does_not_generate_nominal_answer(maintenance,monkeypatch):
    import maintidoc.maintenance.workflow as module
    def failed(*a,**k):raise RuntimeError('TEST_ONLY unavailable server')
    monkeypatch.setattr(module,'connect',failed)
    with pytest.raises(IngestionError,match='MAINTENANCE_UNAVAILABLE'):query(maintenance)
    assert new_ticket_count(maintenance)==0


def test_unconfirmed_equipment_ui_stops_before_documentary_or_tools(maintenance,monkeypatch):
    import maintenance_ui
    def forbidden(*a,**k):pytest.fail('Must not start workflow')
    import maintidoc.assistant.live_workflow as live
    monkeypatch.setattr(live,'ask_workflow',forbidden)
    with pytest.raises(IngestionError,match='EQUIPMENT_CONFIRMATION_REQUIRED'):
        maintenance_ui.ask_maintenance(None,'RTC',dict(visual='',pages=3,images=0,context=4096),None,lambda _:None,
                                      dict(equipment_id='DEMO-E1',confirmed=False,ticket_requested=True))


def test_opaque_token_never_in_result_or_database(maintenance,monkeypatch):
    m=maintenance;sid=query(m)['orchestration']['session_id'];s=coordinator(m);p=s.view(sid)['preview']
    captured=[];approve=s.service.approve
    def record_token(*a,**k):
        token=approve(*a,**k);captured.append(token);return token
    monkeypatch.setattr(s.service,'approve',record_token)
    receipt=s.approve_and_create(sid,p,confirmed=True)
    assert len(captured)==1
    assert captured[0] not in json.dumps(receipt)
    assert captured[0] not in json.dumps(load_session(None,sid))
    assert captured[0].encode() not in m['path'].read_bytes()


def test_stopped_request_does_not_claim_empty_history():
    at=AppTest.from_string("from maintenance_ui import show_history\nshow_history({'history':{},'maintenance_epoch':None})").run()
    assert not at.exception
    assert any('Maintenance non consultée' in x.value for x in at.caption)
    assert not any('Aucune intervention' in x.value for x in at.text)


def test_unknown_demo_equipment_stops_before_workflow_with_maintenance_error(maintenance,monkeypatch):
    import maintenance_ui
    import maintidoc.assistant.live_workflow as live
    monkeypatch.setattr(live,'ask_workflow',lambda *a,**k:pytest.fail('Unauthorized equipment must stop before workflow'))
    with pytest.raises(IngestionError,match='MAINTENANCE_ACCESS_DENIED'):
        maintenance_ui.ask_maintenance(None,'RTC Fault',dict(visual='',pages=3,images=0,context=4096),None,lambda _:None,
            dict(equipment_id='Demo01',confirmed=True,ticket_requested=True))
    assert new_ticket_count(maintenance)==0


def test_document_access_denial_is_not_relabelled_as_maintenance(maintenance,monkeypatch):
    import maintenance_ui
    import maintidoc.assistant.live_workflow as live
    def document_denied(*a,**k):raise IngestionError('ACCESS_DENIED')
    monkeypatch.setattr(live,'ask_workflow',document_denied)
    with pytest.raises(IngestionError,match='^ACCESS_DENIED$'):
        maintenance_ui.ask_maintenance(None,'RTC Fault',dict(visual='',pages=3,images=0,context=4096),None,lambda _:None,
            dict(equipment_id='DEMO-E1',confirmed=True,ticket_requested=True))


def test_real_form_shows_maintenance_denial_instead_of_document_error(maintenance,monkeypatch):
    import assistant_ui
    monkeypatch.setattr(assistant_ui,'registered_images',lambda:[])
    at=AppTest.from_string('from assistant_ui import panel\npanel(None)',default_timeout=30).run()
    at.checkbox(key='mcp_maintenance_enabled').check().run()
    at.text_input(key='mcp_equipment').set_value('Demo01')
    at.checkbox(key='mcp_equipment_confirmed').check()
    at.text_area(key='assistant_question_text').set_value('RTC Fault')
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception
    assert any('Accès maintenance refusé' in e.value and 'catalogue maintenance' in e.value for e in at.error)
    assert not any('génération du document' in e.value for e in at.error)
    assert new_ticket_count(maintenance)==0


def test_issue_list_form_uses_documentary_sources_and_pauses_ticket(maintenance,monkeypatch):
    import assistant_ui
    from PIL import Image
    from maintidoc.assistant import issue_catalogue
    from test_issue_catalogue import catalogue_for

    value=catalogue_for(maintenance['world'])
    monkeypatch.setattr(issue_catalogue,'plan',lambda *args:deepcopy(value))
    monkeypatch.setattr(assistant_ui,'registered_images',lambda:[])
    monkeypatch.setattr(assistant_ui,'render_page',lambda *args:Image.new('RGB',(2,2)))
    monkeypatch.setattr(app,'ensure_ollama',lambda:pytest.fail('An extractive list must not start Ollama'))

    at=AppTest.from_string('from assistant_ui import panel\npanel(None)',default_timeout=30).run()
    at.checkbox(key='mcp_maintenance_enabled').check().run()
    at.selectbox(key='mcp_catalogue_choice').select('DEMO-E1').run()
    at.checkbox(key='mcp_equipment_confirmed').check()
    at.checkbox(key='mcp_ticket_requested').check()
    at.text_area(key='assistant_question_text').set_value('listes de problemes detecteur gaz ??')
    next(b for b in at.button if b.label=='Poser la question').click().run()

    assert not at.exception and not at.error
    result=at.session_state['assistant_result']
    assert result['listing']==value and result['answer']['decision']=='answer'
    assert len(at.dataframe)==1
    assert result['execution']['budget']['model']==2 and result['execution']['budget']['mcp']==2
    workflow=result['orchestration']
    assert workflow['history']['records'] and workflow['open_tickets']
    assert workflow['status']=='awaiting_approval'
    assert workflow['ticket_draft']['equipment_id']=='DEMO-E1'
    assert workflow['ticket_draft']['description']=='Entrée documentée : RTC Fault [S1]'
    assert any(b.label=='Approuver et créer ce ticket fictif' for b in at.button)
    assert new_ticket_count(maintenance)==0
