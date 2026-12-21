"""R4 lifecycle qualification with simulated time and worker processes (no model weights)."""
import logging
from types import SimpleNamespace

import pytest

from maintidoc.assistant.worker_manager import WorkerManager, worker_profile
from maintidoc.security.readiness import RuntimeReadiness


class Timer:
    def __init__(self, seconds, callback):
        self.seconds, self.callback = seconds, callback
        self.cancelled = False

    def start(self): pass
    def cancel(self): self.cancelled = True


class Worker:
    def __init__(self, profile):
        self.profile = profile
        self.resident = ()
        self.exit_code = None
        self.process = SimpleNamespace(poll=lambda: self.exit_code)

    def close(self): self.exit_code = 0


def profile(versions=None, private=True, stamp=(('threads', '8'),)):
    return worker_profile('private-path/python', 'private-path/site',
                          versions or [('torch', '2'), ('transformers', '4')],
                          private, 'cpu_fp32', stamp)


@pytest.fixture
def pair():
    timers = []
    def timer(seconds, callback):
        obj = Timer(seconds, callback)
        timers.append(obj)
        return obj
    manager = WorkerManager(Worker, idle_seconds=1800, timer_factory=timer, name='cpu')
    try: yield manager, timers
    finally: manager.lifecycle.close()


def test_prewarm_reuse_ten_turns_and_simulated_idle(pair, caplog):
    manager, timers = pair
    caplog.set_level(logging.INFO, logger='maintidoc.runtime.residency')
    with manager.session(profile()) as initial:
        initial.resident = ('bge', 'reranker')
    first = manager.snapshot()
    for _ in range(10):
        with manager.lifecycle.request(), manager.session(profile([('transformers','4'), ('torch','2')])) as worker:
            assert worker is initial
            assert manager.snapshot()['generation'] == first['generation']
    # Each idle gap is strictly within 1800 s; cancelled timers must not evict.
    for seconds in (60, 300, 600, 1200):
        assert timers[-1].seconds > seconds
        stale = timers[-1]
        with manager.session(profile()) as worker:
            assert worker is initial
            stale.callback()
        assert manager.snapshot()['resident'] == ('bge', 'reranker')
    assert caplog.text.count('"event": "worker_created"') == 1
    assert 'private-path' not in caplog.text
    timers[-1].callback()
    assert not manager.snapshot()['alive']
    assert 'idle_eviction' in caplog.text
    with manager.session(profile()) as after:
        assert after is not initial
    assert manager.snapshot()['generation'] == first['generation'] + 1


def test_death_release_and_config_invalidation(pair, caplog):
    manager, _ = pair
    caplog.set_level(logging.INFO, logger='maintidoc.runtime.residency')
    with manager.session(profile()) as worker:
        worker.resident = ('bge',)
    worker.exit_code = 9
    assert not manager.snapshot()['alive']
    with manager.session(profile()) as recovered:
        assert recovered is not worker
    with manager.session(profile(private=False)) as changed:
        assert changed is not recovered
    manager.release()
    assert not manager.snapshot()['alive']
    assert all(event in caplog.text for event in ('process_death', 'profile_changed', 'configuration_invalidated', 'explicit_release'))


def test_readiness_loses_and_regains_residency_without_poll_prewarm(pair):
    manager, timers = pair
    qwen = {'ready': True}
    def probe():
        state = manager.snapshot()
        resident = list(state['resident'])
        return dict(ready=state['alive'] and set(resident) == {'bge','reranker'} and qwen['ready'],
                    resident=resident, qwen_resident=qwen['ready'])
    ready = RuntimeReadiness(prewarm_enabled=True, resident_probe=probe)
    assert ready.begin_prewarm()
    assert not ready.begin_prewarm()
    with manager.session(profile()) as w:
        w.resident = ('bge','reranker')
    ready.end_prewarm('ready')
    assert ready.status == 'ready'
    qwen['ready'] = False
    assert ready.snapshot()['residency']['qwen_resident'] is False
    assert ready.status == 'degraded' and not ready.retry_due()
    qwen['ready'] = True
    assert ready.status == 'ready'
    timers[-1].callback()
    assert ready.status == 'degraded'
    assert ready.snapshot()['residency']['resident'] == []
    assert not ready.retry_due()
    with ready.admitted() as (kind, _):
        assert kind == 'degraded'
        assert not ready.begin_prewarm(retry=True)
        with manager.session(profile()) as w:
            w.resident = ('bge','reranker')
    assert ready.status == 'ready'
    ready.close()
    ready.end_prewarm('ready')
    assert ready.status == 'unavailable'


def test_independent_cuda_handoff_does_not_evict_cpu(pair):
    cpu, _ = pair
    cuda = WorkerManager(Worker, name='cuda')
    try:
        with cpu.session(profile()) as cold:
            cold.resident = ('bge','reranker')
        with cuda.session('cuda'):
            assert cpu.snapshot()['resident'] == ('bge','reranker')
        cuda.release()
        with cpu.session(profile()) as warm:
            assert warm is cold
    finally: cuda.lifecycle.close()


def test_prewarm_plan_does_not_load_visual_cpu_interactive(monkeypatch):
    import assistant_service as app
    monkeypatch.setattr(app, 'CANDIDATE_GENERIC_RANKING', False, raising=False)
    assert app.text_cpu_components() == ('torch_runtime','bge','reranker')
    monkeypatch.setattr(app, 'CANDIDATE_GENERIC_RANKING', True)
    assert 'clip_text' in app.text_cpu_components()


def test_readiness_probe_failure_is_degraded_not_ready():
    def unavailable(): raise OSError('not exposed')
    ready = RuntimeReadiness(prewarm_enabled=False, resident_probe=unavailable)
    ready.set_status('ready')
    assert ready.status == 'degraded'
    assert ready.snapshot()['reason'] == 'RESIDENCY_LOST'


def test_memory_observation_is_numeric_only():
    from maintidoc.assistant.memory_admission import read_process_memory
    observed = read_process_memory()
    assert all(type(v) is int and v >= 0 for v in observed.values())
    assert set(observed) <= {'worker_private_bytes','worker_working_set_bytes','worker_peak_commit_bytes','worker_page_fault_count'}


def test_delayed_timer_cannot_advertise_or_reuse_expired_worker():
    now = [0.0]
    manager = WorkerManager(Worker, idle_seconds=1800, timer_factory=Timer, clock=lambda: now[0])
    try:
        with manager.session(profile()) as initial:
            initial.resident = ('bge','reranker')
        for seconds in (60, 300, 600, 1200, 1799):
            now[0] = seconds
            assert manager.snapshot()['alive']
        now[0] = 1800
        assert not manager.snapshot()['alive']
        # Simulate a delayed OS timer: a new request must still evict the old worker.
        with manager.lifecycle.request(), manager.session(profile()) as recovered:
            assert recovered is not initial
    finally:
        manager.lifecycle.close()


def test_prewarm_failures_have_finite_retry_budget():
    now = [0.0]
    readiness = RuntimeReadiness(prewarm_enabled=True, clock=lambda: now[0])
    assert readiness.begin_prewarm()
    readiness.end_prewarm('unavailable', reason='PREWARM_FAILED')
    for _ in range(2):
        now[0] += 120
        assert readiness.retry_due()
        assert readiness.begin_prewarm(retry=True)
        readiness.end_prewarm('unavailable', reason='PREWARM_FAILED')
    now[0] += 10000
    assert readiness.prewarm_attempts == 3
    assert not readiness.retry_due()
    assert not readiness.begin_prewarm(retry=True)


def test_worker_death_during_session_records_reason_and_recovers(pair, caplog):
    manager, _ = pair
    caplog.set_level(logging.INFO, logger='maintidoc.runtime.residency')
    with pytest.raises(RuntimeError):
        with manager.session(profile()) as failed:
            failed.exit_code = 23
            raise RuntimeError('simulated EOF')
    assert not manager.snapshot()['alive']
    with manager.session(profile()) as recovered:
        assert recovered is not failed
    assert 'process_death' in caplog.text
