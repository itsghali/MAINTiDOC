"""Mocked model boundary tests for the generic documentary image route."""
from copy import deepcopy
from io import BytesIO
import json
from PIL import Image as PILImage
import pytest
import assistant_service as app
from maintidoc.ingestion.model import IngestionError, digest
from test_visual_citations_i06 import TEXT, IMAGE, ANSWER, REVIEW


def image_bytes():
    stream=BytesIO()
    PILImage.new('RGB',(32,32),'white').save(stream,format='PNG')
    return stream.getvalue()


def mocked_chat(monkeypatch, review=None):
    calls=[]
    def chat(op,body):
        calls.append((op,body))
        value=ANSWER if op=='ollama.generate' else dict(REVIEW if review is None else review, answer_coverage='complete')
        return {'message':{'content':json.dumps(value)},'total_duration':1}
    monkeypatch.setattr(app,'timed_chat',chat)
    monkeypatch.setattr(app,'prepare_qwen',lambda context:{'reused':True})
    monkeypatch.setattr(app,'gpu_residency',lambda:[])
    return calls


def test_document_image_generation_and_review(monkeypatch):
    calls=mocked_chat(monkeypatch); raw=image_bytes(); attachments=[('S2',raw)]
    answer,generation=app.generate('Which shape is shown?',[TEXT,IMAGE],attachments,4096,False,
                                   candidate_only=True,generic_documentary=True)
    assert answer==ANSWER and generation['visual_attachments_sha256']=={'S2':digest(raw)}
    wire=calls[0][1]
    alternatives=wire['format']['properties']['claims']['items']['anyOf']
    text,visual=[branch['properties'] for branch in alternatives]
    assert text['source_id']['enum']==['S1'] and text['quote']['minLength']==12
    assert visual['source_id']['enum']==['S2'] and visual['quote']['enum']==['']
    assert wire['format']['$defs']['Operand']['properties']['literal']['pattern']
    msg=json.loads(wire['messages'][1]['content'])
    assert msg['image_order']==['S2'] and msg['sources'][1]['image_attached'] is True
    assert msg['sources'][0]['image_attached'] is False
    checked,review=app.review_value('Which shape is shown?',answer,[TEXT,IMAGE],attachments,4096,False,
                                     generic_documentary=True,check_completeness=True)
    assert checked==ANSWER and review['verified_visual_sha256']=={'S2':digest(raw)}
    assert len(calls)==2 and calls[1][0]=='ollama.verify'
    assert calls[1][1]['messages'][1]['images']==wire['messages'][1]['images']


def test_review_refuses_missing_image_or_unsupported_visual_claim(monkeypatch):
    rejected=dict(REVIEW,supported=[False]);calls=mocked_chat(monkeypatch,rejected)
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        app.review_value('Which shape?',ANSWER,[TEXT,IMAGE],[],4096,False,generic_documentary=True)
    assert not calls
    with pytest.raises(IngestionError,match='UNSUPPORTED_CITATION'):
        app.review_value('Which shape?',ANSWER,[TEXT,IMAGE],[('S2',image_bytes())],4096,False,
                         generic_documentary=True,check_completeness=True)
    assert len(calls)==1


def test_legacy_schema_does_not_expose_image_sources():
    fields=app.schema([TEXT,IMAGE])['properties']['claims']['items']['properties']
    assert fields['source_id']['enum']==['S1'] and fields['quote']['minLength']==12
