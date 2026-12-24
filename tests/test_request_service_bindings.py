"""No network/model required. Scope isolation and fail-closed reuse contract."""
from contextvars import copy_context
from types import SimpleNamespace

import pytest
from maintidoc.assistant.service_bindings import bindings_for, request_service_bindings
from maintidoc.ingestion.model import IngestionError


def test_reuse_only_within_one_question(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    owner, other = object(), object()
    created = []

    def factory():
        adapter = object()
        created.append(adapter)
        return adapter

    @request_service_bindings
    def ask(*, app):
        scope = bindings_for(app)
        assert bindings_for(other) is None
        first, hit = scope.resolve('doc', 4, lambda: ('cfg',), factory)
        assert not hit
        assert scope.resolve('doc', 4, lambda: ('cfg',), factory) == (first, True)
        second, hit = scope.resolve('other-doc', 4, lambda: ('cfg',), factory)
        assert second is not first and not hit
        return first

    first = ask(app=owner)
    assert bindings_for(owner) is None
    assert ask(app=owner) is not first
    assert len(created) == 4


@pytest.mark.parametrize('changed', ['configuration', 'document', 'new_document'])
def test_changed_inputs_refused(monkeypatch, changed):
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    owner = object()
    @request_service_bindings
    def ask(*, app):
        scope = bindings_for(app)
        scope.resolve('doc', 4, lambda: ('cfg',), object)
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            scope.resolve('new-doc' if changed == 'new_document' else 'doc',
                          5 if changed == 'document' else 4,
                          lambda: ('cfg2' if changed != 'document' else 'cfg',), object)
    ask(app=owner)


def test_config_changes_during_construction_are_refused(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    state = SimpleNamespace(stamp='a')
    def factory():
        state.stamp = 'b'
        return object()
    @request_service_bindings
    def ask(*, app):
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            bindings_for(app).resolve('doc', 4, lambda: state.stamp, factory)
    ask(app=object())


def test_scope_cleared_even_after_failure_and_copied_context_closed(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    owner, contexts = object(), []
    @request_service_bindings
    def ask(*, app):
        scope = bindings_for(app)
        scope.resolve('doc', 4, lambda: 'cfg', object)
        contexts.append(copy_context())
        raise RuntimeError('test failure')
    with pytest.raises(RuntimeError, match='test failure'):
        ask(app=owner)
    assert bindings_for(owner) is None
    def stale():
        scope = bindings_for(owner)
        assert not scope.entries
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            scope.resolve('doc', 4, lambda: 'cfg', object)
    contexts[0].run(stale)


def test_scope_on_by_default_and_none_when_disabled(monkeypatch):
    # P7-S2 (CHG-0348, R3): request-scoped reuse is the default; MAINTIDOC_REQUEST_SERVICE_REUSE=0
    # is the rollback. The former P6-S4 opt-in contract ("no scope by default") is obsolete.
    owner = object()
    @request_service_bindings
    def ask(*, app):
        return bindings_for(app)
    monkeypatch.delenv('MAINTIDOC_REQUEST_SERVICE_REUSE', raising=False)
    scope = ask(app=owner)
    assert scope is not None and scope.owner is owner
    assert bindings_for(owner) is None  # scope closed after the call
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '0')
    assert ask(app=owner) is None


def test_failed_factory_never_reused(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    @request_service_bindings
    def ask(*, app):
        scope = bindings_for(app)
        def fail():
            raise IngestionError('STORAGE_UNAVAILABLE')
        with pytest.raises(IngestionError, match='STORAGE_UNAVAILABLE'):
            scope.resolve('doc', 4, lambda: 'cfg', fail)
        assert not scope.entries
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            scope.resolve('doc', 4, lambda: 'cfg', object)
    ask(app=object())


@pytest.mark.parametrize('fault', [None, 'revoked', 'changed_manifest', 'wrong_pdf', 'bad_vector'])
def test_integrity_instrumentation_keeps_fresh_verification(fault):
    from maintidoc.assistant.grounding import authorize_packet
    from maintidoc.ingestion.model import digest
    from maintidoc.observability import capture_request_diagnostics
    raw = b'original verified document'
    sha = digest(raw)
    row = {'policy_revision': 1, 'manifest': {'version': 1}}
    payload = dict(evidence_id='S1', kind='text', element_id='p1', point_id='pt',
                   vector_sha256='a'*64, page=1, document_id='manual', version='v1',
                   text='This is the original passage.', source_sha256=sha,
                   generation_id='gen', index_id='idx')
    record = SimpleNamespace(id='pt', payload=dict(payload))
    calls = []
    def active(*args):
        calls.append('active')
        return row, None
    def read(*args):
        calls.append('read')
        if fault == 'bad_vector':
            record.payload['vector_sha256'] = 'b'*64
        return [record]
    def source(*args):
        calls.append('source')
        if fault == 'revoked':
            row['policy_revision'] = 2
        if fault == 'changed_manifest':
            row['manifest']['version'] = 2
        return b'wrong' if fault == 'wrong_pdf' else raw
    index = SimpleNamespace(_active=active, read=read, ingestion=SimpleNamespace(source=source))
    with capture_request_diagnostics() as trace:
        if fault is None:
            assert authorize_packet(index, 'alice', 'idx', 1, 'gen', sha, [payload]) == raw
            assert calls == ['active', 'read', 'source', 'active']
            assert {r['operation'] for r in trace.snapshot()['stages']} >= {
                'request.integrity_active', 'request.integrity_records', 'request.integrity_pdf'}
        else:
            code = 'ACCESS_DENIED' if fault in {'revoked', 'changed_manifest'} else 'CONSISTENCY_FAILED'
            with pytest.raises(IngestionError, match=code):
                authorize_packet(index, 'alice', 'idx', 1, 'gen', sha, [payload])


def test_local_preview_adapters_reused_only_within_explicit_scope(monkeypatch):
    import assistant_service as app
    from maintidoc.ingestion.model import Principal
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    monkeypatch.setenv('MAINTIDOC_GENERIC_PREVIEW', '1')
    processing = app._processing
    created = []
    stamp = ['initial']

    def construct(document):
        adapter = SimpleNamespace(ingestion=SimpleNamespace(principals={
            app.SUBJECT: Principal(frozenset({processing.GROUP}), True),
            'denied': Principal(frozenset({'other'}))}))
        created.append(adapter)
        return adapter

    monkeypatch.setattr(processing, 'service', construct)
    monkeypatch.setattr(processing, 'service_binding_stamp', lambda: stamp[0])
    document = {'sha256': 'a'*64, 'pages': 4}

    @request_service_bindings
    def ask(*, app):
        first = app.service(document)
        assert app.service(document) is first
        return first

    first = ask(app=app)
    assert bindings_for(app) is None
    assert ask(app=app) is not first
    assert len(created) == 2
    assert app.service(document) is not app.service(document)
    assert len(created) == 4

    @request_service_bindings
    def changed(*, app):
        app.service(document)
        stamp[0] = 'changed'
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            app.service(document)

    changed(app=app)

    @request_service_bindings
    def wrong_principal(*, app):
        adapter = app.service(document)
        adapter.ingestion.principals = {}
        with pytest.raises(IngestionError, match='ACCESS_DENIED'):
            app.service(document)

    wrong_principal(app=app)
    monkeypatch.delenv('MAINTIDOC_GENERIC_PREVIEW')
    @request_service_bindings
    def original(*, app):
        assert app.service(document) is not app.service(document)
    original(app=app)


def test_verified_manifest_cache_and_observed_worker_unpack(monkeypatch, tmp_path):
    import sys
    sys.path.insert(0, str(tmp_path.parent))
    import assistant_service as app
    from maintidoc.assistant.budget import Budget, scope as budget_scope
    from maintidoc.assistant.service_bindings import _SCOPE, bindings_for
    from maintidoc.ingestion.model import canonical, digest

    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    unhashable_cfg = SimpleNamespace(runtime_versions=(('x', '1'),))
    models = {
        'bge': {'path': app.PATHS['bge']},
        'clip': {'path': app.PATHS['clip']},
    }
    calls = 0

    def resolver():
        nonlocal calls
        calls += 1
        return models, True, False

    @request_service_bindings
    def run_req(*, app):
        sc = bindings_for(app)
        assert sc.verified_manifest(unhashable_cfg, models, resolver) == (models, True, False)
        assert sc.verified_manifest(unhashable_cfg, models, resolver) == (models, True, True)
        return sc

    run_req(app=app)
    assert calls == 1

    called_phases = []
    class _FakeSession:
        def __init__(self):
            self.used = True
            self.runtime = {}
        def call(self, payload, timeout=None):
            called_phases.append(payload['phase'])
            return {'execution': {}, 'vector': [0.0]}
        def __enter__(self): return self
        def __exit__(self, *a): pass

    monkeypatch.setattr(app, 'CUDA_MANAGER', SimpleNamespace(session=lambda profile: _FakeSession()))
    monkeypatch.setattr(app, 'verified_runtime_models', lambda cfg, exp: (models, True))
    monkeypatch.setattr('maintidoc.assistant.runtime_selector.select_runtime', lambda cfg: ('py', 'pp'))
    monkeypatch.setattr('maintidoc.config.subprocess_configuration_stamp', lambda: 'st')
    idx = SimpleNamespace(
        config=SimpleNamespace(runtime_versions=(('x', '1'),)),
        ingestion=SimpleNamespace(config=SimpleNamespace()),
        _assistant_cached_models=models,
        _assistant_model_stamp=digest(canonical(models).encode()),
    )
    @request_service_bindings
    def run_worker(*, app):
        with budget_scope(Budget()):
            app._observed_worker(idx, tmp_path, 'query', question='q')
            assert len(_SCOPE.get().manifests) == 1
    run_worker(app=app)
    assert called_phases == ['query']
