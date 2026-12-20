import pytest

from maintidoc.assistant.r2_claim_verification import (
    complete_quotes, eligible, may_repair, supported_answer,
)
from maintidoc.ingestion.model import IngestionError


def item(text, **overrides):
    return dict(dict(evidence_id='S1', kind='text', element_id='e1', point_id='p1',
                     vector_sha256='a'*64, page=3, document_id='manual', version='v1', text=text), **overrides)


def answer(*quotes):
    return dict(decision='answer', claims=[dict(statement='A documentary fact', source_id='S1', quote=q)
                                          for q in quotes], observations=[], hypotheses=[],
                clarification='', photo_status='not_provided')


def review(*supports, coverage='complete', **overrides):
    return dict(dict(supported=list(supports), answer_coverage=coverage, contradiction=False,
                     outside_documentary_role=False, observations_supported=[], hypotheses_safe=[],
                     photo_status='not_provided'), **overrides)


def test_completes_a_unique_literal_sentence_with_negation():
    source = item('Description. An accessory is not included. Read the instructions.')
    value = answer('An accessory is')
    result = complete_quotes(value, [source])
    assert result['claims'][0]['quote'] == 'An accessory is not included.'
    assert value['claims'][0]['quote'] == 'An accessory is'


def test_completes_one_table_row_without_copying_the_next_row():
    source = item('Item | Status\nBackup unit | Not included\nPrimary unit | Included')
    assert complete_quotes(answer('Backup unit | Not'), [source])['claims'][0]['quote'] == 'Backup unit | Not included'


def test_does_not_select_an_arbitrary_occurrence_or_other_source():
    excerpt = 'The display shows'
    first = item(f'{excerpt} A. {excerpt} B.')
    second = item(f'{excerpt} C.', evidence_id='S2', element_id='e2', point_id='p2')
    assert complete_quotes(answer(excerpt), [first, second]) == answer(excerpt)
    with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
        complete_quotes(answer('An absent sentence.'), [first, second])


def test_exact_supported_subset_is_retained_only_when_complete():
    candidate = answer('The table states X.', 'The table states Y.')
    kept, outcome = supported_answer(candidate, review(True, False))
    assert outcome == 'complete'
    assert kept['claims'] == candidate['claims'][:1]
    assert supported_answer(candidate, review(True, False, coverage='partial')) == (None, 'partial')
    assert supported_answer(candidate, review(True, False, coverage='unrelated')) == (None, 'unrelated')


def test_never_retries_conflict_or_role_denial_and_respects_budget():
    for field in ('outside_documentary_role', 'contradiction'):
        assert supported_answer(answer('The table states X.'), review(True, **{field: True})) == (None, 'blocked')
    assert not may_repair('blocked', 4)
    assert may_repair('partial', 4)
    assert not may_repair('partial', 5)


def test_malformed_support_refused_and_visual_is_excluded():
    with pytest.raises(IngestionError, match='INVALID_RESPONSE'):
        supported_answer(answer('The table states X.'), review())
    assert not eligible([item('', kind='visual')], [], False)
    assert not eligible([item('Some evidence.')], ['attachment'], False)
    assert not eligible([item('Some evidence.')], [], True)
    assert not eligible([item('Some evidence.')], [], False, generic=True)


def test_caption_companion_selects_matching_prose_from_same_revision_and_page():
    from types import SimpleNamespace
    from maintidoc.assistant.context import caption_companion_id

    caption = item("Diagram 1: optical receiver and isolation controls", generation_id="g")
    question = "Where are the isolation controls on the optical receiver?"
    text = ("The optical receiver isolation controls are mounted inside the left access panel. "
            "They can be identified by their blue markings.")
    fact = dict(caption, element_id="body", text=text, element_type="paragraph")
    wrong_version = dict(fact, element_id="other", version="v2")
    wrong_page = dict(fact, element_id="later", page=4)
    label = dict(fact, element_id="label", text="Optical receiver isolation controls")
    anchor = SimpleNamespace(payload=caption)
    assert caption_companion_id(anchor, [wrong_version,wrong_page,label], question, set()) is None
    assert caption_companion_id(anchor, [wrong_version,wrong_page,label,fact], question, set()) == "body"
    assert caption_companion_id(anchor, [fact], question, {"body"}) is None
    assert caption_companion_id(SimpleNamespace(payload=fact), [caption], question, set()) is None


def test_strict_documentary_result_is_validated_in_the_graph():
    from dataclasses import replace
    from maintidoc.assistant.orchestration import Ports, StrictDocumentaryResult, build_graph

    evidence = item('The table states X.')
    value = answer('The table states X.')
    bad = answer('The table states Y.')
    ports = Ports(authorize=lambda r: True, assess=lambda r: 'ready',
                  retrieve=lambda r: [evidence], get_equipment_history=lambda r: {},
                  generate=lambda r,e: value,
                  review=lambda r,a,e: StrictDocumentaryResult(value))
    request = dict(user_id='TEST_ONLY', groups=['maintenance'], query='Which value?', equipment_id='TEST_ONLY')
    result = build_graph(ports, documentary_only=True).invoke(dict(request=request), {"configurable": {"thread_id": "r2-test-only"}})
    assert result['answer'] == value and result['mcp_calls'] == 0
    result = build_graph(replace(ports,review=lambda r,a,e: StrictDocumentaryResult(bad)),
                         documentary_only=True).invoke(dict(request=request), {"configurable": {"thread_id": "r2-test-only"}})
    assert result['error_code'] == 'UNSUPPORTED_CITATION'
