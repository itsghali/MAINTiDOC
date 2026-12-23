"""P7-S4 role matrix, per-minute limits and audit of refused requests. Users and tickets are TEST_ONLY."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import sqlite3
import threading
import time
from types import SimpleNamespace

from fastapi.routing import APIRoute
import pytest

from test_p7s3_ticket_http import TICKET, URL, approve, bearer, created_count, draft, env  # noqa: F401
from test_security_identity import error, identity, save  # noqa: F401
from maintidoc.security import governance as governance_module
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.http import REFUSED_WAITING, GovernedHTTP
from maintidoc.security.identity import SecurityError
from maintidoc.security.privacy import purge_runtime
from maintidoc.security.roles import BOTH, INFERENCE, MANAGER, MATRIX, ROUTES, TECHNICIAN, require

EQUIPMENT = '/api/v1/equipment/SAN-LAB-2000'
SHA = 'a' * 64


def give(env, role, *, claimed=None):
    env.identity['policy']['revision'] += 1
    env.identity['policy']['subjects']['alice']['roles'] = [role]
    save(env.identity['authority'], env.identity['policy'])
    return lambda: bearer(env, realm_access={'roles': [claimed or role]})


def profile(env, h):
    return [env.client.get(p, headers=h()) for p in ('/api/v1/me', '/api/v1/health', '/api/v1/runtime/status')]


def documents(env, h):
    return [env.client.get('/api/v1/documents' + p, headers=h()) for p in ('', f'/{SHA}/pdf', f'/{SHA}/pages/1')]


def questions(env, h):
    created = env.client.post('/api/v1/conversations', headers=h(), json={'channel': 'web'})
    turn = env.client.post(f"/api/v1/conversations/{created.json().get('conversation_id', 'x')}/turns", headers=h(),
                           json={'request_id': 'req-matrix-0001', 'question': 'Tension nominale ?', 'channel': 'web'})
    return [created, turn, env.client.get('/api/v1/conversations', headers=h()),
            env.client.get('/api/v1/sessions', headers=h()), env.client.get('/api/v1/jobs', headers=h())]


def maintenance_read(env, h):
    return [env.client.get(EQUIPMENT + '/history', headers=h()), env.client.get(EQUIPMENT + '/tickets', headers=h()),
            env.client.get('/api/v1/tickets', params={'equipment_id': 'SAN-LAB-2000'}, headers=h())]


def ticket_draft(env, h):
    created = env.client.post(URL, headers=h(), json=TICKET)
    path = f"{URL}/{created.json().get('draft_id', '0' * 32)}"
    return [created, env.client.get('/api/v1/ticket-equipment', headers=h()), env.client.get(path, headers=h()),
            env.client.put(path, headers=h(), json=dict(expected_revision=0, ticket=TICKET | {'title': 'Titre revu'})),
            env.client.delete(path, headers=h())]


def ticket_approve(env, h):
    preview = env.client.post(URL, headers=h(), json=TICKET).json()
    return [env.client.post(f"{URL}/{preview['draft_id']}/approve", headers=h(),
                            json=dict(displayed=preview, confirmed=True))]


def privacy_admin(env, h):
    return [env.client.post('/api/v1/admin/privacy/purge', headers=h()),
            env.client.get('/api/v1/admin/privacy/export/bob', headers=h()),
            env.client.post('/api/v1/admin/privacy/erase/bob', headers=h())]


CELLS = {f.__name__: f for f in (profile, documents, questions, maintenance_read, ticket_draft, ticket_approve,
                                 privacy_admin)}
EXPECTED = {name: BOTH for name in CELLS} | {'privacy_admin': {MANAGER}}


@pytest.mark.parametrize('role', [TECHNICIAN, MANAGER])
@pytest.mark.parametrize('capability', sorted(CELLS))
def test_matrix_cell_over_http(env, capability, role):
    responses = CELLS[capability](env, give(env, role))
    if role in EXPECTED[capability]:
        assert [r.status_code for r in responses if r.status_code not in {200, 201, 202}] == [], [r.text for r in responses]
    else:
        for response in responses:
            error(response, 403, 'ACCESS_DENIED')


def test_every_authenticated_route_has_one_declared_capability(env):
    def authenticated(route):
        return any(d.call.__name__ == 'access' for d in route.dependant.dependencies)
    routes = {(m, r.path): authenticated(r) for r in env.app.routes if isinstance(r, APIRoute) for m in r.methods}
    assert {key for key, value in routes.items() if value} == set(ROUTES)
    # The only routes without identity: static shell, sign-in, and sign-out (which checks cookie, origin and CSRF).
    assert {key for key, value in routes.items() if not value} == {
        ('GET', '/'), ('GET', '/legacy'), ('GET', '/assets/{name}'), ('GET', '/auth/login'), ('GET', '/auth/callback'),
        ('POST', '/auth/logout')}
    assert set(ROUTES.values()) == set(MATRIX) == set(CELLS) and INFERENCE <= set(ROUTES)


def test_undeclared_route_or_capability_is_denied(env, monkeypatch):
    monkeypatch.delitem(ROUTES, ('GET', '/api/v1/me'))
    error(env.client.get('/api/v1/me', headers=bearer(env)), 403, 'ACCESS_DENIED')
    for roles, capability in ((BOTH, None), (BOTH, 'unknown'), (frozenset(), 'documents')):
        with pytest.raises(SecurityError, match='ACCESS_DENIED'):
            require(roles, capability)


@pytest.mark.parametrize('granted,claimed', [(TECHNICIAN, MANAGER), (MANAGER, TECHNICIAN)])
def test_manager_role_needs_both_keycloak_and_the_server_authority(env, granted, claimed):
    # The intersection is empty, so even the profile is refused.
    h = give(env, granted, claimed=claimed)
    error(env.client.get('/api/v1/me', headers=h()), 403, 'ACCESS_DENIED')
    error(env.client.post('/api/v1/admin/privacy/purge', headers=h()), 403, 'ACCESS_DENIED')


def test_manager_outside_the_named_list_has_no_privacy_right(env):
    env.identity['policy']['subjects']['bob']['roles'] = [MANAGER]
    save(env.identity['authority'], env.identity['policy'])
    h = bearer(env, 'bob', realm_access={'roles': [MANAGER]})
    assert env.client.get('/api/v1/me', headers=h).json()['roles'] == [MANAGER]
    error(env.client.post('/api/v1/admin/privacy/purge', headers=h), 403, 'ACCESS_DENIED')


def test_approval_route_follows_its_own_matrix_row(env, monkeypatch):
    preview = draft(env)
    monkeypatch.setitem(MATRIX, 'ticket_approve', frozenset({MANAGER}))
    error(approve(env, preview), 403, 'ACCESS_DENIED')
    assert created_count(env) == 0
    assert env.client.get(f"{URL}/{preview['draft_id']}", headers=bearer(env)).status_code == 200


def test_manager_cannot_approve_or_read_the_draft_of_a_technician(env):
    preview = draft(env)
    env.identity['policy']['subjects']['bob']['roles'] = [MANAGER]
    save(env.identity['authority'], env.identity['policy'])
    h = bearer(env, 'bob', realm_access={'roles': [MANAGER]})
    error(env.client.get(f"{URL}/{preview['draft_id']}", headers=h), 404, 'DRAFT_NOT_FOUND')
    error(env.client.post(f"{URL}/{preview['draft_id']}/approve", headers=h,
                          json=dict(displayed=preview, confirmed=True)), 404, 'DRAFT_NOT_FOUND')
    assert created_count(env) == 0


# --- per-minute limits ---------------------------------------------------------------

def limits(env, **values):
    env.gov.policy = env.gov.policy.model_copy(update=values)


@pytest.fixture
def clock(monkeypatch):
    now = SimpleNamespace(value=(int(time.time()) // 60) * 60 + 5)
    monkeypatch.setattr(governance_module, 'time', SimpleNamespace(time=lambda: now.value))
    return now


def test_approved_default_limits():
    assert (Policy().navigation_per_minute, Policy().inference_per_minute) == (120, 10)


def test_navigation_limit_is_per_user_and_resets_with_the_minute(env, clock):
    limits(env, navigation_per_minute=3)
    for _ in range(3):
        assert env.client.get('/api/v1/me', headers=bearer(env)).status_code == 200
    refused = env.client.get('/api/v1/documents', headers=bearer(env))
    error(refused, 429, 'RATE_LIMITED')
    assert refused.headers['Retry-After'] == '60'
    assert env.client.get('/api/v1/me', headers=bearer(env, 'bob')).status_code == 200
    clock.value += 60
    assert env.client.get('/api/v1/me', headers=bearer(env)).status_code == 200


def test_inference_limit_is_separate_and_stops_before_any_work(env, clock):
    limits(env, inference_per_minute=2)
    for index in range(2):
        assert env.client.post('/api/v1/questions', headers=bearer(env), json={'question': f'Q{index}'}).status_code == 200
    for path, body in (('/api/v1/questions', {'question': 'Q'}), ('/api/v1/jobs', {'question': 'Q'}),
                       ('/api/v1/conversations/' + '0' * 32 + '/turns',
                        {'request_id': 'req-limit-0001', 'question': 'Q', 'channel': 'web'})):
        error(env.client.post(path, headers=bearer(env), json=body), 429, 'RATE_LIMITED')
    assert len(env.ask_calls) == 2
    assert env.client.get('/api/v1/me', headers=bearer(env)).status_code == 200


def test_concurrent_requests_cannot_exceed_the_limit(tmp_path, clock):
    from cryptography.fernet import Fernet
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy(navigation_per_minute=5))

    def go(_):
        try:
            gov.reserve('alice', 'navigation_per_minute')
            return True
        except SecurityError as refused:
            assert refused.code == 'RATE_LIMITED'
            return False
    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(go, range(20))) == 5


def test_minute_counters_are_purged_and_hourly_quotas_are_kept(tmp_path, clock):
    from cryptography.fernet import Fernet
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())

    def kinds():
        with sqlite3.connect(gov.path) as db:
            return sorted(r[0] for r in db.execute('SELECT kind FROM usage'))
    gov.reserve('alice', 'navigation_per_minute')
    gov.reserve('alice', 'requests')
    gov.purge()
    assert kinds() == ['navigation_per_minute', 'requests']
    dry = purge_runtime(governance=gov, dry_run=True, now=clock.value + 60)
    assert kinds() == ['navigation_per_minute', 'requests'], dry
    clock.value += 60
    gov.purge()
    assert kinds() == ['requests']


# --- audit of requests refused before a route ------------------------------------------

def audit(env):
    with sqlite3.connect(env.gov.path) as db:
        return db.execute('SELECT actor,operation,status FROM audit ORDER BY rowid').fetchall()


REFUSALS = [
    ('413 declared', 413, dict(url='/api/v1/questions', headers={'Content-Length': '999999'}, content=b'CANARY-BODY')),
    ('413 streamed', 413, dict(url='/api/v1/questions', content=b'CANARY-BODY' * 2000)),
    ('413 malformed length', 413, dict(url='/api/v1/questions', headers={'Content-Length': 'CANARY'}, content=b'x')),
    ('401 photo', 401, dict(url='/api/v1/photos', content=b'CANARY-BODY')),
    ('403 photo without CSRF', 403, dict(url='/api/v1/photos', headers={'Cookie': 'maintidoc_session=CANARY'}, content=b'x')),
]


@pytest.mark.parametrize('name,status,call', REFUSALS, ids=[r[0] for r in REFUSALS])
def test_refusal_before_a_route_writes_exactly_one_row_without_content(env, name, status, call):
    before = audit(env)
    assert env.client.post(**call).status_code == status
    assert audit(env)[len(before):] == [(None, 'refused', status)]
    assert b'CANARY' not in env.gov.path.read_bytes()


def test_login_quota_and_capacity_refusals_are_audited(env):
    limits(env, logins=1)
    assert env.client.get('/auth/login', follow_redirects=False).status_code == 303
    assert env.client.get('/auth/login', follow_redirects=False).status_code == 429
    assert audit(env)[-1] == (None, 'refused', 429)
    limits(env, max_http=0)
    assert env.client.get('/api/v1/me', headers=bearer(env)).status_code == 503
    assert audit(env)[-1] == (None, 'refused', 503)


@pytest.mark.parametrize('call,row', [
    (dict(method='GET', url='/api/v1/me'), (None, 'profile', 401)),
    (dict(method='GET', url='/api/v1/me', headers={'Authorization': 'Bearer a.b.c'}), (None, 'profile', 401)),
])
def test_refusal_inside_a_route_keeps_its_single_existing_row(env, call, row):
    before = audit(env)
    assert env.client.request(**call).status_code == row[2]
    assert audit(env)[len(before):] == [row]


def test_unavailable_audit_does_not_change_the_refusal(env, monkeypatch):
    def broken(*args):
        raise SecurityError('GOVERNANCE_UNAVAILABLE', 503)
    monkeypatch.setattr(env.gov, 'audit', broken)
    assert env.client.post('/api/v1/photos', content=b'x').status_code == 401


def test_flood_of_refusals_keeps_a_bounded_backlog_and_frees_its_slots():
    writable = threading.Event()
    rows, answers = [], []

    def write(subject, operation, status):
        assert operation != 'refused' or writable.wait(20)
        rows.append((subject, operation, status))
    gov = SimpleNamespace(policy=SimpleNamespace(max_http=2), audit=write)

    async def application(scope, receive, send):
        await send({'type': 'http.response.start', 'status': 200, 'headers': []})
        await send({'type': 'http.response.body', 'body': b''})
    http = GovernedHTTP(application, governance=gov)

    async def call(method, path):
        async def receive():
            return {'type': 'http.request', 'body': b'', 'more_body': False}

        async def send(message):
            if message['type'] == 'http.response.start':
                answers.append(message['status'])
        await http({'type': 'http', 'method': method, 'path': path, 'headers': []}, receive, send)

    async def flood():
        refused = [asyncio.create_task(call('POST', '/api/v1/photos')) for _ in range(REFUSED_WAITING * 4)]
        await asyncio.sleep(.2)
        waiting = sum(not task.done() for task in refused)
        # The audit is still blocked: the slots must be free, and nobody waiting was answered yet.
        slots, answered = http.active, len(answers)
        await asyncio.wait_for(call('GET', '/api/v1/me'), 5)
        writable.set()
        await asyncio.wait_for(asyncio.gather(*refused), 20)
        return waiting, slots, answered
    try:
        waiting, slots, answered = asyncio.run(flood())
    finally:
        writable.set()
    assert waiting == REFUSED_WAITING and slots == 0
    assert answered == REFUSED_WAITING * 3  # Only those beyond the limit, refused without a row.
    assert answers.count(401) == REFUSED_WAITING * 4 and answers.count(200) == 1
    assert rows.count((None, 'refused', 401)) == REFUSED_WAITING


def test_refused_rows_are_evicted_before_every_other_row(env):
    now = int(time.time())
    with sqlite3.connect(env.gov.path) as db:
        db.execute('DELETE FROM audit')
        db.executemany('INSERT INTO audit VALUES (?,?,?,?,?)',
                       [('unknown', now - 100, None, 'unknown', 404), ('real', now - 99, 'actor', 'maintenance', 200)]
                       + [(f'r{i}', now - 5, None, 'refused', 413) for i in range(9998)])
    env.gov.audit('alice', 'profile', 200)
    with sqlite3.connect(env.gov.path) as db:
        assert db.execute('SELECT count(*) FROM audit').fetchone()[0] == 10000
        assert db.execute("SELECT count(*) FROM audit WHERE operation='refused'").fetchone()[0] == 9997
        assert db.execute("SELECT count(*) FROM audit WHERE id IN ('unknown','real')").fetchone()[0] == 2
