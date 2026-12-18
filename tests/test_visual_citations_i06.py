"""Generic document-image citation contract. No real models or stores."""
from copy import deepcopy
import pytest
from maintidoc.assistant.grounding import (validate_answer, visual_attachment_hashes,
    require_visual_attachments, verified_visual_bindings, apply_review, Answer)
from maintidoc.ingestion.model import IngestionError, digest

TEXT=dict(evidence_id='S1',kind='text',element_id='t',point_id='p1',vector_sha256='a'*64,
          page=2,document_id='fixture',version='v1',text='Original test evidence with a label.')
IMAGE=dict(TEXT,evidence_id='S2',kind='visual',element_id='image',point_id='p2',text='',
           source_sha256='b'*64,index_id='index',generation_id='generation')
ANSWER=dict(decision='answer',claims=[dict(statement='The symbol is triangular.',source_id='S2',quote='')],
            observations=[],hypotheses=[],clarification='',photo_status='not_provided')
REVIEW=dict(supported=[True],contradiction=False,observations_supported=[],hypotheses_safe=[],
            outside_documentary_role=False,photo_status='not_provided')


def test_visual_opt_in_and_round_trip():
    assert validate_answer(ANSWER,[TEXT,IMAGE],allow_visual=True)==ANSWER
    assert Answer.model_validate(ANSWER).model_dump()==ANSWER
    with pytest.raises(IngestionError):validate_answer(ANSWER,[TEXT,IMAGE])


@pytest.mark.parametrize('fault',['text_empty','invented_quote','unknown_source','unbound','photo','whitespace'])
def test_visual_rejects_invalid_claims(fault):
    value=deepcopy(ANSWER); image=deepcopy(IMAGE); photo=False
    if fault=='text_empty':value['claims'][0]['source_id']='S1'
    if fault=='invented_quote':value['claims'][0]['quote']='An invented image description.'
    if fault=='unknown_source':value['claims'][0]['source_id']='S9'
    if fault=='unbound':del image['index_id']
    if fault=='photo':photo=True;value['photo_status']='readable_identified'
    if fault=='whitespace':value['claims'][0]['quote']=' '*12
    with pytest.raises(IngestionError):validate_answer(value,[TEXT,image],photo,allow_visual=True)


def test_text_contract_unchanged():
    value=deepcopy(ANSWER);value['claims'][0].update(source_id='S1',quote=TEXT['text'])
    assert validate_answer(value,[TEXT])==value
    value['claims'][0]['quote']='Different textual claim.'
    with pytest.raises(IngestionError):validate_answer(value,[TEXT],allow_visual=True)


def test_attachment_binding():
    hashes=visual_attachment_hashes([IMAGE],[('S2',b'bytes')])
    assert require_visual_attachments(ANSWER,[IMAGE],hashes)=={'S2':digest(b'bytes')}
    for attachments in ([],[('PHOTO_UTILISATEUR',b'bytes')],[('S9',b'bytes')]):
        with pytest.raises(IngestionError):require_visual_attachments(ANSWER,[IMAGE],visual_attachment_hashes([IMAGE],attachments))
    with pytest.raises(IngestionError):visual_attachment_hashes([IMAGE],[('S2',b'a'),('S2',b'b')])


def result_fixture():
    binding={'S2':digest(b'bytes')}
    return dict(answer=deepcopy(ANSWER),evidence=[deepcopy(IMAGE)],corpus_sources=[{}],
                orchestration={'mode':'documentary'},execution={'generation':{'visual_attachments_sha256':dict(binding)},
                'review':{'verified_visual_sha256':dict(binding),'critique':deepcopy(REVIEW)}})


def test_verified_binding():
    result=result_fixture()
    assert verified_visual_bindings(result)=={'S2':digest(b'bytes')}


@pytest.mark.parametrize('fault',['missing_review','wrong_bytes','unsupported','conflict','maintenance','extra_id'])
def test_published_binding_fails_closed(fault):
    r=result_fixture(); review=r['execution']['review']
    if fault=='missing_review':del review['verified_visual_sha256']
    if fault=='wrong_bytes':review['verified_visual_sha256']['S2']='c'*64
    if fault=='unsupported':review['critique']['supported']=[False]
    if fault=='conflict':review['critique']['contradiction']=True
    if fault=='maintenance':r['orchestration']['mode']='maintenance'
    if fault=='extra_id':review['verified_visual_sha256']['S3']='c'*64
    with pytest.raises(IngestionError):verified_visual_bindings(r)
