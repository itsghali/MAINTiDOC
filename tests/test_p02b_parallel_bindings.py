"""P02b (CHG-0467): request-scoped adapters of different documents build concurrently."""
import threading
import time

import pytest

from maintidoc.assistant.service_bindings import _Bindings
from maintidoc.ingestion.model import IngestionError


def _scope():
    return _Bindings(object())


def test_different_documents_construct_concurrently(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION', '1')
    scope, running, peak = _scope(), [0], [0]
    lock = threading.Lock()

    def factory():
        with lock:
            running[0] += 1
            peak[0] = max(peak[0], running[0])
        time.sleep(0.2)
        with lock:
            running[0] -= 1
        return object()
    threads = [threading.Thread(target=scope.resolve, args=(k, 1, lambda: 'sig', factory)) for k in 'abcd']
    started = time.monotonic()
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert peak[0] >= 2 and time.monotonic() - started < 0.6
    assert set(scope.entries) == set('abcd')


def test_same_document_constructed_once_under_concurrency(monkeypatch):
    monkeypatch.setenv('MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION', '1')
    scope, built, results = _scope(), [], []

    def factory():
        time.sleep(0.1)
        built.append(1)
        return object()
    threads = [threading.Thread(target=lambda: results.append(scope.resolve('a', 1, lambda: 'sig', factory)))
               for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(built) == 1 and len({id(adapter) for adapter, _ in results}) == 1
    assert sorted(hit for _, hit in results) == [False, True, True, True]


@pytest.mark.parametrize('flag', ['0', '1'])
def test_signature_change_during_construction_refuses_and_closes(monkeypatch, flag):
    monkeypatch.setenv('MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION', flag)
    scope, state = _scope(), {'sig': 'one'}

    def factory():
        state['sig'] = 'two'
        return object()
    with pytest.raises(IngestionError) as error:
        scope.resolve('a', 1, lambda: state['sig'], factory)
    assert error.value.code == 'ACCESS_DENIED' and scope.closed and not scope.entries


@pytest.mark.parametrize('flag', ['0', '1'])
def test_document_signature_mismatch_and_factory_failure_close_scope(monkeypatch, flag):
    monkeypatch.setenv('MAINTIDOC_PARALLEL_ADAPTER_CONSTRUCTION', flag)
    scope = _scope()
    scope.resolve('a', 1, lambda: 'sig', object)
    with pytest.raises(IngestionError):
        scope.resolve('a', 2, lambda: 'sig', object)
    assert scope.closed
    failing = _scope()
    with pytest.raises(RuntimeError):
        failing.resolve('b', 1, lambda: 'sig', lambda: (_ for _ in ()).throw(RuntimeError('boom')))
    assert failing.closed
    with pytest.raises(IngestionError):
        failing.resolve('c', 1, lambda: 'sig', object)
