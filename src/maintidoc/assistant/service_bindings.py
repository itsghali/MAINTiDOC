"""Request-scoped service construction reuse. Never caches authority or data."""
from contextvars import ContextVar
from functools import wraps
import os
from threading import Lock, RLock

from maintidoc.ingestion.model import IngestionError

_SCOPE = ContextVar('maintidoc_question_service_bindings', default=None)


class _Bindings:
    def __init__(self, owner):
        self.owner = owner
        self.lock = RLock()
        self.closed = False
        self.signature = None
        self.entries = {}
        self.manifests = {}
        self.key_locks = {}

    def verified_manifest(self, config, expected, resolver):
        from maintidoc.ingestion.model import canonical, digest
        with self.lock:
            if self.closed:
                raise IngestionError('ACCESS_DENIED')
            key = (id(config), repr(config), digest(canonical(expected).encode('utf-8')))
            if key in self.manifests:
                models, enabled = self.manifests[key]
                return models, enabled, True
            models, enabled, hit = resolver()
            self.manifests[key] = (models, enabled)
            return models, enabled, hit

    def resolve(self, key, document_signature, signature, factory):
        # Only constructed adapters are retained. Do not put rows, ACL results,
        # reports, verified bytes, or evidence in this scope.
        if os.environ.get('MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION', '1') == '1':
            return self._resolve_parallel(key, document_signature, signature, factory)
        with self.lock:
            if self.closed:
                raise IngestionError('ACCESS_DENIED')
            try:
                current = signature()
                if self.signature is not None and current != self.signature:
                    raise IngestionError('ACCESS_DENIED')
                if key in self.entries:
                    prior, adapter = self.entries[key]
                    if document_signature != prior:
                        raise IngestionError('ACCESS_DENIED')
                    return adapter, True
                adapter = factory()
                if signature() != current:
                    raise IngestionError('ACCESS_DENIED')
                self.signature = current
                self.entries[key] = (document_signature, adapter)
                return adapter, False
            except BaseException:
                # If config or construction fails, this scope cannot recover by
                # reusing adapters that were bound before the failure.
                self.close()
                raise

    def _resolve_parallel(self, key, document_signature, signature, factory):
        """P02b (CHG-0467): construct different documents' adapters concurrently.

        Same guarantees as the serial path: the configuration signature is read
        before and after construction and must equal the scope signature; a
        document signature mismatch or any failure closes the scope. Only the
        construction of one key runs outside the scope lock, under that key's lock.
        """
        try:
            with self.lock:
                if self.closed:
                    raise IngestionError('ACCESS_DENIED')
                current = signature()
                if self.signature is not None and current != self.signature:
                    raise IngestionError('ACCESS_DENIED')
                if key in self.entries:
                    prior, adapter = self.entries[key]
                    if document_signature != prior:
                        raise IngestionError('ACCESS_DENIED')
                    return adapter, True
                key_lock = self.key_locks.setdefault(key, Lock())
            with key_lock:
                with self.lock:
                    if self.closed:
                        raise IngestionError('ACCESS_DENIED')
                    if key in self.entries:
                        prior, adapter = self.entries[key]
                        if document_signature != prior:
                            raise IngestionError('ACCESS_DENIED')
                        return adapter, True
                adapter = factory()
                with self.lock:
                    if self.closed or signature() != current or (
                            self.signature is not None and self.signature != current):
                        raise IngestionError('ACCESS_DENIED')
                    self.signature = current
                    self.entries[key] = (document_signature, adapter)
                    return adapter, False
        except BaseException:
            self.close()
            raise

    def close(self):
        with self.lock:
            self.closed = True
            self.entries.clear()
            self.manifests.clear()
            self.signature = None


from contextlib import contextmanager


@contextmanager
def request_service_scope(app):
    """Share one guarded service-binding scope across a multi-step call (e.g. conversation reload).

    P02b (CHG-0468): the same request also reuses its read-only database
    connections (``request_connection_scope``; ``MAINTIDOC_REQUEST_DB_REUSE``).
    """
    from maintidoc.ingestion.storage import request_connection_scope
    with request_connection_scope():
        if os.environ.get('MAINTIDOC_REQUEST_SERVICE_REUSE', '1') != '1' or app is None:
            yield
            return
        existing = _SCOPE.get()
        if existing is not None and existing.owner is app and not existing.closed:
            yield
            return
        scope = _Bindings(app)
        token = _SCOPE.set(scope)
        try:
            yield
        finally:
            scope.close()
            _SCOPE.reset(token)


def request_service_bindings(fn):
    """The scope starts before opening sources and ends on success or failure.

    ContextVar propagation may differ between execution engines. A worker
    without the request context constructs a fresh adapter (no global fallback).
    """
    @wraps(fn)
    def call(*args, **kwargs):
        with request_service_scope(kwargs.get('app')):
            return fn(*args, **kwargs)
    return call


def bindings_for(owner):
    scope = _SCOPE.get()
    return scope if scope is not None and scope.owner is owner else None
