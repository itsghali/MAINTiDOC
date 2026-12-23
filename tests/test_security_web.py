"""OIDC state/session, browser boundary and private photo invariants."""
import base64
import hashlib
import io
import json
import sqlite3
import time
from urllib.parse import parse_qs,urlsplit
from types import SimpleNamespace

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import jwt
from PIL import Image
import pytest

from test_security_identity import identity,save,headers,error
from maintidoc.security.api import create_app
from maintidoc.security.documents import Photos,ScopedApp,Documentary
from maintidoc.security.oidc import OIDCSettings,WebSessions,fingerprint,COOKIE
from maintidoc.security.identity import SecurityError
from maintidoc.ingestion.model import IngestionError
from test_corpus import world


@pytest.fixture
def web(identity,tmp_path):
    config=OIDCSettings('web-client','synthetic-client-secret','http://127.0.0.1:18506',
        tmp_path/'private/web.sqlite3',Fernet.generate_key().decode(),secure_cookie=False)
    class Provider:
        nonce='';challenge='';available=True;active_token=True;logout_calls=0;refresh_calls=0;refresh_subject='alice'
        bad_nonce=False
        def refresh_keys(self):pass
        def active(self,token):
            if not self.available:raise SecurityError('AUTHORITY_UNAVAILABLE',503)
            if not self.active_token:raise SecurityError('AUTHENTICATION_REQUIRED',401)
        def call(self,endpoint,*,form=None):
            if not self.available:raise SecurityError('AUTHORITY_UNAVAILABLE',503)
            if endpoint=='logout':self.logout_calls+=1;return {}
            if form.get('grant_type')=='refresh_token':
                self.refresh_calls+=1
                return dict(access_token=identity['token'](sub=self.refresh_subject),refresh_token='rotated-refresh-secret')
            challenge=base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'].encode()).digest()).rstrip(b'=').decode()
            if challenge!=self.challenge:raise SecurityError('AUTHENTICATION_REQUIRED',401)
            access=identity['token']()
            now=int(time.time())
            id_token=jwt.encode(dict(iss=identity['settings'].issuer,aud=config.client_id,sub='alice',iat=now,exp=now+120,
                nonce='wrong' if self.bad_nonce else self.nonce),identity['key'],algorithm='RS256',headers={'kid':'test-key'})
            return dict(access_token=access,refresh_token='private-refresh-secret',id_token=id_token)
    provider=Provider();sessions=WebSessions(identity['settings'],config,provider=provider)
    def begin():
        handle,url=sessions.begin();query=parse_qs(urlsplit(url).query)
        provider.nonce=query['nonce'][0];provider.challenge=query['code_challenge'][0]
        return handle,query['state'][0]
    def login():
        h,s=begin();return sessions.finish(h,s,'one-time-code')
    return SimpleNamespace(config=config,provider=provider,sessions=sessions,begin=begin,login=login,identity=identity)


def test_pkce_session_is_opaque_encrypted_and_survives_new_process_object(web):
    cookie=web.login();token,who,csrf=web.sessions.resolve(cookie)
    assert who.subject=='alice' and csrf and '.' not in cookie
    raw=web.config.database.read_bytes()
    assert cookie.encode() not in raw and token.encode() not in raw and b'private-refresh-secret' not in raw
    reopened=WebSessions(web.identity['settings'],web.config,provider=web.provider)
    assert reopened.resolve(cookie)[1].subject=='alice'


@pytest.mark.parametrize('kind',['wrong_state','missing_cookie','replay','expired','nonce'])
def test_callback_binding_expiry_nonce_and_single_use(web,kind):
    handle,state=web.begin()
    if kind=='wrong_state':state='forged-state'
    if kind=='missing_cookie':handle='unknown-cookie'
    if kind=='replay':web.sessions.finish(handle,state,'code')
    if kind=='expired':
        with sqlite3.connect(web.config.database) as conn:conn.execute('UPDATE login_states SET expires=0')
    if kind=='nonce':web.provider.bad_nonce=True
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):web.sessions.finish(handle,state,'code')


def test_refresh_expired_token_stays_same_subject_and_uses_rotated_refresh(web):
    cookie=web.login()
    with web.sessions.db() as conn:
        row=conn.execute('SELECT payload FROM web_sessions WHERE id=?',(fingerprint(cookie),)).fetchone()
        record=web.sessions.unpack(row[0]);record['access_token']=web.identity['token'](iat=int(time.time())-120,exp=int(time.time())-1)
        conn.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    assert web.sessions.resolve(cookie)[1].subject=='alice'
    assert web.provider.refresh_calls==1
    assert web.sessions.resolve(cookie)[1].subject=='alice' and web.provider.refresh_calls==1


def test_policy_revocation_cannot_be_laundered_by_refresh(web):
    cookie=web.login();web.identity['policy']['revision']+=1
    web.identity['policy']['subjects']['alice']['active']=False;save(web.identity['authority'],web.identity['policy'])
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):web.sessions.resolve(cookie)
    assert web.provider.refresh_calls==0


def test_refresh_subject_switch_is_refused(web):
    cookie=web.login()
    with web.sessions.db() as conn:
        row=conn.execute('SELECT payload FROM web_sessions').fetchone();record=web.sessions.unpack(row[0])
        record['access_token']=web.identity['token'](iat=int(time.time())-120,exp=int(time.time())-1)
        conn.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    web.provider.refresh_subject='bob'
    with pytest.raises(SecurityError):web.sessions.resolve(cookie)


def test_in_flight_session_can_refresh_without_changing_identity_or_rights(web):
    cookie=web.login();token,identity,_=web.sessions.resolve(cookie)
    with web.sessions.db() as conn:
        row=conn.execute('SELECT payload FROM web_sessions').fetchone();record=web.sessions.unpack(row[0])
        record['access_token']=web.identity['token'](iat=int(time.time())-120,exp=int(time.time())-1)
        conn.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    web.sessions.guard(cookie,token,identity)
    assert web.provider.refresh_calls==1


def test_parallel_valid_requests_do_not_hold_sqlite_during_idp_calls(web):
    from concurrent.futures import ThreadPoolExecutor
    cookie=web.login();active=web.provider.active
    def delayed(token):time.sleep(.2);active(token)
    web.provider.active=delayed
    with ThreadPoolExecutor(max_workers=30) as pool:
        assert all(who.subject=='alice' for _,who,_ in pool.map(web.sessions.resolve,[cookie]*30))


def test_concurrent_expired_requests_refresh_once(web):
    from concurrent.futures import ThreadPoolExecutor
    cookie=web.login()
    with web.sessions.db(write=True) as conn:
        row=conn.execute('SELECT payload FROM web_sessions').fetchone();record=web.sessions.unpack(row[0])
        record['access_token']=web.identity['token'](iat=int(time.time())-120,exp=int(time.time())-1)
        conn.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert all(who.subject=='alice' for _,who,_ in pool.map(web.sessions.resolve,[cookie]*8))
    assert web.provider.refresh_calls==1


def test_logout_committed_during_refresh_cannot_be_resurrected(web):
    cookie=web.login();_,_,csrf=web.sessions.resolve(cookie)
    with web.sessions.db(write=True) as conn:
        row=conn.execute('SELECT payload FROM web_sessions').fetchone();record=web.sessions.unpack(row[0])
        record['access_token']=web.identity['token'](iat=int(time.time())-120,exp=int(time.time())-1)
        conn.execute('UPDATE web_sessions SET payload=?',(web.sessions.pack(record),))
    original=web.provider.call
    def race(endpoint,*,form=None):
        result=original(endpoint,form=form)
        if endpoint=='token' and form.get('grant_type')=='refresh_token':
            web.sessions.logout(cookie,csrf,web.config.origin)
        return result
    web.provider.call=race
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):web.sessions.resolve(cookie)
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):web.sessions.resolve(cookie)


@pytest.mark.parametrize('kind',['idp_revoked','idp_unavailable','expired_session'])
def test_external_revocation_outage_and_absolute_expiry_fail_closed(web,kind):
    cookie=web.login()
    if kind=='idp_revoked':web.provider.active_token=False
    elif kind=='idp_unavailable':web.provider.available=False
    else:
        with sqlite3.connect(web.config.database) as conn:conn.execute('UPDATE web_sessions SET expires=0')
    with pytest.raises(SecurityError):web.sessions.resolve(cookie)


def test_logout_csrf_and_local_revocation_survive_idp_outage(web):
    cookie=web.login();_,_,csrf=web.sessions.resolve(cookie)
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):web.sessions.logout(cookie,csrf,'https://attacker.invalid')
    assert web.sessions.resolve(cookie)
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):web.sessions.logout(cookie,'forged',web.config.origin)
    web.provider.available=False
    assert web.sessions.logout(cookie,csrf,web.config.origin) is False
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):web.sessions.resolve(cookie)


def test_browser_cookie_flags_callback_and_no_token_response(web):
    app=create_app(web.identity['settings'],sessions=web.sessions)
    with TestClient(app,base_url=web.config.origin) as client:
        start=client.get('/auth/login',follow_redirects=False);query=parse_qs(urlsplit(start.headers['location']).query)
        web.provider.nonce=query['nonce'][0];web.provider.challenge=query['code_challenge'][0]
        assert query['code_challenge_method']==['S256']
        assert 'HttpOnly' in start.headers['set-cookie'] and 'SameSite=lax' in start.headers['set-cookie']
        finish=client.get('/auth/callback',params={'code':'code','state':query['state'][0]},follow_redirects=False)
        assert finish.status_code==303 and 'HttpOnly' in finish.headers['set-cookie']
        profile=client.get('/api/v1/me');assert profile.json()['subject']=='alice'
        assert not any(x in profile.text for x in ['access_token','refresh_token','private-refresh-secret'])
        state=client.get('/auth/session').json()
        error(client.post('/auth/logout',headers={'X-CSRF-Token':state['csrf'],'Origin':'https://attacker.invalid'}),403,'ACCESS_DENIED')
        assert client.post('/auth/logout',headers={'X-CSRF-Token':state['csrf'],'Origin':web.config.origin}).json()['logged_out']
        error(client.get('/api/v1/me'),401,'AUTHENTICATION_REQUIRED')


def test_cookie_and_bearer_cannot_select_conflicting_identities(web):
    cookie=web.login()
    with TestClient(create_app(web.identity['settings'],sessions=web.sessions),base_url=web.config.origin) as client:
        client.cookies.set(COOKIE,cookie)
        error(client.get('/api/v1/me',headers=headers(web.identity)),401,'AUTHENTICATION_REQUIRED')


def test_logout_in_flight_discards_protected_result(web):
    cookie=web.login();token,identity,csrf=web.sessions.resolve(cookie)
    web.sessions.logout(cookie,csrf,web.config.origin)
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):web.sessions.guard(cookie,token,identity)


def test_photo_is_bound_to_owner_encrypted_and_strips_metadata(tmp_path):
    photos=Photos(tmp_path,Fernet.generate_key().decode())
    image=Image.new('RGB',(20,20),'white');exif=Image.Exif();exif[270]='CANARY_PRIVATE_EXIF'
    output=io.BytesIO();image.save(output,format='JPEG',exif=exif)
    saved=photos.put('alice',output.getvalue())
    assert len(photos.entries('alice'))==1 and photos.entries('bob')==[]
    clean=photos.read('alice',saved['sha256']);assert b'CANARY' not in clean
    assert clean not in photos.path.read_bytes()
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):photos.read('bob',saved['sha256'])


@pytest.mark.parametrize('raw',[b'not-image',b'',b'x'*10_000_001])
def test_bad_photo_payload_refused(tmp_path,raw):
    photos=Photos(tmp_path,Fernet.generate_key().decode())
    with pytest.raises(IngestionError):photos.put('alice',raw)


def test_direct_photo_id_from_other_user_is_not_accepted(web,tmp_path):
    photos=Photos(tmp_path,Fernet.generate_key().decode())
    output=io.BytesIO();Image.new('RGB',(20,20)).save(output,format='PNG')
    saved=photos.put('bob',output.getvalue())
    fake=SimpleNamespace(registered_images=lambda:photos.entries('alice'))
    docs=Documentary(None,tmp_path,photos)
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):docs.ask(fake,'Q',saved['id'])


def test_document_service_instances_never_mutate_global_or_other_principal(web,tmp_path,monkeypatch):
    import manual_processing
    from maintidoc.ingestion.model import Principal
    base=SimpleNamespace(ROOT=tmp_path,SUBJECT='local_owner')
    created=[]
    def service(document):
        value=SimpleNamespace(ingestion=SimpleNamespace(principals={'local_owner':Principal(frozenset({'owner'}))},known_groups=frozenset({'owner'})))
        created.append(value);return value
    monkeypatch.setattr(manual_processing,'service',service)
    first=ScopedApp(base,web.identity['auth'].verify(web.identity['token']()),lambda:None,tmp_path,None)
    index=first.service({})
    assert base.SUBJECT=='local_owner' and set(index.ingestion.principals)=={'alice'}
    assert index.ingestion.principals['alice'].groups==frozenset({'a'})
    independent=manual_processing.service({})
    assert set(independent.ingestion.principals)=={'local_owner'}


def test_catalogue_uses_registered_filename_when_optional_original_name_absent(tmp_path):
    doc=dict(sha256='a'*64,path='registered/manual.pdf')
    app=SimpleNamespace(SUBJECT='alice',documents=lambda:[doc],state=lambda d:dict(status='INDEXED',index_id='i'),
        service=lambda d:SimpleNamespace(_active=lambda *a:None),check=lambda:None)
    assert Documentary(None,tmp_path,None).listing(app)==[dict(source_sha256='a'*64,name='manual.pdf')]


@pytest.mark.parametrize("reuse", [False, True])
def test_scoped_real_graph_sessions_and_revocation_never_use_local_owner(world,tmp_path,monkeypatch,reuse):
    import copy,contextlib,filelock,manual_processing,assistant_service as base
    from maintidoc.security.identity import Identity
    from maintidoc.assistant.budget import charge
    from maintidoc.ingestion.model import Principal
    from maintidoc.assistant.grounding import receipt
    seen=[]
    def service(document):
        old=world.indexes[document['sha256']]
        index=copy.copy(old);index.ingestion=copy.copy(old.ingestion)
        index.ingestion.known_groups=frozenset({'owner','other'})
        def active(subject,iid):
            seen.append(subject)
            principal=index.ingestion.principals.get(subject)
            if principal is None or 'owner' not in principal.groups:raise IngestionError('ACCESS_DENIED')
            row,_=old._active(subject,iid)
            return row,principal
        index._active=active;return index
    monkeypatch.setattr(manual_processing,'service',service)
    monkeypatch.setattr(manual_processing,'service_binding_stamp',lambda:('fixture',))
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1' if reuse else '0')
    monkeypatch.setattr(manual_processing,'current_document',lambda d:d)
    original=filelock.FileLock
    monkeypatch.setattr(filelock,'FileLock',lambda *a,**kw:original(tmp_path/'unit-gpu.lock',thread_local=False))
    def generate(question,evidence,*args,**kwargs):
        charge('model','test_generate')
        return dict(decision='answer',claims=[dict(statement=evidence[0]['text'],source_id=evidence[0]['evidence_id'],quote=evidence[0]['text'])],
            observations=[],hypotheses=[],clarification='',photo_status='not_provided'),dict(prompt_sha256={'answer':'x'})
    def review(question,answer,evidence,*args,**kwargs):
        charge('model','test_review')
        return answer,dict(prompt_sha256={'answer':'x'},critique=dict(supported=[True],contradiction=False,
            observations_supported=[],hypotheses_safe=[],outside_documentary_role=False,photo_status='not_provided'))
    monkeypatch.setattr(base,'generate',generate);monkeypatch.setattr(base,'review_value',review)
    identities=[Identity('oidc-alice',frozenset({'technicien'}),frozenset({'owner'}),'demo-tech','',''),
                Identity('oidc-bob',frozenset({'responsable_maintenance'}),frozenset({'other'}),'demo-denied','','')]
    docs=Documentary(base,tmp_path/'private',SimpleNamespace(entries=lambda owner:[]))
    alice=docs.scoped(identities[0],lambda:None);bob=docs.scoped(identities[1],lambda:None)
    assert docs.listing(bob)==[]
    result=docs.ask(alice,'RTC Fault')
    assert result['answer']['claims'] and result['budget']['model']==4
    assert docs.load(alice,result['session_id'])['answer']==result['answer']
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):docs.load(bob,result['session_id'])
    world.controls[world.docs[0]['sha256']]['denied']=True
    with pytest.raises(IngestionError,match='ACCESS_DENIED'):docs.load(alice,result['session_id'])
    assert set(seen)<={'oidc-alice','oidc-bob'} and base.SUBJECT=='local_owner'


def test_question_binding_reuses_only_clients_and_rechecks_guard(tmp_path,monkeypatch):
    import manual_processing
    from maintidoc.assistant.service_bindings import request_service_bindings
    from maintidoc.ingestion.model import Principal
    monkeypatch.setenv('MAINTIDOC_REQUEST_SERVICE_REUSE', '1')
    counts={'guard':0,'factory':0,'authority':0};control={'allowed':True,'revoked':False,'stamp':'a'}
    def guard():
        counts['guard']+=1
        if not control['allowed']:raise IngestionError('ACCESS_DENIED')
    def active(*args):
        counts['authority']+=1
        if control['revoked']:raise IngestionError('ACCESS_DENIED')
    def factory(document):
        counts['factory']+=1
        return SimpleNamespace(ingestion=SimpleNamespace(principals={'local_owner':Principal(frozenset({'owner'}))},known_groups=frozenset({'owner'})),_active=active)
    monkeypatch.setattr(manual_processing,'service',factory)
    monkeypatch.setattr(manual_processing,'service_binding_stamp',lambda:control['stamp'])
    app=ScopedApp(SimpleNamespace(ROOT=tmp_path,SUBJECT='local_owner'),
                  SimpleNamespace(subject='alice',groups=frozenset({'a'})),guard,tmp_path,None)
    document={'sha256':'a'*64,'pages':3}
    @request_service_bindings
    def ask(*, app):
        first=app.service(document);first._active('alice','index')
        second=app.service(document);second._active('alice','index')
        assert first is second
        control['revoked']=True
        with pytest.raises(IngestionError,match='ACCESS_DENIED'):
            app.service(document)._active('alice','index')
        control['revoked']=False
        control['allowed']=False
        with pytest.raises(IngestionError,match='ACCESS_DENIED'):app.service(document)
        control['allowed']=True
        control['stamp']='b'
        with pytest.raises(IngestionError,match='ACCESS_DENIED'):app.service(document)
    ask(app=app)
    assert counts=={'guard':5,'factory':1,'authority':3}
    assert app.service(document) is not app.service(document)
    assert counts['factory']==3


def test_degraded_reranking_surfaces_without_runtime_details():
    from maintidoc.security.documents import public_result

    result = dict(orchestration={"session_id": "session"}, answer={}, evidence=[],
                  execution={"budget": {}, "retrieval": {"candidate_generic_route": "degraded",
                                                        "candidate_rerank_fallback": "reranker_memory_limit"}})
    assert public_result(result) == dict(session_id="session", answer={}, evidence=[], budget={},
                                         retrieval_degraded=True)
    result["execution"]["retrieval"]["candidate_generic_route"] = "deep"
    assert "retrieval_degraded" not in public_result(result)
