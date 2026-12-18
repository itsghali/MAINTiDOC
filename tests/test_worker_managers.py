"""Independent CPU/CUDA worker manager tests."""

import threading

import pytest

from maintidoc.assistant.worker_manager import WorkerManager


class FakeProcess:
    def __init__(self):
        self.returncode = None

    def poll(self):
        return self.returncode


class FakeWorker:
    def __init__(self, profile):
        self.profile = profile
        self.process = FakeProcess()
        self.closed = False

    def close(self):
        self.closed = True
        self.process.returncode = 0


@pytest.fixture
def managers():
    cpu = WorkerManager(FakeWorker)
    cuda = WorkerManager(FakeWorker)

    yield cpu, cuda

    cpu.release()
    cuda.release()


def test_cpu_worker_reuse(managers):
    cpu, _ = managers

    with cpu.session("cpu") as first:
        pass

    with cpu.session("cpu") as second:
        assert first is second
        assert not second.closed


def test_cuda_worker_reuse(managers):
    _, cuda = managers

    with cuda.session("cuda") as first:
        pass

    with cuda.session("cuda") as second:
        assert first is second
        assert not second.closed


def test_cpu_cuda_coexistence(managers):
    cpu, cuda = managers

    with cpu.session("cpu") as cpu_worker:
        pass

    with cuda.session("cuda") as cuda_worker:
        assert cpu_worker is not cuda_worker
        assert not cpu_worker.closed

    with cpu.session("cpu") as current:
        assert current is cpu_worker
        assert not cuda_worker.closed


def test_independent_release(managers):
    cpu, cuda = managers

    with cpu.session("cpu") as cpu_worker:
        pass

    with cuda.session("cuda") as cuda_worker:
        pass

    cpu.release()

    assert cpu_worker.closed
    assert not cuda_worker.closed

    with cuda.session("cuda") as current:
        assert current is cuda_worker

    cuda.release()
    assert cuda_worker.closed


@pytest.mark.parametrize("failing", ["cpu", "cuda"])
def test_failure_isolation(managers, failing):
    cpu, cuda = managers

    with cpu.session("cpu") as cpu_worker:
        pass

    with cuda.session("cuda") as cuda_worker:
        pass

    manager = cpu if failing == "cpu" else cuda
    failed = cpu_worker if failing == "cpu" else cuda_worker
    healthy = cuda_worker if failing == "cpu" else cpu_worker

    with pytest.raises(RuntimeError):
        with manager.session(failing):
            raise RuntimeError("Simulated failure")

    assert failed.closed
    assert not healthy.closed

    with manager.session(failing) as recovered:
        assert recovered is not failed
        assert not recovered.closed


def test_dead_worker_recovery(managers):
    cpu, _ = managers

    with cpu.session("cpu") as first:
        pass

    first.process.returncode = 1

    with cpu.session("cpu") as recovered:
        assert recovered is not first
        assert not recovered.closed

    assert first.closed


def test_profile_change_isolation(managers):
    cpu, cuda = managers

    with cpu.session("cpu-v1") as first:
        pass

    with cuda.session("cuda") as gpu:
        pass

    with cpu.session("cpu-v2") as second:
        assert second is not first
        assert first.closed
        assert not gpu.closed


def test_independent_locks(managers):
    cpu, cuda = managers

    cpu_entered = threading.Event()
    cuda_entered = threading.Event()
    release_cpu = threading.Event()
    errors = []

    def cpu_task():
        try:
            with cpu.session("cpu"):
                cpu_entered.set()

                if not release_cpu.wait(timeout=5):
                    raise TimeoutError("CPU release timeout")
        except BaseException as error:
            errors.append(error)

    def cuda_task():
        try:
            with cuda.session("cuda"):
                cuda_entered.set()
        except BaseException as error:
            errors.append(error)

    first = threading.Thread(target=cpu_task)
    second = threading.Thread(target=cuda_task)

    first.start()

    try:
        assert cpu_entered.wait(timeout=2)

        second.start()

        assert cuda_entered.wait(timeout=2), (
            "CUDA blocked by CPU manager"
        )
    finally:
        release_cpu.set()
        first.join(timeout=5)

        if second.ident is not None:
            second.join(timeout=5)

    assert not first.is_alive()
    assert not second.is_alive()
    assert not errors


def test_cpu_retention_is_bounded_and_independent():
    from maintidoc.assistant.worker_manager import cpu_idle_seconds
    timers = []
    class Timer:
        def __init__(self, interval, callback):
            self.interval, self.callback = interval, callback
            timers.append(self)
        def start(self): pass
        def cancel(self): pass
    cpu = WorkerManager(FakeWorker, idle_seconds=cpu_idle_seconds('1800'), timer_factory=Timer)
    cuda = WorkerManager(FakeWorker, timer_factory=Timer)
    try:
        with cpu.session('cpu') as worker: pass
        assert timers[-1].interval == 1800
        with cuda.session('cuda'): pass
        assert timers[-1].interval == 300
        with cpu.session('cpu') as again:
            assert again is worker
        assert timers[-1].interval == 1800
    finally:
        cpu.lifecycle.close()
        cuda.lifecycle.close()
    assert cpu_idle_seconds() == 300


@pytest.mark.parametrize('value', ['', '0', '299', '1801', 'unlimited', '-1', '300.0'])
def test_invalid_cpu_retention_refused(value):
    from maintidoc.assistant.worker_manager import cpu_idle_seconds
    with pytest.raises(ValueError, match='INVALID_CPU_IDLE_SECONDS'):
        cpu_idle_seconds(value)
