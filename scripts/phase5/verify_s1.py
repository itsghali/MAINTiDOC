"""Real HTTP -> real MCP demonstration. Fictional issuer, no private key on disk.

Every invocation gets a new evidence directory; failures remain in place.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import time

from cryptography.hazmat.primitives.asymmetric import rsa
import httpx
import jwt
from maintidoc.maintenance.store import initialize_demo

ROOT=Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_snapshot():
    paths=[p for folder in ('src','scripts','prompts') for p in (ROOT/folder).rglob('*')
           if p.is_file() and p.suffix in {'.py','.yaml','.yml'} and '__pycache__' not in p.parts]
    paths.append(ROOT/'pyproject.toml')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def publish(path,value):
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temporary.replace(path)


def demonstrate(out):
    private=out/'private'
    private.mkdir()
    database=private/'fictional.sqlite3'
    initialize_demo(database)
    baseline_tickets=None
    with closing(sqlite3.connect(database)) as db:
        baseline_tickets=db.execute('SELECT * FROM tickets ORDER BY ticket_id').fetchall()
    policy=dict(revision=1,subjects={
        'fictional-technician':dict(active=True,roles=['technicien'],groups=['fictional-a'],
            maintenance_user='demo-tech',tokens_valid_after=0),
        'fictional-manager':dict(active=True,roles=['responsable_maintenance'],groups=['fictional-b'],
            maintenance_user='demo-denied',tokens_valid_after=0)})
    authority=private/'authority.json'
    jwks=private/'jwks.json'
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    public=dict(json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())),kid='fictional-key',alg='RS256',use='sig')
    publish(jwks,{'keys':[public]})
    publish(authority,policy)
    issuer='https://fictional-issuer.invalid/realms/maintidoc'
    now=int(time.time())

    def token(**changes):
        claims=dict(iss=issuer,aud='maintidoc-api',sub='fictional-technician',iat=now-10,exp=now+120,
                    jti='fictional-original',groups=['fictional-a'],realm_access={'roles':['technicien']})
        claims.update(changes)
        return jwt.encode(claims,key,algorithm='RS256',headers={'kid':'fictional-key'})

    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0))
        port=listener.getsockname()[1]
    env=dict(os.environ,PYTHONPATH=str(ROOT/'src'),PYTHONIOENCODING='utf-8',
             MAINTIDOC_AUTH_ISSUER=issuer,MAINTIDOC_AUTH_AUDIENCE='maintidoc-api',
             MAINTIDOC_AUTH_JWKS_FILE=str(jwks.resolve()),MAINTIDOC_AUTH_AUTHORITY_FILE=str(authority.resolve()),
             MAINTIDOC_MCP_DATABASE=str(database.resolve()),
             MAINTIDOC_OBSERVABILITY_MODE='off',LANGSMITH_TRACING='false',LANGCHAIN_TRACING_V2='false')
    initial=code_snapshot()
    publish(out/'application-code.json',initial)
    checks=[]
    summary=dict(status='FAILED',issuer='FICTIONAL_RSA_TEST_ISSUER_NOT_KEYCLOAK',
                 transport='real_loopback_HTTP_to_real_stdio_MCP_subprocess',model_calls=0,
                 created_tickets=0,checks=checks,recorded_at=datetime.now(timezone.utc).isoformat())
    with (private/'server.log').open('wb') as log:
        proc=subprocess.Popen([sys.executable,'-m','uvicorn','maintidoc.security.api:from_environment','--factory',
            '--host','127.0.0.1','--port',str(port),'--no-access-log','--log-level','warning'],
            cwd=ROOT,env=env,stdout=log,stderr=log)
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=25,trust_env=False) as client:
                deadline=time.monotonic()+20
                while True:
                    if proc.poll() is not None:raise RuntimeError('SERVER_START_FAILED')
                    try:
                        if client.get('/api/v1/me').status_code==401:break
                    except httpx.TransportError:pass
                    if time.monotonic()>deadline:raise RuntimeError('SERVER_START_TIMEOUT')
                    time.sleep(.1)

                def check(name,path='/api/v1/me',expected=200,jwt_token=None,extra=None):
                    h={} if jwt_token is None else {'Authorization':'Bearer '+jwt_token}
                    if extra:h.update(extra)
                    response=client.get(path,headers=h)
                    assert response.status_code==expected,(name,response.status_code)
                    assert response.headers['Cache-Control']=='no-store'
                    data=response.json()
                    checks.append(dict(name=name,status=response.status_code,
                        error=data.get('error',{}).get('code'),passed=True))
                    return data

                original=token()
                check('missing_bearer',expected=401)
                check('spoofed_internal_context',expected=401,extra={'X-User-Context':'local_owner'})
                profile=check('signed_identity',jwt_token=original)
                assert profile==dict(subject='fictional-technician',roles=['technicien'],groups=['fictional-a'])
                check('wrong_issuer',expected=401,jwt_token=token(iss='https://attacker.invalid'))
                check('wrong_audience',expected=401,jwt_token=token(aud='other-api'))
                check('expired',expected=401,jwt_token=token(iat=now-60,exp=now-1))
                forged=jwt.encode(jwt.decode(original,options={'verify_signature':False}),
                    rsa.generate_private_key(public_exponent=65537,key_size=2048),algorithm='RS256',headers={'kid':'fictional-key'})
                check('forged_signature',expected=401,jwt_token=forged)
                history=check('authorized_real_mcp_history','/api/v1/equipment/DEMO-E1/history',jwt_token=original)
                tickets=check('authorized_real_mcp_tickets','/api/v1/equipment/DEMO-E1/tickets',jwt_token=original)
                assert history['records'] and len(tickets['tickets'])==1
                manager=token(sub='fictional-manager',groups=['fictional-b'],realm_access={'roles':['responsable_maintenance']},maintenance_user='demo-tech')
                check('role_cannot_grant_mcp_rights','/api/v1/equipment/DEMO-E1/history?user=demo-tech',expected=403,
                      jwt_token=manager,extra={'X-User-Context':'demo-tech'})
                grant=policy['subjects']['fictional-technician']
                grant.update(active=False,tokens_valid_after=now-2)
                policy['revision']+=1;publish(authority,policy)
                check('live_account_revocation',expected=403,jwt_token=original)
                grant['active']=True;policy['revision']+=1;publish(authority,policy)
                check('restoration_does_not_revive_old_token',expected=403,jwt_token=original)
                fresh=token(iat=int(time.time()),jti='fictional-fresh')
                check('new_credential_after_cutoff',jwt_token=fresh)
                grant['revoked_jti']=['fictional-fresh'];policy['revision']+=1;publish(authority,policy)
                check('live_jti_revocation',expected=403,jwt_token=fresh)
                grant['revoked_jti']=[];policy['revision']+=1;publish(authority,policy)
                with closing(sqlite3.connect(database)) as db:
                    db.execute("DELETE FROM permissions WHERE user_id='demo-tech' AND tool='get_equipment_history'")
                    db.commit()
                check('mcp_server_revokes_independently','/api/v1/equipment/DEMO-E1/history',expected=403,jwt_token=fresh)
                check('other_mcp_permission_preserved','/api/v1/equipment/DEMO-E1/tickets',jwt_token=fresh)
                authority.write_text('{',encoding='utf-8')
                check('malformed_authority_fails_closed',expected=503,jwt_token=fresh)
                publish(authority,policy)
                response=client.post('/api/v1/ticket-drafts',headers={'Authorization':'Bearer '+fresh},json={'approval_token':'forged'})
                assert response.status_code==404
                checks.append(dict(name='creation_route_absent',status=404,passed=True))
                with closing(sqlite3.connect(database)) as db:
                    assert db.execute('SELECT * FROM tickets ORDER BY ticket_id').fetchall()==baseline_tickets
                assert code_snapshot()==initial
                summary.update(status='PASS',all_checks=len(checks),code_unchanged=True,tickets_unchanged=True,
                    versions={n:importlib.metadata.version(n) for n in ['fastapi','PyJWT','cryptography','uvicorn','mcp']},
                    limitations=['Fictional RSA issuer; real Keycloak/PKCE remains S2',
                      'Manual trusted public JWKS bundle, no automatic refresh',
                      'Existing Streamlit remains trusted local-owner demonstration',
                      'No document/retrieval/write routes exposed; no global security certification'])
        except Exception as exc:
            # Bounded error class only, never raw HTTP/token/backend material.
            summary['failure_class']=type(exc).__name__
            raise
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=5)
            publish(out/'summary.json',summary)
    print('P5-S1 real HTTP/MCP PASS:',out)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-root',type=Path,default=ROOT/'data/phase5/s1')
    args=parser.parse_args()
    out=args.output_root/datetime.now(timezone.utc).strftime('real-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    demonstrate(out)


if __name__=='__main__':main()
