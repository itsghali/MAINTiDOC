"""P5-S5 tests: retention purge (dry-run vs execute), DSAR export/erasure, and log pseudonymization."""
from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
from pathlib import Path
import time

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
import jwt
from PIL import Image
import pytest

from maintidoc.assistant.budget import Budget
from maintidoc.assistant.grounding import receipt
from maintidoc.observability import Config, Observer, pseudonymize_subject, span, use_observer
from maintidoc.security.api import create_app
from maintidoc.security.documents import Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.identity import Settings
from maintidoc.security.oidc import OIDCSettings, WebSessions
from maintidoc.security.privacy import (
    erase_subject_data,
    export_subject_data,
    is_protected_evidence_path,
    purge_runtime,
)


def _sample_png() -> bytes:
    img = Image.new('RGB', (32, 32), color=(40, 120, 200))
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def _sample_result(question: str) -> dict:
    return {
        'corpus_sources': [],
        'source_sha256': 'a' * 64,
        'question': question,
        'answer': {
            'decision': 'answer',
            'claims': [{'text': 'Pression nominale 2 bar.', 'citations': ['doc-p1-e1']}],
            'observations': [],
            'hypotheses': [],
            'clarification': '',
            'photo_status': 'not_provided',
        },
        'evidence': [
            {
                'element_id': 'doc-p1-e1',
                'document_id': 'doc',
                'version': 'v1',
                'source_sha256': 'a' * 64,
                'page': 1,
                'text': 'Pression nominale 2 bar.',
                'element_type': 'paragraph',
            }
        ],
        'elapsed_seconds': 0.1,
        'execution': {'budget': {'model': 1, 'mcp': 0}, 'runtime_stamp': 'test-stamp'},
        'orchestration': {
            'status': 'complete',
            'ticket_draft': {},
            'draft_revision': 0,
            'model_calls': 1,
            'mcp_calls': 0,
        },
    }


def _make_runtime(tmp_path: Path):
    key = Fernet.generate_key().decode()
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    public_jwk['kid'] = 'test-kid'
    public_jwk['use'] = 'sig'
    public_jwk['alg'] = 'RS256'

    jwks_file = tmp_path / 'jwks.json'
    jwks_file.write_text(json.dumps({'keys': [public_jwk]}), encoding='utf-8')
    authority_file = tmp_path / 'authority.json'
    authority_file.write_text(
        json.dumps(
            {
                'revision': 1,
                'subjects': {
                    'tech_alice': {
                        'active': True,
                        'roles': ['technicien'],
                        'groups': ['honeywell_a'],
                        'maintenance_user': 'tech_alice',
                        'tokens_valid_after': 0,
                        'revoked_jti': [],
                    },
                    'admin_privacy': {
                        'active': True,
                        'roles': ['responsable_maintenance'],
                        'groups': ['honeywell_a'],
                        'maintenance_user': 'admin_privacy',
                        'tokens_valid_after': 0,
                        'revoked_jti': [],
                    },
                },
            }
        ),
        encoding='utf-8',
    )
    mcp_db = tmp_path / 'mcp.sqlite3'
    settings = Settings(
        issuer='http://127.0.0.1:18507/realms/maintidoc',
        audience='maintidoc-api',
        jwks_file=jwks_file,
        authority_file=authority_file,
        maintenance_database=mcp_db,
        allow_loopback_http=True,
    )
    oidc_cfg = OIDCSettings(
        client_id='maintidoc-web',
        client_secret='test-secret-value',
        origin='http://127.0.0.1:18506',
        database=tmp_path / 'web_sessions.sqlite',
        encryption_key=key,
        secure_cookie=False,
    )

    class FakeProvider:
        def refresh_keys(self):
            return None

        def active(self, token):
            return None

        def call(self, endpoint, *, form=None):
            return {}

    sessions = WebSessions(settings, oidc_cfg, provider=FakeProvider())
    gov = Governance(tmp_path / 'governance', key, Policy(retention_seconds=3600, audit_seconds=86400))
    photos = Photos(gov.root, key, retention=3600)
    return {
        'key': key,
        'private_key': private_key,
        'settings': settings,
        'sessions': sessions,
        'gov': gov,
        'photos': photos,
        'authority_file': authority_file,
    }


def _issue_token(private_key, subject: str, *, roles: list[str] | None = None, jti: str = 'jti-1') -> str:
    now = int(time.time())
    payload = {
        'iss': 'http://127.0.0.1:18507/realms/maintidoc',
        'aud': 'maintidoc-api',
        'sub': subject,
        'groups': ['honeywell_a'],
        'realm_access': {'roles': roles or ['technicien']},
        'iat': now,
        'exp': now + 180,
        'jti': jti,
    }
    return jwt.encode(payload, private_key, algorithm='RS256', headers={'kid': 'test-kid'})


def test_purge_dry_run_vs_execute_on_temporary_stores(tmp_path):
    rt = _make_runtime(tmp_path)
    gov, photos, sessions = rt['gov'], rt['photos'], rt['sessions']

    # Create expired documentary session, photo, web session, audit, and trace file.
    with gov.store.start('tech_alice', 'a' * 64, 'test-stamp') as handle:
        handle.charge(0, 0, 'model', 'gen', 1)
        res = _sample_result('Quelle pression ?')
        handle.finish(res)
        sid = handle.id

    photo = photos.put('tech_alice', _sample_png())
    gov.audit('tech_alice', 'question', 200)
    gov.reserve('tech_alice', 'requests', reservation='res-1')
    with sessions.db(write=True) as conn:
        conn.execute(
            'INSERT INTO web_sessions VALUES (?, ?, ?)',
            ('fp-expired', sessions.pack({'subject': 'tech_alice', 'policy_stamp': 's', 'csrf': 'c'}), 1),
        )
    with gov.store.transaction() as conn:
        conn.execute('UPDATE private_expiry SET expires=1 WHERE id=?', (sid,))
    with photos.db() as conn:
        conn.execute('UPDATE photos SET expires=1 WHERE id=?', (photo['id'],))
    with gov.db() as conn:
        conn.execute('UPDATE audit SET ts=1')
        conn.execute('UPDATE reservations SET expires=1')

    obs_dir = tmp_path / 'runtime_obs'
    obs_dir.mkdir()
    trace_file = obs_dir / 'traces-1234.jsonl'
    trace_file.write_text('{"name":"request.documentary"}\n', encoding='utf-8')
    os.utime(trace_file, (1, 1))

    # Default dry_run=True must inspect without deleting anything.
    dry = purge_runtime(governance=gov, photos=photos, sessions=sessions, observability_dir=obs_dir)
    assert dry['dry_run'] is True
    assert dry['surfaces']['documentary_sessions'] == {'eligible': 1, 'deleted': 0}
    assert dry['surfaces']['uploaded_photos'] == {'eligible': 1, 'deleted': 0}
    assert dry['surfaces']['web_sessions'] == {'eligible': 1, 'deleted': 0}
    assert dry['surfaces']['governance_audit'] == {'eligible': 1, 'deleted': 0}
    assert dry['surfaces']['observability_files']['eligible'] == 1
    assert trace_file.exists()

    # Execute mode deletes expired records and files.
    executed = purge_runtime(
        governance=gov, photos=photos, sessions=sessions, observability_dir=obs_dir, dry_run=False
    )
    assert executed['dry_run'] is False
    assert executed['surfaces']['documentary_sessions'] == {'eligible': 1, 'deleted': 1}
    assert executed['surfaces']['uploaded_photos'] == {'eligible': 1, 'deleted': 1}
    assert executed['surfaces']['web_sessions'] == {'eligible': 1, 'deleted': 1}
    assert executed['surfaces']['governance_audit'] == {'eligible': 1, 'deleted': 1}
    assert executed['surfaces']['observability_files']['deleted'] == 1
    assert not trace_file.exists()


def test_historical_evidence_and_streamlit_archives_never_deleted(tmp_path):
    protected = tmp_path / 'data/phase5/s4'
    protected.mkdir(parents=True)
    proof = protected / 'review.json'
    proof.write_text('{"status":"PASS"}\n', encoding='utf-8')
    os.utime(proof, (1, 1))
    trace_like = protected / 'traces-999.jsonl'
    trace_like.write_text('{"ok":true}\n', encoding='utf-8')
    os.utime(trace_like, (1, 1))

    assert is_protected_evidence_path(protected) is True
    assert is_protected_evidence_path(tmp_path / 'data/presentation/honeywell.json') is True

    report = purge_runtime(observability_dir=protected, dry_run=False)
    assert report['surfaces']['observability_files']['protected_skipped'] == 1
    assert report['surfaces']['observability_files']['deleted'] == 0
    assert proof.exists() and trace_like.exists()


def test_dsar_export_erasure_and_post_erasure_access_refused(tmp_path):
    rt = _make_runtime(tmp_path)
    gov, photos, sessions = rt['gov'], rt['photos'], rt['sessions']

    with gov.store.start('tech_alice', 'b' * 64, 'test-stamp') as handle:
        handle.charge(0, 0, 'model', 'gen', 1)
        handle.finish(_sample_result('Question fictive sur vanne ?'))
        sid = handle.id

    photo = photos.put('tech_alice', _sample_png())
    gov.audit('tech_alice', 'question', 200)
    gov.reserve('tech_alice', 'requests', reservation='req-alice')
    with gov.db() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,actor TEXT NOT NULL,status TEXT NOT NULL,payload TEXT,session_id TEXT,error TEXT,cancelled INTEGER NOT NULL DEFAULT 0,expires INTEGER NOT NULL)')
        conn.execute(
            'INSERT INTO jobs(id, actor, status, payload, session_id, error, cancelled, expires) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            ('job-alice-0001', gov.actor('tech_alice'), 'COMPLETE', None, sid, None, 0, int(time.time()) + 3600),
        )
    with sessions.db(write=True) as conn:
        conn.execute(
            'INSERT INTO web_sessions VALUES (?, ?, ?)',
            (
                'fp-alice',
                sessions.pack({'subject': 'tech_alice', 'policy_stamp': 's', 'csrf': 'c'}),
                int(time.time()) + 3600,
            ),
        )

    exported = export_subject_data(
        'tech_alice',
        governance=gov,
        photos=photos,
        sessions=sessions,
        authority_file=rt['authority_file'],
    )
    assert exported['subject_id'] == 'tech_alice'
    assert exported['authority']['active'] is True
    assert len(exported['web_sessions']) == 1
    assert {u['kind'] for u in exported['governance']['usage']} == {'models', 'requests'}
    assert len(exported['governance']['jobs']) == 1
    assert exported['governance']['jobs'][0]['job_id'] == 'job-alice-0001'
    assert len(exported['governance']['audit']) == 1
    assert len(exported['documentary_sessions']) == 1
    assert exported['documentary_sessions'][0]['session_id'] == sid
    assert exported['documentary_sessions'][0]['payload']['question'] == 'Question fictive sur vanne ?'
    assert exported['uploaded_photos'][0]['photo_id'] == photo['id']
    assert rt['key'] not in json.dumps(exported)

    app = create_app(
        rt['settings'],
        sessions=sessions,
        governance=gov,
        photos=photos,
        privacy_admins=('admin_privacy',),
    )
    client = TestClient(app)

    alice_token = _issue_token(rt['private_key'], 'tech_alice', roles=['technicien'], jti='alice-1')
    admin_token = _issue_token(rt['private_key'], 'admin_privacy', roles=['responsable_maintenance'], jti='admin-1')

    # Before erasure: Alice can authenticate and non-admin cannot call DSAR endpoints.
    assert client.get('/api/v1/me', headers={'Authorization': f'Bearer {alice_token}'}).status_code == 200
    assert (
        client.get('/api/v1/admin/privacy/export/tech_alice', headers={'Authorization': f'Bearer {alice_token}'}).status_code
        == 403
    )

    # Admin triggers DSAR erasure via authenticated admin route.
    resp = client.post(
        '/api/v1/admin/privacy/erase/tech_alice?execute=true',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert resp.status_code == 200
    erased = resp.json()
    assert erased['web_sessions_deleted'] == 1
    assert erased['documentary_sessions_deleted'] == 1
    assert erased['photos_deleted'] == 1
    assert erased['authority_deactivated'] is True
    assert erased['erased_tombstone_recorded'] is True

    # Audit row actor is pseudonymized as 'erased' and no longer linked to Alice.
    post_export = export_subject_data(
        'tech_alice', governance=gov, photos=photos, sessions=sessions, authority_file=rt['authority_file']
    )
    assert post_export['web_sessions'] == []
    assert post_export['documentary_sessions'] == []
    assert post_export['uploaded_photos'] == []
    assert post_export['governance']['audit'] == []
    assert post_export['governance']['erased_marker'] is True

    # Subsequent access attempt by erased subject must be refused (403 Bearer, 401/403 cookie).
    denied = client.get('/api/v1/me', headers={'Authorization': f'Bearer {alice_token}'})
    assert denied.status_code == 403
    assert denied.json()['error']['code'] == 'ACCESS_DENIED'
    with pytest.raises(Exception):
        photos.read('tech_alice', photo['sha256'])


def test_log_pseudonymization_and_off_mode_writes_no_raw_content(tmp_path):
    hmac_key = 'server-side-hmac-secret-key'
    pseudo = pseudonymize_subject('tech_alice', hmac_key)
    expected = hmac.new(hmac_key.encode(), b'subject:tech_alice', hashlib.sha256).hexdigest()
    assert pseudo == expected
    assert 'tech_alice' not in pseudo

    # Mode 'off': writes zero files even when spans run with question/token values nearby.
    off_dir = tmp_path / 'obs_off'
    off_obs = Observer(Config(mode='off', directory=off_dir, hmac_key=hmac_key))
    with use_observer(off_obs):
        with span('request.documentary') as s:
            s.subject('tech_alice')
            s.count(model_calls=1)
    assert not off_dir.exists() or list(off_dir.iterdir()) == []

    # Mode 'local': trace JSON contains HMAC subject_ref, never raw subject/question/image/token.
    local_dir = tmp_path / 'obs_local'
    local_obs = Observer(Config(mode='local', directory=local_dir, hmac_key=hmac_key))
    with use_observer(local_obs):
        with span('request.documentary') as s:
            s.subject('tech_alice')
            s.count(model_calls=2)
    files = list(local_dir.glob('traces-*.jsonl'))
    assert len(files) == 1
    content = files[0].read_text(encoding='utf-8')
    assert pseudo in content
    assert 'tech_alice' not in content
    assert 'Bearer' not in content
    assert 'Question' not in content


def test_no_secrets_or_raw_content_in_runtime_files(tmp_path):
    rt = _make_runtime(tmp_path)
    gov, photos, sessions = rt['gov'], rt['photos'], rt['sessions']

    canary_question = 'CANARY_QUESTION_PLAIN_TEXT_V55'
    canary_secret = 'CANARY_RAW_OIDC_SECRET_V55'
    canary_token = 'eyJ.CANARY_JWT_PAYLOAD.sig'

    with gov.store.start('tech_alice', 'd' * 64, 'test-stamp') as handle:
        handle.charge(0, 0, 'model', 'gen', 1)
        handle.finish(_sample_result(canary_question))

    photos.put('tech_alice', _sample_png())
    with sessions.db(write=True) as conn:
        conn.execute(
            'INSERT INTO web_sessions VALUES (?, ?, ?)',
            (
                'fp-canary',
                sessions.pack({'subject': 'tech_alice', 'access_token': canary_token, 'client_secret': canary_secret, 'csrf': 'c'}),
                int(time.time()) + 3600,
            ),
        )

    obs_dir = tmp_path / 'obs_off_scan'
    obs = Observer(Config(mode='off', directory=obs_dir, hmac_key='canary-hmac-key'))
    with use_observer(obs):
        with span('request.documentary') as s:
            s.subject('tech_alice')
            s.count(model_calls=1)

    assert not obs_dir.exists() or list(obs_dir.iterdir()) == []
    runtime_dirs = (gov.root, rt['sessions'].config.database.parent)
    needles = (
        canary_question.encode('utf-8'),
        canary_secret.encode('utf-8'),
        canary_token.encode('utf-8'),
        rt['key'].encode('utf-8'),
        b'\x89PNG\r\n\x1a\n',
        b'tech_alice',
    )
    scanned = 0
    for base_dir in runtime_dirs:
        for path in base_dir.rglob('*'):
            if not path.is_file() or path.name in {'jwks.json', 'authority.json'}:
                continue
            raw = path.read_bytes()
            scanned += 1
            for needle in needles:
                assert needle not in raw, f'Found unencrypted/raw canary {needle!r} in runtime file {path}'
    assert scanned >= 4
