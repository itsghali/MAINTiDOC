"""P7-S4 local TLS, without Docker. The real check is scripts/phase7/local_tls.py check."""
import asyncio
import json
from pathlib import Path
import ssl
import sys

from cryptography.fernet import Fernet
import pytest
import yaml

from maintidoc.security.identity import Settings
from maintidoc.security.oidc import Keycloak, OIDCSettings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase5'))
import prepare_s2  # noqa: E402
import serve_s2  # noqa: E402

SERVICES = yaml.safe_load((ROOT / 'docker/tls/compose.yaml').read_text(encoding='utf-8'))['services']
CADDY = (ROOT / 'docker/tls/Caddyfile').read_text(encoding='utf-8')


def provider(tmp_path, ca):
    issuer = 'https://127.0.0.1:18444/realms/r'
    return Keycloak(Settings(issuer, 'maintidoc-api', tmp_path / 'jwks', tmp_path / 'a', tmp_path / 'm'),
                    OIDCSettings('c', 's', 'https://127.0.0.1:18443', tmp_path / 'w.sqlite3',
                                 Fernet.generate_key().decode(), ca_file=ca))


def test_an_unreadable_ca_stops_the_start(tmp_path):
    with pytest.raises(FileNotFoundError):
        provider(tmp_path, tmp_path / 'absent.crt')
    (tmp_path / 'empty.crt').write_text('')
    with pytest.raises(ssl.SSLError):
        provider(tmp_path, tmp_path / 'empty.crt')


def test_the_local_ca_replaces_the_public_ones(tmp_path, monkeypatch):
    context = ssl.create_default_context()
    seen = []
    monkeypatch.setattr('maintidoc.security.oidc.ssl.create_default_context', lambda **k: seen.append(k) or context)
    local = provider(tmp_path, tmp_path / 'ca.crt')
    assert seen == [{'cafile': str(tmp_path / 'ca.crt')}] and local._verify is context
    assert provider(tmp_path, None)._verify is True and len(seen) == 1
    assert context.check_hostname and context.verify_mode is ssl.CERT_REQUIRED


@pytest.mark.parametrize('origin,extra,port,scheme', [
    ('http://127.0.0.1:18506', {}, 18506, 'http'),
    ('https://127.0.0.1:18443', {'MAINTIDOC_WEB_BIND_PORT': '18508'}, 18508, 'https')])
def test_scheme_comes_from_the_configuration_and_forwarded_headers_are_never_read(tmp_path, monkeypatch, origin, extra, port, scheme):
    runtime = tmp_path / 'runtime.json'
    runtime.write_text(json.dumps({'MAINTIDOC_WEB_ORIGIN': origin} | extra))
    calls = []
    monkeypatch.setattr(serve_s2.uvicorn, 'run', lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(serve_s2.os, 'environ', {})
    monkeypatch.setattr(sys, 'argv', ['serve_s2', '--runtime', str(runtime)])
    serve_s2.main()
    (application,), options = calls[0]
    assert options['host'] == '127.0.0.1' and options['port'] == port
    # The HTTP port is open to every local process: a forged address would get its own login quota.
    assert options['proxy_headers'] is False and options['factory'] is True
    seen = []

    async def web(scope, receive, send):
        seen.append(scope)
    monkeypatch.setattr('maintidoc.security.web.from_environment', lambda: web)
    if application == 'maintidoc.security.web:from_environment':
        application = lambda: web  # noqa: E731
    client = ('127.0.0.1', 5)
    asyncio.run(application()(dict(type='http', scheme='http', client=client), None, None))
    assert seen == [dict(type='http', scheme=scheme, client=client)]


@pytest.mark.parametrize('scheme,loopback', [('http', True), ('https', False)])
def test_provisioning_allows_clear_http_only_for_an_http_origin(tmp_path, scheme, loopback):
    prepare_s2.provision(tmp_path, f'{scheme}://127.0.0.1:1', f'{scheme}://127.0.0.1:2/realms/r', ssl_required='all')
    runtime = json.loads((tmp_path / 'private/runtime.json').read_text(encoding='utf-8'))
    assert ('MAINTIDOC_WEB_LOOPBACK_HTTP' in runtime) is loopback
    assert ('MAINTIDOC_AUTH_LOOPBACK_HTTP' in runtime) is loopback
    assert json.loads((tmp_path / 'private/realm-import/realm.json').read_text(encoding='utf-8'))['sslRequired'] == 'all'


def test_stack_is_pinned_loopback_only_and_least_privilege():
    published = [port for service in SERVICES.values() for port in service.get('ports', [])]
    assert published and all(port.startswith('127.0.0.1:') for port in published)
    assert 'ports' not in SERVICES['keycloak'] and SERVICES['keycloak']['command'][0] == 'start'
    for service in SERVICES.values():
        assert '@sha256:' in service['image'] and service['cap_drop'] == ['ALL']
    assert SERVICES['proxy']['user'] == '1000:1000' and SERVICES['proxy']['read_only'] is True


def test_proxy_uses_its_own_ca_and_publishes_only_the_login_surface():
    assert 'tls internal' in CADDY and 'skip_install_trust' in CADDY and 'admin off' in CADDY
    assert '@public path /realms/* /resources/*' in CADDY and 'respond 404' in CADDY
    assert 'exclude http.log.error' in CADDY and 'trusted_proxies static' not in CADDY
