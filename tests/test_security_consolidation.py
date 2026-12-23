"""S4 destinations, durable jobs, interrupted execution and sensitive boundary."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Event,Thread
from types import SimpleNamespace
import io,json,os,socket,sqlite3,subprocess,sys,time

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

from test_security_identity import identity,headers,error
from test_live_workflow import runtime
from test_security_web import web
from maintidoc.config import get_runtime_settings
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.identity import SecurityError
from maintidoc.security.governance import Governance,Policy
from maintidoc.security.jobs import Jobs,checkpoint
from maintidoc.security import outbound
from maintidoc.security.api import create_app

@pytest.fixture
def local_profile(monkeypatch):monkeypatch.setenv('MAINTIDOC_NETWORK_PROFILE','local-v1')

@pytest.mark.parametrize('url',[
 'https://example.invalid','http://169.254.169.254/latest/meta-data',
 'http://127.0.0.1:18508','http://127.0.0.1.example.invalid:18507',
 'http://127.1:18507','http://2130706433:18507','http://localhost:18507',
 'http://user:secret@127.0.0.1:18507',(get_runtime_settings().model_root/'a').as_uri(),
 'http://127.0.0.1:18507/#fragment','http://[::ffff:127.0.0.1]:18507',
])
def test_unapproved_or_ambiguous_destination_refused(local_profile,url):
    with pytest.raises(PermissionError,match='OUTBOUND_DENIED'):outbound.url(url)

@pytest.mark.parametrize('port',[18507,11435,16390,19190])
def test_explicit_loopback_http_origins_allowed(local_profile,port):outbound.url(f'http://127.0.0.1:{port}/fixed')

@pytest.mark.parametrize('dsn',[
 'host=example.invalid port=15490 dbname=demo', 'host=127.0.0.1 port=15491 dbname=demo',
 'host=127.0.0.1,example.invalid port=15490 dbname=demo', 'service=hidden',
 'host=127.0.0.1 hostaddr=169.254.169.254 port=15490 dbname=demo',
])
def test_native_postgres_cannot_bypass_destination_policy(local_profile,dsn):
    with pytest.raises(PermissionError):outbound.postgres(dsn)

def test_native_postgres_explicit_local_dsn_allowed(local_profile):outbound.postgres('host=127.0.0.1 port=15490 dbname=demo user=demo')

def test_offline_helper_actual_process_rejects_python_socket_before_connection(tmp_path):
    with socket.socket() as sentinel:
        sentinel.bind(('127.0.0.1',0));sentinel.listen();sentinel.settimeout(.15)
        code="from maintidoc.security.outbound import helper_offline;import socket;helper_offline();socket.create_connection(('127.0.0.1',"+str(sentinel.getsockname()[1])+"))"
        env=dict(os.environ,PYTHONPATH=str(Path('src').resolve()),MAINTIDOC_NETWORK_PROFILE='offline-v1')
        result=subprocess.run([sys.executable,'-c',code],env=env,capture_output=True,timeout=10)
        assert result.returncode!=0 and b'OUTBOUND_DENIED' in result.stderr
        with pytest.raises(socket.timeout):sentinel.accept()

def test_redirect_and_environment_proxy_never_reach_sentinel(local_profile,monkeypatch):
    from http.server import BaseHTTPRequestHandler,HTTPServer
    hits=[]
    class Sink(BaseHTTPRequestHandler):
        def do_GET(self):hits.append(1);self.send_response(200);self.end_headers()
        def log_message(self,*a):pass
    sink=HTTPServer(('127.0.0.1',0),Sink)
    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(302);self.send_header('Location',f'http://127.0.0.1:{sink.server_port}/CANARY');self.end_headers()
        def log_message(self,*a):pass
    source=HTTPServer(('127.0.0.1',0),Redirect)
    monkeypatch.setattr(outbound,'PORTS',frozenset({source.server_port}))
    monkeypatch.setenv('HTTP_PROXY',f'http://127.0.0.1:{sink.server_port}');monkeypatch.setenv('NO_PROXY','')
    threads=[Thread(target=s.serve_forever,daemon=True) for s in (source,sink)]
    for t in threads:t.start()
    try:
        address=f'http://127.0.0.1:{source.server_port}/fixed';outbound.url(address)
        with pytest.raises(PermissionError):outbound.opener().open(address,timeout=2)
        assert hits==[]
    finally:
        for s in (source,sink):s.shutdown();s.server_close()
        for t in threads:t.join()

@pytest.mark.requires_local_assets(kind="ollama_store")
def test_ollama_launch_has_no_parent_credentials(tmp_path,monkeypatch):
    import assistant_service as base
    from maintidoc.config import get_runtime_settings
    models_path = get_runtime_settings().model_path('vlm_ollama').as_posix()
    fixture_models = tmp_path / 'models'
    fixture_models.mkdir()
    # Exercise the startup branch without depending on the workstation's drive.
    monkeypatch.setattr(base, 'Path', lambda value: fixture_models if value == models_path else Path(value))
    monkeypatch.setattr(base, 'ROOT', tmp_path)
    executable = tmp_path / 'Programs/Ollama/ollama.exe'
    executable.parent.mkdir(parents=True)
    executable.touch()
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    secret_keys = ('MAINTIDOC_OIDC_CLIENT_SECRET', 'POSTGRES_PASSWORD', 'CUSTOM_SECRET')
    for key in secret_keys:
        monkeypatch.setenv(key, 'CANARY_SECRET_ENV')
    attempts = []
    launch = []

    def api(host, path, *args, **kwargs):
        attempts.append(path)
        if len(attempts) == 1:
            raise IngestionError('MODEL_UNAVAILABLE')
        return {'models': [{'name': base.MODEL}]} if path == '/api/tags' else {'version': 'controlled'}

    monkeypatch.setattr(base, 'api', api)
    monkeypatch.setattr(base.subprocess, 'Popen', lambda *args, **kwargs: launch.append(kwargs))
    base.ensure_ollama()
    assert len(launch) == 1
    environment = launch[0]['env']
    assert all(key not in environment for key in secret_keys)
    assert 'CANARY_SECRET_ENV' not in environment.values()
    assert environment['OLLAMA_NO_CLOUD'] == '1'
    assert environment['OLLAMA_MODELS'] == models_path

@pytest.fixture
def gov(tmp_path):return Governance(tmp_path/'governed',Fernet.generate_key().decode(),Policy(requests=2))

class Deferred:
    def __init__(self):self.tasks=[]
    def submit(self,*args):self.tasks.append(args)
    def shutdown(self,**kw):pass
    def run(self,index=0):fn,*args=self.tasks[index];fn(*args)

class App:
    def __init__(self,subject='alice'):self.SUBJECT=subject;self.revoked=False
    def check(self):
        checkpoint()
        if self.revoked:raise SecurityError('ACCESS_DENIED',403)

class Backend:
    def __init__(self,gov):self.gov=gov;self.effects=[];self.enter=Event();self.release=Event();self.block=False
    def ask(self,app,question,photo):
        with self.gov.question(app.SUBJECT):
            app.check();self.effects.append('first');self.enter.set()
            if self.block:assert self.release.wait(10)
            app.check();self.effects.append('second')
            return dict(session_id='a'*32)
    def load(self,app,sid):app.check();return dict(session_id=sid,answer={'claims':['controlled']})

@pytest.fixture
def jobs(gov,monkeypatch):
    # Controlled session-publication port; real encrypted graph exercised below.
    monkeypatch.setattr(gov.store,'publish_job',lambda *a:None)
    queue=Deferred();backend=Backend(gov);service=Jobs(gov,backend,executor=queue)
    return service,queue,backend,App()

def test_job_input_encrypted_owner_bound_and_minimized_before_queue(jobs):
    service,q,backend,app=jobs
    value=service.submit(app,'CANARY_QUESTION john@example.invalid');jid=value['job_id']
    assert value==dict(job_id=jid,status='QUEUED')
    with service.gov.db() as c:
        row=c.execute('SELECT actor,payload FROM jobs').fetchone()
        assert row[0]!='alice' and row[1].startswith('fernet-v1:')
        assert 'john@' not in service.gov.codec.decode(row[1])['question']
    assert b'CANARY_QUESTION' not in service.gov.path.read_bytes()
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):service.view(App('bob'),jid)
    q.run();assert service.view(app,jid)['status']=='COMPLETE'
    with service.gov.db() as c:assert c.execute('SELECT payload FROM jobs').fetchone()[0] is None

def test_admission_and_execution_charge_request_exactly_once(jobs):
    s,q,b,a=jobs;value=s.submit(a,'Q');q.run()
    with s.gov.db() as c:assert c.execute("SELECT amount FROM usage WHERE kind='requests'").fetchone()[0]==1
    s.submit(a,'Q2');q.run(1)
    with pytest.raises(SecurityError,match='USER_QUOTA_EXCEEDED'):s.submit(a,'Q3')
    assert b.effects==['first','second','first','second']

def test_one_active_job_per_subject_and_bounded_global_queue(jobs):
    s,q,b,a=jobs;s.submit(a,'Q')
    with pytest.raises(SecurityError,match='USER_REQUEST_ACTIVE'):s.submit(a,'duplicate')
    for name in ('bob','charlie','dora'):s.submit(App(name),'Q')
    with pytest.raises(SecurityError,match='JOB_CAPACITY_EXCEEDED'):s.submit(App('eve'),'Q')
    assert b.effects==[] and len(q.tasks)==4

def test_cancel_queued_job_before_any_effect(jobs):
    s,q,b,a=jobs;v=s.submit(a,'Q');assert s.cancel(a,v['job_id'])['status']=='CANCELLED'
    q.run();assert b.effects==[]
    with s.gov.db() as c:assert c.execute('SELECT payload FROM jobs').fetchone()[0] is None

def test_cancel_running_job_stops_next_effect_and_keeps_quota(jobs):
    s,q,b,a=jobs;b.block=True;v=s.submit(a,'Q');thread=Thread(target=q.run);thread.start()
    assert b.enter.wait(5)
    assert s.cancel(a,v['job_id'])['status']=='CANCELLING'
    b.release.set();thread.join(5);assert not thread.is_alive()
    assert s.view(a,v['job_id'])['status']=='CANCELLED' and b.effects==['first']
    with s.gov.db() as c:assert c.execute("SELECT amount FROM usage WHERE kind='requests'").fetchone()[0]==1

def test_revocation_in_flight_stops_future_effect_and_display(jobs):
    s,q,b,a=jobs;b.block=True;v=s.submit(a,'Q');thread=Thread(target=q.run);thread.start();assert b.enter.wait(5)
    a.revoked=True;b.release.set();thread.join(5);assert b.effects==['first']
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):s.view(a,v['job_id'])
    with s.gov.db() as c:assert c.execute('SELECT status,error FROM jobs').fetchone()==('FAILED','ACCESS_DENIED')

def test_restart_marks_incomplete_jobs_without_replay_or_refund(jobs):
    s,q,b,a=jobs;v=s.submit(a,'Q');new_queue=Deferred();fresh=Jobs(s.gov,b,executor=new_queue)
    assert fresh.view(a,v['job_id'])==dict(job_id=v['job_id'],status='FAILED',error='EXECUTION_INTERRUPTED')
    assert new_queue.tasks==[] and b.effects==[]
    with s.gov.db() as c:assert c.execute("SELECT amount FROM usage WHERE kind='requests'").fetchone()[0]==1

def test_completed_job_after_restart_loads_without_effect(jobs):
    s,q,b,a=jobs;v=s.submit(a,'Q');q.run();before=list(b.effects)
    fresh=Jobs(s.gov,b,executor=Deferred());assert fresh.view(a,v['job_id'])['result']['session_id']=='a'*32
    assert b.effects==before


def test_status_only_completed_job_does_not_reconstruct_answer(jobs, monkeypatch):
    service,queue,backend,app=jobs
    jid=service.submit(app,'Question de test')['job_id']
    queue.run()

    def unexpected(*args):
        pytest.fail('Status poll opened a saved answer')

    monkeypatch.setattr(backend,'load',unexpected)
    assert service.view(app,jid,include_result=False)==dict(job_id=jid,status='COMPLETE')

def test_expired_job_refused_and_purged_with_governance(jobs):
    s,q,b,a=jobs;v=s.submit(a,'Q')
    with s.gov.db() as c:c.execute('UPDATE jobs SET expires=0')
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):s.view(a,v['job_id'])
    s.gov.purge()
    with s.gov.db() as c:assert c.execute('SELECT count(*) FROM jobs').fetchone()[0]==0

def test_job_unknown_backend_error_never_echoes_content(jobs):
    s,q,b,a=jobs
    def fail(*a):raise RuntimeError('CANARY_SECRET_FAILURE')
    b.ask=fail;v=s.submit(a,'Q');q.run();answer=s.view(a,v['job_id'])
    assert answer['error']=='EXECUTION_FAILED' and 'CANARY' not in repr(answer)
    assert b'CANARY_SECRET_FAILURE' not in s.gov.path.read_bytes()

def test_http_admission_is_short_owner_bound_and_has_no_creation_route(identity,gov):
    q=Deferred();b=Backend(gov);s=Jobs(gov,b,executor=q)
    b.scoped=lambda who,guard:SimpleNamespace(SUBJECT=who.subject,check=guard)
    with TestClient(create_app(identity['settings'],documentary=b,governance=gov,jobs=s)) as c:
        answer=c.post('/api/v1/jobs',json={'question':'Q'},headers=headers(identity));assert answer.status_code==202
        jid=answer.json()['job_id'];assert b.effects==[]
        error(c.get('/api/v1/jobs/'+jid,headers=headers(identity,sub='bob')),403,'ACCESS_DENIED')
        assert c.post('/api/v1/tickets',json={'approval_token':'forged'},headers=headers(identity)).status_code==404
        assert c.post('/api/v1/jobs/'+jid+'/cancel',headers=headers(identity)).status_code==200
    assert b.effects==[]

@pytest.fixture
def graph_jobs(runtime,gov,monkeypatch):
    import assistant_service as base
    from maintidoc.assistant.live_workflow import ask_workflow,load_session
    from maintidoc.security.documents import public_result
    monkeypatch.setattr(base,'SESSION_STORE',gov.store,raising=False)
    monkeypatch.setattr(base,'service',lambda d:base.ready_service(d))
    monkeypatch.setattr(base,'check',checkpoint,raising=False)
    queue=Deferred();backend=SimpleNamespace()
    def ask(app,question,photo):
        with gov.question(app.SUBJECT) as folder:
            result=ask_workflow(runtime,question,documentary_only=True,app=app)
            return public_result(result)
    backend.ask=ask;backend.load=lambda app,sid:load_session(runtime,sid,app=app)
    return Jobs(gov,backend,executor=queue),queue,backend,base


def test_actual_graph_session_not_visible_before_job_publication(graph_jobs):
    s,q,b,a=graph_jobs;original=b.ask;observed=[]
    def ask(*args):
        result=original(*args)
        with pytest.raises(IngestionError,match='SESSION_INCOMPLETE'):b.load(a,result['session_id'])
        observed.append(True);return result
    b.ask=ask;v=s.submit(a,'Quelle tension ?');q.run()
    assert observed==[True] and s.view(a,v['job_id'])['status']=='COMPLETE'
    assert s.view(a,v['job_id'])['result']['answer']['claims']


def test_cancellation_after_graph_finish_prevents_late_saved_answer(graph_jobs):
    from maintidoc.security.jobs import ACTIVE
    s,q,b,a=graph_jobs;original=b.ask;ids=[]
    def ask(*args):
        result=original(*args);ids.append(result['session_id']);token=ACTIVE.set(None)
        try:s.cancel(a,ACTIVE_ID)
        finally:ACTIVE.reset(token)
        return result
    b.ask=ask;v=s.submit(a,'Quelle tension ?');ACTIVE_ID=v['job_id'];q.run()
    assert s.view(a,ACTIVE_ID)['status']=='CANCELLED'
    with s.gov.store.transaction() as c:
        row=c.execute('SELECT status,payload FROM sessions WHERE id=?',(ids[0],)).fetchone()
        assert tuple(row)==('FAILED',None)
    with pytest.raises(IngestionError):b.load(a,ids[0])


def test_actual_graph_exception_marks_private_session_failed(graph_jobs,monkeypatch):
    s,q,b,a=graph_jobs
    def fail(*args,**kw):raise IngestionError('MODEL_UNAVAILABLE')
    monkeypatch.setattr(a,'generate',fail)
    v=s.submit(a,'Quelle tension ?');q.run()
    assert s.view(a,v['job_id'])['status']=='FAILED'
    with s.gov.store.transaction() as c:assert tuple(c.execute('SELECT status,payload FROM sessions').fetchone())==('FAILED',None)


def test_restart_hides_graph_completed_before_job_commit_without_replay(graph_jobs):
    s,q,b,a=graph_jobs;original=b.ask;ids=[]
    def crash(*args):
        result=original(*args);ids.append(result['session_id']);raise SystemExit('CONTROLLED_PROCESS_CUT')
    b.ask=crash;v=s.submit(a,'Quelle tension ?')
    with pytest.raises(SystemExit):q.run()
    fresh=Jobs(s.gov,b,executor=Deferred());assert fresh.view(a,v['job_id'])['error']=='EXECUTION_INTERRUPTED'
    with pytest.raises(IngestionError):b.load(a,ids[0])
    with s.gov.store.transaction() as c:assert tuple(c.execute('SELECT status,payload FROM sessions').fetchone())==('FAILED',None)

@pytest.mark.parametrize('transport',['minio','keycloak','qdrant'])
def test_all_http_transports_refuse_redirect_and_ambient_proxy(local_profile,monkeypatch,transport):
    from http.server import BaseHTTPRequestHandler,HTTPServer
    hits=[]
    class Sink(BaseHTTPRequestHandler):
        def do_GET(self):hits.append(1);self.send_response(200);self.end_headers()
        def do_POST(self):self.do_GET()
        def log_message(self,*a):pass
    sink=HTTPServer(('127.0.0.1',0),Sink)
    class Redirect(BaseHTTPRequestHandler):
        def do_GET(self):self.send_response(302);self.send_header('Location',f'http://127.0.0.1:{sink.server_port}/CANARY');self.send_header('Content-Length','0');self.end_headers()
        def do_POST(self):self.do_GET()
        def log_message(self,*a):pass
    source=HTTPServer(('127.0.0.1',0),Redirect);threads=[Thread(target=s.serve_forever,daemon=True) for s in (source,sink)]
    monkeypatch.setattr(outbound,'PORTS',frozenset({source.server_port}));monkeypatch.setenv('HTTP_PROXY',f'http://127.0.0.1:{sink.server_port}');monkeypatch.setenv('NO_PROXY','')
    for t in threads:t.start()
    target=f'http://127.0.0.1:{source.server_port}'
    try:
        if transport=='minio':
            pool=outbound.pool();response=pool.urlopen('GET',target+'/fixed');assert response.status==302;response.release_conn();pool.clear()
        elif transport=='keycloak':
            from maintidoc.security.oidc import Keycloak
            client=Keycloak(SimpleNamespace(issuer=target),SimpleNamespace(client_id='fixture',client_secret='CANARY_SECRET',ca_file=None))
            with pytest.raises(SecurityError):client.call('token/introspect',form={'token':'CANARY_TOKEN'})
        else:
            from maintidoc.indexing.vectors import VectorStore
            client=VectorStore(target)
            try:
                with pytest.raises(Exception):client.client.info()
            finally:client.client.close()
        assert hits==[]
    finally:
        for s in (source,sink):s.shutdown();s.server_close()
        for t in threads:t.join()


def test_native_destination_refused_before_libpq_call(local_profile,monkeypatch):
    from maintidoc.ingestion.storage import Postgres
    import psycopg
    monkeypatch.setattr(psycopg,'connect',lambda *a,**kw:pytest.fail('native connect must not run'))
    with pytest.raises(PermissionError):Postgres('host=169.254.169.254 port=15490 dbname=demo').connection()


def test_new_job_mutations_require_cookie_csrf_and_no_caller_identity(web,gov):
    from maintidoc.security.oidc import COOKIE
    q=Deferred();b=Backend(gov);s=Jobs(gov,b,executor=q);b.scoped=lambda who,guard:SimpleNamespace(SUBJECT=who.subject,check=guard)
    cookie=web.login();_,_,csrf=web.sessions.resolve(cookie)
    with TestClient(create_app(web.identity['settings'],sessions=web.sessions,documentary=b,governance=gov,jobs=s)) as c:
        c.cookies.set(COOKIE,cookie)
        error(c.post('/api/v1/jobs',json={'question':'Q'}),403,'ACCESS_DENIED')
        mutation={'Origin':web.config.origin,'X-CSRF-Token':csrf}
        error(c.post('/api/v1/jobs',json={'question':'Q','subject':'admin'},headers=mutation),422,'INVALID_ARGUMENTS')
        v=c.post('/api/v1/jobs',json={'question':'Q'},headers=mutation);assert v.status_code==202;jid=v.json()['job_id']
        error(c.post('/api/v1/jobs/'+jid+'/cancel'),403,'ACCESS_DENIED')
        assert c.get('/api/v1/jobs/'+jid).json()['status']=='QUEUED'
        assert c.post('/api/v1/jobs/'+jid+'/cancel',headers=mutation).json()['status']=='CANCELLED'
    assert b.effects==[]


def test_near_expiry_refresh_prevents_mid_introspection_401_without_extending_session(web):
    cookie=web.login();before=None
    with web.sessions.db() as c:
        row=c.execute('SELECT payload,expires FROM web_sessions').fetchone();before=row['expires'];record=web.sessions.unpack(row['payload'])
        record['access_token']=web.identity['token'](iat=int(time.time())-1,exp=int(time.time())+1)
        c.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    active=web.provider.active
    def delayed(token):time.sleep(1.2);active(token)
    web.provider.active=delayed
    assert web.sessions.resolve(cookie)[1].subject=='alice'
    assert web.provider.refresh_calls==1
    with web.sessions.db() as c:assert c.execute('SELECT expires FROM web_sessions').fetchone()[0]==before


def test_parallel_near_expiry_refresh_happens_once(web):
    cookie=web.login()
    with web.sessions.db() as c:
        row=c.execute('SELECT payload FROM web_sessions').fetchone();record=web.sessions.unpack(row['payload'])
        record['access_token']=web.identity['token'](iat=int(time.time())-1,exp=int(time.time())+5)
        c.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(who.subject=='alice' for _,who,_ in pool.map(web.sessions.resolve,[cookie]*8))
    assert web.provider.refresh_calls==1


def test_active_session_listing_does_not_block_reloaded_job_ui(runtime,gov,monkeypatch):
    import assistant_service as base
    from maintidoc.assistant.corpus import CORPUS_SHA
    from maintidoc.security.documents import Documentary
    monkeypatch.setattr(base,'SESSION_STORE',gov.store,raising=False)
    monkeypatch.setattr(base,'check',lambda:None,raising=False)
    doc=Documentary(base,gov.root,None,gov)
    # Real running-session lock held by execution; listing must remain usable
    # so the same page can then discover its pending job without a resubmission.
    with gov.store.start(base.SUBJECT,CORPUS_SHA,'controlled-runtime'):
        assert doc.sessions(base)==[]
