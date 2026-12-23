"""Persistent admission quotas, bounded technical audit and expiry policy."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib,hmac,json,sqlite3,time,uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from filelock import FileLock,Timeout
from pydantic import BaseModel,ConfigDict,Field
from maintidoc.ingestion.model import IngestionError
from maintidoc.assistant.sessions import SessionStore
from .identity import SecurityError
from .content import ContentGuard
from .storage import StorageCodec,parse_hmac_keys,hmac_digest
from .artifacts import private_execution


PER_MINUTE=frozenset({'navigation_per_minute','inference_per_minute'})
# A past minute no longer limits anything: its counter is removed at once, so no per-minute activity trace is kept.
EXPIRED_USAGE="CASE WHEN kind LIKE '%_per_minute' THEN window<?3 ELSE (window+1)*?1<=?2 END"
KINDS=frozenset({'requests','models','mcp','gpu','photos','logins'})|PER_MINUTE


class Policy(BaseModel):
    model_config=ConfigDict(strict=True,extra='forbid')
    retention_seconds:int=Field(default=3600,ge=60,le=86400)
    audit_seconds:int=Field(default=86400,ge=3600,le=604800)
    window_seconds:int=Field(default=3600,ge=60,le=86400)
    requests:int=Field(default=12,ge=1,le=1000)
    models:int=Field(default=96,ge=1,le=10000)
    mcp:int=Field(default=60,ge=1,le=10000)
    gpu:int=Field(default=24,ge=1,le=1000)
    photos:int=Field(default=12,ge=1,le=1000)
    logins:int=Field(default=30,ge=1,le=1000)
    navigation_per_minute:int=Field(default=120,ge=1,le=10000)
    inference_per_minute:int=Field(default=10,ge=1,le=1000)
    max_http:int=Field(default=16,ge=1,le=64)
    max_payload_bytes:int=Field(default=2_000_000,ge=10000,le=8_000_000)
    max_store_bytes:int=Field(default=268_435_456,ge=4_194_304,le=1_073_741_824)


class Governance:
    def __init__(self,root,key,policy=Policy(),*,hmac_keys=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.policy=policy;self.hmac_key,self.verify_hmac_keys=parse_hmac_keys(key,hmac_keys);self.key=self.hmac_key;self.guard=ContentGuard.from_environment()
        self.audit_evictions=0
        self.path=self.root/'governance.sqlite3';self.locks=self.root/'admission-locks';self.locks.mkdir(exist_ok=True)
        self.runtime=self.root/'runtime';self.runtime.mkdir(exist_ok=True)
        with self.db() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS usage(actor TEXT,kind TEXT,window INTEGER,amount INTEGER NOT NULL,PRIMARY KEY(actor,kind,window))')
            conn.execute('CREATE TABLE IF NOT EXISTS reservations(id TEXT PRIMARY KEY,expires INTEGER NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,ts INTEGER NOT NULL,actor TEXT,operation TEXT NOT NULL,status INTEGER NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS erased_subjects(actor TEXT PRIMARY KEY,erased_at INTEGER NOT NULL)')
        self.codec=StorageCodec(key,hmac_keys=hmac_keys,retention=policy.retention_seconds,max_bytes=policy.max_payload_bytes,
            max_store_bytes=policy.max_store_bytes,charger=self.charge_model)
        self.store=SessionStore(self.root/'documentary-v3',codec=self.codec)

    @contextmanager
    def db(self,*,write=True):
        try:
            conn=sqlite3.connect(self.path,timeout=5);conn.execute('PRAGMA secure_delete=ON');conn.execute('PRAGMA max_page_count=16384')
            try:
                conn.execute('BEGIN IMMEDIATE' if write else 'BEGIN');yield conn;conn.commit()
            finally:conn.close()
        except sqlite3.Error:raise SecurityError('GOVERNANCE_UNAVAILABLE',503) from None
    def actor(self,subject):return hmac_digest(self.hmac_key,'quota:',subject)
    def actor_candidates(self,subject):return tuple(dict.fromkeys(hmac_digest(k,'quota:',subject) for k in self.verify_hmac_keys))
    def _is_erased(self,conn,subject):
        candidates=self.actor_candidates(subject)
        placeholders=','.join('?' for _ in candidates)
        return conn.execute(f'SELECT 1 FROM erased_subjects WHERE actor IN ({placeholders})',candidates).fetchone() is not None
    def assert_not_erased(self,subject):
        with self.db(write=False) as conn:
            if self._is_erased(conn,subject):
                raise SecurityError('ACCESS_DENIED',403)
    def reserve(self,subject,kind,count=1,*,reservation=None):
        if kind not in KINDS or type(count) is not int or count<1:
            raise SecurityError('INVALID_ARGUMENTS',422)
        with self.db() as conn:self._reserve(conn,subject,kind,count,reservation=reservation)
    def _reserve(self,conn,subject,kind,count=1,*,reservation=None):
        if kind not in KINDS or type(count) is not int or count<1:
            raise SecurityError('INVALID_ARGUMENTS',422)
        now=int(time.time());window=now//(60 if kind in PER_MINUTE else self.policy.window_seconds);actor=self.actor(subject)
        if self._is_erased(conn,subject):
            raise SecurityError('ACCESS_DENIED',403)
        if reservation and conn.execute('SELECT 1 FROM reservations WHERE id=?',(reservation,)).fetchone():return
        row=conn.execute('SELECT amount FROM usage WHERE actor=? AND kind=? AND window=?',(actor,kind,window)).fetchone()
        if (row[0] if row else 0)+count>getattr(self.policy,kind):raise SecurityError('RATE_LIMITED' if kind in PER_MINUTE else 'USER_QUOTA_EXCEEDED',429)
        conn.execute('INSERT INTO usage VALUES (?,?,?,?) ON CONFLICT(actor,kind,window) DO UPDATE SET amount=amount+excluded.amount',(actor,kind,window,count))
        if reservation:conn.execute('INSERT INTO reservations VALUES (?,?)',(reservation,now+self.policy.audit_seconds))
    def charge_model(self,owner,kind,count,reservation):
        try:self.reserve(owner,'models' if kind=='model' else 'mcp',count,reservation=reservation)
        except SecurityError:raise IngestionError('RESOURCE_LIMIT') from None
    @contextmanager
    def question(self,subject):
        try:
            with FileLock(self.locks/(self.actor(subject)+'.lock'),timeout=0,thread_local=False):
                from .jobs import reservation
                self.reserve(subject,'requests',reservation=reservation())
                # Resolve the workspace before its recursive cleanup on Windows.
                with TemporaryDirectory(prefix='execution-',dir=self.runtime) as folder:
                    target=Path(folder).resolve();root=self.runtime.resolve()
                    if not target.is_relative_to(root) or target==root:
                        raise SecurityError('GOVERNANCE_UNAVAILABLE',503)
                    with private_execution():yield target
        except Timeout:raise SecurityError('USER_REQUEST_ACTIVE',429) from None
    def audit(self,subject,operation,status):
        operations={'profile','documents','source','question','photo','sessions','maintenance','privacy','login','logout','static','conversations','unknown','refused'}
        if operation not in operations or type(status) is not int or not 100<=status<=599:raise SecurityError('GOVERNANCE_UNAVAILABLE',503)
        now=int(time.time())
        with self.db() as conn:
            count=conn.execute('SELECT count(*) FROM audit').fetchone()[0]
            if count>=10000:
                cur=conn.execute('DELETE FROM audit WHERE ts<=?',(now-self.policy.audit_seconds,))
                evicted=cur.rowcount or 0
                count-=evicted
                if count>=10000:
                    need=count-9999
                    cur=conn.execute("DELETE FROM audit WHERE id IN (SELECT id FROM audit WHERE operation IN ('refused','unknown','static') ORDER BY operation<>'refused', ts ASC, rowid ASC LIMIT ?)",(need,))
                    done=cur.rowcount or 0
                    evicted+=done;count-=done
                if count>=10000:
                    need=count-9999
                    cur=conn.execute('DELETE FROM audit WHERE id IN (SELECT id FROM audit ORDER BY ts ASC, rowid ASC LIMIT ?)',(need,))
                    evicted+=cur.rowcount or 0
                self.audit_evictions+=evicted
            conn.execute('INSERT INTO audit VALUES (?,?,?,?,?)',(uuid.uuid4().hex,now,self.actor(subject) if subject else None,operation,status))
    def expired_usage(self,now):return self.policy.window_seconds,now-self.policy.audit_seconds,now//60
    def purge(self):
        now=int(time.time())
        with self.db() as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone():conn.execute('DELETE FROM jobs WHERE expires<=?',(now,))
            conn.execute('DELETE FROM audit WHERE ts<=?',(now-self.policy.audit_seconds,))
            conn.execute('DELETE FROM usage WHERE '+EXPIRED_USAGE,self.expired_usage(now))
            conn.execute('DELETE FROM reservations WHERE expires<=?',(now,))
        return self.store.purge_expired(now)
