from copy import deepcopy

import pytest

from maintidoc.assistant.calculations import evaluate, presentation
from maintidoc.assistant.grounding import apply_review, normalized, validate_answer
from maintidoc.ingestion.model import IngestionError


def evidence(label, text):
    return dict(evidence_id=f'S{label}', kind='text', element_id=f'passage-{label}',
                point_id=f'point-{label}', vector_sha256='c'*64, page=label,
                document_id=f'document-{label}', version='v1', text=text)


@pytest.fixture
def comparison():
    sources = [evidence(1, 'Pression en service de la cuve nord : 4,8 bar.'),
               evidence(2, 'Pression en service de la cuve sud : 3,2 bar.')]
    claims = [dict(statement='La cuve nord est à 4,8 bar.', source_id='S1', quote=sources[0]['text']),
              dict(statement='La cuve sud est à 3,2 bar.', source_id='S2', quote=sources[1]['text'])]
    calculation = dict(operation='compare', operands=[dict(claim=0, literal='4,8 bar'),
                                                        dict(claim=1, literal='3,2 bar')])
    answer = dict(decision='answer', claims=claims, observations=[], hypotheses=[], clarification='',
                  photo_status='not_provided', calculation=calculation)
    return sources, answer


@pytest.mark.parametrize(('operation', 'expected', 'unit', 'rounded'), [
    ('compare', '1.6', 'bar', False), ('difference', '1.6', 'bar', False),
    ('sum', '8', 'bar', False), ('ratio', '1.5', '', False), ('percent_change', '50', '%', False),
])
def test_two_source_arithmetic(comparison, operation, expected, unit, rounded):
    sources, answer = comparison
    answer['calculation']['operation'] = operation
    assert validate_answer(answer, sources, generic_documentary=True) == answer
    result = evaluate(answer['calculation'], answer['claims'], normalize=normalized)
    assert (result['value'], result['unit'], result['rounded']) == (expected, unit, rounded)
    presented = presentation(answer, normalize=normalized)
    assert presented['source_ids'] == ['S1', 'S2']
    assert expected in presented['statement']
    if operation == 'compare':
        assert 'cuve nord' in presented['statement']


def test_verified_alternatives_can_be_displayed_with_clarification(comparison):
    from maintidoc.assistant.grounding import MORE_CONTEXT_REQUIRED

    sources, answer = comparison
    del answer['calculation']
    review = dict(supported=[True, True], contradiction=False, observations_supported=[], hypotheses_safe=[],
                  outside_documentary_role=False, photo_status='not_provided', answer_coverage='ambiguous')
    checked = apply_review(answer, review)
    assert checked['decision'] == 'clarify'
    assert checked['clarification'] == MORE_CONTEXT_REQUIRED
    assert checked['claims'] == answer['claims']
    assert validate_answer(checked, sources, generic_documentary=True) == checked
    with pytest.raises(IngestionError):
        validate_answer(checked, sources)


@pytest.mark.parametrize('fault', ['unbound_source', 'operand_not_in_quote', 'wrong_unit',
                                   'substring', 'repeat_claim', 'unit_omission', 'operation_injection'])
def test_unsupported_operations_fail_closed(comparison, fault):
    sources, answer = comparison
    first, second = answer['calculation']['operands']
    if fault == 'unbound_source':
        answer['claims'][1]['source_id'] = 'S3'
    elif fault == 'operand_not_in_quote':
        first['literal'] = '4,9 bar'
        answer['claims'][0]['statement'] = 'La cuve nord est à 4,9 bar.'
    elif fault == 'wrong_unit':
        second['literal'] = '3,2 V'
        sources[1]['text'] = 'Tension à la borne sud : 3,2 V.'
        answer['claims'][1].update(statement=sources[1]['text'], quote=sources[1]['text'])
    elif fault == 'substring':
        first['literal'] = '8 bar'
    elif fault == 'repeat_claim':
        second['claim'] = 0
    elif fault == 'unit_omission':
        first['literal'] = '4,8'
        second['literal'] = '3,2'
    else:
        answer['calculation']['operation'] = 'arbitrary_expression'
    with pytest.raises(IngestionError):
        validate_answer(answer, sources, generic_documentary=True)


def test_legacy_and_semantic_reviewer_boundaries(comparison):
    sources, answer = comparison
    with pytest.raises(IngestionError):
        validate_answer(answer, sources)
    review = dict(supported=[True, True], contradiction=False, observations_supported=[],
                  hypotheses_safe=[], outside_documentary_role=False, photo_status='not_provided')
    with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
        apply_review(answer, review)
    review['calculation_supported'] = True
    assert apply_review(answer, review) == answer
    negative = deepcopy(review)
    negative['supported'][1] = False
    with pytest.raises(IngestionError, match='UNSUPPORTED_CITATION'):
        apply_review(answer, negative)
