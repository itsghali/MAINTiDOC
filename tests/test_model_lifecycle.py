from contextlib import contextmanager

import pytest

from maintidoc.assistant.model_lifecycle import (
    ModelLifecycle, IDLE_SECONDS
)

from maintidoc.ingestion.model import IngestionError


class FakeTimer:

    def __init__(self, interval, callback):
        self.interval = interval
        self.callback = callback
        self.started = False
        self.cancelled = False

    def start(self):
        self.started = True

    def cancel(self):
        self.cancelled = True

    def fire(self):
        # Simulate a callback racing with cancellation.
        self.callback()


@pytest.fixture
def environment():

    events = []
    timers = []

    resources = {
        "loaded": False,
        "exclusive": False,
        "fail_prepare": False,
        "fail_release": False
    }

    @contextmanager
    def exclusive():

        assert not resources["exclusive"]

        resources["exclusive"] = True

        try:
            yield
        finally:
            resources["exclusive"] = False

    def prepare():

        assert resources["exclusive"]

        if resources["fail_prepare"]:
            raise RuntimeError("load failure")

        if not resources["loaded"]:
            events.append("load")
            resources["loaded"] = True
        else:
            events.append("reuse")

    def release():

        assert resources["exclusive"]

        if resources["fail_release"]:
            raise RuntimeError("release failure")

        resources["loaded"] = False

        events.append("release")

    def timer_factory(interval, callback):

        timer = FakeTimer(interval, callback)
        timers.append(timer)

        return timer

    manager = ModelLifecycle(
        prepare,
        release,
        exclusive,
        timer_factory=timer_factory
    )

    return manager, resources, events, timers


def test_startup_prewarm(environment):

    manager, resources, events, timers = environment

    assert manager.state == "STOPPED"

    manager.prewarm()

    assert manager.state == "IDLE"
    assert resources["loaded"]
    assert events == ["load"]
    assert timers[0].started
    assert timers[0].interval == IDLE_SECONDS
    assert IDLE_SECONDS == 300


def test_warm_session_reuses_models(environment):

    manager, resources, events, timers = environment

    manager.prewarm()

    with manager.session():

        assert manager.state == "BUSY"
        assert resources["loaded"]

    assert events == ["load", "reuse"]
    assert timers[0].cancelled


def test_idle_timeout_releases_models(environment):

    manager, resources, events, timers = environment

    manager.prewarm()

    timers[-1].fire()

    assert manager.state == "STOPPED"
    assert not resources["loaded"]
    assert events == ["load", "release"]


def test_stale_timer_cannot_interrupt_request(environment):

    manager, resources, events, timers = environment

    manager.prewarm()

    old = timers[-1]

    with manager.session():

        old.fire()

        assert manager.state == "BUSY"
        assert resources["loaded"]
        assert "release" not in events

    old.fire()

    assert resources["loaded"]

    timers[-1].fire()

    assert not resources["loaded"]


def test_reload_after_expiry(environment):

    manager, resources, events, timers = environment

    manager.prewarm()

    timers[-1].fire()

    with manager.session():
        assert resources["loaded"]

    assert events == ["load", "release", "load"]


def test_request_failure_cleans_up(environment):

    manager, resources, events, timers = environment

    with pytest.raises(RuntimeError):

        with manager.session():
            raise RuntimeError("request failure")

    assert manager.state == "STOPPED"
    assert not resources["loaded"]
    assert not timers


def test_prepare_failure_cleans_up(environment):

    manager, resources, events, timers = environment

    resources["fail_prepare"] = True

    with pytest.raises(RuntimeError):
        manager.prewarm()

    assert manager.state == "STOPPED"
    assert not resources["loaded"]
    assert events == ["release"]


def test_cleanup_failure_fails_closed(environment):

    manager, resources, events, timers = environment

    manager.prewarm()

    resources["fail_release"] = True

    timers[-1].fire()

    assert manager.state == "FAULTED"

    with pytest.raises(IngestionError):
        manager.prewarm()

    resources["fail_release"] = False

    manager.close()

    assert manager.state == "STOPPED"
    assert not resources["loaded"]


def test_close_releases_resources(environment):

    manager, resources, events, timers = environment

    manager.prewarm()
    manager.close()
    manager.close()

    assert manager.state == "STOPPED"
    assert not resources["loaded"]
    assert timers[-1].cancelled
    assert events.count("release") == 1

    with pytest.raises(IngestionError):
        manager.prewarm()


def test_close_during_active_session_refused(environment):

    manager, resources, events, timers = environment

    with manager.session():

        with pytest.raises(IngestionError):
            manager.close()

        assert resources["loaded"]
        assert manager.state == "BUSY"


def test_nested_session_refused(environment):

    manager, resources, events, timers = environment

    with manager.session():

        with pytest.raises(IngestionError):

            with manager.session():
                pass

        assert manager.state == "BUSY"


def test_concurrent_sessions_are_serialized(environment):

    import threading

    manager, resources, events, timers = environment

    entered = threading.Event()
    attempted = threading.Event()
    second_entered = threading.Event()
    errors = []

    def second():

        attempted.set()

        try:

            with manager.session():
                second_entered.set()

        except Exception as error:
            errors.append(error)

    with manager.session():

        entered.set()

        thread = threading.Thread(target=second)

        thread.start()

        assert attempted.wait(2)
        assert not second_entered.is_set()

    thread.join(timeout=5)

    assert not thread.is_alive()
    assert not errors
    assert second_entered.is_set()
    assert events == ["load", "reuse"]
