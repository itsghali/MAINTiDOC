"""Serialized model lifecycle with bounded idle retention."""

import threading
import time

from contextlib import contextmanager

from maintidoc.ingestion.model import IngestionError


IDLE_SECONDS = 300


class ModelLifecycle:

    def __init__(
        self,
        prepare,
        release,
        exclusive,
        *,
        idle_seconds=IDLE_SECONDS,
        timer_factory=threading.Timer,
        on_event=lambda event: None,
        clock=time.monotonic,
    ):

        if idle_seconds <= 0:
            raise ValueError("INVALID_IDLE_TIMEOUT")

        self._prepare = prepare
        self._release = release
        self._exclusive = exclusive
        self._idle_seconds = idle_seconds
        self._timer_factory = timer_factory
        self._on_event = on_event
        self._clock = clock
        self._idle_deadline = None

        self._lock = threading.RLock()
        self._timer = None
        self._generation = 0
        self._requests = 0
        self._state = "STOPPED"
        self._closed = False

    @property
    def state(self):
        with self._lock:
            return self._state

    def expired(self):
        deadline = self._idle_deadline
        return self._state == "STOPPING" or (deadline is not None and self._clock() >= deadline)

    def resident_candidate(self):
        # Lock-free observation for health polling; never wait behind inference.
        return not self._closed and self._state in {"IDLE", "BUSY"} and not self.expired()

    def _cancel_timer(self):

        self._idle_deadline = None
        self._generation += 1

        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _arm_timer(self):

        self._cancel_timer()
        if self._requests:
            return

        generation = self._generation
        self._idle_deadline = self._clock() + self._idle_seconds

        self._timer = self._timer_factory(
            self._idle_seconds,
            lambda: self._expire(generation)
        )

        self._timer.daemon = True
        self._timer.start()

    @contextmanager
    def request(self):
        """Suspend expiry between graph stages, even across worker threads."""
        with self._lock:
            if self.expired():
                self._expire(self._generation)
            self._requests += 1
            self._cancel_timer()
        try:
            yield
        finally:
            with self._lock:
                self._requests -= 1
                if not self._requests and self._state == 'IDLE':
                    self._arm_timer()

    def _expire(self, generation):

        with self._lock:

            if (
                self._closed
                or generation != self._generation
                or self._state != "IDLE"
            ):
                return

            self._state = "STOPPING"
            self._cancel_timer()
            self._on_event("idle_eviction")

            try:

                with self._exclusive():
                    self._release()

                self._state = "STOPPED"

            except Exception:

                # Do not silently report successful cleanup.
                self._state = "FAULTED"

    @contextmanager
    def session(self, *prepare_args):

        with self._lock:
            if self.expired():
                self._expire(self._generation)

            if (
                self._closed
                or self._state in {
                    "FAULTED", "BUSY", "LOADING"
                }
            ):
                raise IngestionError(
                    "MODEL_UNAVAILABLE"
                )

            self._cancel_timer()

            try:

                with self._exclusive():

                    try:

                        self._state = "LOADING"

                        # Prepare must verify actual residency,
                        # asset identity and resource admission.
                        # It may reuse already loaded models.
                        self._prepare(*prepare_args)

                        self._state = "BUSY"

                        yield

                    except BaseException:

                        self._state = "FAULTED"

                        self._on_event("session_failure")
                        try:
                            self._release()
                        except Exception:
                            pass
                        else:
                            self._state = "STOPPED"

                        raise

                    else:
                        self._state = "IDLE"

            except BaseException:

                if self._state != "STOPPED":
                    self._state = "FAULTED"

                raise

            try:

                self._arm_timer()

            except Exception:

                self._state = "FAULTED"

                raise IngestionError(
                    "MODEL_UNAVAILABLE"
                ) from None

    def prewarm(self):

        # Startup uses the same exclusion and failure policy
        # as an ordinary session.
        with self.session():
            pass

    def close(self):

        with self._lock:

            if self._closed:
                return

            if self._state in {"BUSY", "LOADING"}:
                raise IngestionError(
                    "RESOURCE_LIMIT"
                )

            self._cancel_timer()

            if self._state != "STOPPED":
                self._on_event("shutdown")

                try:

                    with self._exclusive():
                        self._release()

                except Exception:

                    self._state = "FAULTED"

                    raise IngestionError(
                        "MODEL_UNAVAILABLE"
                    ) from None

            self._state = "STOPPED"
            self._closed = True
