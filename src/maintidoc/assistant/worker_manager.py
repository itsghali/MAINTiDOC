"""Independent persistent worker ownership, sanitized lifecycle events and recovery."""

import hashlib
import json
import logging
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from maintidoc.assistant.model_lifecycle import ModelLifecycle, IDLE_SECONDS


LOG = logging.getLogger('maintidoc.runtime.residency')


def residency_event(event, **fields):
    """Only callers' bounded lifecycle labels, digests and numeric timings."""
    LOG.info('MAINTIDOC_RESIDENCY %s', json.dumps(dict(event=event, utc=datetime.now(timezone.utc).isoformat(),
                                  monotonic_ns=time.monotonic_ns(), **fields), sort_keys=True))


def profile_fingerprint(profile):
    return hashlib.sha256(json.dumps(profile, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def worker_profile(python, pythonpath, versions, private, placement, stamp):
    """Package order is immaterial; dependency search-path order is not."""
    return (python, pythonpath, tuple(sorted(dict(versions).items())), bool(private), placement, tuple(stamp))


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
    def __init__(self, factory, *, idle_seconds=IDLE_SECONDS, timer_factory=threading.Timer, name='worker', clock=time.monotonic):
        self._factory = factory
        self._client = None
        self._lock = threading.RLock()
        self._name = name
        self._generation = 0
        self._idle_seconds = idle_seconds
        self._release_reason = None
        self.lifecycle = ModelLifecycle(
            self._prepare, self._lifecycle_release, lambda: self._lock,
            idle_seconds=idle_seconds, timer_factory=timer_factory, on_event=self._lifecycle_event, clock=clock,
        )

    def _event(self, event, **fields):
        client = self._client
        residency_event(event, worker=self._name, generation=self._generation,
                        fingerprint=profile_fingerprint(client.profile) if client is not None else None,
                        **fields)

    def _lifecycle_event(self, event):
        self._release_reason = (
            "process_death" if event == "session_failure" and self._client is not None
            and self._client.process.poll() is not None else event
        )

    def _lifecycle_release(self):
        reason = self._release_reason or 'session_failure'
        self._release_reason = None
        self.release(reason=reason)

    def release(self, *, reason='explicit_release'):
        with self._lock:
            if self._client is not None:
                started = time.perf_counter()
                if reason == "idle_eviction" and self._client.process.poll() is not None:
                    reason = "process_death"
                self._event(reason)
                self._client.resident = ()
                self._client.close()
                self._event('worker_released', seconds=round(time.perf_counter()-started, 6))
                self._client = None

    def _prepare(self, profile):
        if self._client is not None:
            if self._client.process.poll() is not None:
                self.release(reason='process_death')
            elif self._client.profile != profile:
                self._event('profile_changed', next_fingerprint=profile_fingerprint(profile))
                self.release(reason='configuration_invalidated')
        if self._client is None:
            started = time.perf_counter()
            self._client = self._factory(profile)
            self._generation += 1
            self._event('worker_created', idle_seconds=self._idle_seconds,
                        seconds=round(time.perf_counter()-started, 6))

    def snapshot(self, *, stamp=None, private=None):
        """No worker IPC, model load, or blocking behind a long inference call."""
        client = self._client
        if client is None or client.process.poll() is not None or not self.lifecycle.resident_candidate():
            return dict(alive=False, resident=(), generation=self._generation, compatible=False)
        compatible = stamp is None or (len(client.profile) == 6 and
            client.profile[3] == private and client.profile[5] == stamp)
        resident = tuple(getattr(client, 'resident', ()))
        generation = self._generation
        if client is not self._client or client.process.poll() is not None or not self.lifecycle.resident_candidate():
            return dict(alive=False, resident=(), generation=generation, compatible=False)
        return dict(alive=True, resident=resident, generation=generation, compatible=compatible,
                    fingerprint=profile_fingerprint(client.profile))

    @contextmanager
    def session(self, profile):
        with self.lifecycle.session(profile):
            yield self._client
