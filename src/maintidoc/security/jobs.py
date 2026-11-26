"""Private durable job status, volatile authenticated execution, never replayed."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar
import time,uuid
from maintidoc.ingestion.model import IngestionError
from .identity import SecurityError

ACTIVE=ContextVar('maintidoc_documentary_job',default=None)
ACTIVE_STATES=('QUEUED','RUNNING','CANCELLING')

def checkpoint():
    value=ACTIVE.get()
    if value:value[0].check(value[1],value[2])

def reservation():
    value=ACTIVE.get();return 'job:'+value[1] if value else None

def binding():
    value=ACTIVE.get();return value[1] if value else None

class Jobs:
    def __init__(self,governance,documentary,*,executor=None):
        self.gov=governance;self.documentary=documentary
        self.executor=executor or ThreadPoolExecutor(max_workers=2,thread_name_prefix='maintidoc-documentary')
        with self.gov.db() as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,actor TEXT NOT NULL,status TEXT NOT NULL,payload TEXT,session_id TEXT,error TEXT,cancelled INTEGER NOT NULL DEFAULT 0,expires INTEGER NOT NULL)')
            conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS jobs_active_actor ON jobs(actor) WHERE status IN ('QUEUED','RUNNING','CANCELLING')")
            for row in conn.execute("SELECT id FROM jobs WHERE status IN ('QUEUED','RUNNING','CANCELLING')").fetchall():self.gov.store.abandon_job(row[0])
            conn.execute("UPDATE jobs SET status='FAILED',error='EXECUTION_INTERRUPTED',payload=NULL WHERE status IN ('QUEUED','RUNNING','CANCELLING')")

    def record(self,conn,jid,subject):
        if not isinstance(jid,str) or len(jid)!=32 or any(c not in '0123456789abcdef' for c in jid):raise SecurityError('ACCESS_DENIED',403)
        row=conn.execute('SELECT * FROM jobs WHERE id=? AND actor=? AND expires>?',(jid,self.gov.actor(subject),int(time.time()))).fetchone()
        if row is None:raise SecurityError('ACCESS_DENIED',403)
        return dict(zip(('id','actor','status','payload','session_id','error','cancelled','expires'),row))

    def submit(self,app,question,photo_id=None):
        app.check();jid=uuid.uuid4().hex;subject=app.SUBJECT
        payload=self.gov.codec.encode(dict(question=self.gov.guard.minimize(question),photo_id=photo_id))
        with self.gov.db() as conn:
            if conn.execute("SELECT 1 FROM jobs WHERE actor=? AND status IN ('QUEUED','RUNNING','CANCELLING')",(self.gov.actor(subject),)).fetchone():raise SecurityError('USER_REQUEST_ACTIVE',429)
            if conn.execute("SELECT count(*) FROM jobs WHERE status IN ('QUEUED','RUNNING','CANCELLING')").fetchone()[0]>=4:raise SecurityError('JOB_CAPACITY_EXCEEDED',429)
            self.gov._reserve(conn,subject,'requests',reservation='job:'+jid)
            conn.execute('INSERT INTO jobs(id,actor,status,payload,expires) VALUES (?,?,?,?,?)',(jid,self.gov.actor(subject),'QUEUED',payload,int(time.time())+self.gov.policy.retention_seconds))
        try:self.executor.submit(self.run,jid,app)
        except Exception:
            self.finish(jid,subject,'FAILED',error='EXECUTION_INTERRUPTED')
            raise SecurityError('SERVICE_UNAVAILABLE',503) from None
        return dict(job_id=jid,status='QUEUED')

    def check(self,jid,subject):
        with self.gov.db() as conn:row=self.record(conn,jid,subject)
        if row['cancelled'] or row['status']!='RUNNING':raise IngestionError('EXECUTION_CANCELLED')

    def finish(self,jid,subject,status,*,session_id=None,error=None):
        with self.gov.db() as conn:
            row=conn.execute("SELECT cancelled FROM jobs WHERE id=? AND actor=? AND status IN ('QUEUED','RUNNING','CANCELLING')",(jid,self.gov.actor(subject))).fetchone()
            if row is None:return
            if row and row[0]:status='CANCELLED';session_id=None;error='EXECUTION_CANCELLED'
            if status=='COMPLETE':self.gov.store.publish_job(jid,subject,session_id)
            else:self.gov.store.abandon_job(jid)
            conn.execute("UPDATE jobs SET status=?,payload=NULL,session_id=?,error=? WHERE id=? AND actor=? AND status IN ('QUEUED','RUNNING','CANCELLING')",(status,session_id,error,jid,self.gov.actor(subject)))

    def run(self,jid,app):
        subject=app.SUBJECT
        try:
            with self.gov.db() as conn:
                row=self.record(conn,jid,subject)
                if row['status']!='QUEUED':return
                payload=self.gov.codec.decode(row['payload'])
                conn.execute("UPDATE jobs SET status='RUNNING',payload=NULL WHERE id=?",(jid,))
            token=ACTIVE.set((self,jid,subject))
            try:
                self.check(jid,subject);result=self.documentary.ask(app,payload['question'],payload['photo_id']);app.check()
                sid=result['session_id']
                if not isinstance(sid,str) or len(sid)!=32:raise IngestionError('CONSISTENCY_FAILED')
                self.finish(jid,subject,'COMPLETE',session_id=sid)
            finally:ACTIVE.reset(token)
        except Exception as exc:
            known={'ACCESS_DENIED','RESOURCE_LIMIT','UNTRUSTED_DATA','SENSITIVE_DATA','MODEL_UNAVAILABLE','STORAGE_UNAVAILABLE','CONSISTENCY_FAILED','EXECUTION_CANCELLED'}
            code=getattr(exc,'code','EXECUTION_FAILED');code=code if code in known else 'EXECUTION_FAILED'
            self.finish(jid,subject,'CANCELLED' if code=='EXECUTION_CANCELLED' else 'FAILED',error=code)

    def view(self,app,jid):
        app.check()
        with self.gov.db() as conn:row=self.record(conn,jid,app.SUBJECT)
        result=dict(job_id=jid,status=row['status'])
        if row['error']:result['error']=row['error']
        if row['status']=='COMPLETE':result['result']=self.documentary.load(app,row['session_id'])
        app.check();return result

    def listing(self,app):
        app.check()
        with self.gov.db() as conn:
            rows=conn.execute('SELECT id,status FROM jobs WHERE actor=? AND expires>? ORDER BY rowid DESC LIMIT 20',(self.gov.actor(app.SUBJECT),int(time.time()))).fetchall()
        return [dict(job_id=r[0],status=r[1]) for r in rows]

    def cancel(self,app,jid):
        app.check()
        with self.gov.db() as conn:
            row=self.record(conn,jid,app.SUBJECT)
            if row['status'] in ACTIVE_STATES:
                status='CANCELLED' if row['status']=='QUEUED' else 'CANCELLING'
                conn.execute('UPDATE jobs SET cancelled=1,status=?,payload=NULL WHERE id=?',(status,jid))
        return self.view(app,jid)

    def close(self):
        with self.gov.db() as conn:
            conn.execute("UPDATE jobs SET cancelled=1,status=CASE WHEN status='QUEUED' THEN 'CANCELLED' ELSE 'CANCELLING' END,payload=NULL WHERE status IN ('QUEUED','RUNNING','CANCELLING')")
        self.executor.shutdown(wait=False,cancel_futures=True)
