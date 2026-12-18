"""Assistant boundary checks; models and services are mocked in these unit/UI cases."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/phase1'))
import assistant_service as assistant
import assistant_ui
from maintidoc.ingestion.model import IngestionError

EVIDENCE=[dict(evidence_id='S1',text='Source documentaire exacte pour le contrôle de citation.',kind='text',
               element_id='p1-paragraph-1',point_id='point',vector_sha256='a'*64,page=1,document_id='doc',version='v1')]
ANSWER=dict(decision='answer',claims=[dict(statement='La source documente ce contrôle.',source_id='S1',quote='Source documentaire exacte')],
            observations=[],hypotheses=[],clarification='',photo_status='not_provided')


def test_exact_quote_is_required_beyond_an_existing_citation_id():
    assert assistant.validate_answer(deepcopy(ANSWER),EVIDENCE)==ANSWER
    invalid=deepcopy(ANSWER);invalid['claims'][0]['quote']='Citation inventée qui ne se trouve pas dans la source.'
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        assistant.validate_answer(invalid,EVIDENCE)


@pytest.mark.parametrize('change', ['unknown_source','claims_missing','non_string_id','invented_observation','unreadable_photo'])
def test_invalid_answer_is_refused(change):
    invalid=deepcopy(ANSWER);photo=False
    if change=='unknown_source':invalid['claims'][0]['source_id']='S99'
    elif change=='claims_missing':invalid['claims']=[]
    elif change=='non_string_id':invalid['claims'][0]['source_id']=[]
    elif change=='invented_observation':invalid['observations']=['Une photographie inexistante montre un voyant.']
    elif change=='unreadable_photo':photo=True;invalid['photo_status']='unreadable'
    with pytest.raises(IngestionError):assistant.validate_answer(invalid,EVIDENCE,photo)


def test_model_schema_allows_only_current_text_evidence():
    s=assistant.schema(EVIDENCE+[dict(evidence_id='S2',text='',kind='visual')])
    assert s['properties']['claims']['items']['properties']['source_id']['enum']==['S1']


def test_clarification_cannot_bypass_citation_checks_with_free_form_facts():
    value=deepcopy(ANSWER)
    value.update(decision='abstain',claims=[],clarification='La tension serait 999 V selon une source imaginaire.')
    with pytest.raises(IngestionError,match='INVALID_RESPONSE'):
        assistant.validate_answer(value,EVIDENCE)


@pytest.mark.parametrize('options',[dict(question=''),dict(question='Question',pages=6),dict(question='Question',context=9000),dict(question='Question',photo_sha='a'*64,images=0)])
def test_invalid_request_fails_before_models_and_writes(options,monkeypatch):
    def forbidden():raise AssertionError('Must not start models')
    monkeypatch.setattr(assistant,'ensure_ollama',forbidden)
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        assistant.ask({},**options)


def test_re_display_checks_current_authority_before_returning_source(monkeypatch):
    doc={'sha256':'s'}
    monkeypatch.setattr(assistant,'current_document',lambda d:d)
    monkeypatch.setattr(assistant,'state',lambda d:dict(status='INDEXED',index_id='i',generation_id='g'))
    def denied(*args):raise IngestionError('ACCESS_DENIED')
    def no_source(*args):raise AssertionError('No source after denied read')
    index=SimpleNamespace(_active=lambda *args:({'policy_revision':1},None),read=denied,
                          ingestion=SimpleNamespace(source=no_source))
    result=dict(source_sha256='s',index_id='i',policy_revision=1,evidence=deepcopy(EVIDENCE))
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):
        assistant.authorize_result(doc,result,index)


def test_support_critic_refuses_a_claim_even_with_exact_quote(monkeypatch):
    answers=iter([{'message':{'content':__import__('json').dumps(ANSWER)}},
                  {'message':{'content':'{"supported":[false],"contradiction":false,"observations_supported":[],"hypotheses_safe":[],"outside_documentary_role":false,"photo_status":"not_provided"}'}}])
    def reply(base,path,*args,**kwargs):
        if path=='/api/generate':return {}
        if path=='/api/ps':return {'models':[dict(name=assistant.MODEL,size=1,size_vram=1)]}
        return next(answers)
    monkeypatch.setattr(assistant,'api',reply)
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        assistant.generate('Question',EVIDENCE,[],4096,False)


@pytest.mark.requires_local_assets(kind="manuals")
def test_question_form_is_real_and_requires_a_question(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Empty question must not start inference')
    monkeypatch.setattr(assistant_ui,'ask',forbidden)
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
    assert not at.exception
    assert at.text_area(key='assistant_question_text')
    assert not any(t.key=='assistant_visual_query' for t in at.text_input)
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception
    assert any('Saisis une question' in w.value for w in at.warning)


@pytest.mark.requires_local_assets(kind="manuals")
def test_question_has_no_selected_manual_and_answer_is_rendered(monkeypatch):
    calls=[]
    def run(doc,question,visual,photo,pages,images,context,progress):
        calls.append((doc,question,visual,pages,images,context))
        return dict(corpus_sources=[],source_sha256='global-test',question=question,answer=dict(decision='clarify',claims=[],observations=[],hypotheses=[],
                    clarification='Précise la référence de l’équipement.',photo_status='not_provided'),evidence=[],elapsed_seconds=.1,
                    orchestration=dict(status='clarify',ticket_draft={}))
    monkeypatch.setattr(assistant_ui,'ask',run)
    monkeypatch.setattr(assistant_ui,'authorize_result',lambda *args:b'')
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
    assert at.selectbox(key='active_manual').value is None
    at.text_area(key='assistant_question_text').set_value('Quelle est la référence ?')
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception
    assert calls==[(None,'Quelle est la référence ?','',3,0,4096)]
    assert any('Précise la référence' in item.value for item in at.info)


@pytest.mark.requires_local_assets(kind="manuals")
def test_old_settings_cannot_change_automatic_request(monkeypatch):
    calls=[]
    monkeypatch.setattr(assistant_ui,'ask',lambda *args,**kw:calls.append(args))
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30)
    for key,value in dict(assistant_context=8192,assistant_images=0,assistant_pages=5,
                          assistant_visual_query='Wrong old document').items():
        at.session_state[key]=value
    at.run()
    assert not at.sidebar.slider and not at.sidebar.text_input
    assert not any(b.label=='Tester Ollama' for b in at.button)
    at.text_area(key='assistant_question_text').set_value('Quelle tension ?')
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception and calls[0][2:]==('',None,3,0,4096)


def test_visual_intent_and_photo_get_bounded_automatic_settings():
    assert assistant_ui.automatic_settings('Quelle tension ?')['images']==0
    assert assistant_ui.automatic_settings('liste tous les problemes')['images']==0
    assert assistant_ui.automatic_settings('liste tous les problemes','photo')['images']==1
    query='Quel schéma correspond à ce voyant ?'
    settings=assistant_ui.automatic_settings(query)
    assert settings==dict(context=4096,pages=3,images=1,visual=query)
    assert len(assistant_ui.automatic_settings('schéma '+ 'x'*800)['visual'])==500


@pytest.mark.requires_local_assets(kind="manuals")
def test_old_preselection_is_cleared_and_explorer_cannot_scope_question(monkeypatch):
    from manual_processing import documents
    calls=[]
    monkeypatch.setattr(assistant_ui,'ask',lambda doc,*args,**kwargs: calls.append(doc))
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30)
    at.session_state['active_manual']=documents()[0]['sha256']
    at.run()
    assert not at.exception and at.selectbox(key='active_manual').value is None
    at.run()
    assert at.selectbox(key='active_manual').value is None
    at.selectbox(key='active_manual').select(documents()[-1]['sha256']).run()
    at.text_area(key='assistant_question_text').set_value('RTC Fault')
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception and calls==[None]


@pytest.mark.requires_local_assets(kind="manuals")
@pytest.mark.parametrize('mode', ['Consultation documentaire','Parcours maintenance avec historique et brouillon'])
def test_public_question_always_uses_documentary_mode_even_with_legacy_state(monkeypatch,mode):
    import streamlit as st
    import maintidoc.assistant.live_workflow as live
    calls=[]
    def request(*a,**k):
        calls.append(k);return {}
    monkeypatch.setattr(live,'ask_workflow',request)
    monkeypatch.setattr(assistant_ui,'registered_images',lambda:[])
    # Drive the public page so the wrapper reads real Streamlit session state.
    at=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30)
    at.session_state['assistant_mode']=mode
    at.session_state['assistant_equipment_id']='LEGACY-EQUIPMENT'
    at.run()
    assert not any(r.key=='assistant_mode' for r in at.radio)
    assert not any(t.key=='assistant_equipment_id' for t in at.text_input)
    at.text_area(key='assistant_question_text').set_value('Quelle tension ?')
    next(b for b in at.button if b.label=='Poser la question').click().run()
    assert not at.exception
    assert len(calls)==1
    assert calls[0]['documentary_only'] is True
    assert calls[0]['equipment_id'] is None
