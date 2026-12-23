from contextlib import contextmanager
from contextvars import ContextVar
import os
import threading
import time
import io
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from minio import Minio
from minio.error import S3Error
from urllib3 import PoolManager, Timeout
from maintidoc.observability import observed, span
from .model import IngestionError, canonical, digest


DDL = """
CREATE TABLE IF NOT EXISTS s4_recovery_guard (
 singleton integer PRIMARY KEY CHECK(singleton=1), blocked boolean NOT NULL);
INSERT INTO s4_recovery_guard VALUES (1,false) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS s3_document_policy (
 document_id text PRIMARY KEY, blocked boolean NOT NULL DEFAULT false,
 revision bigint NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS s1_documents (
 document_id text NOT NULL, version text NOT NULL, source_sha256 text NOT NULL,
 equipment_type text NOT NULL, authorized_groups text[] NOT NULL,
 usage_authorization text NOT NULL, PRIMARY KEY(document_id,version),
 CHECK(cardinality(authorized_groups)>0));
CREATE TABLE IF NOT EXISTS s1_generations (
 generation_id text PRIMARY KEY, document_id text NOT NULL, version text NOT NULL,
 status text NOT NULL CHECK(status IN ('EXTRACTING','EXTRACTED','FAILED')),
 manifest jsonb NOT NULL, source_key text NOT NULL,
 FOREIGN KEY(document_id,version) REFERENCES s1_documents(document_id,version));
CREATE TABLE IF NOT EXISTS s1_pages (
 generation_id text REFERENCES s1_generations(generation_id), page integer CHECK(page>0),
 width double precision NOT NULL, height double precision NOT NULL,
 PRIMARY KEY(generation_id,page));
CREATE TABLE IF NOT EXISTS s1_elements (
 generation_id text NOT NULL, page integer NOT NULL, element_id text NOT NULL,
 metadata jsonb NOT NULL, PRIMARY KEY(generation_id,element_id),
 FOREIGN KEY(generation_id,page) REFERENCES s1_pages(generation_id,page));
"""


_REQUEST_CONNECTIONS = ContextVar('maintidoc_request_pg_connections', default=None)


class _RequestConnections:
    """P02b (CHG-0468, corrected CHG-0469): read-only connections reused within one request.

    Per Postgres adapter, an idle list: a use checks a connection out exclusively
    (or opens one) and returns it when done, so concurrent threads get distinct
    connections and short-lived worker threads reuse released ones (open
    connections <= peak concurrency per adapter). Each use is its own READ
    COMMITTED READ ONLY transaction, rolled back at the end: every statement still
    reads current authority; no row, policy or result is retained. Writes, locks
    and schema changes never use this pool. All closed when the request ends.
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.idle = {}
        self.opened = []
        self.closed = False

    def acquire(self, owner, connect):
        key = id(owner)
        while True:
            with self.lock:
                if self.closed:
                    return None, None
                candidates = self.idle.get(key)
                connection = candidates.pop() if candidates else None
            if connection is None:
                break
            if (connection.closed or connection.broken
                    or connection.info.transaction_status != psycopg.pq.TransactionStatus.IDLE):
                self._close(connection)
                continue
            return key, connection
        connection = connect()
        with self.lock:
            if self.closed:
                self._close(connection)
                return None, None
            self.opened.append(connection)
        return key, connection

    def release(self, key, connection):
        with self.lock:
            if not self.closed and not connection.closed and not connection.broken:
                self.idle.setdefault(key, []).append(connection)
                return
        self._close(connection)

    def discard(self, key, connection):
        self._close(connection)

    @staticmethod
    def _close(connection):
        try:
            connection.close()
        except Exception:
            pass

    def close(self):
        with self.lock:
            self.closed = True
            opened, self.opened, self.idle = self.opened, [], {}
        for connection in opened:
            self._close(connection)


@contextmanager
def request_connection_scope():
    """Reuse read connections for one request (``MAINTIDOC_REQUEST_DB_REUSE``, default on)."""
    if os.environ.get('MAINTIDOC_REQUEST_DB_REUSE', '1') != '1' or _REQUEST_CONNECTIONS.get() is not None:
        yield
        return
    scope = _RequestConnections()
    token = _REQUEST_CONNECTIONS.set(scope)
    try:
        yield
    finally:
        _REQUEST_CONNECTIONS.reset(token)
        scope.close()


class Postgres:
    def __init__(self, dsn):
        self._dsn = dsn
        self._read_transaction = ContextVar('maintidoc_postgres_read_transaction', default=None)

    @observed('storage.postgres_connect')
    def connection(self):
        from maintidoc.security.outbound import postgres
        postgres(self._dsn)
        for attempt in (0, 1):
            try:
                return psycopg.connect(self._dsn, connect_timeout=5, row_factory=dict_row,
                                       options="-c statement_timeout=10000")
            except psycopg.OperationalError:
                if attempt:
                    raise
                time.sleep(0.05)

    @contextmanager
    def _pooled_read(self):
        """Yield a request-pooled connection inside a read-only transaction, or None."""
        scope = _REQUEST_CONNECTIONS.get()
        if scope is None:
            yield None
            return
        try:
            key, connection = scope.acquire(self, self.connection)
        except psycopg.Error:
            raise IngestionError('STORAGE_UNAVAILABLE') from None
        if connection is None:
            yield None
            return
        try:
            connection.execute('SET TRANSACTION ISOLATION LEVEL READ COMMITTED READ ONLY')
        except psycopg.Error:
            scope.discard(key, connection)
            raise IngestionError('STORAGE_UNAVAILABLE') from None
        healthy = True
        try:
            yield connection
        except psycopg.Error:
            healthy = False
            raise IngestionError('STORAGE_UNAVAILABLE') from None
        finally:
            if healthy and not connection.closed:
                try:
                    connection.rollback()
                except psycopg.Error:
                    healthy = False
            if healthy:
                scope.release(key, connection)
            else:
                scope.discard(key, connection)

    @contextmanager
    def read_transaction(self):
        """Reuse a connection for one verification, with a fresh snapshot per query."""
        if self._read_transaction.get() is not None:
            # Nested verification of the same adapter: READ COMMITTED gives each
            # statement a fresh snapshot, as a new transaction would.
            yield
            return
        with self._pooled_read() as pooled:
            if pooled is not None:
                token = self._read_transaction.set(pooled)
                try:
                    yield
                finally:
                    self._read_transaction.reset(token)
                return
        try:
            with self.connection() as connection:
                connection.execute('SET TRANSACTION ISOLATION LEVEL READ COMMITTED READ ONLY')
                token = self._read_transaction.set(connection)
                try:
                    yield
                finally:
                    self._read_transaction.reset(token)
        except psycopg.Error:
            raise IngestionError('STORAGE_UNAVAILABLE') from None

    @contextmanager
    def read_connection(self):
        current = self._read_transaction.get()
        if current is not None:
            yield current
            return
        with self._pooled_read() as pooled:
            if pooled is not None:
                yield pooled
                return
        with self.connection() as connection:
            yield connection

    def initialize(self):
        with self.connection() as c:
            c.execute(DDL)

    @contextmanager
    def lock(self, scope, timeout=600, *, shared=False):
        # Session locks survive individual metadata transactions and release on crash.
        with self.connection() as c:
            c.autocommit=True
            acquire='pg_try_advisory_lock_shared' if shared else 'pg_try_advisory_lock'
            release='pg_advisory_unlock_shared' if shared else 'pg_advisory_unlock'
            deadline=time.monotonic()+timeout
            while not c.execute('SELECT '+acquire+'(hashtextextended(%s,0)) AS ok',
                                (scope,)).fetchone()['ok']:
                if time.monotonic()>=deadline:raise IngestionError('RESOURCE_LIMIT')
                time.sleep(0.05)
            try:yield
            finally:c.execute('SELECT '+release+'(hashtextextended(%s,0))',(scope,))

    def reserve(self, req, sha, generation, source_key, manifest):
        with self.connection() as c:
            if c.execute("SELECT blocked AND COALESCE(current_setting('maintidoc.recovery',true),'off')!='on' AS blocked FROM s4_recovery_guard WHERE singleton=1").fetchone()['blocked']:raise IngestionError('ACCESS_DENIED')
            policy=c.execute('SELECT blocked FROM s3_document_policy WHERE document_id=%s',(req.document_id,)).fetchone()
            if policy and policy['blocked']:raise IngestionError('ACCESS_DENIED')
            c.execute("INSERT INTO s1_documents VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                      (req.document_id, req.version, sha, req.equipment_type, list(req.authorized_groups), req.usage_authorization))
            row = c.execute("SELECT * FROM s1_documents WHERE document_id=%s AND version=%s FOR UPDATE",
                            (req.document_id, req.version)).fetchone()
            if row['source_sha256'] != sha:
                raise IngestionError("VERSION_CONFLICT")
            if set(row['authorized_groups']) != set(req.authorized_groups) or row['equipment_type'] != req.equipment_type:
                raise IngestionError("METADATA_CONFLICT")
            c.execute("INSERT INTO s1_generations VALUES (%s,%s,%s,'EXTRACTING',%s,%s) ON CONFLICT DO NOTHING",
                      (generation, req.document_id, req.version, Jsonb(manifest), source_key))
            return c.execute("SELECT status FROM s1_generations WHERE generation_id=%s", (generation,)).fetchone()['status']

    def finish(self, generation, pages, elements, manifest):
        with self.connection() as c:
            for page in pages:
                c.execute("INSERT INTO s1_pages VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                          (generation,page['page'],page['width'],page['height']))
            for e in elements:
                c.execute("INSERT INTO s1_elements VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                          (generation,e['page'],e['element_id'],Jsonb(e)))
            c.execute("UPDATE s1_generations SET status='EXTRACTED',manifest=%s WHERE generation_id=%s",
                      (Jsonb(manifest),generation))

    def fail(self, generation):
        with self.connection() as c:
            c.execute("UPDATE s1_generations SET status='FAILED' WHERE generation_id=%s AND status!='EXTRACTED'",(generation,))

    @observed('storage.generation_permission')
    def authorized(self, generation, groups):
        # Authoritative database filter BEFORE metadata or object retrieval.
        with self.read_connection() as c:
            row=c.execute("""SELECT g.*,d.source_sha256,d.authorized_groups,COALESCE(p.revision,0) AS policy_revision FROM s1_generations g
                JOIN s1_documents d USING(document_id,version) LEFT JOIN s3_document_policy p ON p.document_id=g.document_id
                WHERE g.generation_id=%s AND g.status='EXTRACTED'
                AND (COALESCE(current_setting('maintidoc.recovery',true),'off')='on' OR NOT EXISTS (SELECT 1 FROM s4_recovery_guard WHERE blocked)) AND NOT COALESCE(p.blocked,false) AND d.authorized_groups && %s::text[]""",
                (generation,list(groups))).fetchone()
            if row is None:
                raise IngestionError("ACCESS_DENIED")
            return row

    def elements(self, generation, *, element_ids=None, pages=None):
        query = 'SELECT metadata FROM s1_elements WHERE generation_id=%s'
        params = (generation,)
        if element_ids is not None:
            query += ' AND element_id=ANY(%s::text[])'
            params += (list(element_ids),)
        if pages is not None:
            query += ' AND page=ANY(%s::int[])'
            params += (list(pages),)
        with self.read_connection() as c:
            return [r['metadata'] for r in c.execute(query + ' ORDER BY page,element_id', params)]

    def profile_elements(self, generation):
        """Read the extractive profile's text fields in full-report order."""
        with self.read_connection() as c:
            return list(c.execute("""
                SELECT metadata->'page' AS page, metadata->'element_id' AS element_id,
                       metadata->'element_type' AS element_type, metadata->'text' AS text
                FROM s1_elements
                WHERE generation_id=%s AND page<=2
                  AND metadata->>'element_type' IN ('paragraph', 'ocr_text')
                ORDER BY s1_elements.page, s1_elements.element_id
                """, (generation,)))


class Objects:
    def __init__(self, endpoint, access_key, secret_key, bucket='maintidoc-s1', secure=False):
        self.endpoint=endpoint
        self.bucket=bucket
        from maintidoc.security import outbound
        outbound.url(('https://' if secure else 'http://')+endpoint)
        manager=outbound.pool if outbound.enabled() else PoolManager
        self.client=Minio(endpoint,access_key=access_key,secret_key=secret_key,secure=secure,
                          http_client=manager(timeout=Timeout(connect=3,read=10),retries=False,maxsize=10))

    def initialize(self):
        if not self.client.bucket_exists(self.bucket):
            self.client.make_bucket(self.bucket)

    def get(self, key, sha):
        data,_=self.verify_object(key,sha)
        return data

    def verify_object(self, key, sha, *, version=None):
        if version is not None:
            with span('storage.minio_stat'):
                current=self.client.stat_object(self.bucket,key).version_id
            if current==version:
                return None,version
        with span('storage.minio_get'):
            return self._get_verified(key,sha)

    def _get_verified(self, key, sha):
        response=self.client.get_object(self.bucket,key)
        try:
            data=response.read()
            version=response.headers.get('x-amz-version-id')
        finally:
            response.close(); response.release_conn()
        if digest(data)!=sha:
            raise IngestionError("CONSISTENCY_FAILED")
        return data,version if version and version!='null' else None

    def put(self, key, data):
        sha=digest(data)
        try:
            self.client.stat_object(self.bucket,key)
        except S3Error as e:
            if e.code not in ('NoSuchKey','NoSuchObject'):
                raise
        else:
            self.get(key,sha)  # Never overwrite an object, even on a hash mismatch.
            return sha
        self.client.put_object(self.bucket,key,io.BytesIO(data),len(data))
        self.get(key,sha)
        return sha
