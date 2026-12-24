"""R1-B: coordinated startup readiness and request admission.

States (exposed by the authenticated health endpoint):

* ``starting``    application initialization is underway;
* ``warming``     required model preparation (prewarm) is underway;
* ``ready``       the selected inference configuration is resident;
* ``degraded``    the normal configuration cannot currently be guaranteed
                  (e.g. reranker not resident because of commit headroom);
* ``unavailable`` requests cannot safely execute (e.g. the query encoder
                  itself does not fit in the remaining commit).

A request never contends with an incompatible prewarm: while the runtime is
``starting``/``warming`` the job stays ``QUEUED`` and waits on a condition
(bounded, cancellable) instead of blocking 60 s on the database GPU lock.
A prewarm (startup or retry) never starts while a request is executing.
"""

import os
import threading
import time
from contextlib import contextmanager

from maintidoc.ingestion.model import IngestionError

STATES = frozenset({'starting', 'warming', 'ready', 'degraded', 'unavailable'})
WAIT_VARIABLE = 'MAINTIDOC_READINESS_WAIT_SECONDS'
DEFAULT_WAIT_SECONDS = 900
WAIT_BOUNDS = (30, 1800)
RETRY_SECONDS = 120
MAX_PREWARM_ATTEMPTS = 3


def readiness_wait_seconds(environ=None):
    env = os.environ if environ is None else environ
    raw = env.get(WAIT_VARIABLE)
    if raw is None:
        return DEFAULT_WAIT_SECONDS
    if not raw.isascii() or not raw.isdecimal() or not WAIT_BOUNDS[0] <= int(raw) <= WAIT_BOUNDS[1]:
        raise ValueError('INVALID_READINESS_WAIT')
    return int(raw)


class RuntimeReadiness:
    def __init__(self, *, prewarm_enabled, clock=time.monotonic, wait_seconds=None, resident_probe=None):
        self._condition = threading.Condition()
        self._clock = clock
        self._status = 'starting' if prewarm_enabled else ('degraded' if resident_probe else 'ready')
        self._resident_probe = resident_probe
        self._detail = {}
        self._active = 0
        self._closed = False
        self._prewarm_running = False
        self._last_attempt = None
        self._wait_seconds = readiness_wait_seconds() if wait_seconds is None else wait_seconds
        self.prewarm_enabled = prewarm_enabled
        self.prewarm_attempts = 0

    def _refresh_residency(self):
        # The caller holds the condition. Do not compete with startup or
        # reinterpret an admission refusal as a warm runtime. The probe is
        # bounded and read-only (process poll plus local Ollama /ps).
        if (self._resident_probe is None or self._closed or
                self._status in {'starting', 'warming', 'unavailable'}):
            return
        try:
            result = self._resident_probe()
        except Exception:
            result = {'ready': False, 'resident': [], 'qwen_resident': False}
        residency = dict(self._detail.get('residency') or {})
        residency.update(resident=result['resident'], qwen_resident=result['qwen_resident'])
        if result['ready']:
            self._status = 'ready'
            residency['mode'] = 'full'
            self._detail.pop('reason', None)
        else:
            if self._status == 'ready' or not self._detail.get('reason'):
                self._detail['reason'] = 'RESIDENCY_LOST'
            self._status = 'degraded'
            residency['mode'] = 'staged'
        self._detail['residency'] = residency

    # -- observation ---------------------------------------------------
    @property
    def status(self):
        with self._condition:
            self._refresh_residency()
            return self._status

    def snapshot(self):
        with self._condition:
            self._refresh_residency()
            return dict(status=self._status, active_requests=self._active,
                        prewarm_running=self._prewarm_running,
                        prewarm_attempts=self.prewarm_attempts, **self._detail)

    def set_status(self, status, **detail):
        if status not in STATES:
            raise ValueError('INVALID_READINESS_STATE')
        with self._condition:
            self._status = status
            self._detail = {k: v for k, v in detail.items() if v is not None}
            self._condition.notify_all()

    # -- prewarm coordination -------------------------------------------
    def begin_prewarm(self, *, retry=False):
        """Return True when this caller now owns the (single) prewarm."""
        with self._condition:
            if self._closed or self._prewarm_running or self._active:
                return False
            now = self._clock()
            if retry and (self.prewarm_attempts >= MAX_PREWARM_ATTEMPTS or
                          (self._last_attempt is not None and now - self._last_attempt < RETRY_SECONDS)):
                return False
            self._prewarm_running = True
            self._last_attempt = now
            self.prewarm_attempts += 1
            if retry and self._status == 'degraded':
                # R10: a retry only adds optional residents to a working
                # (degraded/staged) runtime. Keep admitting requests instead of
                # blocking them behind it; worker calls serialize per worker.
                self._condition.notify_all()
                return True
            self._status = 'warming'
            self._detail = {}
            self._condition.notify_all()
            return True

    def end_prewarm(self, status, **detail):
        with self._condition:
            self._prewarm_running = False
            if self._closed:
                return
            self._status = status if status in STATES else 'degraded'
            self._detail = {k: v for k, v in detail.items() if v is not None}
            self._condition.notify_all()

    def retry_due(self):
        with self._condition:
            return (not self._closed and not self._prewarm_running and not self._active
                    and self._status in {'degraded', 'unavailable'}
                    and self.prewarm_attempts < MAX_PREWARM_ATTEMPTS
                    and self._detail.get('reason') != 'RESIDENCY_LOST'
                    and (self._last_attempt is None or self._clock() - self._last_attempt >= RETRY_SECONDS))

    # -- request admission ------------------------------------------------
    def wait_until_admissible(self, *, cancelled=lambda: False, poll=0.5):
        """Block (bounded) while starting/warming. Return the admission class.

        ``warm``     runtime was ready on arrival;
        ``warming``  request waited for the startup/retry prewarm;
        ``degraded`` normal configuration not guaranteed (cold or staged);
        Raises EXECUTION_CANCELLED, or RESOURCE_LIMIT when the wait bound is
        exceeded or the runtime is unavailable.
        """
        started = self._clock()
        waited = False
        with self._condition:
            while True:
                if self._closed or cancelled():
                    raise IngestionError('EXECUTION_CANCELLED')
                if self._status in {'starting', 'warming'}:
                    waited = True
                    remaining = self._wait_seconds - (self._clock() - started)
                    if remaining <= 0:
                        raise IngestionError('RESOURCE_LIMIT', reason='READINESS_WAIT_EXCEEDED')
                    self._condition.wait(timeout=min(poll, remaining))
                    continue
                self._refresh_residency()
                if self._status == 'unavailable':
                    raise IngestionError('RESOURCE_LIMIT', reason='RUNTIME_UNAVAILABLE')
                # Reserve before releasing the condition: a retry prewarm can
                # no longer start between admission and execution.
                self._active += 1
                if self._status == 'degraded':
                    return 'degraded', self._clock() - started
                return ('warming' if waited else 'warm'), self._clock() - started

    def release(self):
        with self._condition:
            self._active = max(0, self._active - 1)
            self._condition.notify_all()

    @contextmanager
    def admitted(self, *, cancelled=lambda: False):
        admission = self.wait_until_admissible(cancelled=cancelled)
        try:
            yield admission
        finally:
            self.release()

    def close(self):
        with self._condition:
            self._closed = True
            self._status = 'unavailable'
            self._detail = {'reason': 'RUNTIME_CLOSED'}
            self._condition.notify_all()
