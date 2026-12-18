import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from maintidoc.assistant import asset_diagnostics, worker
from maintidoc.ingestion.model import IngestionError


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase6'))
import run_s4_asset_recovery as recovery
from s4_resource_samples import GIB, insufficient


@pytest.mark.parametrize(('winerror', 'category'), [(5, 'access_denied'), (32, 'file_sharing_conflict'),
                                                    (1455, 'commit_limit'), (1117, 'os_io_failure')])
def test_os_numbers_survive_without_filename_or_message(monkeypatch, winerror, category):
    error = OSError(13 if winerror == 5 else 22, 'private message', 'private file')
    error.winerror = winerror

    def load(*args):
        raise error

    monkeypatch.setattr(worker, 'CACHE', {})
    monkeypatch.setattr(worker, 'load_asset', load)
    with pytest.raises(worker.WorkerFailure) as failure:
        worker.asset('reranker', {}, {'model_loading_seconds': 0, 'cache_misses': []})
    detail = worker.safe_error(failure.value)['diagnostic']
    assert detail['winerror'] == winerror
    assert detail['errno'] == error.errno
    assert detail['category'] == category
    assert detail['asset'] == 'reranker'
    assert 'private' not in str(detail)


def test_cpu_protocol_reports_decode_and_encode_timings_for_failed_reply(monkeypatch):
    monkeypatch.setattr(worker, 'guarded', lambda payload: {'error': 'ENCODING_FAILED'})
    stdout = io.StringIO()
    worker.serve(io.StringIO('{"request_id":"correlation","payload":{}}\n'), stdout, measure_protocol=True)
    reply = json.loads(stdout.getvalue())
    assert reply['request_id'] == 'correlation'
    assert reply['result']['error'] == 'ENCODING_FAILED'
    assert reply['protocol']['request_decode_seconds'] >= 0
    assert reply['protocol']['reply_encode_seconds'] >= 0


def test_probe_uses_guarded_loader_and_drops_vectors(monkeypatch):
    calls = []

    def guarded(payload, *, load_only, measurements):
        calls.append(load_only)
        return {'execution': {}, 'text': [0.0] * 1024}

    monkeypatch.setattr(worker, 'load_asset', lambda *args: None)
    result = asset_diagnostics.probe({'load_only': False}, guarded)
    assert calls == [False]
    assert result == {'execution': {'verified_vector_dimensions': 1024}}


def test_resource_floor_checks_physical_and_commit_independently():
    assert insufficient(dict(physical_available_bytes=GIB - 1, commit_available_bytes=8 * GIB))
    assert insufficient(dict(physical_available_bytes=8 * GIB, commit_available_bytes=2 * GIB - 1))
    assert not insufficient(dict(physical_available_bytes=GIB, commit_available_bytes=2 * GIB))


def test_probe_uses_production_gpu_check_and_disables_streaming():
    sent = []

    def api(host, endpoint, body, *, timeout):
        sent.append((endpoint, body))
        return dict(done=True, response='Blue', eval_count=1)

    app = SimpleNamespace(api=api, OLLAMA='loopback', MODEL='pinned', ollama_metrics=lambda value: {})
    probe = recovery.Experiments(app, {}, {}, (), None)
    probe.current = {}
    probe.assert_resident = lambda: None
    probe.cpu_request = lambda kind, **kwargs: None
    probe.inference()
    assert sent[0][1]['stream'] is False
    assert 'response' not in probe.current


def test_failed_cold_pair_cannot_enable_full_suite():
    assert not recovery.verify_pair({'status': 'BENCHMARK_WITH_FAILURES', 'exit_code': 1})


def test_isolated_coexistence_skips_application_and_stores(tmp_path, monkeypatch):
    import run_s4_pilot
    import s4_resource_samples
    import s4_storage

    def unexpected(*args, **kwargs):
        pytest.fail('Isolated model probe entered the application or catalogue')

    monkeypatch.setattr(sys, 'argv', ['run_s4_asset_recovery.py', '--coexistence-only'])
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    monkeypatch.syspath_prepend(str(ROOT / 'scripts/phase1'))
    for env in ('MAINTIDOC_NETWORK_PROFILE', 'MAINTIDOC_OBSERVABILITY_MODE', 'LANGSMITH_TRACING',
                'LANGCHAIN_TRACING_V2', 'MAINTIDOC_CANDIDATE_RETRIEVAL', 'MAINTIDOC_QWEN_FIRST'):
        monkeypatch.setenv(env, 'test-sentinel')
    monkeypatch.setattr(recovery, 'EVIDENCE', tmp_path)
    monkeypatch.setattr(recovery, 'verify_source_coverage', unexpected)
    monkeypatch.setattr(recovery, 'require_dedicated_services', unexpected)
    monkeypatch.setattr(recovery, 'live_checks', unexpected)
    monkeypatch.setattr(run_s4_pilot, 'docker_engine_status', unexpected)
    monkeypatch.setattr(run_s4_pilot, 'storage_status', unexpected)
    monkeypatch.setattr(s4_storage, 'snapshot', lambda _: {'status': 'READY'})
    monkeypatch.setattr(s4_resource_samples, 'memory', lambda: dict(
        physical_available_bytes=12 * GIB, commit_available_bytes=24 * GIB))

    def verify_assets(report, app, *, coexistence_only):
        assert coexistence_only
        return dict(bge='fixture-bge', reranker='fixture-reranker')

    def execute(probe):
        assert set(probe.paths) == {'bge', 'reranker'}
        probe.report['experiments'] = [dict(stage=stage, status='PASS') for stage in recovery.STAGES]
        probe.report['qwen_cleanup'] = 'PASS'

    monkeypatch.setattr(recovery, 'assets', verify_assets)
    monkeypatch.setattr(recovery, 'worker_profile', lambda: ('python', 'path', (), True))
    monkeypatch.setattr('assistant_service.worker_paths', lambda *args: [])
    monkeypatch.setattr(recovery.Experiments, 'execute', execute)
    assert recovery.main() == 0
    (artifact,) = tmp_path.glob('coexistence-isolated-*.json')
    report = json.loads(artifact.read_bytes())
    assert report['status'] == 'COEXISTENCE_COMPLETE' and report['wall_seconds'] >= 0
    assert report['storage_after_coexistence']['status'] == 'READY'


def test_real_cpu_probe_protocol_reuses_both_loaded_assets(tmp_path, monkeypatch):
    import assistant_service as app

    monkeypatch.setenv('MAINTIDOC_MODEL_ROOT', str(tmp_path))
    (tmp_path / 'torch.py').write_text(
        'from contextlib import nullcontext as inference_mode\n'
        'from types import SimpleNamespace\n'
        'cuda = SimpleNamespace(is_available=lambda: False)\n'
        'def set_num_threads(value): pass\n'
        'def set_num_interop_threads(value): pass\n',
        encoding='utf-8',
    )
    (tmp_path / 'sentence_transformers.py').write_text(
        'class SentenceTransformer:\n'
        '    def __init__(self, *args, **kwargs): pass\n'
        '    def parameters(self): return []\n'
        '    def eval(self): return self\n'
        'class CrossEncoder(SentenceTransformer):\n'
        '    def predict(self, pairs, batch_size): return [.5 for _ in pairs]\n',
        encoding='utf-8',
    )
    paths = {}
    for kind in ('bge', 'reranker'):
        path = tmp_path / kind
        path.mkdir()
        paths[kind] = str(path)
    client = app.WorkerClient((sys.executable, str(tmp_path), (), True, 'cpu_fp32'), asset_probe=True)
    try:
        payload = dict(paths=paths, model_stamp='test', versions={}, question='test')
        bge = client.call(dict(payload, phase='query', load_only=True))['execution']
        assert bge['cache_misses'] == ['bge']
        assert bge['process_creation_seconds'] >= 0
        assert bge['torch_import_seconds'] >= 0
        assert bge['request_decode_seconds'] >= 0
        reranker = client.call(dict(payload, phase='rerank', texts=['example'], load_only=True))['execution']
        assert reranker['cache_misses'] == ['reranker']
        warm = client.call(dict(payload, phase='rerank', texts=['example']))['execution']
        assert warm['cache_hits'] == ['reranker']
        assert warm['verified_score_count'] == 1
        assert client.call(dict(payload, phase='query', load_only=True))['execution']['cache_hits'] == ['bge']
    finally:
        client.close()
