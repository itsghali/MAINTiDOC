"""R-05 regression tests: PDF CSP sandbox, security headers on API & GovernedHTTP rejections, and Streamlit st.text."""
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

from test_security_identity import identity, headers
from maintidoc.security.api import create_app
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.http import GovernedHTTP


def test_r05_api_security_headers_and_pdf_csp_sandbox(identity):
    class FakeDoc:
        def scoped(self, ident, guard):
            return ident
        def source(self, scope, sha, page=None):
            return b'%PDF-1.4\n%fake'

    app = create_app(identity['settings'], documentary=FakeDoc())
    with TestClient(app) as client:
        r = client.get('/api/v1/documents/' + ('a' * 64) + '/pdf', headers=headers(identity))
        assert r.status_code == 200
        assert r.headers.get('content-security-policy') == 'sandbox'
        assert r.headers.get('x-frame-options') == 'DENY'
        assert r.headers.get('referrer-policy') == 'no-referrer'
        assert 'permissions-policy' in r.headers
        assert r.headers.get('x-content-type-options') == 'nosniff'
        # Over plain HTTP (local), HSTS must not be emitted.
        assert 'strict-transport-security' not in r.headers

        # Over HTTPS scheme, HSTS is emitted.
        r_https = client.get('/api/v1/me', headers=headers(identity), follow_redirects=False)
        assert r_https.status_code == 200
    with TestClient(app, base_url='https://testserver') as client_https:
        r_s = client_https.get('/api/v1/me', headers=headers(identity))
        assert r_s.status_code == 200
        assert 'max-age=' in r_s.headers.get('strict-transport-security', '')


@pytest.mark.anyio
async def test_r05_governed_http_rejections_include_security_headers(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())

    async def inner(scope, receive, send):
        raise AssertionError('should not run')

    async def receive():
        return {'type': 'http.request', 'body': b'', 'more_body': False}

    msgs = []
    async def send(m):
        msgs.append(m)

    app = GovernedHTTP(inner, governance=gov)
    await app({
        'type': 'http', 'method': 'POST', 'path': '/api/v1/photos',
        'headers': [(b'authorization', b'Bearer tok'), (b'content-length', b'11000000')],
        'scheme': 'http', 'client': ('127.0.0.1', 1),
    }, receive, send)
    assert msgs[0]['status'] == 413
    hdrs = {k.lower().decode(): v.decode() for k, v in msgs[0]['headers']}
    assert hdrs.get('x-content-type-options') == 'nosniff'
    assert hdrs.get('pragma') == 'no-cache'
    assert hdrs.get('cache-control') == 'no-store'
    assert hdrs.get('x-frame-options') == 'DENY'
    assert hdrs.get('referrer-policy') == 'no-referrer'
    assert 'permissions-policy' in hdrs


def test_r05_assistant_ui_uses_st_text_for_llm_outputs():
    ui_path = Path(__file__).resolve().parents[1] / 'scripts/phase1/assistant_ui.py'
    src = ui_path.read_text(encoding='utf-8')
    assert "st.write(claim['statement']" not in src
    assert "st.write(calculation['statement']" not in src
    assert "for value in answer['observations']:st.write(value)" not in src
    assert "for value in answer['hypotheses']:st.write(value)" not in src
    assert "st.text(claim['statement']" in src
    assert "st.text(calculation['statement']" in src
    assert "for value in answer['observations']:st.text(value)" in src
    assert "for value in answer['hypotheses']:st.text(value)" in src
