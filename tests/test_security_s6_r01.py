"""R-01 regression tests: bounded audit eviction, pre-buffering auth/CSRF/length checks, per-client login quota."""
import time
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

from maintidoc.security.governance import Governance, Policy
from maintidoc.security.http import GovernedHTTP
from maintidoc.security.identity import SecurityError


def test_r01_audit_table_evicts_instead_of_global_503(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())
    now = int(time.time())
    with gov.db() as conn:
        rows = [(f'id-{i}', now - 10 + (i % 5), None, 'unknown', 404) for i in range(10000)]
        conn.executemany('INSERT INTO audit VALUES (?,?,?,?,?)', rows)
    # Must NOT raise GOVERNANCE_UNAVAILABLE (503).
    gov.audit('alice', 'profile', 200)
    assert gov.audit_evictions >= 1
    with gov.db() as conn:
        count = conn.execute('SELECT count(*) FROM audit').fetchone()[0]
    assert count <= 10000


@pytest.mark.anyio
async def test_r01_photos_rejects_oversize_content_length_without_reading_body(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())
    called_receive = False

    async def inner(scope, receive, send):
        raise AssertionError('inner app must not be called')

    async def receive():
        nonlocal called_receive
        called_receive = True
        return {'type': 'http.request', 'body': b'x' * 100, 'more_body': False}

    messages = []
    async def send(msg):
        messages.append(msg)

    app = GovernedHTTP(inner, governance=gov)
    scope = {
        'type': 'http',
        'method': 'POST',
        'path': '/api/v1/photos',
        'headers': [(b'authorization', b'Bearer tok'), (b'content-length', b'10000001')],
        'client': ('127.0.0.1', 50000),
    }
    await app(scope, receive, send)
    assert called_receive is False
    assert messages[0]['status'] == 413


@pytest.mark.anyio
async def test_r01_photos_rejects_unauthenticated_and_missing_csrf_before_buffering(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())
    called_receive = False

    async def inner(scope, receive, send):
        raise AssertionError('inner app must not be called')

    async def receive():
        nonlocal called_receive
        called_receive = True
        return {'type': 'http.request', 'body': b'x' * 1024, 'more_body': False}

    app = GovernedHTTP(inner, governance=gov)

    # No auth header and no session cookie -> 401 before buffering.
    msgs = []
    async def send(m):
        msgs.append(m)
    await app({'type': 'http', 'method': 'POST', 'path': '/api/v1/photos', 'headers': [], 'client': ('127.0.0.1', 1)}, receive, send)
    assert called_receive is False
    assert msgs[0]['status'] == 401

    # Session cookie without X-CSRF-Token -> 403 before buffering.
    msgs = []
    await app({
        'type': 'http', 'method': 'POST', 'path': '/api/v1/photos',
        'headers': [(b'cookie', b'maintidoc_session=abc')], 'client': ('127.0.0.1', 1),
    }, receive, send)
    assert called_receive is False
    assert msgs[0]['status'] == 403


@pytest.mark.anyio
async def test_r01_login_quota_partitioned_per_client(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy(logins=2))

    async def ok_app(scope, receive, send):
        await send({'type': 'http.response.start', 'status': 303, 'headers': []})
        await send({'type': 'http.response.body', 'body': b''})

    async def receive():
        return {'type': 'http.request', 'body': b'', 'more_body': False}

    app = GovernedHTTP(ok_app, governance=gov)
    for _ in range(2):
        msgs = []
        async def send(m):
            msgs.append(m)
        await app({'type': 'http', 'method': 'GET', 'path': '/auth/login', 'headers': [], 'client': ('198.51.100.1', 1)}, receive, send)
        assert msgs[0]['status'] == 303

    # Client 1 exhausted -> 429.
    msgs = []
    async def send2(m):
        msgs.append(m)
    await app({'type': 'http', 'method': 'GET', 'path': '/auth/login', 'headers': [], 'client': ('198.51.100.1', 1)}, receive, send2)
    assert msgs[0]['status'] == 429

    # Client 2 must NOT be blocked by client 1.
    msgs = []
    async def send3(m):
        msgs.append(m)
    await app({'type': 'http', 'method': 'GET', 'path': '/auth/login', 'headers': [], 'client': ('198.51.100.2', 1)}, receive, send3)
    assert msgs[0]['status'] == 303
