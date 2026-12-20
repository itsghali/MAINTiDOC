"""Opt-in, question-scoped service construction reuse. Never caches authority or data."""
from contextvars import ContextVar
from functools import wraps
import os
from threading import RLock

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

    def close(self):
        with self.lock:
            self.closed = True
            self.entries.clear()
            self.manifests.clear()
            self.signature = None


from contextlib import contextmanager


@contextmanager
def request_service_scope(app):
    """Share one guarded service-binding scope across a multi-step call (e.g. conversation reload)."""
    if os.environ.get('MAINTIDOC_REQUEST_SERVICE_REUSE') != '1' or app is None:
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
