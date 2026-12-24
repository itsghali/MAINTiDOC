"""Windows scheduling, scoped failure injection and R4 qualification plans."""
import importlib.util
from pathlib import Path
import struct
import subprocess
import sys

import pytest

from maintidoc.assistant import cpu_scheduling as scheduling
from maintidoc.assistant.documentary_profile import resolve_documentary_profile
from maintidoc.assistant.worker_manager import WorkerManager
from maintidoc.config import subprocess_configuration_stamp
from maintidoc.observability import worker_environment

ROOT = Path(__file__).resolve().parents[1]


def helper(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts/phase7/recovery' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cpu_record(cpu, core, rank, flags=0):
    return struct.pack('<IIIH6B12x', 32, 0, cpu, 0, cpu, core, 0, 0, rank, flags)


def test_performance_cpu_sets_do_not_assume_processor_numbers():
    raw = b''.join([cpu_record(0, 0, 0), cpu_record(1, 1, 2), cpu_record(2, 1, 2),
                    cpu_record(3, 2, 2, 1), cpu_record(4, 3, 2, 2), cpu_record(5, 4, 2, 6)])
    assert scheduling.performance_ids(raw, 2) == (1, 5)
    assert scheduling.performance_ids(raw, 3) == ()
    assert scheduling.performance_ids(raw[:-1], 1) == ()
    assert scheduling.performance_ids(cpu_record(1, 0, 0), 1) == ()
    assert scheduling.performance_ids(bytes(32), 1) == ()


def test_scheduling_is_opt_in_propagated_and_fingerprinted():
    env = {'MAINTIDOC_CPU_SCHEDULING': 'performance'}
    assert 'MAINTIDOC_CPU_SCHEDULING' not in worker_environment({})
    assert worker_environment(env)['MAINTIDOC_CPU_SCHEDULING'] == 'performance'
    assert subprocess_configuration_stamp({}) != subprocess_configuration_stamp(env)
    assert resolve_documentary_profile(env).fingerprint != resolve_documentary_profile({}).fingerprint
    resolve_documentary_profile({}).apply(env)
    assert 'MAINTIDOC_CPU_SCHEDULING' not in env
    with pytest.raises(ValueError):
        worker_environment({'MAINTIDOC_CPU_SCHEDULING': 'global'})


def test_numeric_stage_deltas_and_missing_counters(monkeypatch):
    counters = iter([dict(cpu_seconds=5, page_faults=73, read_bytes=66),
                     dict(cpu_seconds=7, page_faults=80)])
    monkeypatch.setattr(scheduling, '_counters', lambda: next(counters))
    result = {}
    with scheduling.measure_stage(result, 'inference'):
        pass
    assert result == dict(inference_cpu_seconds=2, inference_page_faults=7)


def test_owned_child_death_during_idle_real_subprocess():
    server = helper('r4_serve')

    class Child:
        def __init__(self, profile):
            self.profile = profile
            self.resident = ('bge',)
            self.process = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(30)'],
                                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))

        def close(self):
            if self.process.poll() is None:
                self.process.terminate()
            self.process.wait(timeout=5)

    manager = WorkerManager(Child, name='test')
    try:
        with manager.session('profile') as old:
            with pytest.raises(RuntimeError):
                server.terminate_idle_cpu(manager)
            assert old.process.poll() is None
        server.terminate_idle_cpu(manager)
        assert not manager.snapshot()['alive']
        with manager.session('profile') as new:
            assert new is not old and new.process.poll() is None
        assert manager.snapshot()['generation'] == 2
    finally:
        manager.lifecycle.close()
    assert new.process.poll() is not None


@pytest.mark.requires_local_assets(kind='manuals')
def test_controlled_scenarios_use_frozen_inputs_and_real_idle(tmp_path):
    checks = helper('r4_checks')
    plan = checks.plan()
    assert plan['baseline'] == plan['performance']
    assert len({x['question'] for x in plan['baseline']}) == 1
    assert plan['baseline'][2]['pause_before_s'] == 300
    assert plan['expiry'][1]['pause_before_s'] > 1800
    assert plan['recovery'][1]['fail_idle_worker']
    assert plan['low-memory'][0]['expected_readiness'] == 'unavailable'
    assert plan['photo'][1]['photo_control']
    folder = tmp_path / 'plan'
    checks.prepare(folder)
    with pytest.raises(FileExistsError):
        checks.prepare(folder)


def test_rejects_changed_or_incomplete_comparison():
    checks = helper('r4_checks')
    timing = dict(input_digest='a', inference_api_seconds=2, wall_s=4)
    trial = dict(technical_pass=True, timings=[timing.copy() for _ in range(4)])
    assert checks.compare(trial, trial)['performance']['idle_rerank_s'] == 2
    other = dict(technical_pass=True, timings=[dict(timing, input_digest='b')] * 4)
    with pytest.raises(ValueError):
        checks.compare(trial, other)
    with pytest.raises(ValueError):
        checks.compare(trial, dict(other, timings=[]))


def test_missing_capture_records_failure_and_never_overwrites(tmp_path):
    checks = helper('r4_checks')
    result = checks.verify(tmp_path, 'baseline')
    assert not result['technical_pass']
    assert 'INCOMPLETE_EVIDENCE' in result['failures']
    with pytest.raises(FileExistsError):
        checks.verify(tmp_path, 'baseline')


@pytest.mark.parametrize('defect', [None, 'FALSE_READY', 'WARM_RELOAD', 'SERVER_EXIT', 'INCOMPLETE_MEMORY_TIMELINE'])
def test_baseline_evidence_checks(tmp_path, monkeypatch, defect):
    import json
    checks = helper('r4_checks')
    cases = [dict(id=name) for name in ('settle', 'warm', 'idle', 'repeat')]
    monkeypatch.setattr(checks, 'plan', lambda: {'baseline': cases})

    def emit(filename, obj):
        (tmp_path / filename).write_text(json.dumps(obj), encoding='utf-8')

    def lines(filename, rows, prefix=''):
        (tmp_path / filename).write_text(''.join(prefix + json.dumps(row) + '\n'
                                                for row in rows), encoding='utf-8')

    ready = dict(status='ready', resident=['bge', 'reranker', 'torch_runtime'],
                 prewarm_attempts=1, qwen_resident=True)
    status = dict(status='stable', runtime_stamp='same', drift_detected=False, readiness=ready)
    probes = [dict(case_id='startup', stage='full_prewarm', readiness=ready)]
    for case in cases:
        for stage in ('before_submit', 'after_terminal'):
            probes.append(dict(case_id=case['id'], stage=stage, readiness=ready))
    if defect == 'FALSE_READY':
        probes[5]['readiness'] = dict(ready, resident=[])
    emit('browser-capture.json', dict(finished_utc='test', runtime_status_start=status,
        runtime_status_end=status, r4_readiness=probes,
        turns=[dict(case_id=c['id'], state='complete', error=None, wall_s=3) for c in cases],
        reload_turns=[dict(reopened=True) for _ in cases]))
    emit('graceful-stop.json', dict(workers_exited=True, qwen_unload_acknowledged=True,
                                    owned_workers_checked=1))
    (tmp_path / 'playwright-exit-code.txt').write_text('0')
    lines('server.stderr.log', [
        dict(event='startup_prewarm', private=True, cpu_idle_seconds=1800, keep_alive_minutes=30),
        dict(event='worker_created', worker='cpu'),
        dict(event='model_loaded', worker='cpu', assets=['bge', 'reranker'])], 'MAINTIDOC_RESIDENCY ')
    lines('combined-traces.jsonl', [dict(name='runtime.worker_reply', metadata=dict(
        cpu_threads=4, cpu_interop_threads=1, rerank_batch_size=4, cpu_performance_requested=0))])
    emit('process-exit.json', dict(server_exited=True, server_exit_code=int(defect == 'SERVER_EXIT'), stop_receipt=True,
                                   sampler_exited=True, sampler_exit_code=0))
    lines('memory-timeline.jsonl', [dict(commit_available_mib=6000),
                                  dict(commit_available_mib=5500, final=defect != 'INCOMPLETE_MEMORY_TIMELINE')])
    lines('quality-r1b.jsonl', [dict(stage='retrieval_ranks', dropped_stages=0,
        question_sha256='question', stages=[dict(stage='rerank.input',
        hits=[dict(passage_ref='p', sha256='content')])], ranking=dict(rerank=dict(
        model_loading_seconds=int(defect == 'WARM_RELOAD' and case['id'] == 'idle'),
        inference_api_seconds=2, inference_cpu_seconds=6))) for case in cases])
    result = checks.verify(tmp_path, 'baseline')
    assert result['technical_pass'] is (defect is None)
    assert result['failures'] == ([defect] if defect else [])


def test_previous_timings_cannot_mask_execution_failure():
    checks = helper('r4_checks')
    rows = [dict(input_digest='a', inference_api_seconds=2, wall_s=4)] * 4
    base = dict(technical_pass=False, scenario='baseline', timing_only=True,
                failures=['EXIT_UNRECORDED', 'INCOMPLETE_MEMORY_TIMELINE'], timings=rows)
    trial = dict(technical_pass=True, timings=rows)
    assert checks.compare(base, trial)['default']['idle_rerank_s'] == 2
    for failure in ('SERVER_EXIT', 'WARM_RELOAD', 'FALSE_READY', 'SHUTDOWN'):
        with pytest.raises(ValueError):
            checks.compare(dict(base, failures=[failure]), trial)
    with pytest.raises(ValueError):
        checks.compare(base, dict(trial, technical_pass=False))


def test_sampler_survives_missing_process_counters(monkeypatch):
    support = helper('r1b_live_support')
    monkeypatch.setattr(support, 'processes', lambda: [
        dict(server=True, pid=1, ppid=2, private=None, ws=1),
        dict(worker=True, pid=3, ppid=1, private=1048576, ws=1048576)])
    monkeypatch.setattr(support, 'gpu', lambda: None)
    row = support.snapshot()
    assert row['partial_process_sample']
    assert [p['pid'] for p in row['processes']] == [3]


def test_sampler_records_transient_failure_and_finishes(tmp_path, monkeypatch):
    import json
    support = helper('r1b_live_support')
    stop = tmp_path / 'stop'
    def snapshot():
        if not stop.exists():
            stop.touch()
            raise OSError('private detail')
        return dict(commit_available_mib=10000)
    monkeypatch.setattr(support, 'snapshot', snapshot)
    target = tmp_path / 'samples.jsonl'
    support.sample(target, stop, 0)
    rows = [json.loads(line) for line in target.read_text().splitlines()]
    assert rows[0]['sample_error'] == 'OSError' and 'private detail' not in target.read_text()
    assert rows[-1]['final'] and rows[-1]['commit_available_mib'] == 10000
