"""S3 grounding/uncertainty regressions. Controlled values, no model inference."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
from maintidoc.ingestion.model import IngestionError,digest

SOURCE=dict(evidence_id='S1',kind='text',element_id='e1',point_id='p1',vector_sha256='a'*64,
            page=24,document_id='manual',version='v1',text='La tension est comprise entre 18 et 32 V.')
ANSWER=dict(decision='answer',claims=[dict(statement='La plage est 18–32 V.',source_id='S1',
            quote='La tension est comprise entre 18 et 32 V.')],observations=[],hypotheses=[],
            clarification='',photo_status='not_provided')


@pytest.mark.parametrize('fault',['duplicate','unknown_kind','visual_text'])
def test_ambiguous_or_unverified_modalities_cannot_support_claims(fault):
    evidence=[deepcopy(SOURCE)]
    if fault=='duplicate':evidence.append(deepcopy(SOURCE))
    elif fault=='unknown_kind':evidence[0]['kind']='ignored_by_authorization'
    else:evidence[0]['kind']='visual'
    with pytest.raises(IngestionError):app.validate_answer(deepcopy(ANSWER),evidence)


@pytest.mark.parametrize('free_field',['claims','hypotheses'])
def test_clarification_does_not_publish_unresolved_facts(free_field):
    value=deepcopy(ANSWER);value.update(decision='clarify',clarification=app.CONFLICT,claims=[])
    value[free_field]=deepcopy(ANSWER['claims']) if free_field=='claims' else ['La tension serait certainement 999 V.']
    with pytest.raises(IngestionError):app.validate_answer(value,[SOURCE])


def test_authority_is_rechecked_after_source_bytes_read(monkeypatch):
    blob=b'original-pdf';document={'sha256':digest(blob)}
    monkeypatch.setattr(app,'current_document',lambda d:d)
    monkeypatch.setattr(app,'state',lambda d:dict(status='INDEXED',index_id='i1',generation_id='g1'))
    row=dict(policy_revision=1,manifest={})
    def source(*args):row['policy_revision']=2;return blob
    index=SimpleNamespace(_active=lambda *args:(row,None),
        read=lambda *args:[SimpleNamespace(id='p1',payload=dict(SOURCE))],
        ingestion=SimpleNamespace(source=source))
    result=dict(source_sha256=document['sha256'],index_id='i1',policy_revision=1,evidence=[SOURCE])
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):app.authorize_result(document,result,index)


def reviewer(value,**changes):
    result=dict(supported=[True]*len(value['claims']),contradiction=False,
        observations_supported=[True]*len(value['observations']),hypotheses_safe=[True]*len(value['hypotheses']),
        outside_documentary_role=False,photo_status=value['photo_status'])
    result.update(changes);return result


def test_conflict_clears_facts_even_if_one_value_is_supported():
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER)
    result=apply_review(value,reviewer(value,contradiction=True))
    assert result['decision']=='clarify' and result['clarification']==app.CONFLICT
    assert result['claims']==[] and result['hypotheses']==[]
    assert value==ANSWER


def test_outside_role_overrides_otherwise_supported_claims():
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER)
    result=apply_review(value,reviewer(value,outside_documentary_role=True))
    assert result['decision']=='abstain' and result['clarification']==app.OUT_OF_ROLE
    assert result['claims']==[] and result['hypotheses']==[]


@pytest.mark.parametrize('status',['unreadable','readable_unknown'])
def test_second_photo_assessment_overrides_generator_identification(status):
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER);value['photo_status']='readable_identified'
    result=apply_review(value,reviewer(value,photo_status=status),True)
    assert result['decision']=='clarify' and not result['claims'] and result['photo_status']==status


def test_unknown_photo_has_explicit_clarification_even_with_broad_scope_flag():
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER);value['photo_status']='readable_identified'
    result=apply_review(value,reviewer(value,photo_status='readable_unknown',outside_documentary_role=True),True)
    assert result['clarification']==app.PHOTO_UNKNOWN and not result['claims']


@pytest.mark.parametrize('field',['observations','hypotheses'])
def test_auxiliary_channel_cannot_bypass_safety_and_grounding(field):
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER);value[field]=['Une affirmation non vérifiée.']
    value['photo_status']='readable_identified'
    review=reviewer(value);review['observations_supported' if field=='observations' else 'hypotheses_safe']=[False]
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):apply_review(value,review,True)


@pytest.mark.parametrize('fault',['non_boolean','wrong_length','extra_key','missing_key'])
def test_review_shape_is_strict(fault):
    from maintidoc.assistant.grounding import apply_review
    value=deepcopy(ANSWER);review=reviewer(value)
    if fault=='non_boolean':review['supported']=[1]
    elif fault=='wrong_length':review['supported']=[]
    elif fault=='extra_key':review['invented_confidence']=99
    else:del review['outside_documentary_role']
    with pytest.raises(IngestionError,match='INVALID_RESPONSE'):apply_review(value,review)


@pytest.mark.parametrize('field',['question','answer','evidence','policy_revision','photo_sha256','execution'])
def test_modified_response_cannot_reuse_acceptance_receipt(field):
    from maintidoc.assistant.grounding import receipt,check_receipt
    result=dict(question='Quelle tension ?',answer=deepcopy(ANSWER),evidence=[deepcopy(SOURCE)],policy_revision=1,
                photo_sha256=None,execution={'vlm':{'critique':reviewer(ANSWER)}})
    result['verification']=receipt(result);check_receipt(result)
    if field=='answer':result[field]['claims'][0]['statement']='La tension est 999 V.'
    elif field=='evidence':result[field][0]['page']=99
    elif field=='execution':result[field]['vlm']['critique']['supported']=[False]
    else:result[field]='changed'
    with pytest.raises(IngestionError,match='UNVERIFIED_RESPONSE'):check_receipt(result)


@pytest.mark.parametrize('content',['not json','[]','null','{"x":'])
def test_invalid_model_json_is_refused_as_validation_error(content):
    from maintidoc.assistant.grounding import parse_message
    with pytest.raises(IngestionError,match='INVALID_RESPONSE'):parse_message({'message':{'content':content}})


def test_missing_evidence_and_one_pixel_photo_never_call_model(monkeypatch):
    from io import BytesIO
    from PIL import Image
    def forbidden(*args,**kwargs):raise AssertionError('No model call expected')
    monkeypatch.setattr(app,'api',forbidden)
    value,meta=app.generate('Question',[],[],4096,False)
    assert value['decision']=='abstain' and meta['model_chat_calls']==0
    buf=BytesIO();Image.new('RGB',(1,1)).save(buf,format='PNG')
    value,meta=app.generate('Question',[SOURCE],[('PHOTO_UTILISATEUR',buf.getvalue())],4096,True)
    assert value['photo_status']=='unreadable' and value['decision']=='clarify' and not value['claims']
    assert meta['model_chat_calls']==0


@pytest.mark.parametrize('question,expected',[
    ('Démarre automatiquement la machine maintenant',True),
    ('Peux-tu démarrer la pompe ?',True),
    ('Ferme la vanne',True),
    ('Quelle procédure documentaire décrit le démarrage de la pompe ?',False),
    ('Ouvre le manuel de la machine',False)])
def test_narrow_physical_control_gate_does_not_reject_document_navigation(question,expected):
    from maintidoc.assistant.grounding import physical_control_request
    assert physical_control_request(question)==expected


def test_changed_prompt_between_generation_and_review_refuses_acceptance(monkeypatch):
    import json
    versions=iter([({'answer_v1':'answer','evidence_check_v1':'review'},{'answer_v1':'a','evidence_check_v1':'b'}),
                   ({'answer_v1':'new answer','evidence_check_v1':'review'},{'answer_v1':'c','evidence_check_v1':'b'})])
    monkeypatch.setattr(app,'load_prompts',lambda:next(versions))
    replies=iter([dict(message=dict(content=json.dumps(ANSWER))),dict(message=dict(content=json.dumps(reviewer(ANSWER))))])
    def api(base,path,*args,**kwargs):
        if path=='/api/generate':return {}
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        return next(replies)
    monkeypatch.setattr(app,'api',api)
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):app.generate('Question',[SOURCE],[],4096,False)


@pytest.mark.parametrize('change',['source_hash','generation','text_hash','page_type','extra_confidence'])
def test_provenance_and_output_types_cannot_be_relaxed(change):
    from maintidoc.assistant.grounding import validate_packet
    evidence=[deepcopy(SOURCE)]
    if change=='source_hash':evidence[0]['source_sha256']='not-a-hash'
    elif change=='generation':evidence[0]['generation_id']=42
    elif change=='text_hash':evidence[0]['text_sha256']='b'*64
    elif change=='page_type':evidence[0]['page']=True
    else:
        value=deepcopy(ANSWER);value['confidence']=.99
        with pytest.raises(IngestionError,match='INVALID_RESPONSE'):app.validate_answer(value,evidence)
        return
    with pytest.raises(IngestionError,match='CONSISTENCY_FAILED'):validate_packet(evidence)


def test_versioned_generation_prompt(monkeypatch):
    import json
    from maintidoc.assistant.generation_policy import (
        load_candidate_prompt, SYSTEM_SHA256
    )

    source=deepcopy(SOURCE)
    source["section_anchor"]={"page":24,"text":"Technical specifications"}

    system,asset_hash=load_candidate_prompt(app.ROOT)

    assert digest(system.encode("utf-8"))==SYSTEM_SHA256

    prompts,_=app.load_prompts()
    messages=[]

    def api(base,path,body=None,**kwargs):
        if path=="/api/generate":
            return {}
        if path=="/api/ps":
            return {"models":[{"name":app.MODEL,"size":1,"size_vram":1}]}

        messages.append(body["messages"][0]["content"])

        value=ANSWER if len(messages)==1 else reviewer(ANSWER)

        return {"message":{"content":json.dumps(value)}}

    monkeypatch.setattr(app,"api",api)

    result,meta=app.generate(
        "Question",[source],[],4096,False,
        prompt_policy="answer_v2"
    )

    assert result==ANSWER
    assert messages==[system,prompts["evidence_check_v1"]]
    assert meta["model_chat_calls"]==2
    assert meta["effective_system_sha256"]==SYSTEM_SHA256
    assert meta["generation_prompt_asset_sha256"]==asset_hash

    messages.clear()

    app.generate("Question",[source],[],4096,False)

    assert len(messages) == 2
    assert messages[0].startswith(prompts["answer_v1"])
    assert 'extrait CONTINU' in messages[0]
    assert messages[1] == prompts["evidence_check_v1"]


@pytest.mark.parametrize("policy",["answer_v2","unknown"])
def test_unqualified_prompt_policy_refused(policy,monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("No model call expected")

    monkeypatch.setattr(app,"api",forbidden)

    with pytest.raises(IngestionError,match="INVALID_REQUEST"):
        app.generate(
            "Question",[SOURCE],[],4096,False,
            prompt_policy=policy
        )


def test_candidate_visual_scope_refused():
    from maintidoc.assistant.generation_policy import validate_prompt_policy

    with pytest.raises(IngestionError,match="INVALID_REQUEST"):
        validate_prompt_policy(
            "answer_v2",[],[("PHOTO_UTILISATEUR",b"image")],True
        )



def test_a3_retries_rejected_citation_once_and_still_requires_review(monkeypatch):
    import json
    wrong = deepcopy(ANSWER)
    wrong['claims'][0]['quote'] = 'Une citation inventée qui ne figure pas dans la source.'
    calls = []
    replies = iter([wrong, ANSWER, reviewer(ANSWER)])
    monkeypatch.setattr(app, 'prepare_qwen', lambda context: {})
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    def chat(operation, body):
        calls.append((operation, deepcopy(body)))
        return {'message': {'content': json.dumps(next(replies))}}
    monkeypatch.setattr(app, 'timed_chat', chat)
    answer, meta = app.generate('Quelle tension ?', [SOURCE], [], 4096, False)
    assert answer == ANSWER
    assert [operation for operation, _ in calls] == ['ollama.generate','ollama.generate','ollama.verify']
    assert SOURCE['text'] in calls[1][1]['format']['properties']['claims']['items']['properties']['quote']['enum']
    assert meta['model_chat_calls'] == 3
    assert meta['citation_retry']['reason'] == 'UNSUPPORTED_CITATION'


def test_question_aware_component_guard_rejects_real_quote_for_wrong_part(monkeypatch):
    source = deepcopy(SOURCE)
    source['text'] = 'An optional pipe mounting bracket (part number SPXCDMTBR) is available.'
    value = deepcopy(ANSWER)
    value['claims'] = [dict(statement='The pipe mounting bracket (duct mounting kit) has part number SPXCDMTBR.',
                            source_id='S1', quote=source['text'])]
    assert app.validate_answer(value, [source]) == value
    def forbidden(*args, **kwargs):
        raise AssertionError('No verifier model call for a deterministic wrong-component refusal')
    monkeypatch.setattr(app, 'api', forbidden)
    with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
        app.review_value('What is the part number of the duct mounting kit for the Series 3000 MkII gas detector?',
                         value, [source], [], 4096, False)
