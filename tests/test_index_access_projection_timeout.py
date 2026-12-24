"""Store-free regression for the A->B->A live failure (P7-S2 P01).

In the live run a filtered Qdrant ``set_payload(wait=True)`` issued by
``IndexService.change_access`` completed in 18.2 s while the client timeout is
15 s. qdrant-client raised ``ResponseHandlingException(ReadTimeout)`` and
``change_access`` reported ``STORAGE_UNAVAILABLE`` although the store had
accepted and applied the write. These tests pin the corrected behaviour: one
idempotent resend on a client-side transport timeout, while any other error or
a repeated timeout stays a fail-closed ``STORAGE_UNAVAILABLE`` with the
document still blocked.
"""
from contextlib import contextmanager
from types import SimpleNamespace

import httpx
import pytest
from qdrant_client.http.exceptions import ResponseHandlingException

from maintidoc.indexing.service import IndexService
from maintidoc.indexing.vectors import VectorStore
from maintidoc.ingestion.model import IngestionError


def timeout():
    # Exact shape produced by qdrant-client 1.x on an HTTP read timeout.
    return ResponseHandlingException(httpx.ReadTimeout('timed out'))


class Rows:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return list(self.rows)

    def fetchone(self):
        return self.rows[0] if self.rows else None


class Database:
    """Minimal metadata store for one document and one BUILDING index run."""

    def __init__(self):
        self.groups = ['group_a']
        self.policy = None
        self.run = dict(index_id='run-1', extraction_generation='gen-1', document_id='doc-1',
                        version='v1', status='BUILDING',
                        manifest=dict(authorized_groups=['group_a'], counts={'text': 0, 'visual': 0}))

    @contextmanager
    def lock(self, scope, timeout=600, *, shared=False):
        yield

    @contextmanager
    def connection(self):
        yield self

    def execute(self, sql, params=()):
        if sql.startswith('SELECT authorized_groups FROM s1_documents'):
            return Rows([{'authorized_groups': list(self.groups)}])
        if sql.startswith('INSERT INTO s3_document_policy'):
            revision = (self.policy or {}).get('revision', 0) + 1
            self.policy = {'blocked': True, 'revision': revision}
        elif sql.startswith('UPDATE s1_documents'):
            self.groups = list(params[0])
        elif sql.startswith('SELECT * FROM s2_index_runs'):
            return Rows([dict(self.run)])
        elif sql.startswith('UPDATE s3_document_policy SET blocked=false'):
            self.policy['blocked'] = False
        return Rows([])


class Client:
    def __init__(self, failures):
        self.failures = list(failures)
        self.calls = []

    def set_payload(self, name, payload, points=None, wait=True):
        self.calls.append((name, payload['authorized_groups']))
        if self.failures:
            raise self.failures.pop(0)
        return SimpleNamespace(status='completed')


def service(failures):
    database = Database()
    principal = SimpleNamespace(groups=frozenset({'group_a', 'group_b'}))
    ingestion = SimpleNamespace(database=database, principal=lambda subject, write=False: principal)
    store = VectorStore.__new__(VectorStore)
    store.client = Client(failures)
    return IndexService(ingestion, store), database, store.client


def test_slow_but_applied_payload_update_is_not_storage_unavailable():
    index, database, client = service([timeout()])
    result = index.change_access('writer', 'doc-1', ['group_b'])
    assert result == {'document_id': 'doc-1', 'blocked': False, 'authorized_groups': ['group_b']}
    assert client.calls == [('maintidoc_text_chunks', ['group_b'])] * 2 + [('maintidoc_visual_assets', ['group_b'])]
    assert database.policy == {'blocked': False, 'revision': 1}


def test_repeated_timeout_stays_storage_unavailable_and_blocked():
    index, database, client = service([timeout(), timeout()])
    with pytest.raises(IngestionError) as error:
        index.change_access('writer', 'doc-1', ['group_b'])
    assert error.value.code == 'STORAGE_UNAVAILABLE'
    assert len(client.calls) == 2
    assert database.policy == {'blocked': True, 'revision': 1}


@pytest.mark.parametrize('failure', [RuntimeError(), ResponseHandlingException(ValueError('bad body'))])
def test_non_transport_error_is_not_retried(failure):
    index, database, client = service([failure])
    with pytest.raises(IngestionError) as error:
        index.change_access('writer', 'doc-1', ['group_b'])
    assert error.value.code == 'STORAGE_UNAVAILABLE'
    assert len(client.calls) == 1
    assert database.policy == {'blocked': True, 'revision': 1}
