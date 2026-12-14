"""Library selection must preserve pinned versions and configured precedence."""
import os
import json
from io import StringIO
from pathlib import Path
import sys
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase1'))
import assistant_service as app
from maintidoc.assistant import worker as cuda_worker
from maintidoc.assistant.budget import Budget, scope
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.artifacts import private_execution


def distribution(root, name, version):
    folder = root / (name.replace('-', '_') + '-' + version + '.dist-info')
    folder.mkdir(parents=True)
    (folder / 'METADATA').write_text('Name: ' + name + '\nVersion: ' + version + '\n', encoding='utf-8')
    return str(root)


def test_selects_required_library_but_excludes_unrelated_app_packages(tmp_path):
    library = distribution(tmp_path / 'required', 'torchvision', '1.0')
    unrelated = distribution(tmp_path / 'unrelated', 'other', '1.0')
    assert app.worker_paths(os.pathsep.join([unrelated, library, library]), [('torchvision', '1.0')]) == [library]


def test_refuses_mismatched_first_distribution_instead_of_switching_versions(tmp_path):
    old = distribution(tmp_path / 'old', 'torchvision', '0.9')
    new = distribution(tmp_path / 'new', 'torchvision', '1.0')
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        app.worker_paths(os.pathsep.join([old, new]), [('torchvision', '1.0')])


def test_missing_required_library_fails_closed(tmp_path):
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        app.worker_paths(str(tmp_path), [('torchvision', '1.0')])


def test_hyphenated_distribution_name_and_configured_order_are_preserved(tmp_path):
    one = distribution(tmp_path / 'one', 'sentence-transformers', '1.0')
    two = distribution(tmp_path / 'two', 'pillow', '2.0')
    assert app.worker_paths(os.pathsep.join([two, one]), [('sentence-transformers', '1.0'), ('pillow', '2.0')]) == [two, one]


def gpu_fixture(monkeypatch, failures):
    attempts = []
    cleanup = []

    @contextmanager
    def lock(*args, **kwargs):
        attempts.append('entry')
        if failures:
            raise failures.pop(0)
        yield
        attempts.append('exit')

    monkeypatch.setattr(app, 'release_worker', lambda: cleanup.append('released'))
    monkeypatch.setattr(app.time, 'sleep', lambda _: None)
    return SimpleNamespace(ingestion=SimpleNamespace(database=SimpleNamespace(lock=lock))), attempts, cleanup


def test_gpu_connection_timeout_retries_before_body_only(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [app.psycopg.errors.ConnectionTimeout('temporary')])
    body = []
    with app.gpu_session(index):
        body.append('once')
    assert attempts == ['entry', 'entry', 'exit'] and body == ['once'] and cleanup == []


def test_gpu_connection_timeout_stops_after_three_attempts(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [app.psycopg.errors.ConnectionTimeout('temporary') for _ in range(3)])
    with pytest.raises(app.psycopg.errors.ConnectionTimeout):
        with app.gpu_session(index):
            pytest.fail('No body may run without a lock')
    assert attempts == ['entry'] * 3 and cleanup == []


def test_gpu_access_denial_never_retried(monkeypatch):
    index, attempts, _ = gpu_fixture(monkeypatch, [IngestionError('ACCESS_DENIED')])
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        with app.gpu_session(index):
            pytest.fail('Denied access')
    assert attempts == ['entry']


def test_gpu_body_connection_error_never_replays_work(monkeypatch):
    index, attempts, cleanup = gpu_fixture(monkeypatch, [])
    with pytest.raises(app.psycopg.errors.ConnectionTimeout):
        with app.gpu_session(index):
            raise app.psycopg.errors.ConnectionTimeout('after entry')
    assert attempts == ['entry'] and cleanup == []


def test_worker_reused_then_replaced_after_failure_without_replay(monkeypatch, tmp_path):
    @contextmanager
    def lock(*args, **kwargs):
        yield

    from maintidoc.assistant.worker_manager import WorkerManager

    monkeypatch.setattr(
        app, 'CPU_MANAGER',
        WorkerManager(lambda profile: app.WorkerClient(profile))
    )
    monkeypatch.setattr(
        app, 'CUDA_MANAGER',
        WorkerManager(lambda profile: app.WorkerClient(profile))
    )
    index = SimpleNamespace(config=SimpleNamespace(runtime_versions=()), _assistant_model_stamp='verified',
                            ingestion=SimpleNamespace(database=SimpleNamespace(lock=lock),
                                config=SimpleNamespace(worker_python='python', worker_pythonpath='runtime')))
    clients = []

    class Client:
        def __init__(self, profile):
            self.profile = profile
            self.process = SimpleNamespace(poll=lambda: None)
            self.used = False
            self.runtime = {}
            self.calls = []
            self.closed = False
            clients.append(self)

        def close(self):
            self.closed = True

        def call(self, payload):
            self.calls.append(payload['question'])
            if payload['question'] == 'fail':
                return dict(error='ENCODING_FAILED')
            return dict(execution={}, text=[len(payload['question'])])

    monkeypatch.setattr(app, 'WorkerClient', Client)
    budget = Budget()
    try:
        with scope(budget), private_execution():
            with app.gpu_session(index):
                first = app.worker(index, tmp_path, 'query', question='first')
            with app.gpu_session(index):
                warm = app.worker(index, tmp_path, 'query', question='next')
            assert first['execution']['worker_reused'] is False
            assert warm['execution']['worker_reused'] is True
            assert warm['text'] != first['text']
            with app.gpu_session(index), pytest.raises(IngestionError, match='ENCODING_FAILED'):
                app.worker(index, tmp_path, 'query', question='fail')
            assert app.CUDA_MANAGER._client is None and clients[0].closed
            with app.gpu_session(index):
                recovered = app.worker(index, tmp_path, 'query', question='after')
            assert recovered['execution']['worker_reused'] is False
        assert [client.calls for client in clients] == [['first', 'next', 'fail'], ['after']]
        assert budget.model == 4
        assert not list(tmp_path.iterdir())
        with app.gpu_session(index):
            result = app.worker(index, tmp_path, 'query', question='public')
        assert result['execution']['worker_reused'] is False and clients[1].closed
    finally:
        app.release_worker()


def test_model_asset_identity_changes_for_processor_and_runtime(monkeypatch, tmp_path):
    monkeypatch.setattr(cuda_worker, 'MODEL_ROOT', tmp_path)
    snapshot = tmp_path / 'clip'
    snapshot.mkdir()
    config = snapshot / 'preprocessor_config.json'
    config.write_text('{}', encoding='utf-8')
    payload = dict(model_stamp='verified', versions={'torch': 'one'}, paths={'clip': str(snapshot)})
    original = cuda_worker.model_identity(payload)
    assert original != cuda_worker.model_identity(dict(payload, versions={'torch': 'two'}))
    config.write_text('{"size": 224}', encoding='utf-8')
    assert original != cuda_worker.model_identity(payload)


def test_cache_reuses_clip_processor_and_replaces_it_on_asset_change(monkeypatch, tmp_path):
    monkeypatch.setattr(cuda_worker, 'MODEL_ROOT', tmp_path)
    monkeypatch.setattr(cuda_worker, 'GPU_LOCK', tmp_path / 'gpu.lock')
    monkeypatch.setattr(cuda_worker, 'CACHE', {})
    monkeypatch.setattr(cuda_worker, 'STAMP', None)
    snapshot = tmp_path / 'clip'
    snapshot.mkdir()
    config = snapshot / 'preprocessor_config.json'
    config.write_text('{}', encoding='utf-8')
    loads = []

    class Device:
        def __getattr__(self, name):
            return lambda *args: 'fake CUDA' if name == 'get_device_name' else True

    def load(kind, paths):
        loads.append(kind)
        return object()

    def infer(payload, torch, measurements):
        cuda_worker.asset('clip_processor', payload['paths'], measurements)
        cuda_worker.asset('clip', payload['paths'], measurements)
        return dict(visual_photo=[1.0])

    monkeypatch.setitem(sys.modules, 'torch', SimpleNamespace(cuda=Device(), manual_seed=lambda _: None))
    monkeypatch.setattr(cuda_worker, 'load_asset', load)
    monkeypatch.setattr(cuda_worker, 'infer', infer)
    payload = dict(model_stamp='verified', versions={}, paths={'clip': str(snapshot)})
    cold = cuda_worker.run(payload)['execution']
    warm = cuda_worker.run(payload)['execution']
    assert cold['cache_misses'] == warm['cache_hits'] == ['clip_processor', 'clip']
    assert warm['model_loading_seconds'] == warm['processor_loading_seconds'] == 0
    config.write_text('{"size": 224}', encoding='utf-8')
    changed = cuda_worker.run(payload)['execution']
    assert changed['cache_invalidated'] and changed['cache_misses'] == cold['cache_misses']
    assert loads == cold['cache_misses'] * 2


def test_worker_replies_are_correlated_and_failed_process_stops(monkeypatch):
    received = []

    def run(payload):
        received.append(payload)
        return dict(error='ENCODING_FAILED') if payload == 'fail' else dict(execution={})

    monkeypatch.setattr(cuda_worker, 'guarded', run)
    stdin = StringIO('\n'.join(json.dumps(dict(request_id=str(i), payload=payload))
                               for i, payload in enumerate(['one', 'fail', 'never'])))
    stdout = StringIO()
    cuda_worker.serve(stdin, stdout)
    replies = [json.loads(line) for line in stdout.getvalue().splitlines()]
    assert [reply['request_id'] for reply in replies] == ['0', '1']
    assert received == ['one', 'fail']


def test_worker_client_rejects_stale_reply_on_real_pipe(monkeypatch):
    command = """
import json
import sys
from itertools import count
for i, line in zip(count(), sys.stdin):
    envelope = json.loads(line)
    print(json.dumps({'request_id': envelope['request_id'] if i == 0 else 'stale',
                      'result': {'execution': {}, 'text': [i]}}), flush=True)
"""
    spawn = app.subprocess.Popen
    monkeypatch.setattr(app, 'worker_paths', lambda *args: [])
    monkeypatch.setattr(app.subprocess, 'Popen',
                        lambda _, **kwargs: spawn([sys.executable, '-u', '-c', command], **kwargs))
    client = app.WorkerClient((sys.executable, '', (), True))
    try:
        assert client.call({'question': 'one'})['text'] == [0]
        with app.capture_worker_diagnostic() as captured, pytest.raises(IngestionError, match='ENCODING_FAILED'):
            client.call({'question': 'two'})
        assert captured == [dict(operation='correlate_reply', exception_class='IngestionError',
                                 code='ENCODING_FAILED')]
    finally:
        client.close()
    assert client.process.poll() is not None
    assert client.process.stdout.closed and client.process.stdin.closed


def test_worker_failure_keeps_operation_and_exception_class_without_backend_message(monkeypatch):
    @contextmanager
    def active(*args):
        def encode(*args, **kwargs):
            raise AttributeError('private query and local credential')

        yield SimpleNamespace(encode=encode)

    monkeypatch.setattr(cuda_worker, 'active_model', active)
    result = cuda_worker.guarded_infer(dict(phase='query', paths={}, question='private query'), None, {})
    assert result == dict(error='ENCODING_FAILED', diagnostic=dict(
        operation='bge_encode', exception_class='AttributeError', code='ENCODING_FAILED'))


def test_worker_uses_public_sentence_transformers_inference_apis(monkeypatch):
    calls = []

    def encode(text, **options):
        calls.append(('encode', text, options))
        return SimpleNamespace(tolist=lambda: [1.0])

    def predict(pairs, **options):
        calls.append(('predict', pairs, options))
        return [0.8]

    @contextmanager
    def active(*args):
        yield SimpleNamespace(encode=encode, predict=predict)

    monkeypatch.setattr(cuda_worker, 'active_model', active)
    torch = SimpleNamespace(cuda=SimpleNamespace(synchronize=lambda: None))
    timing = {'inference_api_seconds': 0.0}
    assert cuda_worker.infer(dict(phase='query', paths={}, question='query', visual_query='image'), torch, timing) == {
        'text': [1.0], 'visual_text': [1.0]}
    assert cuda_worker.infer(dict(phase='rerank', paths={}, question='query', texts=['passage']), torch, timing) == {
        'scores': [0.8]}
    assert calls == [
        ('encode', 'query', {'normalize_embeddings': True}),
        ('encode', 'image', {'normalize_embeddings': True}),
        ('predict', [('query', 'passage')], {'batch_size': 4}),
    ]


@pytest.fixture
def s4_pilot(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / 'scripts/phase6'))
    import run_s4_pilot

    return run_s4_pilot


def test_lifecycle_trial_persists_first_failed_case_and_skips_remaining_cases(s4_pilot, monkeypatch, tmp_path):
    from maintidoc.assistant import live_workflow
    from maintidoc.observability import span

    requests = []

    def ask(document, question, **kwargs):
        requests.append(question)
        with span('retrieval.encode'):
            app.report_worker_failure('bge_encode', 'AttributeError', 'ENCODING_FAILED')
            raise IngestionError('STAGE_FAILED')

    monkeypatch.setattr(live_workflow, 'ask_workflow', ask)
    cases = s4_pilot.CASES[:2]
    report = s4_pilot.run_live(cases, tmp_path, verify=lambda row: None)
    assert requests == [cases[0]['question']]
    assert report['status'] == 'PILOT_WITH_FAILURES'
    failed = json.loads((tmp_path / 'text-searchline-text_only.json').read_bytes())
    assert failed['error'] == 'STAGE_FAILED'
    assert failed['worker_diagnostic'] == dict(
        operation='bge_encode', exception_class='AttributeError', code='ENCODING_FAILED')
    diagnostic = (tmp_path / 'diagnostics-text-searchline-text_only.json').read_text(encoding='utf-8')
    safe = json.loads(diagnostic)
    assert safe["trace"]["stages"][0]["operation"] == "retrieval.encode"
    assert safe["trace"]["stages"][0]["status"] == "error"
    assert cases[0]["question"] not in diagnostic
    assert not list(tmp_path.glob("private-*"))
    assert not (tmp_path / 'text-honeywell-text_only.json').exists()


@pytest.mark.parametrize('smoke_ok', [False, True])
def test_lifecycle_benchmark_stops_after_first_failure(s4_pilot, monkeypatch, tmp_path, smoke_ok):
    smoke = {'status': 'PILOT_COMPLETE' if smoke_ok else 'PILOT_WITH_FAILURES'}
    monkeypatch.setattr(s4_pilot, 'lifecycle_smoke', lambda *args: smoke)
    baseline = tmp_path / 'baseline'
    baseline.mkdir()
    (baseline / 'review.json').write_text('{"results": []}', encoding='utf-8')
    monkeypatch.setattr(s4_pilot, 'ROOT', tmp_path)
    monkeypatch.setattr(s4_pilot, 'LIFECYCLE_BASELINE', baseline)
    runs = []

    def fail(cases, folder, **kwargs):
        runs.append(folder.name)
        return {'status': 'PILOT_WITH_FAILURES', 'results': [{'status': 'FAILED'}]}

    monkeypatch.setattr(s4_pilot, 'run_live', fail)
    report = s4_pilot.lifecycle_benchmark([], tmp_path, repetitions=3)
    assert report['status'] == ('BENCHMARK_WITH_FAILURES' if smoke_ok else 'BENCHMARK_BLOCKED')
    assert runs == (['cold-1'] if smoke_ok else [])
    assert len(report['trials']) == len(runs)


@pytest.mark.parametrize('fail', [False, True])
def test_quick_lifecycle_runs_identical_fixtures_and_saves_each_trial(s4_pilot, monkeypatch, tmp_path, fail):
    from maintidoc.assistant.budget import charge
    from maintidoc.security.documents import ScopedApp

    (tmp_path / 'fixture.png').write_bytes(b'fixture')
    monkeypatch.setattr(s4_pilot, 'ROOT', tmp_path)
    cases = [
        dict(id='text-searchline', source_sha256='source', question='question'),
        dict(id='visual-honeywell', image='fixture.png', question='image question'),
    ]
    index = SimpleNamespace(
        config=SimpleNamespace(manifest=lambda: {'models': {}}),
        _active=lambda *_: ({'manifest': {'models': {'models': {}}}}, None),
    )
    monkeypatch.setattr(ScopedApp, 'documents', lambda _: [{'sha256': 'source'}])
    monkeypatch.setattr(ScopedApp, 'ready_service', lambda *_: index)
    monkeypatch.setattr(app, 'state', lambda _: {'status': 'INDEXED', 'index_id': 'index'})
    monkeypatch.setattr(app, 'release_worker', lambda: None)

    @contextmanager
    def lock(_):
        yield

    monkeypatch.setattr(app, 'gpu_session', lock)
    calls = []

    def worker(_, folder, phase, **values):
        assert (tmp_path / 'cold.json').exists() == (len(calls) >= 2)
        reused = bool(calls)
        warm = len(calls) >= 2
        calls.append((phase, values))
        if fail:
            raise IngestionError('ENCODING_FAILED')
        charge('model', phase)
        assets = ['bge', 'clip_text', 'clip_processor', 'clip'] if phase == 'query' else ['reranker']
        execution = dict(placement='cuda', device='TEST_GPU', cpu_fallback=False,
                         worker_reused=reused, cache_hits=assets if warm else [],
                         cache_misses=[] if warm else assets, model_loading_seconds=0,
                         processor_loading_seconds=0, h2d_seconds=0, d2h_seconds=0,
                         inference_api_seconds=0, total_seconds=0)
        return dict(execution=execution, text=[1.] + [0.] * 1023, visual_text=[1.] + [0.] * 511,
                    visual_photo=[1.] + [0.] * 511, scores=[0.2, 0.1])

    monkeypatch.setattr(app, 'worker', worker)
    report = s4_pilot.lifecycle_quick(cases, tmp_path)
    assert (tmp_path / 'cold.json').exists()
    assert (tmp_path / 'warm.json').exists() == (not fail)
    assert report['status'] == ('BENCHMARK_WITH_FAILURES' if fail else 'BENCHMARK_COMPLETE')
    assert len(calls) == (1 if fail else 4)
    if not fail:
        assert calls[:2] == calls[2:]
