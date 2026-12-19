"""P7-S1 API tests for /api/v1/conversations behind identity, CSRF, and ACL checks."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import threading
import time
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import jwt
from PIL import Image
import pytest

from test_security_identity import error, headers, identity, save
from maintidoc.assistant.conversations import ConversationStore
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.api import create_app
from maintidoc.security.conversations import ConversationFacade
from maintidoc.security.documents import Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.jobs import Jobs
from maintidoc.security.oidc import OIDCSettings, WebSessions
from maintidoc.security.privacy import erase_subject_data, export_subject_data, purge_runtime


def _sample_png() -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (32, 32), color=(40, 120, 200)).save(buf, format='PNG')
    return buf.getvalue()


def _sample_result(session_id: str, source_sha: str, text: str = 'Plage alimentation 18-32 V DC.') -> dict:
    return {
        'session_id': session_id,
        'answer': {
            'decision': 'answer',
            'claims': [{'statement': text, 'source_id': 'doc-p1-e1', 'quote': text}],
            'observations': [],
            'hypotheses': [],
            'clarification': '',
            'photo_status': 'not_provided',
        },
        'evidence': [
            {
                'evidence_id': 'doc-p1-e1',
                'page': 1,
                'document_id': 'manual-a',
                'source_sha256': source_sha,
                'kind': 'text',
                'text': text,
            }
        ],
        'budget': {'model': 1, 'mcp': 0},
    }


def _build_env(tmp_path, identity, monkeypatch):
    key = Fernet.generate_key().decode()
    config = OIDCSettings(
        'web-client',
        'synthetic-client-secret',
        'http://127.0.0.1:18506',
        tmp_path / 'private/web.sqlite3',
        key,
        secure_cookie=False,
    )
    current_sub = {'sub': 'alice'}

    class Provider:
        nonce = ''
        challenge = ''

        def refresh_keys(self):
            pass

        def active(self, token):
            pass

        def call(self, endpoint, *, form=None):
            if endpoint == 'logout':
                return {}
            challenge = (
                base64.urlsafe_b64encode(hashlib.sha256(form['code_verifier'].encode()).digest())
                .rstrip(b'=')
                .decode()
            )
            assert challenge == self.challenge
            sub = current_sub['sub']
            now = int(time.time())
            return {
                'access_token': identity['token'](sub=sub),
                'refresh_token': f'refresh-{sub}',
                'id_token': jwt.encode(
                    dict(
                        iss=identity['settings'].issuer,
                        aud=config.client_id,
                        sub=sub,
                        iat=now,
                        exp=now + 120,
                        nonce=self.nonce,
                    ),
                    identity['key'],
                    algorithm='RS256',
                    headers={'kid': 'test-key'},
                ),
            }

    provider = Provider()
    sessions = WebSessions(identity['settings'], config, provider=provider)
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=Fernet.generate_key().decode())
    monkeypatch.setattr(gov.store, 'publish_job', lambda *a: None)
    photos = Photos(gov.root, key, hmac_keys=gov.hmac_key, retention=gov.policy.retention_seconds)
    conv_store = ConversationStore(gov.root / 'conversations-v1', codec=gov.codec, retention=gov.policy.retention_seconds)

    allowed_sha = 'a' * 64
    gate = threading.Event()
    gate.set()
    revoked_source = {'flag': False}
    ask_calls = []

    class FakeDocumentary:
        def __init__(self):
            self.photos = photos

        def scoped(self, ident, guard_fn):
            return SimpleNamespace(
                SUBJECT=ident.subject,
                identity=ident,
                check=guard_fn,
                registered_images=lambda: photos.entries(ident.subject),
            )

        def listing(self, app):
            app.check()
            if 'a' in app.identity.groups:
                return [{'source_sha256': allowed_sha, 'name': 'Searchline.pdf'}]
            return []

        def source(self, app, sha, page=None):
            app.check()
            if 'a' not in app.identity.groups or sha != allowed_sha:
                raise IngestionError('ACCESS_DENIED')
            return b'%PDF-1.4\n' if page is None else _sample_png()

        def sessions(self, app):
            app.check()
            return []

        def ask(self, app, question, photo_id=None):
            app.check()
            gate.wait(timeout=5)
            app.check()
            ask_calls.append((app.SUBJECT, question, photo_id))
            sid = ('1' * 31) + str(len(ask_calls))[-1]
            return _sample_result(sid, allowed_sha)

        def load(self, app, sid):
            app.check()
            if revoked_source['flag'] or 'a' not in app.identity.groups:
                raise IngestionError('ACCESS_DENIED')
            return _sample_result(sid, allowed_sha)

    doc = FakeDocumentary()
    jobs = Jobs(gov, doc)
    facade = ConversationFacade(conv_store, doc, jobs=jobs, governance=gov)
    app = create_app(
        identity['settings'],
        sessions=sessions,
        documentary=doc,
        governance=gov,
        jobs=jobs,
        conversations=facade,
        privacy_admins=['alice'],
    )

    def login_cookie(client: TestClient, sub: str):
        current_sub['sub'] = sub
        start = client.get('/auth/login', follow_redirects=False)
        query = parse_qs(urlsplit(start.headers['location']).query)
        provider.nonce = query['nonce'][0]
        provider.challenge = query['code_challenge'][0]
        finish = client.get('/auth/callback', params={'code': 'code', 'state': query['state'][0]}, follow_redirects=False)
        assert finish.status_code == 303
        return client.get('/auth/session').json()['csrf']

    return SimpleNamespace(
        app=app,
        config=config,
        gov=gov,
        photos=photos,
        conv_store=conv_store,
        jobs=jobs,
        gate=gate,
        revoked_source=revoked_source,
        ask_calls=ask_calls,
        login_cookie=login_cookie,
        identity=identity,
    )


def test_conversations_api_auth_csrf_dedup_cancel_and_isolation(tmp_path, identity, monkeypatch):
    env = _build_env(tmp_path, identity, monkeypatch)
    with TestClient(env.app, base_url=env.config.origin) as client:
        # Unauthenticated requests fail closed.
        error(client.get('/api/v1/conversations'), 401, 'AUTHENTICATION_REQUIRED')
        error(client.post('/api/v1/conversations', json={'channel': 'web'}), 401, 'AUTHENTICATION_REQUIRED')

        csrf_alice = env.login_cookie(client, 'alice')
        csrf_headers = {'Origin': env.config.origin, 'X-CSRF-Token': csrf_alice}

        # CSRF required on mutations in cookie mode.
        error(client.post('/api/v1/conversations', json={'channel': 'web'}), 403, 'ACCESS_DENIED')

        # Create conversation & verify strict schema.
        created = client.post('/api/v1/conversations', headers=csrf_headers, json={'channel': 'web', 'title': 'Searchline'})
        assert created.status_code == 201
        cid = created.json()['conversation_id']
        assert len(cid) == 32

        error(
            client.post('/api/v1/conversations', headers=csrf_headers, json={'channel': 'telegram'}),
            422,
            'INVALID_ARGUMENTS',
        )
        error(
            client.post(
                f'/api/v1/conversations/{cid}/turns',
                headers=csrf_headers,
                json={'request_id': 'req-spoof-01', 'question': 'Test', 'subject': 'bob'},
            ),
            422,
            'INVALID_ARGUMENTS',
        )

        # Upload photo and submit turn 1 (async 202) + deduplicate retry (200).
        photo_resp = client.post(
            '/api/v1/photos',
            headers={'Origin': env.config.origin, 'X-CSRF-Token': csrf_alice},
            content=_sample_png(),
        )
        assert photo_resp.status_code == 200
        pid = photo_resp.json()['id']

        env.gate.clear()
        turn_req = {
            'request_id': 'req-turn-0001',
            'question': 'Quelle est la plage alimentation ?',
            'photo_id': pid,
            'channel': 'web',
        }
        r1 = client.post(f'/api/v1/conversations/{cid}/turns', headers=csrf_headers, json=turn_req)
        assert r1.status_code == 202
        body1 = r1.json()
        assert body1['deduplicated'] is False
        assert body1['turn']['state'] in {'queued', 'running'}

        r2 = client.post(f'/api/v1/conversations/{cid}/turns', headers=csrf_headers, json=turn_req)
        assert r2.status_code == 200
        assert r2.json()['deduplicated'] is True
        assert r2.json()['turn']['turn_id'] == body1['turn']['turn_id']

        # Conflicting request_id yields 409.
        r_conflict = client.post(
            f'/api/v1/conversations/{cid}/turns',
            headers=csrf_headers,
            json={'request_id': 'req-turn-0001', 'question': 'Autre question', 'channel': 'web'},
        )
        error(r_conflict, 409, 'CONVERSATION_CONFLICT')

        # Release background job and poll conversation to completion.
        env.gate.set()
        convo = None
        for _ in range(40):
            resp = client.get(f'/api/v1/conversations/{cid}')
            assert resp.status_code == 200
            convo = resp.json()
            if convo['turns'][0]['state'] == 'complete':
                break
            time.sleep(0.05)
        assert convo['turns'][0]['state'] == 'complete'
        assert convo['turns'][0]['verified_answer']['evidence'][0]['source_sha256'] == 'a' * 64
        assert convo['session_refs'] and convo['source_refs'] == ['a' * 64]

        # Test cooperative cancel on a held turn 2.
        env.gate.clear()
        r3 = client.post(
            f'/api/v1/conversations/{cid}/turns',
            headers=csrf_headers,
            json={'request_id': 'req-turn-0002', 'question': 'Seconde question', 'channel': 'desktop_tauri'},
        )
        assert r3.status_code == 202
        tid2 = r3.json()['turn']['turn_id']
        cancelled = client.post(f'/api/v1/conversations/{cid}/turns/{tid2}/cancel', headers=csrf_headers)
        assert cancelled.status_code == 200
        assert cancelled.json()['turns'][1]['state'] in {'cancelling', 'cancelled'}
        env.gate.set()
        time.sleep(0.1)

        # Combining cookie session and Bearer header fails closed with 401.
        bob_headers = headers(env.identity, sub='bob', groups=['b'], realm_access={'roles': ['responsable_maintenance']})
        error(client.get(f'/api/v1/conversations/{cid}', headers=bob_headers), 401, 'AUTHENTICATION_REQUIRED')

        # Foreign user (bob via Bearer token, no Alice cookie) is denied access to Alice's conversation ID.
        with TestClient(env.app, base_url=env.config.origin) as bob_client:
            error(bob_client.get(f'/api/v1/conversations/{cid}', headers=bob_headers), 403, 'ACCESS_DENIED')
            error(
                bob_client.post(
                    f'/api/v1/conversations/{cid}/turns',
                    headers=bob_headers,
                    json={'request_id': 'req-bob-0001', 'question': 'Piratage', 'channel': 'web'},
                ),
                403,
                'ACCESS_DENIED',
            )
            assert bob_client.get('/api/v1/conversations', headers=bob_headers).json() == []

        # Revoking source rights removes cached verified_answer on re-read.
        env.revoked_source['flag'] = True
        after_revoke = client.get(f'/api/v1/conversations/{cid}').json()
        assert after_revoke['turns'][0]['verified_answer'] is None
        assert after_revoke['turns'][0]['error'] == 'ACCESS_DENIED'

        # Existing S2 endpoints remain functional.
        assert len(client.get('/api/v1/documents').json()) == 1
        assert client.get('/api/v1/sessions').json() == []


def test_conversations_privacy_purge_export_and_erasure(tmp_path, identity, monkeypatch):
    env = _build_env(tmp_path, identity, monkeypatch)
    with TestClient(env.app, base_url=env.config.origin) as client:
        csrf_alice = env.login_cookie(client, 'alice')
        csrf_headers = {'Origin': env.config.origin, 'X-CSRF-Token': csrf_alice}
        created = client.post('/api/v1/conversations', headers=csrf_headers, json={'channel': 'web'}).json()
        cid = created['conversation_id']

        exported = export_subject_data(
            'alice',
            governance=env.gov,
            photos=env.photos,
            conversations=env.conv_store,
            authority_file=identity['authority'],
        )
        assert len(exported['conversations']) == 1
        assert exported['conversations'][0]['conversation_id'] == cid

        # Dry-run purge reports 0 expired when active, 1 when cutoff is past expiry.
        future = int(time.time()) + env.gov.policy.retention_seconds + 10
        dry = purge_runtime(governance=env.gov, conversations=env.conv_store, now=future, dry_run=True)
        assert dry['surfaces']['conversations']['eligible'] == 1
        assert dry['surfaces']['conversations']['deleted'] == 0

        # Erase subject deletes conversations and blocks future access.
        erased = erase_subject_data(
            'alice',
            governance=env.gov,
            photos=env.photos,
            conversations=env.conv_store,
            authority_file=identity['authority'],
            dry_run=False,
        )
        assert erased['conversations_deleted'] == 1
        assert env.conv_store.list('alice') == []
        error(client.get(f'/api/v1/conversations/{cid}'), 403, 'ACCESS_DENIED')
