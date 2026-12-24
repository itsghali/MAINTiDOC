"""Exercise application routing, residency and expiry without loading weights."""
from contextlib import nullcontext
from types import SimpleNamespace

import filelock
import pytest

from test_corpus import app, corpus, initial, world
from test_live_workflow import runtime, ask_workflow
from maintidoc.assistant.budget import Budget, scope
from maintidoc.assistant.cpu_worker import rerank_texts
from maintidoc.assistant.worker_manager import WorkerManager
from maintidoc.ingestion.model import IngestionError


@pytest.mark.parametrize('visual,placement', [('', 'cpu_fp32'), ('diagram', 'cuda')])
def test_corpus_explicit_routing(world, monkeypatch, visual, placement):
    sources, result = initial(world)
    original = app.worker
    calls = []
    monkeypatch.setattr(app, 'cuda_handoff', lambda: calls.append('handoff'))

    def worker(index, folder, phase, **values):
        calls.append((phase, values['worker_placement']))
        return original(index, folder, phase, **values)

    monkeypatch.setattr(app, 'worker', worker)
    value, _ = corpus.prepare(app, sources, result, 'RTC Fault', visual, None,
                              3, 0, 4096, world.root, lambda _: None)
    assert calls == (['handoff'] if visual else []) + [('query', placement), ('rerank', placement)]
    assert value['execution']['timings']['context_seconds'] >= 0


@pytest.mark.parametrize("enabled", [True, False])
def test_candidate_loads_qwen_before_cpu_query(world, monkeypatch, enabled):
    sources, result = initial(world)
    monkeypatch.setattr(app, 'CANDIDATE_RETRIEVAL', True)
    monkeypatch.setattr(app, 'QWEN_FIRST', enabled)

    def prime(context, *, reauthorize):
        assert context == 4096
        reauthorize()
        world.events.append('qwen-prime')

    monkeypatch.setattr(app, 'prime_qwen_before_cpu', prime)
    monkeypatch.setattr(corpus, 'search', lambda index, subject, iid, question, encoded, transport, settings=None:
                        dict(candidates=[index.record], policy_revision=1, trace={}))
    corpus.prepare(app, sources, result, 'RTC Fault', '', None, 3, 0, 4096, world.root, lambda _: None)
    assert ('qwen-prime' in world.events) is enabled
    if enabled:
        assert world.events.index('qwen-prime') < world.events.index('query') < world.events.index('rerank')


def test_early_qwen_respects_authorization_and_warm_residency(monkeypatch):
    calls = []
    state = {'resident': False}
    monkeypatch.setattr(filelock, 'FileLock', lambda *a, **k: nullcontext())
    monkeypatch.setattr(app, 'qwen_ready', lambda *a, **k: state['resident'])
    monkeypatch.setattr(app, 'ensure_ollama', lambda: calls.append('ensure'))
    monkeypatch.setattr(app, 'prepare_qwen', lambda _: state.update(resident=True) or calls.append('prepare'))

    def denied():
        raise IngestionError('ACCESS_DENIED')

    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        app.prime_qwen_before_cpu(4096, reauthorize=denied)
    assert calls == []
    app.prime_qwen_before_cpu(4096, reauthorize=lambda: calls.append('authorize'))
    app.prime_qwen_before_cpu(4096)
    assert calls == ['authorize', 'ensure', 'prepare']


def test_corpus_over_cpu_bound_reauthorizes_after_handoff(world, monkeypatch):
    from copy import deepcopy
    sources, result = initial(world)
    original = corpus.search

    def many(*args):
        found = original(*args)
        rows = [deepcopy(found['candidates'][0]) for _ in range(51)]
        for i, record in enumerate(rows):
            record.id += str(i)
        return dict(found, candidates=rows)

    def revoke():
        world.controls[world.docs[0]['sha256']]['denied'] = True

    monkeypatch.setattr(corpus, 'search', many)
    monkeypatch.setattr(app, 'cuda_handoff', revoke)
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        corpus.prepare(app, sources, result, 'RTC Fault', '', None, 3, 0, 4096,
                       world.root, lambda _: None)
    assert 'rerank' not in world.events


def test_multi_index_rerank_bounded_order_and_single_charge(tmp_path, monkeypatch):
    texts = [str(n) for n in range(60)]
    calls = []

    class Client:
        used = False
        runtime = {}

        def __init__(self, profile):
            self.profile = profile

        def close(self):
            pass

        def call(self, payload):
            calls.append(payload)
            return dict(scores=[float(t) for t in rerank_texts(payload)],
                        execution=dict(placement='cpu_fp32', device='cpu', cpu_fallback=False))

    manager = WorkerManager(Client)
    monkeypatch.setattr(app, 'CPU_MANAGER', manager)
    config = SimpleNamespace(worker_python='test', worker_pythonpath='test')
    index = SimpleNamespace(config=SimpleNamespace(runtime_versions=()),
                            ingestion=SimpleNamespace(config=config), _assistant_model_stamp='test')
    budget = Budget()
    with scope(budget):
        value = app.worker(index, tmp_path, 'rerank', worker_placement='cpu_fp32',
                           question='Q', texts=texts)
        with pytest.raises(IngestionError, match='RESOURCE_LIMIT'):
            app.worker(index, tmp_path, 'rerank', worker_placement='cpu_fp32',
                       question='Q', texts=texts * 2)
    manager.lifecycle.close()
    assert budget.model == 1 and len(calls) == 1
    assert list(map(len, calls[0]['text_groups'])) == [25, 25, 10]
    assert value['scores'] == list(range(60))


@pytest.mark.parametrize('groups', [[['a']], [['a'], ['']], [['a']] * 5, [['a'], ['b'] * 26]])
def test_rerank_groups_fail_closed(groups):
    with pytest.raises(ValueError):
        rerank_texts(dict(text_groups=groups))


def test_native_residency_reuse_and_context_change(monkeypatch):
    calls = []

    def fake(base, path, body=None):
        assert base == 'http://127.0.0.1:11435'
        if path == '/api/ps':
            return dict(models=[dict(name=app.MODEL, size=42, size_vram=42, context_length=4096)])
        calls.append(body)
        return dict(load_duration=120)

    monkeypatch.setattr(app, 'api', fake)
    assert app.prepare_qwen(4096)['reused']
    assert not calls
    assert app.prepare_qwen(6144)['load_duration'] == 120
    assert len(calls) == 1 and calls[0]['keep_alive'] == '5m'
    assert calls[0]['options'] == dict(num_gpu=99, num_ctx=6144)


def test_live_success_retains_qwen_and_failure_does_not_mask_error(runtime, monkeypatch):
    calls = []

    def failed_cleanup():
        calls.append('retire')
        raise IngestionError('MODEL_UNAVAILABLE')

    def fail(*args, **kwargs):
        raise IngestionError('ACCESS_DENIED')

    monkeypatch.setattr(app, 'unload_qwen', failed_cleanup)
    ask_workflow(runtime, 'Voltage?', documentary_only=True)
    assert not calls
    monkeypatch.setattr(app, 'generate', fail)
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        ask_workflow(runtime, 'Voltage?', documentary_only=True)
    assert calls == ['retire']


def test_request_suspends_idle_until_last_owner_returns():
    timers, closed = [], []

    def timer(seconds, callback):
        assert seconds == 300
        timers.append(callback)
        return SimpleNamespace(start=lambda: None, cancel=lambda: None)

    manager = WorkerManager(
        # WorkerManager client contract: idle release checks process.poll() for process death.
        lambda p: SimpleNamespace(profile=p, process=SimpleNamespace(poll=lambda: None),
                                  close=lambda: closed.append(p)),
        timer_factory=timer)
    with manager.lifecycle.request():
        with manager.session('cpu'):
            pass
        with manager.lifecycle.request():
            pass
        assert not timers
    with manager.lifecycle.request():
        timers[0]()
        assert not closed
    timers[1]()
    assert closed == ['cpu']


def test_startup_only_after_index_admission_and_under_locks(monkeypatch):
    import manual_processing
    calls = []
    monkeypatch.setattr(manual_processing, 'documents', lambda: [{}])
    monkeypatch.setattr(app, 'state', lambda _: None)
    with pytest.raises(IngestionError, match='DOCUMENT_NOT_INDEXED'):
        app.prewarm_local()
    index = SimpleNamespace(
        config=SimpleNamespace(manifest=lambda: dict(models={})),
        _active=lambda *_: (dict(manifest=dict(models=dict(models={}))), None))
    monkeypatch.setattr(app, 'state', lambda _: dict(status='INDEXED', index_id='test'))
    monkeypatch.setattr(app, 'ready_service', lambda _: index)
    monkeypatch.setattr(app, 'gpu_session', lambda _: calls.append('database') or nullcontext())
    monkeypatch.setattr(filelock, 'FileLock', lambda *a, **k: calls.append('file') or nullcontext())
    monkeypatch.setattr(app, 'worker', lambda i, f, phase, **kw: calls.append((phase, kw['worker_placement'])))
    monkeypatch.setattr(app, 'QWEN_FIRST', True)
    state = {'resident': False}
    monkeypatch.setattr(app, 'qwen_ready', lambda *a, **k: state['resident'])
    monkeypatch.setattr(app, 'ensure_ollama', lambda: calls.append('server'))
    monkeypatch.setattr(app, 'prepare_qwen', lambda ctx: state.update(resident=True) or calls.append(ctx))
    assert app.prewarm_local() >= 0
    assert calls == ['database', 'file', 'server', 4096, ('query', 'cpu_fp32'), ('rerank', 'cpu_fp32'), 'file', 'server']


def test_resident_qwen_can_reset_its_idle_window_without_model_input(monkeypatch):
    calls = []
    monkeypatch.setattr(app, 'qwen_ready', lambda *_: True)
    monkeypatch.setattr(app, 'gpu_residency', lambda: [])
    monkeypatch.setattr(app, 'api', lambda base, path, body: calls.append((path, body)) or {})
    measurement = app.prepare_qwen(4096,keep_alive='5m',renew=True)
    assert measurement['reused'] is True
    assert calls == [('/api/generate', dict(model=app.MODEL,keep_alive='5m',options=dict(num_ctx=4096,num_gpu=99)))]
