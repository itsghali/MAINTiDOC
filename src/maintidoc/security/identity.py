"""Verify issuer signatures, then intersect claims with current server authority.

No token-directed network fetches, authorization caches, or caller-supplied
internal identities. Files and their administrator remain trusted in this sprint.
"""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import jwt
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from maintidoc.observability import observed

ROLES = frozenset({'technicien', 'responsable_maintenance'})


class SecurityError(Exception):
    def __init__(self, code, status):
        self.code, self.status = code, status
        super().__init__(code)


def reject():
    raise SecurityError('AUTHENTICATION_REQUIRED', 401)


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('duplicate field')
        value[key] = item
    return value


def _read_authority_bytes(path, limit=131072):
    try:
        with Path(path).open('rb') as source:
            raw = source.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('oversize file')
        return raw
    except (OSError, ValueError, TypeError):
        raise SecurityError('AUTHORITY_UNAVAILABLE', 503) from None


def read_json(path, limit=131072):
    raw = _read_authority_bytes(path, limit)
    try:
        return json.loads(raw, object_pairs_hook=unique_object), hashlib.sha256(raw).hexdigest()
    except (ValueError, TypeError):
        raise SecurityError('AUTHORITY_UNAVAILABLE', 503) from None


@dataclass(frozen=True)
class Settings:
    issuer: str
    audience: str
    jwks_file: Path
    authority_file: Path
    maintenance_database: Path
    max_token_seconds: int = 300
    allow_loopback_http: bool = False

    def __post_init__(self):
        url = urlsplit(self.issuer)
        loopback = self.allow_loopback_http and url.scheme == 'http' and url.hostname in {'127.0.0.1', 'localhost', '::1'}
        if (not url.hostname or url.username or url.password or url.query or url.fragment
                or not (url.scheme == 'https' or loopback)
                or not isinstance(self.audience, str) or not self.audience.strip()
                or type(self.max_token_seconds) is not int or not 1 <= self.max_token_seconds <= 3600):
            raise ValueError('Invalid trusted authentication configuration')

    @classmethod
    def from_environment(cls):
        return cls(os.environ['MAINTIDOC_AUTH_ISSUER'], os.environ['MAINTIDOC_AUTH_AUDIENCE'],
                   Path(os.environ['MAINTIDOC_AUTH_JWKS_FILE']), Path(os.environ['MAINTIDOC_AUTH_AUTHORITY_FILE']),
                   Path(os.environ['MAINTIDOC_MCP_DATABASE']),
                   allow_loopback_http=os.environ.get('MAINTIDOC_AUTH_LOOPBACK_HTTP') == '1')


class Grant(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    active: bool
    roles: list[str] = Field(max_length=16)
    groups: list[str] = Field(max_length=64)
    maintenance_user: str = Field(min_length=1, max_length=100)
    tokens_valid_after: int = Field(ge=0)
    revoked_jti: list[str] = Field(default_factory=list, max_length=1024)


class Authority(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    revision: int = Field(ge=1)
    subjects: dict[str, Grant]


def labels(value, limit=64):
    return (isinstance(value, list) and len(value) <= limit
            and all(isinstance(x, str) and x.strip() == x and 0 < len(x) <= 128 for x in value)
            and len(value) == len(set(value)))


@dataclass(frozen=True)
class Identity:
    subject: str
    roles: frozenset[str]
    groups: frozenset[str]
    maintenance_user: str
    policy_stamp: str
    key_stamp: str


class Authenticator:
    def __init__(self, settings):
        self.settings = settings

    @observed('auth.jwks_read')
    def _keys(self):
        return read_json(self.settings.jwks_file)

    @observed('auth.policy_read')
    def _policy(self):
        return read_json(self.settings.authority_file)

    @observed('auth.policy_read')
    def assert_policy(self, expected):
        if hashlib.sha256(_read_authority_bytes(self.settings.authority_file)).hexdigest() != expected:
            raise SecurityError('ACCESS_DENIED', 403)

    @observed('auth.jwks_read')
    def assert_keys(self, expected):
        if hashlib.sha256(_read_authority_bytes(self.settings.jwks_file)).hexdigest() != expected:
            raise SecurityError('ACCESS_DENIED', 403)

    @observed('auth.token_signature')
    def signed_claims(self, token, *, audience=None, required=None,allow_expired=False):
        if not isinstance(token, str) or not 1 <= len(token) <= 16384 or token.count('.') != 2:
            reject()
        try:
            header = jwt.get_unverified_header(token)
            if (header.get('alg') != 'RS256' or not isinstance(header.get('kid'), str)
                    or not 1 <= len(header['kid']) <= 128 or 'crit' in header or 'b64' in header):
                reject()
        except (jwt.PyJWTError, ValueError, TypeError):
            reject()
        bundle, key_stamp = self._keys()
        try:
            keys = bundle['keys']
            if (not isinstance(keys, list) or not 1 <= len(keys) <= 32
                    or any(not isinstance(k, dict) or not isinstance(k.get('kid'), str) for k in keys)
                    or len({k['kid'] for k in keys}) != len(keys)):
                raise ValueError()
            selected = next((k for k in keys if k['kid'] == header['kid']), None)
            if selected is None:
                reject()
            if (selected.get('kty') != 'RSA' or selected.get('alg', 'RS256') != 'RS256'
                    or selected.get('use', 'sig') != 'sig' or selected.get('key_ops', ['verify']) != ['verify']
                    or any(k in selected for k in ('d', 'p', 'q', 'dp', 'dq', 'qi'))):
                raise ValueError()
            key = jwt.PyJWK.from_dict(selected, algorithm='RS256').key
            if key.key_size < 2048:
                raise ValueError()
        except (KeyError, TypeError, ValueError, jwt.PyJWTError):
            raise SecurityError('AUTHORITY_UNAVAILABLE', 503) from None
        try:
            claims = jwt.decode(token, key, algorithms=['RS256'], issuer=self.settings.issuer,
                                audience=audience or self.settings.audience, leeway=0,
                                options={'require': required or ['iss', 'aud', 'sub', 'iat', 'exp', 'jti'],
                                         'verify_exp':not allow_expired})
            issued, expires = claims['iat'], claims['exp']
            if (type(issued) is not int or type(expires) is not int
                    or not 0 < expires - issued <= self.settings.max_token_seconds
                    or ('nbf' in claims and (type(claims['nbf']) is not int or claims['nbf'] > expires))
                    or not isinstance(claims['sub'], str) or not 1 <= len(claims['sub']) <= 128
                    or ('jti' in claims and (not isinstance(claims['jti'], str) or not 1 <= len(claims['jti']) <= 128))):
                reject()
        except (jwt.PyJWTError, ValueError, TypeError, KeyError, OverflowError):
            reject()
        return claims, key_stamp

    def verify(self, token):
        claims, key_stamp = self.signed_claims(token)
        return self._identity_from_claims(claims, key_stamp)

    def _identity_from_claims(self, claims, key_stamp):
        issued = claims['iat']
        try:
            groups = claims.get('groups', [])
            realm = claims.get('realm_access', {})
            roles = realm.get('roles', []) if isinstance(realm, dict) else None
            if not labels(groups) or not labels(roles):
                reject()
        except (jwt.PyJWTError, ValueError, TypeError, KeyError, OverflowError):
            reject()
        raw_policy, policy_stamp = self._policy()
        try:
            policy = Authority.model_validate(raw_policy)
            mappings = [g.maintenance_user for g in policy.subjects.values()]
            if (len(policy.subjects) > 1024 or len(set(mappings)) != len(mappings)
                    or any(not s or len(s) > 128 or not labels(g.groups) or not labels(g.roles, 16)
                           or not set(g.roles) <= ROLES or not labels(g.revoked_jti, 1024)
                           for s, g in policy.subjects.items())):
                raise ValueError()
        except (ValidationError, ValueError, TypeError):
            raise SecurityError('AUTHORITY_UNAVAILABLE', 503) from None
        grant = policy.subjects.get(claims['sub'])
        if (grant is None or not grant.active or issued < grant.tokens_valid_after
                or claims['jti'] in grant.revoked_jti):
            raise SecurityError('ACCESS_DENIED', 403)
        effective_roles = frozenset(roles) & frozenset(grant.roles) & ROLES
        if not effective_roles:
            raise SecurityError('ACCESS_DENIED', 403)
        return Identity(claims['sub'], effective_roles, frozenset(groups) & frozenset(grant.groups),
                        grant.maintenance_user, policy_stamp, key_stamp)

    def revalidate(self, token, identity):
        if self.verify(token) != identity:
            raise SecurityError('ACCESS_DENIED', 403)
