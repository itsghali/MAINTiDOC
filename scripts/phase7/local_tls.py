"""Local TLS for the application and Keycloak: `prepare`, `up`, `check`, `down`.

    python scripts/phase7/local_tls.py prepare --output data/phase7/s4/p07/tls-<name>
    python scripts/phase7/local_tls.py up      --output <same folder>
    python scripts/phase5/serve_s2.py --runtime <folder>/private/runtime.json
    python scripts/phase7/local_tls.py check   --output <same folder>   # starts and stops its own server
    python scripts/phase7/local_tls.py down    --output <same folder>   # keeps the CA volume

Everything listens on 127.0.0.1. The CA belongs to the proxy container; only its public certificate is
copied out, and it is not installed in Windows. The realm, users and tickets are FICTITIOUS.
"""
import argparse
from datetime import datetime, timezone
from html.parser import HTMLParser
import http.client
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts/phase5')]
COMPOSE = ROOT / 'docker/tls/compose.yaml'
ORIGIN = 'https://127.0.0.1:18443'
IDP = 'https://127.0.0.1:18444'
ISSUER = IDP + '/realms/maintidoc-p5-s2'
APP_PORT = 18508
HSTS = 'max-age=31536000; includeSubDomains'


def compose(out, *arguments, **options):
    # Fixed project name: the two published ports allow only one instance.
    return subprocess.run(['docker', 'compose', '-p', 'maintidoc-tls', '-f', str(COMPOSE), *arguments], cwd=ROOT,
                          env=os.environ | {'MAINTIDOC_TLS_PRIVATE': (out / 'private').resolve().as_posix(),
                                            'MAINTIDOC_TLS_APP_PORT': str(APP_PORT)}, **options)


def prepare(out):
    from prepare_s2 import provision
    out.mkdir(parents=True)
    provision(out, ORIGIN, ISSUER, ssl_required='all')
    path = out / 'private/runtime.json'
    runtime = json.loads(path.read_text(encoding='utf-8'))
    runtime.update(MAINTIDOC_AUTH_CA_FILE=str((out / 'private/ca.crt').resolve()), MAINTIDOC_WEB_BIND_PORT=str(APP_PORT),
                   MAINTIDOC_NETWORK_PROFILE='local-v1', MAINTIDOC_ALLOWED_PORTS='18444')
    path.write_text(json.dumps(runtime, indent=2), encoding='utf-8')


def up(out):
    compose(out, 'up', '-d', check=True)
    certificate = out / 'private/ca.crt'
    deadline = time.monotonic() + 240
    while time.monotonic() < deadline:
        copied = compose(out, 'exec', '-T', 'proxy', 'cat', '/data/caddy/pki/authorities/local/root.crt', capture_output=True)
        if copied.returncode == 0 and copied.stdout.startswith(b'-----BEGIN CERTIFICATE-----'):
            certificate.write_bytes(copied.stdout)
            try:
                with httpx.Client(verify=ssl.create_default_context(cafile=str(certificate)), trust_env=False) as client:
                    if client.get(ISSUER + '/.well-known/openid-configuration').status_code == 200:
                        return
            except httpx.TransportError:
                pass
        time.sleep(2)
    raise SystemExit('Local TLS stack not ready')


class LoginForm(HTMLParser):
    action = None

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if tag == 'form' and values.get('id') == 'kc-form-login':
            self.action = values['action']


def cookies(response):
    return {value.split('=', 1)[0]: value for value in response.headers.get_list('set-cookie')}


def refused(call):
    try:
        call()
    except (httpx.ConnectError, ssl.SSLError) as error:
        return str(error)
    raise AssertionError('Connection accepted')


def old_protocol(port, version):
    context = ssl.create_default_context()
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    # Without this the local OpenSSL refuses first and the server is never asked.
    context.set_ciphers('ALL:@SECLEVEL=0')
    context.minimum_version = context.maximum_version = version
    with socket.create_connection(('127.0.0.1', port), timeout=5) as raw, context.wrap_socket(raw):
        pass


def checks(out):
    """Yield (name, detail); an exception is a failure."""
    context = ssl.create_default_context(cafile=str(out / 'private/ca.crt'))
    users = json.loads((out / 'private/credentials.json').read_text(encoding='utf-8'))['users']
    for port in (18443, 18444):
        reason = refused(lambda: httpx.get(f'https://127.0.0.1:{port}/', trust_env=False))
        assert 'CERTIFICATE_VERIFY_FAILED' in reason
        yield f'{port}: refused without the local CA', reason
        reason = refused(lambda: old_protocol(port, ssl.TLSVersion.TLSv1_1))
        assert 'ALERT_PROTOCOL_VERSION' in reason.upper().replace(' ', '_')
        yield f'{port}: TLS 1.1 refused by the server', reason
        plain = httpx.get(f'http://127.0.0.1:{port}/', trust_env=False)
        assert plain.status_code == 400 and 'set-cookie' not in plain.headers
        yield f'{port}: clear HTTP refused', plain.status_code
    with httpx.Client(verify=context, trust_env=False, timeout=30) as client:
        assert client.get(IDP + '/admin/master/console/').status_code == 404
        yield 'Keycloak administration not published', 404
        metadata = client.get(ISSUER + '/.well-known/openid-configuration').json()
        assert metadata['issuer'] == ISSUER and metadata['token_endpoint'].startswith(IDP + '/')
        yield 'issuer and endpoints are https', metadata['issuer']
        page = client.get(ORIGIN + '/')
        assert page.status_code == 200 and page.headers['strict-transport-security'] == HSTS
        policy = page.headers['content-security-policy']
        assert "default-src 'self'" in policy or "default-src 'none'" in policy
        assert page.headers['x-frame-options'] == 'DENY' and page.headers['x-content-type-options'] == 'nosniff'
        yield 'HSTS, CSP and framing headers on the page', policy
        refusal = client.post(ORIGIN + '/api/v1/photos', content=b'x')
        assert refusal.status_code == 401 and refusal.headers['strict-transport-security'] == HSTS
        yield 'HSTS on a request refused before a route', refusal.status_code
        start = client.get(ORIGIN + '/auth/login')
        assert start.status_code in {302, 303, 307} and start.headers['location'].startswith(ISSUER + '/')
        state = cookies(start)['maintidoc_login']
        assert 'Secure' in state and 'HttpOnly' in state
        form = LoginForm()
        login = client.get(start.headers['location'])
        form.feed(login.text)
        assert form.action.startswith(IDP + '/')
        assert all('secure' in value.lower() for value in cookies(login).values())
        back = client.post(form.action, data={'username': 'demo-tech-a', 'password': users['demo-tech-a']})
        assert back.status_code == 302 and back.headers['location'].startswith(ORIGIN + '/auth/callback?')
        done = client.get(back.headers['location'])
        session = cookies(done)['maintidoc_session']
        assert all(flag in session for flag in ('Secure', 'HttpOnly', 'SameSite=lax'))
        yield 'PKCE login over TLS, Secure cookies', done.status_code
        me = client.get(ORIGIN + '/auth/session')
        assert me.status_code == 200 and me.headers['strict-transport-security'] == HSTS
        yield 'session accepted through the proxy', me.status_code
        # Same host over clear HTTP: the client must keep the Secure cookie to itself.
        clear = client.build_request('GET', f'http://127.0.0.1:{APP_PORT}/auth/session')
        assert 'maintidoc_session' not in clear.headers.get('cookie', '')
        yield 'session cookie withheld from clear HTTP', True
    # A header sent by a client must not change the scheme the application sees.
    connection = http.client.HTTPSConnection('127.0.0.1', 18443, context=context, timeout=10)
    connection.request('GET', '/', headers={'X-Forwarded-Proto': 'http', 'X-Forwarded-For': '203.0.113.9'})
    answer = connection.getresponse()
    assert answer.status == 200 and answer.getheader('strict-transport-security') == HSTS
    connection.close()
    yield 'client X-Forwarded-* ignored', answer.status


def check(out):
    report = dict(status='FAILED', data='FICTIONAL_TEST_ONLY', started=datetime.now(timezone.utc).isoformat(), checks={},
                  head=subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    environment = os.environ | {'PYTHONPATH': os.pathsep.join([str(ROOT / 'src'), str(ROOT / 'scripts/phase1')]),
                                'MAINTIDOC_STARTUP_PREWARM': '0'}
    with (out / 'private/server.log').open('w', encoding='utf-8') as log:
        server = subprocess.Popen([sys.executable, str(ROOT / 'scripts/phase5/serve_s2.py'), '--runtime',
                                   str(out / 'private/runtime.json')], cwd=ROOT, env=environment, stdout=log,
                                  stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + 120
            while True:
                if server.poll() is not None or time.monotonic() > deadline:
                    raise SystemExit('Server not reachable; see private/server.log')
                try:
                    if httpx.get(f'http://127.0.0.1:{APP_PORT}/', trust_env=False).status_code == 200:
                        break
                except httpx.TransportError:
                    time.sleep(0.5)
            for name, detail in checks(out):
                report['checks'][name] = detail
                print('PASS', name)
            report['status'] = 'PASS'
        finally:
            subprocess.run(['taskkill', '/PID', str(server.pid), '/T', '/F'], capture_output=True)
            server.wait(30)
            target = out / f"check-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
            target.write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(report['status'], target)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('prepare', 'up', 'check', 'down'))
    parser.add_argument('--output', type=Path, required=True)
    arguments = parser.parse_args()
    out = arguments.output.resolve()
    if arguments.action == 'down':
        compose(out, 'down', check=True)
    else:
        dict(prepare=prepare, up=up, check=check)[arguments.action](out)


if __name__ == '__main__':
    main()
