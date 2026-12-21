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
    load_calls = []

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
            load_calls.append((app.SUBJECT, sid))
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
        load_calls=load_calls,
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


def test_frontend_dist_csp_and_legacy_fallback(tmp_path, identity, monkeypatch):
    import re

    expected_csp = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'"
    )
    env = _build_env(tmp_path, identity, monkeypatch)
    with TestClient(env.app, base_url=env.config.origin) as client:
        root_resp = client.get('/')
        assert root_resp.status_code == 200
        assert root_resp.headers.get('content-security-policy') == expected_csp
        assert root_resp.headers.get('x-frame-options') == 'DENY'
        assert root_resp.headers.get('x-content-type-options') == 'nosniff'
        assert 'id="root"' in root_resp.text

        # Every built JS/CSS asset referenced in index.html must be served cleanly.
        assets = re.findall(r'/assets/([A-Za-z0-9._-]+)', root_resp.text)
        assert assets
        for name in assets:
            asset_resp = client.get(f'/assets/{name}')
            assert asset_resp.status_code == 200

        # Legacy UI and assets stay accessible on /legacy and /assets/web.{js,css}.
        legacy_resp = client.get('/legacy')
        assert legacy_resp.status_code == 200
        assert legacy_resp.headers.get('content-security-policy') == expected_csp
        assert 'src="/assets/web.js"' in legacy_resp.text
        assert client.get('/assets/web.js').status_code == 200
        assert client.get('/assets/web.css').status_code == 200

        # Path traversal and unknown assets return 404.
        assert client.get('/assets/..%2F..%2Fetc%2Fpasswd').status_code == 404
        assert client.get('/assets/missing.js').status_code == 404

    # Feature flag MAINTIDOC_LEGACY_WEB_UI=1 switches / back to legacy web.html.
    monkeypatch.setenv('MAINTIDOC_LEGACY_WEB_UI', '1')
    env_legacy = _build_env(tmp_path / 'legacy-flag', identity, monkeypatch)
    with TestClient(env_legacy.app, base_url=env_legacy.config.origin) as client:
        resp = client.get('/')
        assert resp.status_code == 200
        assert resp.headers.get('content-security-policy') == expected_csp
        assert 'src="/assets/web.js"' in resp.text


@pytest.mark.parametrize('transient_code', ['RESOURCE_LIMIT', 'AUTHORITY_UNAVAILABLE', 'STORAGE_UNAVAILABLE'])
def test_reauthorize_turn_transient_errors_preserve_active_state_and_complete_reauthorizes(
    tmp_path, identity, monkeypatch, transient_code
):
    from maintidoc.security.identity import SecurityError

    env = _build_env(tmp_path, identity, monkeypatch)
    with TestClient(env.app, base_url=env.config.origin) as client:
        csrf_alice = env.login_cookie(client, 'alice')
        csrf_headers = {'Origin': env.config.origin, 'X-CSRF-Token': csrf_alice}
        cid = client.post('/api/v1/conversations', headers=csrf_headers, json={'channel': 'web'}).json()[
            'conversation_id'
        ]

        env.gate.clear()
        r1 = client.post(
            f'/api/v1/conversations/{cid}/turns',
            headers=csrf_headers,
            json={'request_id': 'req-transient-01', 'question': 'Plage Searchline ?', 'channel': 'web'},
        )
        assert r1.status_code == 202
        initial_state = r1.json()['turn']['state']

        original_view = env.jobs.view
        mode = {'kind': 'transient'}

        def scripted_view(app, jid):
            if mode['kind'] == 'transient':
                if transient_code == 'RESOURCE_LIMIT':
                    raise IngestionError('RESOURCE_LIMIT')
                raise SecurityError(transient_code, 503)
            if mode['kind'] == 'denied':
                raise SecurityError('ACCESS_DENIED', 403)
            return original_view(app, jid)

        monkeypatch.setattr(env.jobs, 'view', scripted_view)

        # (a) Transient error from jobs.view keeps the active turn in its current state with verified_answer=None.
        transient_convo = client.get(f'/api/v1/conversations/{cid}').json()
        turn_a = transient_convo['turns'][0]
        assert turn_a['state'] == initial_state
        assert turn_a['verified_answer'] is None
        assert turn_a['error'] is None

        # (b) ACCESS_DENIED from jobs.view marks the active turn failed without a verified_answer.
        mode['kind'] = 'denied'
        denied_convo = client.get(f'/api/v1/conversations/{cid}').json()
        turn_b = denied_convo['turns'][0]
        assert turn_b['state'] == 'failed'
        assert turn_b['error'] == 'ACCESS_DENIED'
        assert turn_b['verified_answer'] is None

        # (b') ACCESS_DENIED is persisted as terminal: once jobs.view recovers and the job finishes,
        # the denied turn must stay failed and never resurface as complete.
        mode['kind'] = 'normal'
        env.gate.set()
        denied_job_id = env.conv_store.get('alice', cid).turns[0].job_id
        assert denied_job_id
        job_status = None
        for _ in range(100):
            with env.gov.db() as conn:
                job_status = conn.execute('SELECT status FROM jobs WHERE id=?', (denied_job_id,)).fetchone()[0]
            if job_status not in {'QUEUED', 'RUNNING', 'CANCELLING'}:
                break
            time.sleep(0.05)
        # The underlying job really reached its final state before we check the turn stays failed.
        assert job_status == 'COMPLETE'
        for _ in range(5):
            body = client.get(f'/api/v1/conversations/{cid}').json()
            assert body['turns'][0]['state'] == 'failed'
            assert body['turns'][0]['error'] == 'ACCESS_DENIED'
            assert body['turns'][0]['verified_answer'] is None
            time.sleep(0.05)

        # A fresh turn that never sees ACCESS_DENIED completes normally.
        r2 = client.post(
            f'/api/v1/conversations/{cid}/turns',
            headers=csrf_headers,
            json={'request_id': 'req-transient-02', 'question': 'Plage Searchline ?', 'channel': 'web'},
        )
        assert r2.status_code == 202
        completed = None
        for _ in range(40):
            body = client.get(f'/api/v1/conversations/{cid}').json()
            if body['turns'][1]['state'] == 'complete':
                completed = body
                break
            time.sleep(0.05)
        assert completed is not None
        assert completed['turns'][1]['verified_answer'] is not None
        assert completed['turns'][0]['state'] == 'failed'

        # (c) Completed turn is re-authorized via Documentary.load on every subsequent read.
        loads_before = len(env.load_calls)
        reread1 = client.get(f'/api/v1/conversations/{cid}').json()
        reread2 = client.get(f'/api/v1/conversations/{cid}').json()
        assert reread1['turns'][1]['verified_answer'] is not None
        assert reread2['turns'][1]['verified_answer'] is not None
        assert len(env.load_calls) == loads_before + 2

        env.revoked_source['flag'] = True
        revoked = client.get(f'/api/v1/conversations/{cid}').json()
        assert len(env.load_calls) == loads_before + 3
        assert revoked['turns'][1]['verified_answer'] is None
        assert revoked['turns'][1]['error'] == 'ACCESS_DENIED'


@pytest.mark.parametrize('terminal_state', ['failed', 'cancelled'])
def test_late_complete_write_after_terminal_state_is_refused(tmp_path, terminal_state):
    """failed/cancelled are final: a stale reader's late 'complete' write is a no-op (CHG-0342)."""
    key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=Fernet.generate_key().decode())
    store = ConversationStore(gov.root / 'conversations-v1', codec=gov.codec, retention=gov.policy.retention_seconds)
    cid = store.create('alice').conversation_id
    job_id = 'b' * 32
    _, turn, _ = store.append_turn(
        'alice',
        cid,
        request_id='req-late-write-01',
        channel='web',
        question='Plage Searchline ?',
        transient_image_refs=[],
        state='running',
        job_id=job_id,
    )
    # A stale reader captured the turn while it was still running.
    stale_turn = store.get('alice', cid).turns[0]
    assert stale_turn.state == 'running'

    terminal_error = 'ACCESS_DENIED' if terminal_state == 'failed' else 'EXECUTION_CANCELLED'
    store.update_turn('alice', cid, turn.turn_id, state=terminal_state, error=terminal_error)
    revision_after_terminal = store.get('alice', cid).revision

    # (1) Store level: a late 'complete' write (any field) is a silent no-op.
    late_sid = 'c' * 32
    returned = store.update_turn('alice', cid, turn.turn_id, state='complete', session_id=late_sid, error='OTHER')
    persisted = store.get('alice', cid)
    for convo in (returned, persisted):
        assert convo.revision == revision_after_terminal
        assert convo.turns[0].state == terminal_state
        assert convo.turns[0].error == terminal_error
        assert convo.turns[0].session_id is None
        assert late_sid not in convo.session_refs

    # (2) Facade level: the stale reader sees the job COMPLETE but must report the persisted terminal
    # turn, never the answer.
    class CompleteJobs:
        def view(self, app, jid):
            assert jid == job_id
            return {'job_id': jid, 'status': 'COMPLETE', 'result': _sample_result(late_sid, 'a' * 64)}

    facade = ConversationFacade(store, documentary=None, jobs=CompleteJobs(), governance=None)
    app = SimpleNamespace(SUBJECT='alice', check=lambda: None)
    refreshed = facade._reauthorize_turn(app, cid, stale_turn)
    assert refreshed.state == terminal_state
    assert refreshed.error == terminal_error
    assert refreshed.verified_answer is None
    assert refreshed.session_id is None
    assert store.get('alice', cid).turns[0].state == terminal_state


def _completed_turn_store(tmp_path, session_id: str):
    key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=Fernet.generate_key().decode())
    store = ConversationStore(gov.root / 'conversations-v1', codec=gov.codec, retention=gov.policy.retention_seconds)
    cid = store.create('alice').conversation_id
    _, turn, _ = store.append_turn(
        'alice',
        cid,
        request_id='req-lock-contention-01',
        channel='web',
        question='Plage Searchline ?',
        transient_image_refs=[],
        state='running',
        job_id='d' * 32,
    )
    store.update_turn('alice', cid, turn.turn_id, state='complete', session_id=session_id)
    return store, cid


class _ScriptedLoad:
    """Documentary.load stand-in raising scripted IngestionError codes before succeeding."""

    def __init__(self, session_id: str, failures: list[str]):
        self.session_id = session_id
        self.failures = list(failures)
        self.calls = 0

    def load(self, app, sid):
        assert sid == self.session_id
        self.calls += 1
        if self.failures:
            raise IngestionError(self.failures.pop(0))
        return _sample_result(sid, 'a' * 64)


def test_completed_turn_retries_session_lock_contention(tmp_path, monkeypatch):
    """A concurrent reader holding the session lock (RESOURCE_LIMIT) must not freeze a verified answer."""
    import maintidoc.security.conversations as conv_module

    monkeypatch.setattr(conv_module, '_COMPLETED_LOAD_RETRY_DELAYS', (0.0, 0.0, 0.0))
    sid = 'e' * 32
    store, cid = _completed_turn_store(tmp_path, sid)
    app = SimpleNamespace(SUBJECT='alice', check=lambda: None)

    doc = _ScriptedLoad(sid, ['RESOURCE_LIMIT', 'RESOURCE_LIMIT'])
    facade = ConversationFacade(store, doc, jobs=None, governance=None)
    turn = facade.get_conversation(app, cid).turns[0]
    assert turn.state == 'complete'
    assert turn.error is None
    assert turn.verified_answer is not None
    assert doc.calls == 3

    # Persistent contention stays bounded and is reported as the transient code, never as an answer.
    stuck = _ScriptedLoad(sid, ['RESOURCE_LIMIT'] * 10)
    facade = ConversationFacade(store, stuck, jobs=None, governance=None)
    turn = facade.get_conversation(app, cid).turns[0]
    assert turn.state == 'complete'
    assert turn.verified_answer is None
    assert turn.error == 'RESOURCE_LIMIT'
    assert stuck.calls == len(conv_module._COMPLETED_LOAD_RETRY_DELAYS) + 1

    # Non-transient refusals are never retried.
    denied = _ScriptedLoad(sid, ['ACCESS_DENIED', 'ACCESS_DENIED'])
    facade = ConversationFacade(store, denied, jobs=None, governance=None)
    turn = facade.get_conversation(app, cid).turns[0]
    assert turn.verified_answer is None
    assert turn.error == 'ACCESS_DENIED'
    assert denied.calls == 1


def test_documentary_load_serializes_same_session_reads(monkeypatch):
    """Concurrent in-process reads of one session must wait for each other, not fail on the session lock."""
    import maintidoc.security.documents as documents

    store_lock = threading.Lock()
    calls = {'n': 0}

    def fake_load_session(_settings, sid, *, app, terminal_read):
        assert terminal_read is True
        # Mirrors SessionStore.lock(timeout=0): a second concurrent holder is refused immediately.
        if not store_lock.acquire(blocking=False):
            raise IngestionError('RESOURCE_LIMIT')
        try:
            calls['n'] += 1
            time.sleep(0.05)
            return {'session_id': sid}
        finally:
            store_lock.release()

    monkeypatch.setattr(documents, 'load_session', fake_load_session)
    monkeypatch.setattr(documents, 'public_result', lambda value: value)
    app = SimpleNamespace(check=lambda: None)
    sid = 'f' * 32
    errors: list[str] = []

    def reader():
        try:
            assert documents.Documentary.load(None, app, sid) == {'session_id': sid}
        except IngestionError as exc:
            errors.append(exc.code)

    threads = [threading.Thread(target=reader) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert errors == []
    assert calls['n'] == 6

    # Different sessions are not serialized against each other.
    other = documents._session_read_gate('a' * 32)
    with documents._session_read_gate(sid):
        with other:
            pass

    # A gate held past its bound reports the transient code instead of hanging.
    monkeypatch.setattr(documents, '_READ_GATE_TIMEOUT_S', 0.05)
    with documents._session_read_gate(sid):
        failed: list[str] = []

        def blocked():
            try:
                with documents._session_read_gate(sid):
                    pass
            except IngestionError as exc:
                failed.append(exc.code)

        worker = threading.Thread(target=blocked)
        worker.start()
        worker.join(timeout=5)
    assert failed == ['RESOURCE_LIMIT']
