"""Local durable sessions. Server-private IDs, checkpoints and identity inputs.

Only human-pause recovery is supported. A crashed automatic stage is never
replayed. Approval here creates no MCP token and performs no external action.
"""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import time
from uuid import uuid4

from filelock import FileLock, Timeout
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from pydantic import ValidationError

from maintidoc.assistant.budget import Budget
from maintidoc.assistant.grounding import receipt
from maintidoc.assistant.orchestration import Ports, TicketDraft, build_graph
from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.observability import observed

PAUSE='interruption_approbation_humaine'


def checksum(value):
    return digest(canonical(value).encode('utf-8'))


def draft_digest(owner, result):
    state=result['orchestration']
    return checksum(dict(user_id=owner,revision=state['draft_revision'],ticket=state['ticket_draft']))


class Handle:
    def __init__(self,store,session_id,owner):
        self.store=store;self.id=session_id;self.owner=owner
        self.conn=store.connect()
        self.checkpointer=(store.codec.checkpoint(self.conn) if store.codec else SqliteSaver(self.conn,serde=JsonPlusSerializer(
            pickle_fallback=False,allowed_json_modules=(),allowed_msgpack_modules=())))
        self.config=dict(configurable=dict(thread_id=self.id),callbacks=[])

    def charge(self,model,mcp,kind,label,count):
        # Commit reservation before the actual effect. Failed attempts stay paid.
        if self.store.codec and self.store.codec.charger:
            self.store.codec.charger(self.owner,kind,count,f'{self.id}:{model}:{mcp}:{kind}')
        with self.store.transaction() as conn:
            self.store.alive(conn,self.id)
            row=conn.execute('SELECT * FROM sessions WHERE id=? AND owner=?',(self.id,self.store.owner_key(self.owner))).fetchone()
            if row is None or row['status']!='RUNNING':raise IngestionError('ACCESS_DENIED')
            if (row['model_calls'],row['mcp_calls'])!=(model,mcp):raise IngestionError('CONSISTENCY_FAILED', reason='BUDGET_MISMATCH')
            new_model=model+(count if kind=='model' else 0)
            new_mcp=mcp+(count if kind=='mcp' else 0)
            if new_model>6 or new_mcp>3:raise IngestionError('RESOURCE_LIMIT')
            updated=conn.execute('UPDATE sessions SET model_calls=?,mcp_calls=? WHERE id=? AND model_calls=? AND mcp_calls=?',
                                (new_model,new_mcp,self.id,model,mcp)).rowcount
            if updated!=1:raise IngestionError('SESSION_CONFLICT')
            self.store.event(conn,self.id,'budget',0,checksum(dict(kind=kind,label=label,count=count)))

    def finish(self,result):
        state=result['orchestration']
        state.update(session_id=self.id,draft_revision=0,approval_status='pending' if state['ticket_draft'] else 'not_applicable',
                     approved_draft_sha256='',approved_user_id='')
        result['verification']=receipt(result)
        budget=result['execution']['budget']
        with self.store.transaction() as conn:
            self.store.alive(conn,self.id)
            row=conn.execute('SELECT * FROM sessions WHERE id=? AND owner=?',(self.id,self.store.owner_key(self.owner))).fetchone()
            if row is None or row['status']!='RUNNING':raise IngestionError('SESSION_CONFLICT')
            if (row['model_calls'],row['mcp_calls'])!=(budget['model'],budget['mcp']):raise IngestionError('CONSISTENCY_FAILED', reason='BUDGET_MISMATCH')
            status='PAUSED' if state['status']=='awaiting_approval' else 'COMPLETE'
            conn.execute('UPDATE sessions SET status=?,payload=?,payload_sha=? WHERE id=?',
                         (status,self.store.encode(result),checksum(result),self.id))
            self.store.event(conn,self.id,'finished',0,checksum(result))

    def close(self):self.conn.close()


class SessionStore:
    def __init__(self,root,*,codec=None):
        self.codec=codec
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.path=self.root/'sessions.sqlite'
        try:
            with self.transaction() as conn:
                conn.execute('PRAGMA journal_mode=WAL')
                conn.executescript('''
                    CREATE TABLE IF NOT EXISTS sessions (
                        id TEXT PRIMARY KEY,owner TEXT NOT NULL,document_sha TEXT NOT NULL,
                        status TEXT NOT NULL,revision INTEGER NOT NULL DEFAULT 0,
                        model_calls INTEGER NOT NULL DEFAULT 0 CHECK(model_calls BETWEEN 0 AND 6),
                        mcp_calls INTEGER NOT NULL DEFAULT 0 CHECK(mcp_calls BETWEEN 0 AND 3),
                        runtime_stamp TEXT NOT NULL,payload TEXT,payload_sha TEXT);
                    CREATE TABLE IF NOT EXISTS session_events (
                        seq INTEGER PRIMARY KEY AUTOINCREMENT,session_id TEXT NOT NULL,
                        name TEXT NOT NULL,revision INTEGER NOT NULL,checksum TEXT NOT NULL,created_at TEXT NOT NULL);
                ''')
                if self.codec:
                    conn.execute('CREATE TABLE IF NOT EXISTS private_format(id INTEGER PRIMARY KEY CHECK(id=1),key_id TEXT NOT NULL)')
                    row=conn.execute('SELECT key_id FROM private_format WHERE id=1').fetchone()
                    expected=self.codec.subject('storage-format')
                    candidates=self.codec.subject_candidates('storage-format') if hasattr(self.codec,'subject_candidates') else (expected,)
                    if row is None:
                        if conn.execute('SELECT count(*) FROM sessions').fetchone()[0]:raise IngestionError('CONSISTENCY_FAILED', reason='STORAGE_KEY_MISMATCH')
                        conn.execute('INSERT INTO private_format VALUES (1,?)',(expected,))
                    elif row['key_id'] not in candidates:raise IngestionError('CONSISTENCY_FAILED', reason='STORAGE_KEY_MISMATCH')
                    conn.execute('CREATE TABLE IF NOT EXISTS private_expiry(id TEXT PRIMARY KEY,expires INTEGER NOT NULL)')
                    conn.execute('CREATE TABLE IF NOT EXISTS private_jobs(session_id TEXT PRIMARY KEY,job_id TEXT NOT NULL,published INTEGER NOT NULL DEFAULT 0)')
        except sqlite3.Error:raise IngestionError('STORAGE_UNAVAILABLE') from None

    @observed('session.connect')
    def connect(self):
        conn=sqlite3.connect(self.path,timeout=5,check_same_thread=False)
        conn.row_factory=sqlite3.Row
        conn.execute('PRAGMA synchronous=FULL')
        if self.codec:
            conn.execute('PRAGMA secure_delete=ON')
            conn.execute('PRAGMA max_page_count='+str(self.codec.max_store_bytes//4096))
        return conn

    def owner_key(self,owner):return self.codec.subject(owner) if self.codec else owner
    def encode(self,value):return self.codec.encode(value) if self.codec else canonical(value)
    def alive(self,conn,sid):
        if self.codec:
            row=conn.execute('SELECT expires FROM private_expiry WHERE id=?',(sid,)).fetchone()
            if row is None or row['expires']<=time.time():raise IngestionError('ACCESS_DENIED')

    @contextmanager
    def transaction(self):
        conn=self.connect()
        try:
            with conn:yield conn
        finally:conn.close()

    @staticmethod
    def valid(session_id):
        if not isinstance(session_id,str) or not re.fullmatch('[0-9a-f]{32}',session_id):
            raise IngestionError('ACCESS_DENIED')

    @staticmethod
    def event(conn,session_id,name,revision,value):
        conn.execute('INSERT INTO session_events(session_id,name,revision,checksum,created_at) VALUES (?,?,?,?,?)',
                     (session_id,name,revision,value,datetime.now(timezone.utc).isoformat()))

    @contextmanager
    def lock(self,session_id):
        self.valid(session_id)
        try:
            with FileLock(self.root/(session_id+'.lock'),timeout=0,thread_local=False):yield
        except Timeout:raise IngestionError('RESOURCE_LIMIT') from None
        except sqlite3.Error:raise IngestionError('STORAGE_UNAVAILABLE') from None
        except (KeyError,TypeError,ValueError):raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID') from None

    @contextmanager
    def start(self,owner,document_sha,runtime_stamp):
        session_id=uuid4().hex
        with self.lock(session_id):
            with self.transaction() as conn:
                conn.execute('INSERT INTO sessions(id,owner,document_sha,status,runtime_stamp) VALUES (?,?,?,?,?)',
                            (session_id,self.owner_key(owner),document_sha,'RUNNING',runtime_stamp))
                if self.codec:conn.execute('INSERT INTO private_expiry VALUES (?,?)',(session_id,int(time.time())+self.codec.retention))
                if self.codec:
                    from maintidoc.security.jobs import binding
                    jid=binding()
                    if jid:conn.execute('INSERT INTO private_jobs VALUES (?,?,0)',(session_id,jid))
            handle=Handle(self,session_id,owner)
            try:yield handle
            except Exception:
                if self.codec:
                    with self.transaction() as conn:
                        conn.execute("UPDATE sessions SET status='FAILED',payload=NULL,payload_sha=NULL WHERE id=?",(session_id,))
                        self.event(conn,session_id,'failed',0,checksum('EXECUTION_FAILED'))
                raise
            finally:handle.close()

    def list(self,owner,document_sha):
        try:
            with self.transaction() as conn:
                return [dict(id=r['id'],status=r['status']) for r in conn.execute(
                    'SELECT id,status FROM sessions WHERE owner=? AND document_sha=? ORDER BY rowid DESC LIMIT 50',
                    (self.owner_key(owner),document_sha)) if not self.codec or conn.execute('SELECT 1 FROM private_expiry WHERE id=? AND expires>?',(r['id'],time.time())).fetchone()]
        except sqlite3.Error:raise IngestionError('STORAGE_UNAVAILABLE') from None

    def record(self,conn,owner,session_id,guard,runtime_stamp,*,terminal_read=False):
        # Identity checked before decoding payload or reading graph checkpoints.
        row=conn.execute('SELECT * FROM sessions WHERE id=? AND owner=?',(session_id,self.owner_key(owner))).fetchone()
        if row is None:raise IngestionError('ACCESS_DENIED')
        self.alive(conn,session_id)
        if self.codec and conn.execute('SELECT 1 FROM private_jobs WHERE session_id=? AND published=0',(session_id,)).fetchone():raise IngestionError('SESSION_INCOMPLETE')
        if row['status']=='RUNNING':raise IngestionError('SESSION_INCOMPLETE')
        if row['runtime_stamp']!=runtime_stamp:raise IngestionError('CONSISTENCY_FAILED', reason='RUNTIME_REVISION_INCOMPATIBLE')
        try:result=self.codec.decode(row['payload']) if self.codec else json.loads(row['payload'])
        except (TypeError,ValueError):raise IngestionError('CONSISTENCY_FAILED', reason='PAYLOAD_DECODE_FAILED') from None
        if checksum(result)!=row['payload_sha']:raise IngestionError('CONSISTENCY_FAILED', reason='PAYLOAD_CHECKSUM_MISMATCH')
        if not (terminal_read and self.codec and row['status']=='COMPLETE'):
            guard(result)
        if result['orchestration']['draft_revision']!=row['revision']:raise IngestionError('CONSISTENCY_FAILED', reason='REVISION_MISMATCH')
        return row,result

    def _graph(self,handle,owner,result,guard,approval_handler=None):
        def authorize(request):
            if request.user_id!=owner:return False
            guard(result);return True
        def forbidden(*args):raise IngestionError('SESSION_INCOMPLETE')
        return build_graph(Ports(authorize,forbidden,forbidden,forbidden,forbidden,forbidden),
                           checkpointer=handle.checkpointer,approval_handler=approval_handler)

    @staticmethod
    @observed('session.checkpoint_verify')
    def validate_snapshot(graph,config,row,result,owner=None):
        owner=owner or row['owner']
        snapshot=graph.get_state(config);state=result['orchestration']
        if (snapshot.values.get('ticket_draft',{})!=state['ticket_draft'] or
            snapshot.values.get('model_calls',0)!=row['model_calls'] or
            snapshot.values.get('mcp_calls',0)!=row['mcp_calls']):
            raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID')
        expected=(PAUSE,) if row['status']=='PAUSED' else ()
        if snapshot.next!=expected:raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID')
        if row['status']=='APPROVED' and (snapshot.values.get('approved_user_id')!=owner or
                snapshot.values.get('approved_draft_sha256')!=draft_digest(owner,result)):
            raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID')
        return snapshot

    def load(self,owner,session_id,guard,runtime_stamp,*,terminal_read=False):
        with self.lock(session_id):
            handle=Handle(self,session_id,owner)
            try:
                row,result=self.record(handle.conn,owner,session_id,guard,runtime_stamp,terminal_read=terminal_read)
                graph=self._graph(handle,owner,result,guard)
                self.validate_snapshot(graph,handle.config,row,result,owner)
                guard(result)
                self.alive(handle.conn,session_id)
                return deepcopy(result)
            finally:handle.close()

    def change(self,owner,session_id,expected_revision,guard,runtime_stamp,*,draft=None,approve_digest=None):
        if type(expected_revision) is not int or expected_revision<0:raise IngestionError('INVALID_REQUEST')
        with self.lock(session_id):
            handle=Handle(self,session_id,owner)
            try:
                row,result=self.record(handle.conn,owner,session_id,guard,runtime_stamp)
                if row['revision']!=expected_revision:raise IngestionError('SESSION_CONFLICT')
                if row['status'] not in {'PAUSED','APPROVED'}:raise IngestionError('SESSION_INCOMPLETE')
                graph=self._graph(handle,owner,result,guard)
                self.validate_snapshot(graph,handle.config,row,result,owner)
                state=result['orchestration']
                if draft is not None:
                    try:value=TicketDraft.model_validate(draft).model_dump()
                    except ValidationError:raise IngestionError('INVALID_REQUEST') from None
                    if value['equipment_id']!=state['ticket_draft']['equipment_id']:raise IngestionError('INVALID_REQUEST')
                    if value==state['ticket_draft']:return deepcopy(result)
                    guard(result)
                    state.update(ticket_draft=value,draft_revision=row['revision']+1,status='awaiting_approval',
                                 approval_status='pending',approved_draft_sha256='',approved_user_id='',pending=[PAUSE])
                    graph.update_state(handle.config,dict(ticket_draft=value,status='awaiting_approval',
                        approval_status='pending',approved_draft_sha256='',approved_user_id=''),as_node='preparation_ticket')
                    status='PAUSED';event='draft_edited'
                else:
                    if approve_digest!=draft_digest(owner,result):raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID')
                    if row['status']=='APPROVED':return deepcopy(result)
                    def approve(state_value):
                        if state_value['ticket_draft']!=state['ticket_draft']:raise IngestionError('CONSISTENCY_FAILED', reason='CHECKPOINT_INVALID')
                        return dict(status='approved_pending_mcp',approval_status='approved',
                                    approved_user_id=owner,approved_draft_sha256=approve_digest)
                    graph=self._graph(handle,owner,result,guard,approve)
                    final=graph.invoke(None,handle.config)
                    if final.get('status')!='approved_pending_mcp':raise IngestionError(final.get('error_code','CONSISTENCY_FAILED'))
                    state.update(status='approved_pending_mcp',approval_status='approved',approved_user_id=owner,
                                 approved_draft_sha256=approve_digest,pending=[])
                    status='APPROVED';event='draft_approved'
                result['verification']=receipt(result)
                guard(result)
                with self.transaction() as conn:
                    updated=conn.execute('UPDATE sessions SET status=?,revision=?,payload=?,payload_sha=? WHERE id=? AND owner=? AND revision=?',
                        (status,state['draft_revision'],self.encode(result),checksum(result),session_id,self.owner_key(owner),expected_revision)).rowcount
                    if updated!=1:raise IngestionError('SESSION_CONFLICT')
                    self.event(conn,session_id,event,state['draft_revision'],draft_digest(owner,result))
                return deepcopy(result)
            finally:handle.close()

    def publish_job(self,jid,owner,sid):
        with self.lock(sid),self.transaction() as conn:
            self.alive(conn,sid)
            row=conn.execute("SELECT 1 FROM sessions s JOIN private_jobs j ON j.session_id=s.id WHERE s.id=? AND s.owner=? AND s.status='COMPLETE' AND j.job_id=?",(sid,self.owner_key(owner),jid)).fetchone()
            if row is None:raise IngestionError('CONSISTENCY_FAILED', reason='JOB_BINDING_MISMATCH')
            conn.execute('UPDATE private_jobs SET published=1 WHERE session_id=?',(sid,))

    def abandon_job(self,jid):
        if not self.codec:return
        with self.transaction() as conn:
            conn.execute("UPDATE sessions SET status='FAILED',payload=NULL,payload_sha=NULL WHERE id IN (SELECT session_id FROM private_jobs WHERE job_id=?)",(jid,))
            conn.execute('UPDATE private_jobs SET published=0 WHERE job_id=?',(jid,))

    def purge_expired(self,now=None):
        if not self.codec:return 0
        now=time.time() if now is None else now
        with self.transaction() as conn:ids=[r['id'] for r in conn.execute('SELECT id FROM private_expiry WHERE expires<=?',(now,))]
        count=0
        for sid in ids:
            try:
                with self.lock(sid),self.transaction() as conn:
                    if conn.execute('SELECT 1 FROM private_expiry WHERE id=? AND expires<=?',(sid,now)).fetchone() is None:continue
                    tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    for table in ('checkpoints','writes'):
                        if table in tables:conn.execute('DELETE FROM '+table+' WHERE thread_id=?',(sid,))
                    conn.execute('DELETE FROM session_events WHERE session_id=?',(sid,))
                    conn.execute('DELETE FROM sessions WHERE id=?',(sid,))
                    conn.execute('DELETE FROM private_expiry WHERE id=?',(sid,));count+=1
                    conn.execute('DELETE FROM private_jobs WHERE session_id=?',(sid,))
            except IngestionError as error:
                if error.code!='RESOURCE_LIMIT':raise
        return count
