"""Provision an isolated fictional Keycloak realm; never print credentials."""
import argparse
from datetime import datetime,timezone
import hashlib,json,os,secrets,subprocess,time
from pathlib import Path
from urllib.parse import urlsplit
from cryptography.fernet import Fernet
import httpx
from maintidoc.maintenance.store import initialize_demo

ROOT=Path(__file__).resolve().parents[2]
IMAGE='quay.io/keycloak/keycloak@sha256:c68e286cacd87b942ac1939a0a1481461109d6acd3a57dc496969a319a76bbf0'

def write(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')

def provision(out,origin,issuer,*,ssl_required='none'):
    """Write the private files of one fictional realm; start nothing."""
    private=out/'private';imports=private/'realm-import';imports.mkdir(parents=True)
    client_secret=secrets.token_urlsafe(40);passwords={n:secrets.token_urlsafe(24) for n in ('demo-tech-a','demo-manager-b')}
    admin_user='test-admin';admin_password=secrets.token_urlsafe(32)
    ids=['4a8b0000-0000-4000-8000-000000000001','4a8b0000-0000-4000-8000-000000000002']
    realm=dict(realm='maintidoc-p5-s2',enabled=True,sslRequired=ssl_required,registrationAllowed=False,
        accessTokenLifespan=120,ssoSessionIdleTimeout=3600,revokeRefreshToken=True,refreshTokenMaxReuse=0,
        roles=dict(realm=[dict(name=r) for r in ('technicien','responsable_maintenance')]),
        groups=[dict(name='local_owner_demo'),dict(name='other')],
        users=[dict(id=ids[i],username=name,enabled=True,firstName='Fictif',lastName='A' if i==0 else 'B',
            email=name+'@example.invalid',emailVerified=True,
            credentials=[dict(type='password',value=passwords[name],temporary=False)],
            realmRoles=['technicien' if i==0 else 'responsable_maintenance'],groups=['/local_owner_demo' if i==0 else '/other'])
            for i,name in enumerate(passwords)],
        clients=[dict(clientId='maintidoc-web',secret=client_secret,enabled=True,publicClient=False,
            standardFlowEnabled=True,directAccessGrantsEnabled=False,serviceAccountsEnabled=False,
            redirectUris=[origin+'/auth/callback'],webOrigins=[origin],protocol='openid-connect',
            attributes={'pkce.code.challenge.method':'S256'},
            protocolMappers=[dict(name='api-audience',protocol='openid-connect',protocolMapper='oidc-audience-mapper',
                config={'included.custom.audience':'maintidoc-api','access.token.claim':'true','id.token.claim':'false','introspection.token.claim':'true'}),
                dict(name='web-audience',protocol='openid-connect',protocolMapper='oidc-audience-mapper',
                config={'included.client.audience':'maintidoc-web','access.token.claim':'true','id.token.claim':'false','introspection.token.claim':'true'}),
                dict(name='document-groups',protocol='openid-connect',protocolMapper='oidc-group-membership-mapper',
                config={'claim.name':'groups','full.path':'false','access.token.claim':'true','id.token.claim':'true','userinfo.token.claim':'true','introspection.token.claim':'true'})])])
    write(imports/'realm.json',realm)
    env_file=private/'keycloak.env'
    with env_file.open('x',encoding='utf-8') as f:f.write('KC_BOOTSTRAP_ADMIN_USERNAME='+admin_user+'\nKC_BOOTSTRAP_ADMIN_PASSWORD='+admin_password+'\n')
    authority=private/'authority.json'
    write(authority,dict(revision=1,subjects={ids[i]:dict(active=True,roles=['technicien' if i==0 else 'responsable_maintenance'],
        groups=['local_owner_demo' if i==0 else 'other'],maintenance_user='demo-tech' if i==0 else 'demo-denied',tokens_valid_after=0)
        for i in range(2)}))
    database=private/'fictional-maintenance.sqlite3';initialize_demo(database)
    configuration=dict(MAINTIDOC_AUTH_ISSUER=issuer,MAINTIDOC_AUTH_AUDIENCE='maintidoc-api',
        MAINTIDOC_AUTH_JWKS_FILE=str((private/'jwks.json').resolve()),MAINTIDOC_AUTH_AUTHORITY_FILE=str(authority.resolve()),
        MAINTIDOC_MCP_DATABASE=str(database.resolve()),
        MAINTIDOC_OIDC_CLIENT_ID='maintidoc-web',MAINTIDOC_OIDC_CLIENT_SECRET=client_secret,
        MAINTIDOC_WEB_ORIGIN=origin,MAINTIDOC_WEB_SESSION_DB=str((private/'web.sqlite3').resolve()),
        MAINTIDOC_WEB_ENCRYPTION_KEY=Fernet.generate_key().decode())
    if urlsplit(origin).scheme=='http':
        configuration.update(MAINTIDOC_AUTH_LOOPBACK_HTTP='1',MAINTIDOC_WEB_LOOPBACK_HTTP='1')
    write(private/'runtime.json',configuration)
    write(private/'credentials.json',dict(users=passwords,admin_user=admin_user,admin_password=admin_password,subjects=ids))
    return imports,env_file


def prepare(out):
    origin='http://127.0.0.1:18506';issuer='http://127.0.0.1:18507/realms/maintidoc-p5-s2'
    imports,env_file=provision(out,origin,issuer)
    container='maintidoc-p5-s2-'+out.name.replace('real-','')[:24].lower()
    result=subprocess.run(['docker','run','-d','--name',container,'--memory','1g','--cpus','2',
        '-p','127.0.0.1:18507:8080','--env-file',str(env_file.resolve()),
        '-v',str(imports.resolve())+':/opt/keycloak/data/import:ro',IMAGE,'start-dev','--import-realm',
        '--http-host=0.0.0.0','--hostname=http://127.0.0.1:18507'],capture_output=True,text=True)
    if result.returncode:raise RuntimeError('KEYCLOAK_START_FAILED')
    write(out/'infrastructure.json',dict(container=container,image=IMAGE,issuer=issuer,origin=origin,data='FICTIONAL_TEST_ONLY'))
    with httpx.Client(timeout=2,trust_env=False) as client:
        deadline=time.monotonic()+180
        while time.monotonic()<deadline:
            try:
                if client.get(issuer+'/.well-known/openid-configuration').status_code==200:break
            except httpx.TransportError:pass
            time.sleep(1)
        else:raise RuntimeError('KEYCLOAK_NOT_READY')
    print('Isolated fictional Keycloak ready:',out)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    out=args.output or ROOT/'data/phase5/s2'/datetime.now(timezone.utc).strftime('real-%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False);prepare(out)

if __name__=='__main__':main()
