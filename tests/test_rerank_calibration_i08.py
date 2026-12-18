from types import SimpleNamespace
import pytest
from maintidoc.config import get_rerank_batch_size, RERANK_BATCH_VARIABLE, subprocess_configuration_stamp
from maintidoc.assistant.cpu_worker import predict_rerank_scores, validate_payload
from maintidoc.assistant.rerank_calibration import choose, equivalent


@pytest.mark.parametrize('batch', [2, 4, 8])
def test_config_and_prediction_preserve_original_order(batch):
    assert get_rerank_batch_size({RERANK_BATCH_VARIABLE: str(batch)}) == batch
    def predict(pairs, *, batch_size):
        assert batch_size == batch
        assert pairs == [('q', 'x'), ('q', 'xxx'), ('q', 'xxxxx')]
        return [1., 3., 5.]
    assert predict_rerank_scores(SimpleNamespace(predict=predict), 'q', ['xxxxx', 'x', 'xxx'], batch_size=batch) == [5., 1., 3.]


@pytest.mark.parametrize('bad', ['0', '3', '16', '', ' 4', 4, True])
def test_invalid_batch_rejected(bad):
    with pytest.raises(ValueError):
        get_rerank_batch_size({RERANK_BATCH_VARIABLE: bad})


def test_default_and_worker_stamp(tmp_path):
    env = {'MAINTIDOC_MODEL_ROOT': str(tmp_path)}
    assert get_rerank_batch_size({}) == 4
    assert subprocess_configuration_stamp(env) != subprocess_configuration_stamp(dict(env, MAINTIDOC_RERANK_BATCH_SIZE='2'))


@pytest.mark.parametrize('phase,batch', [('query', 4), ('rerank', True), ('rerank', 5)])
def test_probe_override_rejected_outside_contract(phase, batch):
    with pytest.raises(ValueError):
        validate_payload(dict(phase=phase, question='q', texts=['x'], rerank_batch_size=batch))


def test_equivalence_requires_full_rank_and_numeric_agreement():
    assert equivalent([3., 2., 1.], [3.0001, 2., 1.])
    assert not equivalent([3., 2., 1.], [3., 1., 2.])
    assert not equivalent([3., 2., 1.], [3.2, 2., 1.])
    assert not equivalent([3., 2., 1.], [3., float('nan'), 1.])
    assert not equivalent([3., 2.], [3.])


def rows():
    return [dict(case=case, repeat=repeat, batch=batch, seconds={2:0.8,4:1.,8:1.2}[batch], scores=[3.,2.,1.])
            for case in ['a','b'] for repeat in range(2) for batch in [2,4,8]]


def test_select_measured_equivalent_gain():
    selected, summary = choose(rows(), expected_cases=['a','b'])
    assert selected == 2 and summary['2']['equivalent']


def test_reject_changed_order_and_keep_default():
    r = rows(); r[0]['scores'] = [3.,1.,2.]
    assert choose(r, expected_cases=['a','b'])[0] == 4


def test_reject_worst_case_regression():
    r = rows(); r[0]['seconds'] = 1.2
    assert choose(r, expected_cases=['a','b'])[0] == 4


def test_reject_incomplete_or_unstable_baseline():
    r = rows()
    with pytest.raises(ValueError, match='INCOMPLETE'):
        choose(r[:-1], expected_cases=['a','b'])
    next(item for item in r if item['batch']==4 and item['repeat']==1)['scores'] = [3.,1.,2.]
    with pytest.raises(ValueError, match='UNSTABLE'):
        choose(r, expected_cases=['a','b'])
