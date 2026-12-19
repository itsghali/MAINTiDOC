"""R-09 regression tests: rotating refresh_token required on OIDC refresh, optional MAINTIDOC_VLM_DIGEST check (OFF by default)."""
import sys
import time
from pathlib import Path
from cryptography.fernet import Fernet
import pytest

from test_security_identity import identity
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.identity import SecurityError
from maintidoc.security.oidc import OIDCSettings, WebSessions


def test_r09_oidc_refresh_requires_non_empty_refresh_token(identity, tmp_path):
    class Provider:
        def __init__(self):
            self.refresh_reply = None
        def refresh_keys(self):
            pass
        def active(self, token):
            return True
        def call(self, endpoint, *, form=None):
            if endpoint == 'token':
                return self.refresh_reply
            return {}

    provider = Provider()
    cfg = OIDCSettings(
        'cid', 'csec', 'https://maintidoc.example', tmp_path / 'web.sqlite3',
        Fernet.generate_key().decode(), secure_cookie=True,
    )
    sessions = WebSessions(identity['settings'], cfg, provider=provider)
    expiring_token = identity['token'](exp=int(time.time()) + 5)
    fresh_token = identity['token'](exp=int(time.time()) + 120)
    cookie = 'c' * 32
    from maintidoc.security.oidc import fingerprint
    from maintidoc.security.identity import read_json
    _, policy_stamp = read_json(identity['settings'].authority_file)
    record = dict(
        access_token=expiring_token,
        refresh_token='old-refresh',
        subject='alice',
        policy_stamp=policy_stamp,
        csrf='x' * 32,
    )
    with sessions.db(write=True) as conn:
        conn.execute('INSERT INTO web_sessions VALUES (?,?,?)', (fingerprint(cookie), sessions.pack(record), int(time.time()) + 600))

    # Missing refresh_token -> refused (401).
    provider.refresh_reply = {'access_token': fresh_token}
    with pytest.raises(SecurityError) as exc:
        sessions.resolve(cookie)
    assert exc.value.code == 'AUTHENTICATION_REQUIRED'
    assert exc.value.status == 401

    # Empty refresh_token -> refused (401).
    provider.refresh_reply = {'access_token': fresh_token, 'refresh_token': ''}
    with pytest.raises(SecurityError) as exc:
        sessions.resolve(cookie)
    assert exc.value.code == 'AUTHENTICATION_REQUIRED'

    # Non-empty rotated refresh_token -> accepted.
    provider.refresh_reply = {'access_token': fresh_token, 'refresh_token': 'new-refresh-1'}
    tok, who, csrf = sessions.resolve(cookie)
    assert tok == fresh_token
    assert who.subject == 'alice'


def test_r09_vlm_digest_check_off_by_default_and_enforced_when_set(monkeypatch):
    scripts = str(Path(__file__).resolve().parents[1] / 'scripts/phase1')
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import assistant_service as svc

    def fake_api(base, path, timeout=None):
        if path == '/api/version':
            return {'version': '0.12.0'}
        if path == '/api/tags':
            return {'models': [{'name': svc.MODEL, 'digest': 'sha256:actualdigest123'}]}
        raise AssertionError(path)

    monkeypatch.setattr(svc, 'api', fake_api)

    # OFF by default -> succeeds regardless of digest.
    monkeypatch.delenv('MAINTIDOC_VLM_DIGEST', raising=False)
    svc.ensure_ollama()

    # Matching digest -> succeeds.
    monkeypatch.setenv('MAINTIDOC_VLM_DIGEST', 'sha256:actualdigest123')
    svc.ensure_ollama()

    # Mismatched digest -> fails closed with MODEL_UNAVAILABLE.
    monkeypatch.setenv('MAINTIDOC_VLM_DIGEST', 'sha256:expectedother999')
    with pytest.raises(IngestionError, match='MODEL_UNAVAILABLE'):
        svc.ensure_ollama()
