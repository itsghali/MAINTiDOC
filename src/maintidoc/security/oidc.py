"""Keycloak code/PKCE and encrypted server sessions. No browser token storage."""
from contextlib import contextmanager
from dataclasses import dataclass, field
import hashlib
from http.cookiejar import CookieJar, DefaultCookiePolicy
import json
import logging
import os
from pathlib import Path
import secrets
import sqlite3
import ssl
import threading
import time
from urllib.parse import urlencode, urlsplit

from cryptography.fernet import Fernet, InvalidToken
import httpx
from filelock import FileLock,Timeout

from maintidoc.observability import observed, span
from .identity import Authenticator, SecurityError

COOKIE='maintidoc_session'
STATE_COOKIE='maintidoc_login'
log=logging.getLogger('maintidoc.security.oidc')


def fingerprint(value):return hashlib.sha256(value.encode()).hexdigest()


@dataclass(frozen=True)
class OIDCSettings:
    client_id: str
    client_secret: str = field(repr=False)
    origin: str
    database: Path
    encryption_key: str = field(repr=False)
    session_seconds: int = 3600
    secure_cookie: bool = True
    subject_hmac_keys: str | None = None
    ca_file: Path | None = None  # Only trust anchor for the identity provider when set.

    def __post_init__(self):
        parsed=urlsplit(self.origin)
        if (parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password
                or not parsed.hostname or parsed.scheme not in {'https','http'}
                or (not self.secure_cookie and parsed.hostname not in {'127.0.0.1','localhost','::1'})
                or (self.secure_cookie and parsed.scheme!='https')
                or not self.client_id or not self.client_secret or not 60<=self.session_seconds<=3600):
            raise ValueError('Invalid trusted OIDC configuration')
        from .storage import parse_fernet_keys
        parse_fernet_keys(self.encryption_key)

    @classmethod
    def from_environment(cls):
        return cls(os.environ['MAINTIDOC_OIDC_CLIENT_ID'],os.environ['MAINTIDOC_OIDC_CLIENT_SECRET'],
                   os.environ['MAINTIDOC_WEB_ORIGIN'],Path(os.environ['MAINTIDOC_WEB_SESSION_DB']),
                   os.environ['MAINTIDOC_WEB_ENCRYPTION_KEY'],
                   secure_cookie=os.environ.get('MAINTIDOC_WEB_LOOPBACK_HTTP')!='1',
                   subject_hmac_keys=os.getenv('MAINTIDOC_SUBJECT_HMAC_KEYS') or None,
                   ca_file=Path(os.environ['MAINTIDOC_AUTH_CA_FILE']) if os.getenv('MAINTIDOC_AUTH_CA_FILE') else None)


class _NoCookies(DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        return False


class Keycloak:
    def __init__(self,settings,config):
        self.settings=settings;self.config=config
        self.base=settings.issuer.rstrip('/')+'/protocol/openid-connect/'
        # Read once at start: an unreadable CA stops the application instead of weakening TLS.
        self._verify=ssl.create_default_context(cafile=str(config.ca_file)) if config.ca_file else True
        self._client_lock=threading.Lock()
        self._client=None
        self._closed=False

    def _transport(self):
        # Keep only the HTTP connection pool. Every call still checks the target,
        # contacts Keycloak, and validates the fresh response. httpx.Client is
        # thread-safe; initialization is serialized for concurrent first requests.
        with self._client_lock:
            if self._closed:
                raise SecurityError('AUTHORITY_UNAVAILABLE',503)
            if self._client is None:
                self._client=httpx.Client(timeout=5,verify=self._verify,trust_env=False,follow_redirects=False,
                                          cookies=CookieJar(policy=_NoCookies()))
            return self._client

    def close(self):
        with self._client_lock:
            self._closed=True
            if self._client is not None:
                self._client.close()

    def call(self,endpoint,*,form=None):
        if endpoint not in {'certs','token','token/introspect','logout'}:
            raise SecurityError('AUTHORITY_UNAVAILABLE',503)
        try:
            from .outbound import url
            url(self.base+endpoint)
            with self._transport().stream('GET' if form is None else 'POST',self.base+endpoint,data=form,
                        auth=None if form is None else (self.config.client_id,self.config.client_secret)) as response:
                if response.status_code not in {200,204}:
                    if response.status_code in {400,401} and endpoint in {'token','token/introspect'}:
                        raise SecurityError('AUTHENTICATION_REQUIRED',401)
                    raise SecurityError('AUTHORITY_UNAVAILABLE',503)
                chunks=[];size=0
                for chunk in response.iter_bytes():
                    size+=len(chunk)
                    if size>131072:raise SecurityError('AUTHORITY_UNAVAILABLE',503)
                    chunks.append(chunk)
                raw=b''.join(chunks)
                return json.loads(raw) if raw else {}
        except (httpx.HTTPError,ValueError,TypeError):
            raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None

    @observed('auth.keycloak_jwks')
    def refresh_keys(self):
        value=self.call('certs')
        if not isinstance(value,dict) or not isinstance(value.get('keys'),list):
            raise SecurityError('AUTHORITY_UNAVAILABLE',503)
        # Only public signing material is accepted by Authenticator as well.
        path=Path(self.settings.jwks_file)
        raw=json.dumps(value,sort_keys=True,separators=(',',':')).encode()
        path.parent.mkdir(parents=True,exist_ok=True)
        # Avoid replacing identical files under concurrent Windows readers.
        try:
            if path.read_bytes()==raw:return
        except FileNotFoundError:pass
        except OSError:raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None
        temporary=path.with_name(path.name+'.'+secrets.token_hex(8)+'.tmp')
        try:
            with temporary.open('xb') as out:out.write(raw)
            os.replace(temporary,path)
        except OSError:raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None

    def active(self,token):
        from maintidoc.observability import span
        with span('auth.keycloak_introspect'):
            data=self.call('token/introspect',form={'token':token})
            if not isinstance(data,dict) or data.get('active') is not True:
                raise SecurityError('AUTHENTICATION_REQUIRED',401)


class WebSessions:
    def __init__(self,settings,config,*,provider=None):
        self.settings=settings;self.config=config;self.auth=Authenticator(settings)
        self.provider=provider or Keycloak(settings,config)
        from .storage import make_cipher
        self.cipher,_=make_cipher(config.encryption_key)
        config.database.parent.mkdir(parents=True,exist_ok=True)
        self.refresh_locks=config.database.parent/'refresh-locks';self.refresh_locks.mkdir(exist_ok=True)
        with self.db(write=True) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS login_states(id TEXT PRIMARY KEY, payload BLOB NOT NULL, expires INTEGER NOT NULL)')
            conn.execute('CREATE TABLE IF NOT EXISTS web_sessions(id TEXT PRIMARY KEY, payload BLOB NOT NULL, expires INTEGER NOT NULL)')

    @contextmanager
    def db(self,*,write=False):
        try:
            conn=sqlite3.connect(self.config.database,timeout=5)
            conn.row_factory=sqlite3.Row
            try:
                conn.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
                yield conn
                conn.commit()
            finally:conn.close()
        except (sqlite3.Error,OSError,InvalidToken,ValueError,KeyError,TypeError) as error:
            log.info('oidc_store_unavailable class=%s',type(error).__name__)
            raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None

    def pack(self,value):return self.cipher.encrypt(json.dumps(value).encode())
    @observed('auth.session_decrypt')
    def unpack(self,value):
        try:return json.loads(self.cipher.decrypt(value))
        except (InvalidToken,ValueError,TypeError):raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None

    def begin(self):
        import base64
        handle=secrets.token_urlsafe(32);state=secrets.token_urlsafe(32)
        verifier=secrets.token_urlsafe(48);nonce=secrets.token_urlsafe(32)
        challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
        with self.db(write=True) as conn:
            conn.execute('DELETE FROM login_states WHERE expires<?',(int(time.time()),))
            conn.execute('INSERT INTO login_states VALUES (?,?,?)',(fingerprint(handle),self.pack(dict(state=state,nonce=nonce,verifier=verifier)),int(time.time())+300))
        url=self.settings.issuer.rstrip('/')+'/protocol/openid-connect/auth?'+urlencode(dict(
            client_id=self.config.client_id,redirect_uri=self.config.origin+'/auth/callback',response_type='code',
            scope='openid',state=state,nonce=nonce,code_challenge=challenge,code_challenge_method='S256',prompt='login'))
        return handle,url

    def finish(self,handle,state,code):
        if not all(isinstance(x,str) and 1<=len(x)<=4096 for x in (handle,state,code)):
            raise SecurityError('AUTHENTICATION_REQUIRED',401)
        with self.db(write=True) as conn:
            row=conn.execute('SELECT * FROM login_states WHERE id=?',(fingerprint(handle),)).fetchone()
            conn.execute('DELETE FROM login_states WHERE id=?',(fingerprint(handle),))
        if row is None or row['expires']<=time.time():raise SecurityError('AUTHENTICATION_REQUIRED',401)
        pending=self.unpack(row['payload'])
        if not secrets.compare_digest(state,pending['state']):raise SecurityError('AUTHENTICATION_REQUIRED',401)
        value=self.provider.call('token',form=dict(grant_type='authorization_code',code=code,
            redirect_uri=self.config.origin+'/auth/callback',code_verifier=pending['verifier']))
        log.info('oidc_callback_step code_exchanged')
        self.provider.refresh_keys()
        token=value.get('access_token') if isinstance(value,dict) else None
        who=self.auth.verify(token)
        log.info('oidc_callback_step access_verified')
        claims,_=self.auth.signed_claims(value.get('id_token'),audience=self.config.client_id,
            required=['iss','aud','sub','iat','exp','nonce'])
        log.info('oidc_callback_step id_verified')
        if (claims['sub']!=who.subject or not isinstance(claims.get('nonce'),str)
                or not secrets.compare_digest(claims['nonce'],pending['nonce'])
                or claims.get('azp',self.config.client_id)!=self.config.client_id
                or not isinstance(value.get('refresh_token'),str)):
            raise SecurityError('AUTHENTICATION_REQUIRED',401)
        self.provider.active(token)
        log.info('oidc_callback_step session_active')
        cookie=secrets.token_urlsafe(32)
        record=dict(access_token=token,refresh_token=value['refresh_token'],subject=who.subject,
                    policy_stamp=who.policy_stamp,csrf=secrets.token_urlsafe(32))
        with self.db(write=True) as conn:
            conn.execute('INSERT INTO web_sessions VALUES (?,?,?)',(fingerprint(cookie),self.pack(record),int(time.time())+self.config.session_seconds))
        return cookie

    @observed('auth.session_db_read')
    def _session_row(self,cookie,*,include_payload=True):
        if not isinstance(cookie,str) or not 20<=len(cookie)<=128:raise SecurityError('AUTHENTICATION_REQUIRED',401)
        columns='payload,expires' if include_payload else 'expires'
        with self.db() as conn:
            row=conn.execute(f'SELECT {columns} FROM web_sessions WHERE id=?',(fingerprint(cookie),)).fetchone()
        if row is None or row['expires']<=time.time():raise SecurityError('AUTHENTICATION_REQUIRED',401)
        return row

    def record(self,cookie):
        row=self._session_row(cookie)
        record=self.unpack(row['payload'])
        self.auth.assert_policy(record['policy_stamp'])
        return row,record

    def check_local(self,cookie,identity):
        self._session_row(cookie,include_payload=False)
        self.auth.assert_policy(identity.policy_stamp)
        self.auth.assert_keys(identity.key_stamp)

    def resolve(self,cookie):
        with span('auth.session_resolve'):
            row,record=self.record(cookie)
            # Network calls never hold a SQLite transaction or global session lock.
            self.provider.refresh_keys()
            # A valid access token may expire during introspection/revalidation.
            # Refresh the server session before that boundary; never accept an
            # expired JWT for a business response or extend the absolute session.
            data,key_stamp=self.auth.signed_claims(record['access_token'],allow_expired=True)
            if data['exp']>time.time()+30:
                with span('auth.token_validate'):
                    who=self.auth._identity_from_claims(data,key_stamp)
            else:
                try:
                    with FileLock(self.refresh_locks/(fingerprint(cookie)+'.lock'),timeout=10,thread_local=False):
                        row,record=self.record(cookie)
                        data,key_stamp=self.auth.signed_claims(record['access_token'],allow_expired=True)
                        if data['exp']>time.time()+30:
                            with span('auth.token_validate'):
                                who=self.auth._identity_from_claims(data,key_stamp)
                        else:
                            value=self.provider.call('token',form=dict(grant_type='refresh_token',refresh_token=record['refresh_token']))
                            if not isinstance(value,dict):raise SecurityError('AUTHORITY_UNAVAILABLE',503)
                            with span('auth.token_validate'):
                                data,key_stamp=self.auth.signed_claims(value.get('access_token'))
                                who=self.auth._identity_from_claims(data,key_stamp)
                            if who.subject!=record['subject'] or who.policy_stamp!=record['policy_stamp']:raise SecurityError('AUTHENTICATION_REQUIRED',401)
                            next_refresh=value.get('refresh_token')
                            if not isinstance(next_refresh,str) or not next_refresh:raise SecurityError('AUTHENTICATION_REQUIRED',401)
                            record.update(access_token=value['access_token'],refresh_token=next_refresh)
                            with self.db(write=True) as conn:
                                changed=conn.execute('UPDATE web_sessions SET payload=? WHERE id=? AND payload=? AND expires>?',
                                    (self.pack(record),fingerprint(cookie),row['payload'],int(time.time()))).rowcount
                                if changed!=1:raise SecurityError('AUTHENTICATION_REQUIRED',401)
                except Timeout:raise SecurityError('AUTHORITY_UNAVAILABLE',503) from None
            if who.subject!=record['subject'] or who.policy_stamp!=record['policy_stamp']:
                raise SecurityError('ACCESS_DENIED',403)
            self.provider.active(record['access_token'])
            # Re-read authority and the live session after the network call.
            # The same signed bytes need no second signature check if the keys
            # are unchanged and the verified expiry still holds.
            now=time.time()
            if data['exp']<=now or data['iat']>now or data.get('nbf',data['iat'])>now:
                raise SecurityError('AUTHENTICATION_REQUIRED',401)
            self.check_local(cookie,who)
            return record['access_token'],who,record['csrf']

    def guard(self,cookie,token,identity):
        # A long document run may outlive one access token. Renew only through
        # the still-active server session; never extend its absolute lifetime or
        # change the identity/rights captured for the operation already in flight.
        _,current,_=self.resolve(cookie)
        if current!=identity:raise SecurityError('ACCESS_DENIED',403)

    def logout(self,cookie,csrf,origin):
        # Local revocation commits before the network request, including outages.
        with self.db(write=True) as conn:
            row=conn.execute('SELECT * FROM web_sessions WHERE id=?',(fingerprint(cookie or ''),)).fetchone()
            if row is None:raise SecurityError('AUTHENTICATION_REQUIRED',401)
            record=self.unpack(row['payload'])
            if origin!=self.config.origin or not isinstance(csrf,str) or not secrets.compare_digest(csrf,record['csrf']):
                raise SecurityError('ACCESS_DENIED',403)
            conn.execute('DELETE FROM web_sessions WHERE id=?',(fingerprint(cookie),))
        try:self.provider.call('logout',form={'refresh_token':record['refresh_token']})
        except SecurityError:return False
        return True

    def purge_expired(self):
        now=int(time.time())
        with self.db(write=True) as conn:
            count=conn.execute('DELETE FROM login_states WHERE expires<=?',(now,)).rowcount
            return count+conn.execute('DELETE FROM web_sessions WHERE expires<=?',(now,)).rowcount

    def close(self):
        close=getattr(self.provider,'close',None)
        if close is not None:
            close()
