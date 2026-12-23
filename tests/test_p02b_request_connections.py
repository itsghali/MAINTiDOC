"""P02b (CHG-0468): read-only Postgres connections reused within one request (no DB needed)."""
import contextvars
import threading

import psycopg
import pytest

from maintidoc.ingestion import storage
from maintidoc.ingestion.model import IngestionError


class FakeConnection:
    def __init__(self, log):
        self.log, self.closed, self.broken = log, False, False
        self.info = type('Info', (), {'transaction_status': psycopg.pq.TransactionStatus.IDLE})()

    def execute(self, sql, *args):
        self.log.append(('execute', id(self), sql))
        if 'boom' in sql:
            raise psycopg.OperationalError('boom')
        self.info.transaction_status = psycopg.pq.TransactionStatus.INTRANS
        return self

    def rollback(self):
        self.log.append(('rollback', id(self)))
        self.info.transaction_status = psycopg.pq.TransactionStatus.IDLE

    def close(self):
        self.closed = True
        self.log.append(('close', id(self)))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@pytest.fixture
def db(monkeypatch):
    log, made = [], []
    pg = storage.Postgres('host=127.0.0.1 dbname=x')

    def connect():
        connection = FakeConnection(log)
        made.append(connection)
        return connection
    monkeypatch.setattr(pg, 'connection', connect)
    monkeypatch.setenv('MAINTIDOC_REQUEST_DB_REUSE', '1')
    return pg, log, made


def _read(pg, sql='SELECT 1'):
    with pg.read_transaction():
        with pg.read_connection() as c:
            c.execute(sql)


def test_sequential_uses_share_one_connection_within_a_request(db):
    pg, log, made = db
    with storage.request_connection_scope():
        for _ in range(5):
            _read(pg)
        with pg.read_connection() as c:
            c.execute('SELECT 2')
        other = []
        # Worker threads of ordered_source_reads run in a copied context.
        context = contextvars.copy_context()
        thread = threading.Thread(target=lambda: other.append(context.run(_read, pg)))
        thread.start(); thread.join()
        assert len(made) == 1 and not any(c.closed for c in made)
        # every use is its own read-only transaction, ended by a rollback
        sets = [e for e in log if e[0] == 'execute' and e[2].startswith('SET TRANSACTION')]
        assert len(sets) == 7 and sum(1 for e in log if e[0] == 'rollback') == 7
    assert all(c.closed for c in made)


def test_without_request_scope_each_read_opens_a_connection(db):
    pg, log, made = db
    _read(pg)
    _read(pg)
    assert len(made) == 2 and all(c.closed for c in made)


def test_flag_off_keeps_the_old_behaviour(db, monkeypatch):
    pg, log, made = db
    monkeypatch.setenv('MAINTIDOC_REQUEST_DB_REUSE', '0')
    with storage.request_connection_scope():
        _read(pg)
        _read(pg)
    assert len(made) == 2


def test_error_discards_connection_and_maps_to_storage_unavailable(db):
    pg, log, made = db
    with storage.request_connection_scope():
        with pytest.raises(IngestionError) as error:
            _read(pg, 'SELECT boom')
        assert error.value.code == 'STORAGE_UNAVAILABLE' and made[0].closed
        _read(pg)
        assert len(made) == 2 and not made[1].closed


def test_authority_refusal_propagates_and_connection_stays_reusable(db):
    pg, log, made = db
    with storage.request_connection_scope():
        with pytest.raises(IngestionError) as error:
            with pg.read_transaction():
                raise IngestionError('ACCESS_DENIED')
        assert error.value.code == 'ACCESS_DENIED'
        _read(pg)
        assert len(made) == 1 and log[-1][0] == 'rollback'


def test_connection_left_in_transaction_is_replaced(db):
    pg, log, made = db
    with storage.request_connection_scope():
        _read(pg)
        made[0].info.transaction_status = psycopg.pq.TransactionStatus.INTRANS
        _read(pg)
        assert len(made) == 2 and made[0].closed


def test_fresh_worker_threads_reuse_released_connections(db):
    """P02b qual-store failure: each ordered_source_reads call starts new threads; the pool must not grow."""
    pg, log, made = db
    with storage.request_connection_scope():
        for _ in range(10):
            context = contextvars.copy_context()
            thread = threading.Thread(target=lambda: context.run(_read, pg))
            thread.start(); thread.join()
        assert len(made) == 1


def test_concurrent_users_get_distinct_connections(db):
    pg, log, made = db
    inside, release = threading.Barrier(3), threading.Event()

    def hold():
        with pg.read_transaction():
            inside.wait()
            release.wait()
    with storage.request_connection_scope():
        threads = []
        for _ in range(3):
            context = contextvars.copy_context()
            threads.append(threading.Thread(target=lambda c=context: c.run(hold)))
        [t.start() for t in threads]
        while sum(1 for e in log if e[0] == 'execute') < 3:
            pass
        release.set()
        [t.join() for t in threads]
        assert len(made) == 3
        _read(pg)
        assert len(made) == 3
    assert all(c.closed for c in made)
