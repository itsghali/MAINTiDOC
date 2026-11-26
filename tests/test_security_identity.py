"""Cryptographic and HTTP boundary checks with explicit fictional identities."""
import json
import logging
import sqlite3
import time

from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
import jwt
import pytest

from maintidoc.maintenance.store import initialize_demo
from maintidoc.security.api import create_app
from maintidoc.security.identity import Authenticator, SecurityError, Settings


def save(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value), encoding='utf-8')
    temporary.replace(path)


def public(key, kid='test-key'):
    return dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),
                kid=kid, alg='RS256', use='sig')


@pytest.fixture
def identity(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwks = tmp_path/'jwks.json'
    authority = tmp_path/'authority.json'
    database = tmp_path/'fictional.sqlite3'
    initialize_demo(database)
    save(jwks, {'keys': [public(key)]})
    policy = dict(revision=1, subjects={
        'alice': dict(active=True, roles=['technicien'], groups=['a'],
                      maintenance_user='demo-tech', tokens_valid_after=0),
        'bob': dict(active=True, roles=['responsable_maintenance'], groups=['b'],
                    maintenance_user='demo-denied', tokens_valid_after=0)})
    save(authority, policy)
    settings = Settings('https://issuer.invalid/realms/maintidoc', 'maintidoc-api', jwks, authority, database)

    def token(**changes):
        now = int(time.time())
        value = dict(iss=settings.issuer, aud=settings.audience, sub='alice', iat=now, exp=now+120,
                     jti='fictional-jti', groups=['a'], realm_access={'roles': ['technicien']})
        value.update(changes)
        return jwt.encode(value, key, algorithm='RS256', headers={'kid': 'test-key'})
    return dict(key=key, policy=policy, settings=settings, token=token, jwks=jwks,
                authority=authority, database=database, auth=Authenticator(settings))


def headers(world, **changes):
    return {'Authorization': 'Bearer '+world['token'](**changes)}


def error(response, status, code):
    assert response.status_code == status, response.text
    assert response.json() == {'error': {'code': code}}
    assert response.headers['Cache-Control'] == 'no-store'


def test_valid_identity_intersects_claims_and_current_directory(identity):
    with TestClient(create_app(identity['settings'])) as client:
        response = client.get('/api/v1/me', headers=headers(identity, groups=['a','b'],
                            realm_access={'roles': ['technicien','responsable_maintenance','admin']}))
    assert response.json() == dict(subject='alice', roles=['technicien'], groups=['a'])
    assert 'maintenance_user' not in response.text


@pytest.mark.parametrize('changes', [
    {'iss':'https://attacker.invalid'}, {'aud':'other-api'}, {'sub':''}, {'sub':123}, {'jti':''},
    {'iat':1,'exp':2}, {'iat':2**40,'exp':2**40+60}, {'exp':int(time.time())+4000},
    {'nbf':2**40}, {'iat':True}, {'exp':'300'}, {'groups':'a'}, {'groups':['a','a']},
    {'realm_access':{'roles':'technicien'}}, {'realm_access':[]}, {'groups':[1]},
])
def test_invalid_signed_claims_refused(identity, changes):
    with TestClient(create_app(identity['settings'])) as client:
        error(client.get('/api/v1/me',headers=headers(identity,**changes)),401,'AUTHENTICATION_REQUIRED')


@pytest.mark.parametrize('claim', ['iss','aud','sub','iat','exp','jti'])
def test_missing_required_claim_refused(identity, claim):
    value = jwt.decode(identity['token'](), options={'verify_signature':False})
    del value[claim]
    token = jwt.encode(value, identity['key'], algorithm='RS256', headers={'kid':'test-key'})
    with pytest.raises(SecurityError, match='AUTHENTICATION_REQUIRED'):
        identity['auth'].verify(token)


@pytest.mark.parametrize('kind',['forged','none','hs256','missing_kid','unknown_kid','crit','oversize','malformed'])
def test_bad_signatures_headers_and_algorithms_refused(identity, kind):
    value = jwt.decode(identity['token'](), options={'verify_signature':False})
    if kind == 'forged':
        key = rsa.generate_private_key(public_exponent=65537,key_size=2048)
        token = jwt.encode(value,key,algorithm='RS256',headers={'kid':'test-key'})
    elif kind == 'none': token = jwt.encode(value,None,algorithm='none',headers={'kid':'test-key'})
    elif kind == 'hs256': token = jwt.encode(value,b'fictional-attacker-secret-long-enough',algorithm='HS256',headers={'kid':'test-key'})
    elif kind == 'oversize': token = 'a'*17000
    elif kind == 'malformed': token = 'a.b.c'
    else:
        header = {} if kind=='missing_kid' else {'kid':'unknown-key' if kind=='unknown_kid' else 'test-key','crit':['unknown']}
        token = jwt.encode(value,identity['key'],algorithm='RS256',headers=header)
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):
        identity['auth'].verify(token)


def test_token_urls_never_trigger_network_or_choose_identity(identity, monkeypatch):
    import urllib.request
    monkeypatch.setattr(urllib.request,'urlopen',lambda *a,**kw:pytest.fail('token-directed network access'))
    value=jwt.decode(identity['token'](),options={'verify_signature':False})
    value.update(user_id='demo-tech',maintenance_user='local_owner')
    token=jwt.encode(value,identity['key'],algorithm='RS256',headers={'kid':'test-key','jku':'https://attacker.invalid/keys'})
    assert identity['auth'].verify(token).maintenance_user=='demo-tech'


@pytest.mark.parametrize('change',[
    {'active':False}, {'roles':[]}, {'revoked_jti':['fictional-jti']},
    {'tokens_valid_after':2**40}])
def test_current_revocation_without_restarting_server(identity, change):
    with TestClient(create_app(identity['settings'])) as client:
        token_headers=headers(identity)
        assert client.get('/api/v1/me',headers=token_headers).status_code==200
        identity['policy']['revision']+=1
        identity['policy']['subjects']['alice'].update(change)
        save(identity['authority'],identity['policy'])
        error(client.get('/api/v1/me',headers=token_headers),403,'ACCESS_DENIED')


def test_revoke_restore_does_not_revive_old_token_with_cutoff(identity):
    token=identity['token']()
    grant=identity['policy']['subjects']['alice']
    grant.update(active=False,tokens_valid_after=int(time.time())+1)
    save(identity['authority'],identity['policy'])
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):identity['auth'].verify(token)
    grant['active']=True
    identity['policy']['revision']+=1
    save(identity['authority'],identity['policy'])
    with pytest.raises(SecurityError,match='ACCESS_DENIED'):identity['auth'].verify(token)


def test_current_groups_removed_despite_signed_stale_groups(identity):
    identity['policy']['subjects']['alice']['groups']=[]
    save(identity['authority'],identity['policy'])
    assert identity['auth'].verify(identity['token']()).groups==frozenset()


@pytest.mark.parametrize('mode',['missing_policy','broken_policy','duplicate_mapping','unknown_role','missing_keys','duplicate_kid','weak_key','private_key'])
def test_invalid_authority_or_keys_fail_closed(identity, mode):
    if mode=='missing_policy':identity['authority'].unlink()
    elif mode=='broken_policy':identity['authority'].write_text('{',encoding='utf-8')
    elif mode=='duplicate_mapping':
        identity['policy']['subjects']['bob']['maintenance_user']='demo-tech'
        save(identity['authority'],identity['policy'])
    elif mode=='unknown_role':
        identity['policy']['subjects']['alice']['roles']=['admin']
        save(identity['authority'],identity['policy'])
    elif mode=='missing_keys':identity['jwks'].unlink()
    elif mode=='duplicate_kid':save(identity['jwks'],{'keys':[public(identity['key']),public(identity['key'])]})
    elif mode=='weak_key':
        key=rsa.generate_private_key(public_exponent=65537,key_size=1024)
        save(identity['jwks'],{'keys':[public(key)]})
    else:
        jwk=public(identity['key']);jwk['d']='not-public'
        save(identity['jwks'],{'keys':[jwk]})
    with TestClient(create_app(identity['settings'])) as client:
        error(client.get('/api/v1/me',headers=headers(identity)),503,'AUTHORITY_UNAVAILABLE')


def test_jwks_rotation_removed_old_key_refused(identity):
    token=identity['token']()
    assert identity['auth'].verify(token).subject=='alice'
    new=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    save(identity['jwks'],{'keys':[public(new,'rotated')]})
    with pytest.raises(SecurityError,match='AUTHENTICATION_REQUIRED'):identity['auth'].verify(token)


def test_header_spoof_and_query_identity_have_no_authority(identity):
    with TestClient(create_app(identity['settings'])) as client:
        error(client.get('/api/v1/me',headers={'X-User-Context':'local_owner'}),401,'AUTHENTICATION_REQUIRED')
        response=client.get('/api/v1/me?user=local_owner&groups=b',headers=dict(headers(identity),**{'X-User-Context':'admin'}))
        assert response.json()['subject']=='alice' and response.json()['groups']==['a']
        error(client.get('/api/v1/me',headers=[('Authorization','Bearer '+identity['token']()),('Authorization','Bearer forged')]),401,'AUTHENTICATION_REQUIRED')


@pytest.mark.parametrize('sub,roles',[('unknown',['technicien']),('alice',['admin']),('bob',['technicien'])])
def test_unregistered_subject_and_nonmatching_role_denied(identity, sub, roles):
    with TestClient(create_app(identity['settings'])) as client:
        error(client.get('/api/v1/me',headers=headers(identity,sub=sub,realm_access={'roles':roles})),403,'ACCESS_DENIED')


def test_real_mcp_reads_identity_binding_and_server_revocation(identity):
    with TestClient(create_app(identity['settings'])) as client:
        good=headers(identity)
        assert client.get('/api/v1/equipment/DEMO-E1/history',headers=good).json()['records']
        assert len(client.get('/api/v1/equipment/DEMO-E1/tickets',headers=good).json()['tickets'])==1
        denied=headers(identity,sub='bob',realm_access={'roles':['responsable_maintenance']},groups=['b'],maintenance_user='demo-tech')
        error(client.get('/api/v1/equipment/DEMO-E1/history?user=demo-tech',headers=denied),403,'ACCESS_DENIED')
        with sqlite3.connect(identity['database']) as db:
            db.execute("DELETE FROM permissions WHERE user_id='demo-tech' AND tool='get_equipment_history'")
        error(client.get('/api/v1/equipment/DEMO-E1/history',headers=good),403,'ACCESS_DENIED')


def test_authority_changed_during_read_discards_content(identity):
    class Reader:
        async def read(self,*args):
            identity['policy']['revision']+=1
            identity['policy']['subjects']['alice']['groups']=[]
            save(identity['authority'],identity['policy'])
            return {'secret':'CANARY_MUST_NOT_LEAK'}
    with TestClient(create_app(identity['settings'],reader=Reader())) as client:
        response=client.get('/api/v1/equipment/DEMO-E1/history',headers=headers(identity))
        error(response,403,'ACCESS_DENIED')
        assert 'CANARY' not in response.text


def test_no_auth_never_calls_mcp_and_no_write_routes(identity):
    class Reader:
        async def read(self,*args):pytest.fail('unauthenticated backend call')
    with TestClient(create_app(identity['settings'],reader=Reader())) as client:
        error(client.get('/api/v1/equipment/DEMO-E1/history'),401,'AUTHENTICATION_REQUIRED')
        for path in ['/docs','/openapi.json','/api/v1/ticket-drafts','/api/v1/create_ticket']:
            assert client.post(path,headers=headers(identity),json={'approval_token':'forged'}).status_code==404


def test_errors_and_access_logs_never_include_tokens_or_backend_content(identity, caplog):
    caplog.set_level(logging.INFO,logger='maintidoc.security')
    token=identity['token'](sub='unregistered')
    with TestClient(create_app(identity['settings'])) as client:
        response=client.get('/api/v1/me',headers={'Authorization':'Bearer '+token})
    error(response,403,'ACCESS_DENIED')
    assert token not in caplog.text and 'unregistered' not in caplog.text
    assert str(identity['authority']) not in response.text


def test_nonloopback_http_issuer_rejected(identity):
    s=identity['settings']
    with pytest.raises(ValueError):
        Settings('http://untrusted.invalid','api',s.jwks_file,s.authority_file,s.maintenance_database,allow_loopback_http=True)


def test_missing_maintenance_store_fails_without_creating_file(identity):
    from dataclasses import replace
    missing=identity['database'].parent/'missing.sqlite3'
    settings=replace(identity['settings'],maintenance_database=missing)
    with TestClient(create_app(settings)) as client:
        error(client.get('/api/v1/equipment/DEMO-E1/history',headers=headers(identity)),503,'MAINTENANCE_UNAVAILABLE')
    assert not missing.exists()


def test_authorization_expiry_and_jwks_change_before_delivery_discard_content(identity):
    class Reader:
        async def read(self,*args):
            new=rsa.generate_private_key(public_exponent=65537,key_size=2048)
            save(identity['jwks'],{'keys':[public(new,'rotation')]})
            return {'records':['CANARY_PRIVATE_CONTENT']}
    with TestClient(create_app(identity['settings'],reader=Reader())) as client:
        response=client.get('/api/v1/equipment/DEMO-E1/history',headers=headers(identity))
        error(response,401,'AUTHENTICATION_REQUIRED')
        assert 'CANARY' not in response.text


def test_duplicate_policy_json_field_refused(identity):
    identity['authority'].write_text('{"revision":1,"revision":2,"subjects":{}}',encoding='utf-8')
    with pytest.raises(SecurityError,match='AUTHORITY_UNAVAILABLE'):
        identity['auth'].verify(identity['token']())
