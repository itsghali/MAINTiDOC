"""Focused regressions for identity phases, result reads and versioned PDF receipts."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from maintidoc.assistant.conversations import ConversationStore
from maintidoc.assistant.grounding import authorize_packet, verified_pdf_context
from maintidoc.ingestion.model import IngestionError, Principal, digest
from maintidoc.ingestion.service import IngestionService
from maintidoc.ingestion.storage import Objects
from maintidoc.security.api import create_app
from maintidoc.security.conversations import ConversationFacade
from maintidoc.security.documents import ScopedApp
from maintidoc.security.identity import SecurityError
from maintidoc.security.oidc import Keycloak
from test_security_web import web
from test_security_identity import headers, identity, save


def scoped_for(web, tmp_path, *, base=None):
    cookie = web.login()
    token, who, csrf = web.sessions.resolve(cookie)
    app = ScopedApp(base or SimpleNamespace(ROOT=tmp_path), who,
                    lambda: web.sessions.guard(cookie, token, who), tmp_path, None,
                    local_guard=lambda: web.sessions.check_local(cookie, who))
    return app, cookie, csrf


def test_warm_cookie_resolution_verifies_once_and_rereads_live_row(web, monkeypatch):
    cookie = web.login()
    rows, decrypted, signatures, introspections = [], [], [], []
    for owner, name, events in (
        (web.sessions, '_session_row', rows),
        (web.sessions, 'unpack', decrypted),
        (web.sessions.auth, 'signed_claims', signatures),
        (web.provider, 'active', introspections),
    ):
        original = getattr(owner, name)

        def capture(*args, original=original, events=events, **kwargs):
            events.append(kwargs)
            return original(*args, **kwargs)

        monkeypatch.setattr(owner, name, capture)
    assert web.sessions.resolve(cookie)[1].subject == 'alice'
    assert rows == [{}, {'include_payload': False}]
    assert len(decrypted) == len(signatures) == len(introspections) == 1


def test_keycloak_pool_drops_cookies_and_closes(web, monkeypatch):
    from maintidoc.security import oidc
    requests, clients = [], []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, json={'keys': [], 'active': True},
                              headers={'set-cookie': 'provider-state=test; Path=/'})

    real_client = httpx.Client

    def create(**kwargs):
        client = real_client(transport=httpx.MockTransport(respond), **kwargs)
        clients.append(client)
        return client

    monkeypatch.setattr(oidc.httpx, 'Client', create)
    settings = SimpleNamespace(issuer='http://127.0.0.1:18507/realms/test')
    keycloak = Keycloak(settings, web.config)
    keycloak.call('certs')
    keycloak.active('TEST_ONLY')
    assert len(clients) == 1
    assert len(requests) == 2 and all('cookie' not in request.headers for request in requests)
    keycloak.close()
    assert clients[0].is_closed
    with pytest.raises(SecurityError, match='AUTHORITY_UNAVAILABLE'):
        keycloak.call('certs')


@pytest.mark.parametrize('event', ['logout', 'expiry', 'group_change', 'policy_revision', 'idp_outage', 'revoked'])
def test_phase_fail_closed_at_current_local_or_remote_boundary(web, tmp_path, event):
    app, cookie, csrf = scoped_for(web, tmp_path)
    with pytest.raises(SecurityError), app.authorization_phase():
        app.check()
        if event == 'logout':
            web.sessions.logout(cookie, csrf, web.config.origin)
        elif event == 'expiry':
            with web.sessions.db(write=True) as conn:
                conn.execute('UPDATE web_sessions SET expires=0')
        elif event in {'group_change', 'policy_revision'}:
            policy = web.identity['policy']
            policy['revision'] += 1
            if event == 'group_change':
                policy['subjects']['alice']['groups'] = []
            save(web.identity['settings'].authority_file, policy)
        elif event == 'idp_outage':
            web.provider.available = False
        else:
            web.provider.active_token = False
        app.check()


@pytest.mark.parametrize('step', ['retrieval', 'generation', 'publication'])
def test_revocation_during_inference_and_before_publication(web, tmp_path, step):
    def revoke():
        web.provider.active_token = False

    def retrieve(*args, **kwargs):
        revoke()

    def generate(*args, **kwargs):
        revoke()
        return {}, {}

    base = SimpleNamespace(ROOT=tmp_path, worker=retrieve, generate=generate)
    app, _, _ = scoped_for(web, tmp_path, base=base)
    with pytest.raises(SecurityError, match='AUTHENTICATION_REQUIRED'):
        if step == 'retrieval':
            app.worker(None, tmp_path, 'retrieve')
        elif step == 'generation':
            app.generate('Question de test', [])
        else:
            app.check()
            revoke()
            app.check_publication()


def test_nested_check_keeps_cancellation_and_erasure_immediate(web, tmp_path, monkeypatch):
    from maintidoc.security import jobs, privacy
    from maintidoc.security.governance import Governance
    app, _, _ = scoped_for(web, tmp_path)
    with pytest.raises(IngestionError, match='EXECUTION_CANCELLED'), app.authorization_phase():
        def cancel():
            raise IngestionError('EXECUTION_CANCELLED')

        monkeypatch.setattr(jobs, 'checkpoint', cancel)
        app.check()
    monkeypatch.undo()
    governance = Governance(tmp_path / 'test-governance', web.config.encryption_key)
    local_check = app.local_guard

    def governed_check():
        local_check()
        governance.assert_not_erased(app.SUBJECT)

    app.local_guard = governed_check
    with pytest.raises(SecurityError, match='ACCESS_DENIED'), app.authorization_phase():
        privacy.erase_subject_data(app.SUBJECT,governance=governance)
        app.check()


class VersionedSource:
    def __init__(self, data):
        self.data = data
        self.version = 'version-1'
        self.gets = 0
        self.stats = 0

    def stat_object(self, bucket, key):
        self.stats += 1
        return SimpleNamespace(version_id=self.version)

    def get_object(self, bucket, key):
        self.gets += 1
        response = BytesIO(self.data)
        response.headers = {'x-amz-version-id': self.version}
        response.release_conn = lambda: None
        return response


def test_pdf_cache_requires_fresh_object_version_and_all_permission_checks(monkeypatch):
    source = VersionedSource(b'TEST_ONLY PDF')
    sha = digest(source.data)
    objects = object.__new__(Objects)
    objects.endpoint, objects.bucket, objects.client = '127.0.0.1:9000', 'test-only', source
    row = dict(source_key='fixture', source_sha256=sha, policy_revision=1, authorized_groups=['a', 'b'])
    reads = []

    def authorized(generation, groups):
        reads.append((generation, groups))
        if not set(row['authorized_groups']) & groups:
            raise IngestionError('ACCESS_DENIED')
        return dict(row)

    ingestion = IngestionService(SimpleNamespace(authorized=authorized), objects,
                                 {'alice': Principal(frozenset({'a'})), 'bob': Principal(frozenset({'b'}))},
                                 {'a', 'b'}, set())
    index = SimpleNamespace(ingestion=ingestion, _active=lambda *args: (dict(row, manifest={}), None))

    def check(subject='alice', idx='i1', generation='g1'):
        with verified_pdf_context():
            return authorize_packet(index, subject, idx, row['policy_revision'], generation, sha, [])

    assert check() == source.data
    assert check() == b''
    assert (source.gets, source.stats, len(reads)) == (1, 1, 4)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(lambda _: check(), range(4))) == [b''] * 4
    assert check(subject='bob') == source.data
    ingestion.principals['alice'] = Principal(frozenset({'a', 'b'}))
    assert check() == source.data
    assert check(idx='i2') == source.data
    assert check(generation='g2') == source.data
    row['policy_revision'] = 2
    assert check() == source.data
    row['source_key'] = 'replacement'
    assert check() == source.data
    row['authorized_groups'] = ['private-other']
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        check()
    row['authorized_groups'] = ['a']
    source.version = 'modified-version'
    source.data = b'changed bytes'
    with pytest.raises(IngestionError, match='CONSISTENCY_FAILED'):
        check()
    source.version, source.data = 'version-1', b'TEST_ONLY PDF'
    monkeypatch.setenv('MAINTIDOC_PDF_HASH_CACHE_SECONDS', '0')
    assert check() == source.data
    monkeypatch.setenv('MAINTIDOC_PDF_HASH_CACHE_SECONDS', '1')
    from maintidoc.assistant.grounding import process_pdf_hashes
    assert process_pdf_hashes().ttl() == 1
    import time
    start = time.monotonic()
    monkeypatch.setattr(time, 'monotonic', lambda: start + 2)
    assert check() == source.data


def test_turn_read_reconstructs_one_answer_and_applies_current_rights(tmp_path, identity):
    reads = []
    denied = set()

    def load(app, sid):
        reads.append(sid)
        if sid in denied:
            raise IngestionError('ACCESS_DENIED')
        return dict(session_id=sid, evidence=[], budget=dict(model=0,mcp=0),
                    answer=dict(decision='clarify', claims=[], observations=[], hypotheses=[],
                                clarification='Question de test.', photo_status='not_provided'))

    backend = SimpleNamespace(load=load, scoped=lambda who, guard: SimpleNamespace(SUBJECT=who.subject, check=guard))
    store = ConversationStore(tmp_path / 'conversations')
    facade = ConversationFacade(store, backend)
    convo = store.create('alice')
    for seq in range(1, 6):
        _, turn, _ = store.append_turn('alice', convo.conversation_id, request_id=f'req-r3-test-{seq:02d}',
                                      channel='web', question='Question de test', state='complete',
                                      session_id=f'{seq:032x}', transient_image_refs=[])
    base = f'/api/v1/conversations/{convo.conversation_id}'
    with TestClient(create_app(identity['settings'], documentary=backend, conversations=facade)) as client:
        reply = client.get(f'{base}/turns/{turn.turn_id}', headers=headers(identity))
        assert reply.status_code == 200
        assert reply.json()['turn']['verified_answer']
        assert reads == [turn.session_id]
        assert client.get(f'{base}/turns/{turn.turn_id}', headers=headers(identity, sub='bob')).status_code == 403
        denied.add(turn.session_id)
        reply = client.get(base + '?answer_limit=1', headers=headers(identity))
        assert reply.status_code == 200
        result = reply.json()['turns']
        assert len(result) == 5 and all(t['verified_answer'] is None for t in result)
        assert result[-1]['error'] == 'ACCESS_DENIED'
        assert reads == [turn.session_id, turn.session_id]
