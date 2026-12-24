"""R1-B: measured memory admission, worker admission, coordinated readiness."""
from __future__ import annotations

import json
import threading
import time
from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from test_security_identity import identity, headers  # noqa: F401  (fixture)

from maintidoc.config import get_runtime_settings
from maintidoc.assistant import memory_admission as ma
from maintidoc.assistant import worker
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.api import create_app, readiness_summary
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.jobs import Jobs
from maintidoc.security.readiness import RuntimeReadiness, readiness_wait_seconds

GIB = 1024 ** 3
MIB = 1024 ** 2


def snap(available_gib, limit_gib=48.0):
    limit = int(limit_gib * GIB)
    return ma.MemorySnapshot(limit - int(available_gib * GIB), limit, None, None)


COSTS = ma._costs_from_mib(ma.MEASURED_COSTS_MIB)
HEADROOM = int(2.5 * GIB)
CPU = ('torch_runtime', 'bge', 'reranker', 'clip_text')


# --------------------------------------------------------------------- admission model

def test_measured_costs_cover_observed_increments():
    # R1-B probe (data/phase7/s2/recovery/r1b-*/memory): torch 1515, bge 3360(+50 load,+8 infer),
    # reranker 2475(+9 load,+75 infer), clip_text measured by the same probe.
    assert COSTS['torch_runtime'].steady >= 1515 * MIB
    assert COSTS['bge'].steady + COSTS['bge'].load_peak >= (3360 + 50) * MIB
    assert COSTS['reranker'].steady + COSTS['reranker'].load_peak >= (2475 + 9) * MIB
    assert COSTS['reranker'].infer_peak >= 75 * MIB


def test_plan_full_when_everything_fits_with_headroom():
    plan = ma.plan_residency(snap(20), CPU, costs=COSTS, headroom=HEADROOM)
    assert plan.mode == 'full' and plan.load == CPU and plan.skip == ()
    assert plan.full_deficit_bytes == 0


def test_plan_staged_skips_optional_reranker_but_keeps_query_encoder():
    need_core = sum(COSTS[n].steady for n in ('torch_runtime', 'bge')) + COSTS['bge'].load_peak
    available = (need_core + HEADROOM + 600 * MIB) / GIB
    plan = ma.plan_residency(snap(available), CPU, costs=COSTS, headroom=HEADROOM)
    assert plan.mode == 'staged'
    assert 'bge' in plan.load and 'torch_runtime' in plan.load
    assert 'reranker' in plan.skip
    assert plan.full_deficit_bytes > 0


def test_plan_unavailable_when_query_encoder_cannot_fit():
    plan = ma.plan_residency(snap(4), CPU, costs=COSTS, headroom=HEADROOM)
    assert plan.mode == 'unavailable'
    assert 'bge' in plan.skip
    # never loads an optional component while a required one is missing
    assert 'clip_text' not in plan.load and 'reranker' not in plan.load


def test_plan_accounts_for_resident_components():
    plan = ma.plan_residency(snap(3.5), CPU, residents=('torch_runtime', 'bge'), costs=COSTS, headroom=HEADROOM)
    assert plan.residents == ('torch_runtime', 'bge')
    assert 'reranker' in plan.skip and plan.mode == 'staged'
    plan = ma.plan_residency(snap(7), CPU, residents=('torch_runtime', 'bge'), costs=COSTS, headroom=HEADROOM)
    assert plan.mode == 'full' and plan.load == ('reranker', 'clip_text')


def test_plan_unmeasured_preserves_previous_behaviour():
    plan = ma.plan_residency(None, CPU, costs=COSTS, headroom=HEADROOM)
    assert plan.mode == 'unmeasured' and plan.load == CPU


def test_admit_load_and_infer_use_headroom():
    ok = ma.admit('reranker', 'load', snap(6), costs=COSTS, headroom=HEADROOM)
    assert ok.admitted and ok.measured
    refused = ma.admit('reranker', 'load', snap(4), costs=COSTS, headroom=HEADROOM)
    assert not refused.admitted and refused.deficit_bytes > 0
    infer = ma.admit('reranker', 'infer', snap(2.6), costs=COSTS, headroom=HEADROOM)
    assert not infer.admitted
    assert ma.admit('reranker', 'infer', snap(3.0), costs=COSTS, headroom=HEADROOM).admitted
    unmeasured = ma.admit('bge', 'load', None, costs=COSTS, headroom=HEADROOM)
    assert unmeasured.admitted and not unmeasured.measured
    public = refused.public()
    assert set(public) >= {'admitted', 'component', 'required_mib', 'available_mib', 'deficit_mib'}
    with pytest.raises(ValueError):
        ma.admit('unknown', 'load', snap(10), costs=COSTS, headroom=HEADROOM)


def test_headroom_is_bounded(monkeypatch):
    monkeypatch.delenv(ma.HEADROOM_VARIABLE, raising=False)
    assert ma.headroom_bytes() == int(2.5 * GIB)
    monkeypatch.setenv(ma.HEADROOM_VARIABLE, '3')
    assert ma.headroom_bytes() == 3 * GIB
    for bad in ('1', '9', 'abc'):
        monkeypatch.setenv(ma.HEADROOM_VARIABLE, bad)
        with pytest.raises(ValueError):
            ma.headroom_bytes()


def test_cost_calibration_file_is_validated(tmp_path, monkeypatch):
    path = tmp_path / 'costs.json'
    path.write_text(json.dumps({'components_mib': {'bge': [3000, 100, 100]}}), encoding='utf-8')
    monkeypatch.setenv(ma.COST_FILE_VARIABLE, str(path))
    assert ma.load_costs()['bge'].steady == 3000 * MIB
    path.write_text(json.dumps({'components_mib': {'bge': [-1, 0, 0]}}), encoding='utf-8')
    with pytest.raises(ValueError, match='INVALID_MEMORY_COSTS'):
        ma.load_costs()
    path.write_text(json.dumps({'components_mib': {'evil': [1, 1, 1]}}), encoding='utf-8')
    with pytest.raises(ValueError, match='INVALID_MEMORY_COSTS'):
        ma.load_costs()


def test_read_system_memory_reports_physical_counters():
    native = getattr(ma, '_native_read_system_memory', ma.read_system_memory)
    value = native()
    if value is None:
        pytest.skip('counters unavailable on this platform')
    assert value.available_commit_bytes > 0
    assert value.physical_available_bytes is not None and value.physical_total_bytes > 0
    assert value.commit_limit_bytes >= value.commit_total_bytes


# --------------------------------------------------------------------- worker admission

def test_worker_refuses_load_before_any_allocation(monkeypatch):
    from maintidoc.assistant import cpu_worker
    loads = []
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(1.0))
    monkeypatch.setattr(worker, 'CACHE', {})
    monkeypatch.setattr(worker, 'load_asset', lambda kind, paths: loads.append(kind) or object())
    measurements = dict(model_loading_seconds=0.0, processor_loading_seconds=0.0, cache_hits=[], cache_misses=[])
    with pytest.raises(worker.WorkerFailure) as failure:
        cpu_worker.admitted_asset('reranker', {}, measurements)
    assert loads == []
    detail = failure.value.detail
    assert detail['category'] == 'commit_admission' and detail['code'] == 'RESOURCE_LIMIT'
    assert detail['asset'] == 'reranker' and detail['operation'] == 'asset_load'
    assert worker.reranker_memory_limit(detail)          # host takes the degraded ranking route
    assert worker.recoverable_cpu_allocation(detail)     # worker keeps resident encoder alive
    assert detail['admission']['deficit_mib'] > 0


def test_worker_admits_cached_model_without_recheck(monkeypatch):
    from maintidoc.assistant import cpu_worker
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(0.5))
    model = object()
    monkeypatch.setattr(worker, 'CACHE', {'bge': model})
    measurements = dict(model_loading_seconds=0.0, processor_loading_seconds=0.0, cache_hits=[], cache_misses=[])
    assert cpu_worker.admitted_asset('bge', {}, measurements) is model
    assert measurements['cache_hits'] == ['bge']


def test_bge_load_refusal_is_not_recoverable_but_inference_refusal_is():
    load = worker.diagnostic('asset_load', 'MemoryError', 'RESOURCE_LIMIT', asset='bge', admission=True)
    assert not worker.recoverable_cpu_allocation(load)
    infer = worker.diagnostic('bge_encode', 'MemoryError', 'RESOURCE_LIMIT', asset='bge', admission=True)
    assert worker.recoverable_cpu_allocation(infer)
    rerank = worker.diagnostic('reranker_predict', 'MemoryError', 'RESOURCE_LIMIT', asset='reranker', admission=True)
    assert worker.reranker_memory_limit(rerank)
    # Historical categories unchanged.
    native = worker.diagnostic('asset_load', 'OSError', 'ENCODING_FAILED', asset='reranker', winerror=1455)
    assert native['category'] == 'commit_limit' and worker.reranker_memory_limit(native)


def test_visual_encoder_admission_evicts_optional_reranker_first(monkeypatch):
    from maintidoc.assistant import cpu_worker
    state = {'available': 0.9}
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(state['available']))
    cache = {'bge': object(), 'reranker': object()}
    monkeypatch.setattr(worker, 'CACHE', cache)

    def fake_release():
        state['available'] = 6.0  # eviction returned commit to Windows
        return True
    monkeypatch.setattr(worker, 'release_heap', fake_release)
    monkeypatch.setattr(worker, 'load_asset', lambda kind, paths: object())
    measurements = dict(model_loading_seconds=0.0, processor_loading_seconds=0.0, cache_hits=[], cache_misses=[])
    cpu_worker.load_visual_encoder({}, measurements)
    assert 'reranker' not in cache and 'clip_text' in cache and 'bge' in cache
    assert measurements == {'model_loading_seconds': measurements['model_loading_seconds'],
                            'processor_loading_seconds': 0.0, 'cache_hits': [], 'cache_misses': ['clip_text'],
                            'reranker_evicted_for_visual_allocation': True}


# --------------------------------------------------------------------- readiness

def test_readiness_states_and_single_prewarm_owner():
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=30)
    assert readiness.status == 'starting'
    assert readiness.begin_prewarm() is True
    assert readiness.status == 'warming'
    assert readiness.begin_prewarm() is False  # no duplicate prewarm
    readiness.end_prewarm('ready')
    assert readiness.status == 'ready'
    assert RuntimeReadiness(prewarm_enabled=False).status == 'ready'
    with pytest.raises(ValueError):
        readiness.set_status('bogus')


def test_request_waits_for_prewarm_then_is_classified_warming():
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=30)
    readiness.begin_prewarm()
    result = {}

    def request():
        result['value'] = readiness.wait_until_admissible(poll=0.01)
    thread = threading.Thread(target=request)
    thread.start()
    time.sleep(0.1)
    assert thread.is_alive()  # waits instead of contending with the prewarm lock
    readiness.end_prewarm('ready')
    thread.join(5)
    assert result['value'][0] == 'warming'
    assert readiness.snapshot()['active_requests'] == 1
    readiness.release()
    assert readiness.wait_until_admissible()[0] == 'warm'
    readiness.release()


def test_prewarm_never_starts_while_request_active():
    readiness = RuntimeReadiness(prewarm_enabled=False)
    readiness.set_status('degraded')
    admission, _ = readiness.wait_until_admissible()
    assert admission == 'degraded'
    assert readiness.begin_prewarm(retry=True) is False
    assert readiness.retry_due() is False
    readiness.release()
    assert readiness.retry_due() is True
    assert readiness.begin_prewarm(retry=True) is True
    readiness.end_prewarm('degraded')
    assert readiness.begin_prewarm(retry=True) is False  # bounded retry interval


def test_wait_is_bounded_cancellable_and_unavailable_fails_fast():
    clock = {'t': 0.0}
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=30, clock=lambda: clock['t'])
    readiness.begin_prewarm()

    def advance():
        clock['t'] += 31
        return False
    with pytest.raises(IngestionError) as exceeded:
        readiness.wait_until_admissible(cancelled=advance, poll=0.001)
    assert exceeded.value.code == 'RESOURCE_LIMIT' and exceeded.value.reason == 'READINESS_WAIT_EXCEEDED'
    with pytest.raises(IngestionError) as cancelled:
        readiness.wait_until_admissible(cancelled=lambda: True)
    assert cancelled.value.code == 'EXECUTION_CANCELLED'
    readiness.end_prewarm('unavailable', reason='MEMORY_HEADROOM_UNAVAILABLE')
    with pytest.raises(IngestionError) as unavailable:
        readiness.wait_until_admissible()
    assert unavailable.value.reason == 'RUNTIME_UNAVAILABLE'
    assert readiness.snapshot()['active_requests'] == 0
    readiness.close()
    with pytest.raises(IngestionError, match='EXECUTION_CANCELLED'):
        readiness.wait_until_admissible()


def test_readiness_wait_bounds(monkeypatch):
    monkeypatch.delenv('MAINTIDOC_READINESS_WAIT_SECONDS', raising=False)
    assert readiness_wait_seconds() == 900
    for bad in ('5', '99999', 'x'):
        monkeypatch.setenv('MAINTIDOC_READINESS_WAIT_SECONDS', bad)
        with pytest.raises(ValueError):
            readiness_wait_seconds()


# --------------------------------------------------------------------- jobs integration

class Deferred:
    def __init__(self):
        self.tasks = []

    def submit(self, *args):
        self.tasks.append(args)

    def shutdown(self, **kw):
        pass

    def run(self, index=0):
        fn, *args = self.tasks[index]
        fn(*args)


class Backend:
    def __init__(self):
        self.effects = []

    def ask(self, app, question, photo):
        self.effects.append(question)
        return dict(session_id='a' * 32)

    def load(self, app, sid):
        return dict(session_id=sid)


@pytest.fixture
def gov(tmp_path, monkeypatch):
    value = Governance(tmp_path / 'governed', Fernet.generate_key().decode(), Policy(requests=5))
    monkeypatch.setattr(value.store, 'publish_job', lambda *a: None)
    return value


def app_for(subject='alice'):
    return SimpleNamespace(SUBJECT=subject, check=lambda: None)


def test_job_stays_queued_during_prewarm_and_runs_after(gov):
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=30)
    readiness.begin_prewarm()
    queue, backend = Deferred(), Backend()
    jobs = Jobs(gov, backend, executor=queue, readiness=readiness)
    app = app_for()
    submitted = jobs.submit(app, 'Q1')
    thread = threading.Thread(target=queue.run)
    thread.start()
    time.sleep(0.3)
    assert backend.effects == []
    assert jobs.view(app, submitted['job_id'])['status'] == 'QUEUED'
    assert readiness.begin_prewarm(retry=True) is False
    readiness.end_prewarm('ready')
    thread.join(5)
    assert backend.effects == ['Q1']
    assert jobs.view(app, submitted['job_id'])['status'] == 'COMPLETE'
    assert readiness.snapshot()['active_requests'] == 0


def test_job_cancelled_while_waiting_never_executes(gov):
    readiness = RuntimeReadiness(prewarm_enabled=True, wait_seconds=30)
    readiness.begin_prewarm()
    queue, backend = Deferred(), Backend()
    jobs = Jobs(gov, backend, executor=queue, readiness=readiness)
    app = app_for()
    submitted = jobs.submit(app, 'Q1')
    thread = threading.Thread(target=queue.run)
    thread.start()
    time.sleep(0.2)
    assert jobs.cancel(app, submitted['job_id'])['status'] == 'CANCELLED'
    thread.join(5)
    assert not thread.is_alive()
    assert backend.effects == []
    assert readiness.snapshot()['active_requests'] == 0


def test_job_fails_fast_when_runtime_unavailable(gov):
    readiness = RuntimeReadiness(prewarm_enabled=False)
    readiness.set_status('unavailable', reason='MEMORY_HEADROOM_UNAVAILABLE')
    queue, backend = Deferred(), Backend()
    jobs = Jobs(gov, backend, executor=queue, readiness=readiness)
    app = app_for()
    submitted = jobs.submit(app, 'Q1')
    started = time.perf_counter()
    queue.run()
    assert time.perf_counter() - started < 5
    view = jobs.view(app, submitted['job_id'])
    assert view == dict(job_id=submitted['job_id'], status='FAILED', error='RESOURCE_LIMIT')
    assert backend.effects == []


def test_jobs_without_readiness_keep_previous_behaviour(gov):
    queue, backend = Deferred(), Backend()
    jobs = Jobs(gov, backend, executor=queue)
    app = app_for()
    submitted = jobs.submit(app, 'Q1')
    queue.run()
    assert jobs.view(app, submitted['job_id'])['status'] == 'COMPLETE'


# --------------------------------------------------------------------- HTTP surfaces

def test_health_reports_readiness_states(identity):  # noqa: F811
    readiness = RuntimeReadiness(prewarm_enabled=True)
    client = TestClient(create_app(identity['settings'], health_state={'readiness': readiness}))
    assert client.get('/api/v1/health').status_code == 401
    assert client.get('/api/v1/health', headers=headers(identity)).json() == {'status': 'starting'}
    for status in ('warming', 'ready', 'degraded', 'unavailable'):
        readiness.set_status(status)
        assert client.get('/api/v1/health', headers=headers(identity)).json() == {'status': status}


def test_readiness_summary_has_no_paths_or_content():
    readiness = RuntimeReadiness(prewarm_enabled=True)
    readiness.begin_prewarm()
    plan = ma.plan_residency(snap(8), CPU, costs=COSTS, headroom=HEADROOM)
    readiness.end_prewarm('degraded', reason='MEMORY_HEADROOM_STAGED',
                          residency=dict(mode=plan.mode, plan=plan.public(), refused=[], resident=['torch_runtime', 'bge']))
    view = readiness_summary(readiness)['readiness']
    assert view['status'] == 'degraded' and view['reason'] == 'MEMORY_HEADROOM_STAGED'
    assert view['plan']['mode'] == 'staged'
    text = json.dumps(view)
    assert ':\\\\' not in text and 'D:/' not in text and '/models' not in text


def test_prewarm_failure_detail_preserves_closed_reasons():
    from maintidoc.security.web import prewarm_failure_detail
    assert prewarm_failure_detail(IngestionError('MODEL_UNAVAILABLE')) == (
        'degraded', {'reason': 'MODEL_UNAVAILABLE'})
    assert prewarm_failure_detail(IngestionError('STORAGE_UNAVAILABLE')) == (
        'degraded', {'reason': 'STORAGE_UNAVAILABLE'})
    assert prewarm_failure_detail(IngestionError('RESOURCE_LIMIT', reason='MEMORY_ADMISSION_REFUSED')) == (
        'unavailable', {'reason': 'MEMORY_ADMISSION_REFUSED'})
    assert prewarm_failure_detail(RuntimeError((get_runtime_settings().model_root/'secret/path').as_posix())) == (
        'degraded', {'reason': 'PREWARM_FAILED'})


def test_qwen_cold_load_releases_cpu_worker_then_refuses(monkeypatch):
    import assistant_service as app_mod
    state = {'available': 6.0, 'released': 0}
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(state['available']))
    monkeypatch.setattr(app_mod, 'cpu_worker_residents', lambda: ('torch_runtime', 'bge'))

    def release():
        state['released'] += 1
        state['available'] += 5.0  # CPU worker exit returns its commit
    monkeypatch.setattr(app_mod.CPU_MANAGER, 'release', release)
    assert app_mod.admit_qwen_load().admitted          # 11 GiB after release >= 7.8+0.25+2.5
    assert state['released'] == 1
    state.update(available=3.0, released=0)
    with pytest.raises(IngestionError) as refused:
        app_mod.admit_qwen_load()
    assert refused.value.code == 'RESOURCE_LIMIT' and refused.value.reason == 'MEMORY_ADMISSION_REFUSED'
    monkeypatch.setattr(ma, 'read_system_memory', lambda: None)
    assert app_mod.admit_qwen_load().measured is False  # non-Windows: previous behaviour


def test_retry_only_when_plan_improves(monkeypatch):
    from maintidoc.security import web
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(20))
    assert web.retry_would_improve('degraded') is True
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(8))
    assert web.retry_would_improve('degraded') is False
    assert web.retry_would_improve('unavailable') is True
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(2))
    assert web.retry_would_improve('unavailable') is False


def test_memory_admission_mode_switch(monkeypatch):
    from maintidoc.security import web
    monkeypatch.delenv('MAINTIDOC_MEMORY_ADMISSION', raising=False)
    assert web.measured_admission_enabled() is True
    monkeypatch.setenv('MAINTIDOC_MEMORY_ADMISSION', 'legacy')
    assert web.measured_admission_enabled() is False
    monkeypatch.setenv('MAINTIDOC_MEMORY_ADMISSION', 'other')
    with pytest.raises(ValueError):
        web.measured_admission_enabled()


def test_new_observability_names_are_whitelisted():
    from maintidoc import observability as obs
    assert {'job.readiness_wait', 'runtime.memory_admission', 'runtime.prewarm'} <= obs.NAMES
    assert {'admission_warm', 'admission_warming', 'admission_degraded', 'memory_refused'} <= obs.COUNTS
    assert {'readiness_wait_seconds', 'commit_available_bytes', 'commit_required_bytes'} <= obs.MEASUREMENTS


def test_admission_reasons_are_sanitized_whitelist():
    for reason in ('READINESS_WAIT_EXCEEDED', 'RUNTIME_UNAVAILABLE', 'MEMORY_ADMISSION_REFUSED'):
        assert IngestionError('RESOURCE_LIMIT', reason=reason).reason == reason
    assert IngestionError('RESOURCE_LIMIT', reason='C:/x').reason is None


def test_memory_planned_prewarm_phases():
    import assistant_service as app_mod
    full = ma.plan_residency(snap(20), CPU, costs=COSTS, headroom=HEADROOM)
    phases = app_mod.memory_planned_phases(full)
    assert [p for p, _ in phases] == ['query', 'rerank'] and phases[0][1].get('visual_text_cpu') is True
    staged = ma.ResidencyPlan('staged', ('torch_runtime', 'bge'), ('reranker', 'clip_text'), 1, 1, 1)
    assert app_mod.memory_planned_phases(staged) == [('query', {})]
    none = ma.ResidencyPlan('unavailable', (), CPU, 1, 1, 1)
    assert app_mod.memory_planned_phases(none) == []


# --------------------------------------------------------------------- Mission D: IdP recheck window

def _scoped(tmp_path, guard):
    from maintidoc.security.documents import ScopedApp
    return ScopedApp(SimpleNamespace(ROOT=tmp_path, SUBJECT='local_owner'),
                     SimpleNamespace(subject='alice', groups=frozenset({'a'})), guard, tmp_path, None)


def test_idp_recheck_default_is_per_call_revocation(tmp_path, monkeypatch):
    from maintidoc.security.identity import SecurityError
    monkeypatch.delenv('MAINTIDOC_IDP_RECHECK_SECONDS', raising=False)
    state = {'revoked': False}

    def guard():
        if state['revoked']:
            raise SecurityError('ACCESS_DENIED', 403)
    app = _scoped(tmp_path, guard)
    app.check()
    state['revoked'] = True
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        app.check()  # approved default: immediate


def test_idp_recheck_5s_experiment_bounds_revocation_exposure(tmp_path, monkeypatch):
    """Isolated experiment only (R1/R1-B runs): revocation is detected once the
    window elapses; job cancellation is still checked on every call."""
    from maintidoc.security.identity import SecurityError
    from maintidoc.security import jobs as jobs_mod
    monkeypatch.setenv('MAINTIDOC_IDP_RECHECK_SECONDS', '5')
    state = {'revoked': False}

    def guard():
        if state['revoked']:
            raise SecurityError('ACCESS_DENIED', 403)
    app = _scoped(tmp_path, guard)
    app.check()
    state['revoked'] = True
    app.check()  # inside the window: documented exposure (<= 5 s)
    app._guard_ok_at = time.monotonic() - 5.01
    with pytest.raises(SecurityError, match='ACCESS_DENIED'):
        app.check()
    # Cancellation/job state is never cached by the window.
    state['revoked'] = False
    app._guard_ok_at = time.monotonic()
    calls = []

    class Cancelled:
        def check(self, jid, subject):
            calls.append(jid)
            raise IngestionError('EXECUTION_CANCELLED')
    token = jobs_mod.ACTIVE.set((Cancelled(), 'j' * 32, 'alice'))
    try:
        with pytest.raises(IngestionError, match='EXECUTION_CANCELLED'):
            app.check()
    finally:
        jobs_mod.ACTIVE.reset(token)
    assert calls == ['j' * 32]


# --------------------------------------------------------------------- run-3 follow-up: optional eviction

def _measure():
    return dict(model_loading_seconds=0.0, processor_loading_seconds=0.0, cache_hits=[], cache_misses=[])


def test_inference_refusal_evicts_optional_models_before_failing(monkeypatch):
    from maintidoc.assistant import cpu_worker
    state = {'available': 2.5}
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(state['available']))
    cache = {'bge': object(), 'clip_text': object(), 'reranker': object()}
    monkeypatch.setattr(worker, 'CACHE', cache)
    evictions = []

    def release():
        evictions.append(sorted(cache))
        state['available'] += 0.55 if 'clip_text' not in cache and 'reranker' in cache else 2.4
        return True
    monkeypatch.setattr(worker, 'release_heap', release)
    m = _measure()
    cpu_worker.admit_inference('bge', {'visual_text_cpu': False}, m)
    # 2.5 GiB < 64 MiB + 2.5 GiB headroom -> CLIP evicted first (+0.55 GiB) -> admitted, reranker kept
    assert 'clip_text' not in cache and 'reranker' in cache and 'bge' in cache
    assert 'reranker_evicted_for_memory' not in m


def test_inference_refusal_keeps_clip_for_visual_request_and_evicts_reranker(monkeypatch):
    from maintidoc.assistant import cpu_worker
    state = {'available': 2.0}
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(state['available']))
    cache = {'bge': object(), 'clip_text': object(), 'reranker': object()}
    monkeypatch.setattr(worker, 'CACHE', cache)
    monkeypatch.setattr(worker, 'release_heap', lambda: state.update(available=state['available'] + 2.4) or True)
    m = _measure()
    cpu_worker.admit_inference('bge', {'visual_text_cpu': True}, m)
    assert 'clip_text' in cache and 'reranker' not in cache
    assert m['reranker_evicted_for_memory'] is True


def test_inference_refusal_without_optional_models_is_reported(monkeypatch):
    from maintidoc.assistant import cpu_worker
    monkeypatch.setattr(ma, 'read_system_memory', lambda: snap(1.0))
    monkeypatch.setattr(worker, 'CACHE', {'bge': object()})
    with pytest.raises(worker.WorkerFailure) as failure:
        cpu_worker.admit_inference('bge', {}, _measure())
    assert failure.value.detail['category'] == 'commit_admission'
    assert worker.recoverable_cpu_allocation(failure.value.detail)


def test_candidate_route_degrades_when_reranker_refused(tmp_path):
    from maintidoc.assistant import corpus
    records = [SimpleNamespace(id=f"{i:02d}", payload={"text": str(i)}) for i in range(12)]
    source = {"job": {"index_id": "i"}}

    def refusing_worker(*args, **kwargs):
        raise worker.RerankerMemoryLimit()
    execution = {}
    ranked = corpus.rank_candidate_corpus(
        SimpleNamespace(worker=refusing_worker), None, tmp_path, "What is the operating voltage?",
        records, [r.payload["text"] for r in records], [(source, {"candidates": records})], {}, execution)
    assert [r.id for r, _ in ranked] == [r.id for r in records]          # fusion order kept
    assert all(score is None for _, score in ranked)
    assert execution['candidate_rerank_fallback'] == 'reranker_memory_limit'
    assert execution['candidate_rerank_depth'] == 0
    # Reranker already released for memory in this request: no reload attempt at all.
    calls = []
    execution = {'query': {'reranker_evicted_for_memory': True}}
    corpus.rank_candidate_corpus(
        SimpleNamespace(worker=lambda *a, **k: calls.append(1)), None, tmp_path, "What is the operating voltage?",
        records, [r.payload["text"] for r in records], [(source, {"candidates": records})], {}, execution)
    assert calls == [] and execution['candidate_rerank_fallback'] == 'reranker_memory_limit'
