"""Independent persistent worker ownership and recovery."""

import threading
from contextlib import contextmanager
from maintidoc.assistant.model_lifecycle import ModelLifecycle, IDLE_SECONDS


def cpu_idle_seconds(value=None):
    """Local opt-in, bounded retention; defaults preserve existing policy."""
    if value is None:
        return IDLE_SECONDS
    if not isinstance(value, str) or not value.isascii() or not value.isdecimal():
        raise ValueError("INVALID_CPU_IDLE_SECONDS")
    seconds = int(value)
    if not IDLE_SECONDS <= seconds <= 1800:
        raise ValueError("INVALID_CPU_IDLE_SECONDS")
    return seconds


class WorkerManager:
    def __init__(self, factory, *, idle_seconds=IDLE_SECONDS, timer_factory=threading.Timer):
        self._factory = factory
        self._client = None
        self._lock = threading.RLock()
        self.lifecycle = ModelLifecycle(
            self._prepare, self.release, lambda: self._lock,
            idle_seconds=idle_seconds, timer_factory=timer_factory,
        )

    def release(self):
        with self._lock:
            if self._client is not None:
                self._client.close()
                self._client = None

    def _prepare(self, profile):
        if self._client is not None and (
            self._client.profile != profile or self._client.process.poll() is not None
        ):
            self.release()
        if self._client is None:
            self._client = self._factory(profile)

    @contextmanager
    def session(self, profile):
        # Only the helper and its configuration outlive a call. Each placement
        # has an independent generation counter and bounded idle timer.
        with self.lifecycle.session(profile):
            yield self._client
