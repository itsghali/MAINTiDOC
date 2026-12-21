"""Local TEST_ONLY R2/R3 benchmark with a real OIDC login and one inferred answer per arm."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
from unittest.mock import patch

import uvicorn

ORIGIN = 'http://127.0.0.1:18506'


def instrument():
    from maintidoc import observability as obs
    from maintidoc.assistant.sessions import SessionStore
    from maintidoc.indexing.database import IndexDatabase
    from maintidoc.ingestion.storage import Objects, Postgres
    from maintidoc.security.identity import Authenticator
    from maintidoc.security.oidc import Keycloak, WebSessions
    from maintidoc.security import identity, oidc

    metrics = [
        (WebSessions, '_session_row' if hasattr(WebSessions, '_session_row') else 'record', 'session_db_read'),
        (WebSessions, 'unpack', 'session_decrypt'),
        (Authenticator, 'signed_claims', 'token_signature'),
        (Keycloak, 'refresh_keys', 'keycloak_jwks'),
        (Postgres, 'connection', 'postgres_connect'),
        (Postgres, 'authorized', 'generation_permission'),
        (IndexDatabase, 'authorized', 'index_permission'),
        (Objects, '_get_verified' if hasattr(Objects, '_get_verified') else 'get', 'minio_get'),
    ]
    for klass, method, label in metrics:
        name = 'performance.' + label
        obs.NAMES |= {name}
        setattr(klass, method, obs.observed(name)(getattr(klass, method)))
    name = 'performance.checkpoint_verify'
    obs.NAMES |= {name}
    SessionStore.validate_snapshot = staticmethod(obs.observed(name)(SessionStore.validate_snapshot))
    if hasattr(oidc, 'read_json'):
        # R2 imports this function in both modules. Keep both counters on the
        # original signatures, with only fixed names entering the trace.
        read_json = identity.read_json
        obs.NAMES |= {'auth.policy_read', 'auth.jwks_read'}

        def read(path, limit=131072):
            name = 'auth.jwks_read' if Path(path).name == 'jwks.json' else 'auth.policy_read'
            with obs.span(name):
                return read_json(path, limit)

        identity.read_json = oidc.read_json = read


def run(args):
    project = Path.cwd().resolve()
    sys.path.insert(0, str(project / 'scripts/phase7/recovery'))
    from r1b_live_support import runtime_copy
    from maintidoc.security import web
    if not Path(web.__file__).resolve().is_relative_to(project / 'src'):
        raise RuntimeError('Benchmark imported the backend from another checkout')

    out = args.output.resolve()
    out.mkdir(parents=True)
    private = out / 'private' / 'runtime.json'
    runtime_copy(args.runtime.resolve(), private, out, [
        'MAINTIDOC_DOCUMENTARY_PROFILE=interactive', 'MAINTIDOC_IDP_RECHECK_SECONDS=0',
        'MAINTIDOC_REQUEST_SERVICE_REUSE=1', 'MAINTIDOC_RECOVERY_RANK_TRACE=0',
        'MAINTIDOC_STARTUP_PREWARM=1', 'MAINTIDOC_QUALITY_DIAGNOSTICS_FILE=',
    ])
    config = json.loads(private.read_text(encoding='utf-8'))
    # A fresh private ledger retains the normal project policy.
    config.pop('MAINTIDOC_GOVERNANCE_POLICY', None)
    os.environ.pop('MAINTIDOC_GOVERNANCE_POLICY', None)
    private.write_text(json.dumps(config, indent=2),encoding='utf-8')
    public_file=out/'runtime-config-public.json'
    public=json.loads(public_file.read_text(encoding='utf-8'))
    public.pop('MAINTIDOC_GOVERNANCE_POLICY', None)
    public_file.write_text(json.dumps(public,indent=2),encoding='utf-8')
    if config.get('MAINTIDOC_WEB_ORIGIN') != ORIGIN:
        raise ValueError('Use the authorized loopback fixture')
    os.environ.update(config)
    instrument()
    components = {}
    factory = web.create_app

    def capture(*args, **kwargs):
        components.update(kwargs)
        return factory(*args, **kwargs)

    with patch.object(web, 'create_app', capture):
        app = web.from_environment()
    server = uvicorn.Server(uvicorn.Config(app, host='127.0.0.1', port=18506,
                                           proxy_headers=False, access_log=False, log_level='warning'))
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        (out / 'revision.txt').write_text(
            subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True), encoding='utf-8')
        with subprocess.Popen(['node', str(args.browser.resolve()), str(args.login_dir.resolve()), str(out),
                               str(args.cases.resolve()), args.arm], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True, encoding='utf-8') as browser:
            for line in browser.stdout:
                fixture = json.loads(line)
                try:
                    seed(components, fixture)
                    reply = {'ok': True}
                except Exception as error:
                    reply = {'error': getattr(error, 'code', type(error).__name__)}
                browser.stdin.write(json.dumps(reply) + '\n')
                browser.stdin.flush()
            if browser.wait():
                raise RuntimeError('Browser measurement failed. See browser.json.')
    finally:
        server.should_exit = True
        thread.join()


def seed(components, fixture):
    """Repeat a verified session reference to isolate history reconstruction from inference."""
    sessions = components['sessions']
    token, who, _ = sessions.resolve(fixture['cookie'])
    facade = components['conversations']
    convo = facade.store.get(who.subject, fixture['id'])
    target = int(fixture['turns'])
    recent = convo.turns[-1]
    if target not in {1, 5, 10, 20} or recent.state != 'complete' or not recent.session_id:
        raise ValueError('Expected a verified turn')
    scoped = components['documentary'].scoped(who, lambda: sessions.guard(fixture['cookie'], token, who))
    components['documentary'].load(scoped, recent.session_id)
    for sequence in range(len(convo.turns) + 1, target + 1):
        facade.store.append_turn(who.subject, convo.conversation_id, request_id=f'req-r3-fixture-{sequence:02d}',
                                 channel='web', question=recent.question, state='complete',
                                 session_id=recent.session_id, transient_image_refs=[])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('runtime', 'login-dir', 'output', 'browser', 'cases'):
        parser.add_argument('--' + option, type=Path, required=True)
    parser.add_argument('--arm', choices=('r2', 'r3'), required=True)
    run(parser.parse_args())
