from copy import deepcopy
from types import SimpleNamespace
import pytest
from maintidoc.assistant.decision_recovery import eligible, choose_reconsidered
from maintidoc.assistant.grounding import safe_response, NO_SUPPORT, NO_DOCUMENTED_FACT, CONFLICT, OUT_OF_ROLE

SOURCE=dict(evidence_id='S1',kind='text',element_id='e1',point_id='p1',vector_sha256='a'*64,
            page=1,document_id='test',version='v1',text='The nominal pressure is 23 bar.')
ANSWER=dict(decision='answer',claims=[dict(statement='The nominal pressure is 23 bar.',source_id='S1',
            quote=SOURCE['text'])],observations=[],hypotheses=[],clarification='',photo_status='not_provided')

def gate(value=None, **changes):
    args=dict(value=safe_response(NO_SUPPORT) if value is None else value,evidence=[SOURCE],attachments=[],
              has_photo=False,generic=True,candidate_only=True,chat_calls=1,budget=SimpleNamespace(model=4))
    args.update(changes)
    return eligible(**args)

@pytest.mark.parametrize('reason',[NO_SUPPORT,NO_DOCUMENTED_FACT])
def test_recover_ordinary_nonanswer(reason,monkeypatch):
    assert not gate(safe_response(reason))
    monkeypatch.setenv('MAINTIDOC_DECISION_RECOVERY','1')
    assert gate(safe_response(reason))

@pytest.mark.parametrize('changes',[dict(generic=False),dict(candidate_only=False),dict(has_photo=True),
    dict(attachments=[('S2',b'image')]),dict(evidence=[]),dict(budget=None),
    dict(budget=SimpleNamespace(model=5)),dict(chat_calls=2)])
def test_no_recovery_outside_scope(changes,monkeypatch):
    monkeypatch.setenv('MAINTIDOC_DECISION_RECOVERY','1')
    assert not gate(**changes)

@pytest.mark.parametrize('reason',[CONFLICT,OUT_OF_ROLE])
def test_preserve_protective_decisions(reason,monkeypatch):
    monkeypatch.setenv('MAINTIDOC_DECISION_RECOVERY','1')
    assert not gate(safe_response(reason))

def test_answer_not_retried():
    assert not gate(ANSWER)

def test_candidate_requires_valid_original_citation():
    original=safe_response(NO_DOCUMENTED_FACT)
    assert choose_reconsidered(original,ANSWER,[SOURCE])==(ANSWER,'answer_candidate')
    invalid=deepcopy(ANSWER);invalid['claims'][0]['quote']='Invented unsupported quotation.'
    assert choose_reconsidered(original,invalid,[SOURCE])==(original,'rejected')

def test_no_fabricated_claim_for_nonanswer():
    original=safe_response(NO_SUPPORT);next_value=safe_response(NO_DOCUMENTED_FACT)
    assert choose_reconsidered(original,next_value,[SOURCE])==(next_value,'nonanswer')
