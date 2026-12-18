"""S4: versioned photo instructions in the existing single generation call."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys

import pytest
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
from maintidoc.assistant.grounding import load_prompts,safe_response,PHOTO_UNKNOWN
from maintidoc.ingestion.model import digest
from test_grounding import SOURCE,ANSWER


def test_all_declared_prompt_assets_exist_and_versions_are_traced():
    prompts,hashes=load_prompts()
    assert set(prompts)=={'answer_v1','visual_analysis_v1','evidence_check_v1'}
    assert hashes=={name:digest((app.ROOT/'prompts'/(name+'.yaml')).read_bytes()) for name in prompts}
    assert (app.ROOT/'prompts/ticket_draft_v1.yaml').is_file()


def test_generic_evidence_absence_is_distinct_from_clarification(monkeypatch):
    from maintidoc.assistant.grounding import MORE_CONTEXT_REQUIRED, NO_DOCUMENTED_FACT, validate_answer
    from maintidoc.ingestion.model import IngestionError

    def unexpected_api(*args, **kwargs):
        pytest.fail("A call was made without evidence")

    monkeypatch.setattr(app, 'api', unexpected_api)
    answer, _ = app.generate('Quel est le numéro du dossier ?', [], [], 4096, False, generic_documentary=True)
    assert answer['decision'] == 'abstain' and answer['clarification'] == NO_DOCUMENTED_FACT
    validate_answer(safe_response(MORE_CONTEXT_REQUIRED), [])
    with pytest.raises(IngestionError, match='INVALID_RESPONSE'):
        validate_answer(dict(answer, decision='clarify'), [])


@pytest.mark.parametrize('mode',['text','document_image','user_photo'])
def test_photo_composition_has_one_chat_and_preserves_text_prompt(mode,tmp_path,monkeypatch):
    prompts,hashes=load_prompts();chats=[]
    image=BytesIO();Image.new('RGB',(2,2)).save(image,format='PNG')
    attachments=[] if mode=='text' else [('PHOTO_UTILISATEUR' if mode=='user_photo' else 'S2',image.getvalue())]
    has_photo=mode=='user_photo'
    answer=safe_response(PHOTO_UNKNOWN,True) if has_photo else deepcopy(ANSWER)
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat';chats.append(body)
        return dict(message=dict(content=json.dumps(answer)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    value,meta=app.generate('Question TEST_ONLY',[SOURCE],attachments,4096,has_photo,tmp_path,candidate_only=True)
    assert value==answer and len(chats)==1 and meta['model_chat_calls']==1
    expected=(prompts['answer_v1']+('\n\n'+prompts['visual_analysis_v1'] if has_photo else '')
              +app.ANSWER_V1_CITATION_RULES)
    assert chats[0]['messages'][0]['content']==expected
    policy=json.loads((tmp_path/'generation-prompt-policy.json').read_text(encoding='utf-8'))
    assert policy==dict(visual_analysis_applied=has_photo,effective_system_sha256=digest(expected.encode('utf-8')),prompt_assets_sha256=hashes)
    assert meta['visual_analysis_applied']==has_photo
    for name,h in hashes.items():assert digest((tmp_path/'generation-prompts'/(name+'.yaml')).read_bytes())==h


def test_compact_documentary_keeps_original_contract(tmp_path,monkeypatch):
    from maintidoc.ingestion.model import IngestionError
    chats=[]
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat'
        chats.append(body)
        return dict(message=dict(content=json.dumps(ANSWER)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    answer,meta=app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,tmp_path,candidate_only=True,
                             compact_documentary=True)
    assert answer==ANSWER and meta['compact_documentary'] is True
    assert chats[0]['format']==app.schema([SOURCE],False)
    assert chats[0]['options']['num_predict']==1100
    system=chats[0]['messages'][0]['content']
    assert system.startswith(load_prompts()[0]['answer_v1']+app.ANSWER_V1_CITATION_RULES)
    assert 'Ne supprime aucune condition' in system
    assert meta['effective_system_sha256']==digest(system.encode('utf-8'))
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        app.generate('Question TEST_ONLY',[SOURCE],[('S2',b'image')],4096,False,
                     candidate_only=True,compact_documentary=True)
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,compact_documentary=True)


def test_linked_quotes_restore_exact_text_and_reject_wrong_source(tmp_path,monkeypatch):
    from maintidoc.assistant.quote_links import quote_links_for, resolve_quote_links
    from maintidoc.ingestion.model import IngestionError

    wire=deepcopy(ANSWER)
    wire['claims'][0]['quote']='@S1'
    links=quote_links_for([SOURCE])
    assert resolve_quote_links(wire,links)==ANSWER
    assert wire['claims'][0]['quote']=='@S1'
    for bad in ('@S2','@S1 extra'):
        invalid=deepcopy(wire)
        invalid['claims'][0]['quote']=bad
        with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
            resolve_quote_links(invalid,links)
    invalid=deepcopy(wire)
    invalid['claims'][0]['source_id']='S2'
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        resolve_quote_links(invalid,links)
    long_source=dict(SOURCE,text='Original text. '*40)
    assert not quote_links_for([long_source])
    assert resolve_quote_links(ANSWER,links)==ANSWER

    chats=[]
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat'
        chats.append(body)
        return dict(message=dict(content=json.dumps(wire)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    result,meta=app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,tmp_path,
                             candidate_only=True,compact_documentary=True,linked_quotes=True)
    assert result==ANSWER
    assert len(chats)==1 and meta['linked_quotes'] is True and meta['linked_quote_count']==1
    assert chats[0]['format']['properties']['claims']['items']['properties']['quote']['minLength']==3
    assert chats[0]['format']['properties']['claims']['items']['properties']['quote']['enum']==['@S1']
    assert meta['linked_quotes_required'] is True and meta['linked_quotes_used']==1
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        resolve_quote_links(ANSWER,links,required=True)
    assert json.loads(chats[0]['messages'][1]['content'])['sources'][0]['quote_link']=='@S1'
    assert 'Ne raccourcis jamais en omettant un fait demandé' in chats[0]['messages'][0]['content']
    assert app.validate_answer(result,[SOURCE])==ANSWER


def test_linked_quote_review_preserves_independent_rejection(tmp_path,monkeypatch):
    from maintidoc.ingestion.model import IngestionError
    from test_grounding import reviewer
    calls=[]
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        assert path=='/api/chat'
        calls.append(body)
        return dict(message=dict(content=json.dumps(reviewer(ANSWER,supported=[False]))),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        app.review_value('Quelle est la tension et la fréquence ?',
                         ANSWER,[SOURCE],[],4096,False,tmp_path,check_completeness=True)
    assert len(calls)==1
    assert 'TOUTES les informations demandées' in calls[0]['messages'][0]['content']
    assert json.loads(calls[0]['messages'][1]['content'])['candidate']==ANSWER
    assert calls[0]['format']==app.review_schema(ANSWER,False)


@pytest.mark.parametrize("has_photo", [False, True])
def test_generic_visual_review_checks_completeness_and_citation_support(monkeypatch, has_photo):
    from maintidoc.ingestion.model import IngestionError
    from test_grounding import reviewer

    image = BytesIO()
    Image.new("RGB", (4, 4)).save(image, format="PNG")
    attachment_id = "PHOTO_UTILISATEUR" if has_photo else "S2"
    answer = deepcopy(ANSWER)
    if has_photo:
        answer["photo_status"] = "readable_identified"
    calls = []

    def api(base, path, body=None, **kwargs):
        if path == "/api/ps":
            return {"models": [{"name": app.MODEL, "size": 1, "size_vram": 1}]}
        assert path == "/api/chat"
        calls.append(body)
        critique=dict(reviewer(answer, supported=[False]), answer_coverage='complete')
        return {"message": {"content": json.dumps(critique)}, "total_duration": 1}

    monkeypatch.setattr(app, "api", api)
    with pytest.raises(IngestionError, match="UNSUPPORTED_CITATION"):
        app.review_value("Quelle valeur est documentée ?", answer, [SOURCE], [(attachment_id, image.getvalue())],
                         4096, has_photo, check_completeness=True, generic_documentary=True)
    assert len(calls) == 1
    assert "answer_coverage" in calls[0]["messages"][0]["content"]
    assert json.loads(calls[0]["messages"][1]["content"])["image_order"] == [attachment_id]
    assert len(calls[0]["messages"][1]["images"]) == 1


def test_generic_partial_answer_keeps_verified_claim(monkeypatch):
    from test_grounding import reviewer

    def chat(operation, body):
        assert operation == 'ollama.verify'
        assert 'answer_coverage juge séparément' in body['messages'][0]['content']
        assert 'answer_coverage' in body['format']['required']
        verdict = dict(reviewer(ANSWER), answer_coverage='partial')
        return {'message': {'content': json.dumps(verdict)}}

    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'timed_chat', chat)
    answer, metadata = app.review_value('Quelle tension et quelle fréquence ?', ANSWER, [SOURCE], [],
                                        4096, False, check_completeness=True, generic_documentary=True)
    assert answer == ANSWER
    assert metadata['critique']['answer_coverage'] == 'partial'


def test_generic_reconsideration_repairs_only_empty_conflicting_decision(monkeypatch):
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.assistant.grounding import NO_SUPPORT, NO_DOCUMENTED_FACT

    candidate = deepcopy(ANSWER)
    candidate['decision'] = 'abstain'
    candidate['claims'][0]['quote'] = '@S1'
    replies = iter([safe_response(NO_SUPPORT), candidate])
    calls = []

    def chat(operation, body):
        calls.append((operation,body))
        return {'message': {'content': json.dumps(next(replies))}}

    monkeypatch.setattr(app,'prepare_qwen',lambda _: {})
    monkeypatch.setattr(app,'gpu_residency',lambda: [])
    monkeypatch.setattr(app,'timed_chat',chat)
    # Disabled by default to preserve fast explicit abstentions on NO_DOCUMENTED_FACT.
    monkeypatch.delenv('MAINTIDOC_DECISION_RECOVERY', raising=False)
    calls_disabled = []
    monkeypatch.setattr(app,'timed_chat',lambda op, body: (calls_disabled.append((op,body)) or {'message': {'content': json.dumps(safe_response(NO_DOCUMENTED_FACT))}}))
    with scope(Budget()):
        abstained, meta_disabled = app.generate('Quelle masse est documentée ?', [SOURCE], [], 4096, False,
                                                candidate_only=True, compact_documentary=True, linked_quotes=True,
                                                generic_documentary=True)
    assert len(calls_disabled) == 1
    assert abstained['decision'] == 'abstain' and abstained['clarification'] == NO_DOCUMENTED_FACT
    assert 'decision_recovery' not in meta_disabled

    monkeypatch.setattr(app,'timed_chat',chat)
    monkeypatch.setenv('MAINTIDOC_DECISION_RECOVERY', '1')
    with scope(Budget()):
        answer, metadata = app.generate('Quelle tension est documentée ?', [SOURCE], [], 4096, False,
                                        candidate_only=True, compact_documentary=True, linked_quotes=True,
                                        generic_documentary=True)
    assert len(calls)==2
    assert list(calls[1][1]['format']['properties'])[0]=='claims'
    assert answer['decision']=='answer' and answer['claims'][0]['quote']==SOURCE['text']
    assert metadata['decision_recovery']['outcome']=='answer_candidate'


def test_required_quote_links_allow_bounded_literal_retry(tmp_path,monkeypatch):
    chats=[]
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat'
        chats.append(body)
        # A backend that ignores the constrained first schema must not bypass
        # server validation. The second attempt uses the original quote format.
        return dict(message=dict(content=json.dumps(ANSWER)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    answer,meta=app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,tmp_path,
                             candidate_only=True,compact_documentary=True,linked_quotes=True)
    assert answer==ANSWER
    assert len(chats)==2 and meta['model_chat_calls']==2
    assert meta['linked_quotes_required'] is True and meta['linked_quotes_used']==0
    assert meta['citation_retry']['reason']=='UNSUPPORTED_CITATION'
    first,second=[c['format']['properties']['claims']['items']['properties']['quote'] for c in chats]
    assert first['enum']==['@S1']
    assert second['minLength']==12 and ANSWER['claims'][0]['quote'] in second['enum']
    assert '@S1' not in second['enum']


def test_calculation_schema_gated_by_intent_and_subset_review_allows_ambiguous(monkeypatch):
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.assistant.grounding import MORE_CONTEXT_REQUIRED, NO_SUPPORT

    chats = []
    def chat(operation, body):
        chats.append(body)
        if len(chats) == 1:
            return {'message': {'content': json.dumps(safe_response(NO_SUPPORT))}}
        return {'message': {'content': json.dumps(ANSWER)}}

    monkeypatch.setattr(app, 'prepare_qwen', lambda _: {})
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'timed_chat', chat)
    monkeypatch.setenv('MAINTIDOC_DECISION_RECOVERY', '1')
    s2 = dict(SOURCE, evidence_id='S2', element_id='e2', point_id='p2', text='Limit is 39 W here and 22 W there.')
    with scope(Budget()):
        app.generate('Which route is active for case W-61?', [SOURCE, s2], [], 4096, False,
                     candidate_only=True, generic_documentary=True)
    assert 'calculation' in chats[0]['format']['properties']
    assert 'calculation' not in chats[1]['format']['properties']

    chats.clear()
    with scope(Budget()):
        app.generate('Quelle est la différence entre les deux limites ?', [SOURCE, s2], [], 4096, False,
                     candidate_only=True, generic_documentary=True)
    assert 'calculation' in chats[0]['format']['properties']
    assert 'calculation' in chats[1]['format']['properties']

    two = deepcopy(ANSWER)
    two['claims'].append(dict(statement='Extra unsupported claim.', source_id='S2', quote=s2['text']))
    reviews = iter([
        {'supported': [True, False], 'contradiction': False, 'observations_supported': [],
         'hypotheses_safe': [], 'outside_documentary_role': False, 'photo_status': 'not_provided',
         'answer_coverage': 'ambiguous'},
        {'supported': [True], 'contradiction': False, 'observations_supported': [],
         'hypotheses_safe': [], 'outside_documentary_role': False, 'photo_status': 'not_provided',
         'answer_coverage': 'ambiguous'},
    ])
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: {'message': {'content': json.dumps(next(reviews))}})
    with scope(Budget()):
        checked, meta = app.review_value('Which route is active?', two, [SOURCE, s2], [], 4096, False,
                                         check_completeness=True, generic_documentary=True)
    assert checked['decision'] == 'clarify'
    assert checked['clarification'] == MORE_CONTEXT_REQUIRED
    assert checked['claims'] == [ANSWER['claims'][0]]
    assert meta['retained_claim_indices'] == [0]


def test_generic_prompts_enforce_single_answer_disambiguation_and_silent_absence():
    assert 'answer_coverage=ambiguous' in app.GENERIC_REVIEW_SYSTEM
    assert 'plage min–max' in app.GENERIC_REVIEW_SYSTEM
    assert 'sans mention explicite d’absence' in app.GENERIC_REVIEW_SYSTEM
    assert 'n’exige pas que le second passage répète tout le contexte' in app.GENERIC_REVIEW_SYSTEM


def test_generic_citation_retry_binds_quotes_per_source_id(monkeypatch):
    from maintidoc.assistant.budget import Budget, scope
    from maintidoc.assistant.grounding import normalized

    s2 = dict(SOURCE, evidence_id='S2', element_id='e2', point_id='p2',
              text='Second source unique passage text for binding check.')
    bodies = []
    replies = iter([
        {'message': {'content': json.dumps(dict(ANSWER, claims=[dict(statement='Bad.', source_id='S1', quote='Nonexistent verbatim quote here.')]))}},
        {'message': {'content': json.dumps(dict(ANSWER, claims=[dict(statement='Good.', source_id='S2', quote=s2['text'])]))}},
    ])
    monkeypatch.setattr(app, 'prepare_qwen', lambda _: {})
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    def chat(op, body):
        bodies.append(body)
        return next(replies)
    monkeypatch.setattr(app, 'timed_chat', chat)
    with scope(Budget()):
        res, _ = app.generate('Question TEST_ONLY', [SOURCE, s2], [], 4096, False,
                              candidate_only=True, compact_documentary=True, linked_quotes=True, generic_documentary=True)
    assert res['decision'] == 'answer' and len(bodies) == 2
    branches = bodies[1]['format']['properties']['claims']['items']['anyOf']
    assert {b['properties']['source_id']['const']: b['properties']['quote']['enum'] for b in branches}['S2'] == [s2['text']]
    assert normalized(res['claims'][0]['quote']) in normalized(s2['text'])


def test_mixed_quote_links_schema_isolates_unlinked_sources(monkeypatch):
    from maintidoc.assistant.budget import Budget, scope

    long_s2 = dict(SOURCE, evidence_id='S2', element_id='e2', point_id='p2',
                   text='Long unlinked source text. ' * 35)
    bodies = []
    answer_s2 = deepcopy(ANSWER)
    answer_s2['claims'][0]['source_id'] = 'S2'
    answer_s2['claims'][0]['quote'] = 'Long unlinked source text.'
    monkeypatch.setattr(app, 'prepare_qwen', lambda _: {})
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: (bodies.append(body) or {'message': {'content': json.dumps(answer_s2)}}))
    with scope(Budget()):
        res, meta = app.generate('Question TEST_ONLY', [SOURCE, long_s2], [], 4096, False,
                                 candidate_only=True, compact_documentary=True, linked_quotes=True,
                                 generic_documentary=True)
    assert res['decision'] == 'answer' and not meta['linked_quotes_required']
    branches = {
        b['properties']['source_id']['const']: b['properties']['quote']
        for b in bodies[0]['format']['properties']['claims']['items']['anyOf']
    }
    assert branches['S1']['const'] == '@S1'
    assert branches['S2']['minLength'] == 12

    # When multiple linked sources are present, each source_id pairs strictly with its own @Si link.
    short_s2 = dict(SOURCE, evidence_id='S2', element_id='e2', point_id='p2', text='Backup short verified passage.')
    linked_bodies = []
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: (linked_bodies.append(body) or {'message': {'content': json.dumps(dict(ANSWER, claims=[dict(statement='First.', source_id='S1', quote='@S1')]))}}))
    with scope(Budget()):
        res2, _ = app.generate('Question TEST_ONLY', [SOURCE, short_s2], [], 4096, False,
                               candidate_only=True, compact_documentary=True, linked_quotes=True,
                               generic_documentary=True)
    assert res2['decision'] == 'answer'
    paired = {
        b['properties']['source_id']['const']: b['properties']['quote']['const']
        for b in linked_bodies[0]['format']['properties']['claims']['items']['anyOf']
    }
    assert paired == {'S1': '@S1', 'S2': '@S2'}


def test_generic_review_preserves_abstain_and_grounded_clarification_details(monkeypatch):
    from maintidoc.assistant.grounding import (
        CONFLICT, MORE_CONTEXT_REQUIRED, NO_DOCUMENTED_FACT, apply_review, validate_answer
    )

    abstain = safe_response(NO_DOCUMENTED_FACT)
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: {'message': {'content': json.dumps({
        'supported': [], 'contradiction': False, 'observations_supported': [], 'hypotheses_safe': [],
        'outside_documentary_role': False, 'photo_status': 'not_provided',
        'answer_coverage': 'unrelated', 'clarification_detail': '',
    })}})
    checked_abstain, _ = app.review_value('Propriété absente ?', abstain, [SOURCE], [], 4096, False,
                                          check_completeness=True, generic_documentary=True)
    assert checked_abstain['decision'] == 'abstain'
    assert checked_abstain['clarification'] == NO_DOCUMENTED_FACT

    empty_clarify = safe_response(MORE_CONTEXT_REQUIRED)
    checked_empty_clarify, _ = app.review_value('Propriété absente ?', empty_clarify, [SOURCE], [], 4096, False,
                                                check_completeness=True, generic_documentary=True)
    assert checked_empty_clarify['decision'] == 'abstain'
    assert checked_empty_clarify['clarification'] == NO_DOCUMENTED_FACT

    s2 = dict(SOURCE, evidence_id='S2', element_id='e2', point_id='p2', text='Backup voltage is 24 V.')
    two = deepcopy(ANSWER)
    two['claims'].append(dict(statement='Second documented voltage.', source_id='S2', quote=s2['text']))
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: {'message': {'content': json.dumps({
        'supported': [True, True], 'contradiction': True, 'observations_supported': [], 'hypotheses_safe': [],
        'outside_documentary_role': False, 'photo_status': 'not_provided',
        'answer_coverage': 'ambiguous', 'clarification_detail': 'S1 donne 230 V tandis que S2 donne 24 V.',
    })}})
    checked_conflict, meta = app.review_value('Quelle tension ?', two, [SOURCE, s2], [], 4096, False,
                                              check_completeness=True, generic_documentary=True)
    assert checked_conflict['decision'] == 'clarify'
    assert checked_conflict['clarification'].startswith(f'{CONFLICT} — ')
    assert checked_conflict['claims'] == two['claims']
    assert validate_answer(checked_conflict, [SOURCE, s2], False, generic_documentary=True) == checked_conflict
    assert apply_review(checked_conflict, meta['critique']) == checked_conflict
    ambiguous = deepcopy(two)
    monkeypatch.setattr(app, 'timed_chat', lambda op, body: {'message': {'content': json.dumps({
        'supported': [True, True], 'contradiction': False, 'observations_supported': [], 'hypotheses_safe': [],
        'outside_documentary_role': False, 'photo_status': 'not_provided',
        'answer_coverage': 'ambiguous', 'clarification_detail': 'Préciser le mode (nominal 230 V ou secours 24 V).',
    })}})
    checked_ambig, meta_ambig = app.review_value('Quelle tension unique ?', ambiguous, [SOURCE, s2], [], 4096, False,
                                                check_completeness=True, generic_documentary=True)
    assert checked_ambig['decision'] == 'clarify'
    assert checked_ambig['clarification'].startswith(f'{MORE_CONTEXT_REQUIRED} — ')
    assert checked_ambig['claims'] == ambiguous['claims']
    assert apply_review(checked_ambig, meta_ambig['critique']) == checked_ambig


def test_documentary_prompt_sources_attaches_multi_document_titles():
    from maintidoc.assistant.context_packing import document_titles_context, documentary_prompt_sources

    s1 = dict(SOURCE, document_id='docA', source_sha256='a'*64)
    s2 = dict(SOURCE, evidence_id='S2', document_id='docB', source_sha256='b'*64)
    with document_titles_context({'a'*64: 'Guide de classement AMBRE-R5', 'b'*64: 'Registre local AMBRE-R5'}):
        packed = documentary_prompt_sources([s1, s2])
    assert packed[0]['document_title'] == 'Guide de classement AMBRE-R5'
    assert packed[1]['document_title'] == 'Registre local AMBRE-R5'


