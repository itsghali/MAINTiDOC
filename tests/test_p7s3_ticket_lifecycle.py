"""P7-S3 P04: draft expiry, P5-S5 purge/export/erase coverage, single audit row, equipment list. TEST_ONLY data."""
from contextlib import closing
import json
import sqlite3
import time

import pytest

from maintidoc.maintenance.creation import CreationService
from maintidoc.maintenance.ticket_demo import initialize_ticket_demo, require_ticket_demo
from maintidoc.security import privacy
from maintidoc.security.governance import Governance
from maintidoc.security.http import operation
from maintidoc.security.privacy import erase_subject_data, export_subject_data, purge_runtime
from maintidoc.security.tickets import TicketDrafts
from test_p7s3_ticket_http import (TICKET, URL, approve, ask, bearer, change, created_count, draft, env, finished,  # noqa: F401
                                   from_turn, put, rows)
from test_security_identity import error, identity, save  # noqa: F401

TABLES = ('http_drafts', 'drafts', 'approvals', 'creation_receipts')


def counts(env):
    return {table: rows(env, f'SELECT count(*) FROM {table}')[0][0] for table in TABLES}


def expire(env, preview):
    change(env, 'UPDATE http_drafts SET expires=? WHERE draft_id=?', (int(time.time()) - 1, preview['draft_id']))


def audit_rows(env):
    with closing(sqlite3.connect(env.gov.path)) as db:
        return db.execute('SELECT operation,status FROM audit ORDER BY rowid').fetchall()


# --- expiry -----------------------------------------------------------------------------

def test_draft_expires_with_the_governance_retention_from_its_creation(env):
    before = int(time.time())
    preview = draft(env)
    [(expires,)] = rows(env, 'SELECT expires FROM http_drafts')
    assert before + env.gov.policy.retention_seconds <= expires <= int(time.time()) + env.gov.policy.retention_seconds
    put(env, preview, title='Titre fictif modifié')
    assert rows(env, 'SELECT expires FROM http_drafts') == [(expires,)]  # An edit does not extend it.


def test_expired_draft_is_refused_on_every_route_before_any_purge(env):
    preview = draft(env)
    expire(env, preview)
    path = f"{URL}/{preview['draft_id']}"
    error(env.client.get(path, headers=bearer(env)), 404, 'DRAFT_NOT_FOUND')
    error(put(env, preview, title='Trop tard'), 404, 'DRAFT_NOT_FOUND')
    error(approve(env, preview), 404, 'DRAFT_NOT_FOUND')
    error(env.client.delete(path, headers=bearer(env)), 404, 'DRAFT_NOT_FOUND')
    assert created_count(env) == 0 and counts(env)['approvals'] == 0


def test_a_database_without_draft_expiry_is_refused(tmp_path):
    database = tmp_path / 'old.sqlite3'
    initialize_ticket_demo(database)
    with closing(sqlite3.connect(database)) as db:
        db.execute('ALTER TABLE http_drafts DROP COLUMN expires')
        db.commit()
    with pytest.raises(ValueError):
        require_ticket_demo(database)


# --- purge ------------------------------------------------------------------------------

def test_purge_is_a_dry_run_by_default_then_removes_only_expired_drafts(env):
    old, created, kept = draft(env), draft(env), draft(env)
    ticket = approve(env, created).json()['ticket']
    expire(env, old)
    expire(env, created)
    before = counts(env)
    assert purge_runtime(tickets=env.service)['surfaces']['ticket_drafts'] == {'eligible': 2, 'deleted': 0}
    assert counts(env) == before
    assert purge_runtime(tickets=env.service, dry_run=False)['surfaces']['ticket_drafts'] == {'eligible': 2, 'deleted': 2}
    assert counts(env) == {'http_drafts': 1, 'drafts': 1, 'approvals': 0, 'creation_receipts': 0}
    assert env.client.get(f"{URL}/{kept['draft_id']}", headers=bearer(env)).json() == kept
    listed = env.client.get('/api/v1/tickets?equipment_id=SAN-LAB-2000', headers=bearer(env)).json()['tickets']
    assert ticket in listed  # The approved ticket is a maintenance record, not a draft.
    assert not (env.service.locks / (created['draft_id'] + '.lock')).exists()


def test_purge_removes_a_draft_left_without_owner_by_a_crash(env):
    CreationService(env.database, 'demo-tech').prepare(TICKET)
    assert env.service.count_expired() == 1 and env.service.purge_expired() == 1
    assert counts(env)['drafts'] == 0


def test_purged_text_does_not_remain_in_the_database_file(env):
    marker = 'DEMO FICTIF phrase témoin 7f3a'
    preview = draft(env, description=marker)
    [(envelope,)] = rows(env, 'SELECT description FROM drafts')
    assert marker.encode() not in env.database.read_bytes() and envelope[-60:].encode() in env.database.read_bytes()
    expire(env, preview)
    env.service.purge_expired()
    assert envelope[-60:].encode() not in env.database.read_bytes()


def test_text_shortened_by_an_edit_does_not_remain_in_the_database_file(env):
    marker = 'DEMO FICTIF phrase témoin 9c1e '
    preview = draft(env, description=marker * 100)  # Long enough for pages that the edit releases.
    assert put(env, preview, description='Texte court').status_code == 200
    expire(env, preview)
    env.service.purge_expired()
    assert marker.encode() not in env.database.read_bytes()


# --- export and erase ---------------------------------------------------------------------

def test_export_contains_the_subjects_drafts_only(env):
    mine, _ = draft(env), draft(env, 'bob')
    ticket_id = approve(env, mine).json()['ticket']['ticket_id']
    data = export_subject_data('alice', governance=env.gov, tickets=env.service)
    [item] = data['ticket_drafts']
    assert item['draft_id'] == mine['draft_id'] and item['status'] == 'created' and item['ticket_id'] == ticket_id
    assert item['ticket'] == TICKET and item['maintenance_user'] == 'demo-tech' and item['expires'] > time.time()
    text = json.dumps(data)
    assert 'subject_key' not in text and 'token' not in text
    assert export_subject_data('nobody', governance=env.gov, tickets=env.service)['ticket_drafts'] == []


def test_erase_removes_the_subjects_drafts_and_blocks_new_ones(env):
    mine, other = draft(env), draft(env, 'bob')
    approve(env, mine)
    draft(env)
    preview = erase_subject_data('alice', governance=env.gov, tickets=env.service, dry_run=True)
    assert preview['ticket_drafts_deleted'] == 2 and counts(env)['http_drafts'] == 3
    done = erase_subject_data('alice', governance=env.gov, tickets=env.service)
    assert done['ticket_drafts_deleted'] == 2
    assert counts(env) == {'http_drafts': 1, 'drafts': 1, 'approvals': 0, 'creation_receipts': 0}
    assert created_count(env) == 1  # Kept, and no longer linked to the subject.
    error(env.client.post(URL, headers=bearer(env), json=TICKET), 403, 'ACCESS_DENIED')
    assert env.client.get(f"{URL}/{other['draft_id']}", headers=bearer(env, 'bob')).json() == other


def test_a_draft_prepared_while_the_subject_is_erased_is_not_stored(env, monkeypatch):
    original = CreationService.prepare

    def erase_first(self, ticket):
        erase_subject_data('alice', governance=env.gov)
        return original(self, ticket)

    monkeypatch.setattr(CreationService, 'prepare', erase_first)
    error(env.client.post(URL, headers=bearer(env), json=TICKET), 403, 'ACCESS_DENIED')
    env.service.purge_expired()
    assert counts(env) == dict.fromkeys(TABLES, 0)


def test_admin_routes_cover_the_drafts(env, monkeypatch):
    preview = draft(env)
    env.identity['policy']['subjects']['bob']['roles'] = ['responsable_maintenance']
    save(env.identity['authority'], env.identity['policy'])
    monkeypatch.setenv('MAINTIDOC_PRIVACY_ADMIN_SUBJECTS', 'bob')
    from fastapi.testclient import TestClient
    from maintidoc.security.api import create_app
    app = create_app(env.identity['settings'], governance=env.gov, ticket_drafts=env.service)
    with TestClient(app) as client:
        admin = bearer(env, 'bob', realm_access={'roles': ['responsable_maintenance']})
        exported = client.get('/api/v1/admin/privacy/export/alice', headers=admin)
        assert exported.status_code == 200, exported.text
        assert [d['draft_id'] for d in exported.json()['ticket_drafts']] == [preview['draft_id']]
        expire(env, preview)
        purged = client.post('/api/v1/admin/privacy/purge?execute=true', headers=admin).json()
        assert purged['surfaces']['ticket_drafts'] == {'eligible': 1, 'deleted': 1}
        assert client.post('/api/v1/admin/privacy/erase/alice', headers=admin).json()['ticket_drafts_deleted'] == 0


def test_cli_covers_the_drafts(tmp_path, capsys, monkeypatch):
    from cryptography.fernet import Fernet
    key = Fernet.generate_key().decode()
    database = tmp_path / 'tickets.sqlite3'
    initialize_ticket_demo(database)
    TicketDrafts(database, Governance(tmp_path / 'gov', key))
    monkeypatch.setenv('MAINTIDOC_TICKET_DATABASE', str(database))
    assert privacy._cli(['purge', '--governance-root', str(tmp_path / 'gov'), '--encryption-key', key]) == 0
    assert json.loads(capsys.readouterr().out)['surfaces']['ticket_drafts'] == {'eligible': 0, 'deleted': 0}
    with pytest.raises(SystemExit):
        privacy._cli(['purge', '--ticket-database', str(database)])


# --- audit ------------------------------------------------------------------------------------

def test_middleware_labels_ticket_routes_only():
    for path in (URL, URL + '/' + 'a' * 32, URL + '/x/approve', '/api/v1/tickets', '/api/v1/ticket-equipment'):
        assert operation(path) == 'maintenance'
    for path in ('/api/v1/ticket', '/api/v1/tickets-other', '/api/v1/ticket-draftsx', '/tickets'):
        assert operation(path) == 'unknown'


def test_each_ticket_call_writes_exactly_one_audit_row(env):
    calls = []

    def call(method, path, auth, body=None):
        start = len(audit_rows(env))
        response = env.client.request(method, path, headers=auth, json=body)
        written = audit_rows(env)[start:]
        assert written == [('maintenance', response.status_code)], (method, path, written)
        calls.append(response)
        return response

    auth = bearer(env)
    preview = call('POST', URL, auth, TICKET).json()
    path = f"{URL}/{preview['draft_id']}"
    call('GET', path, auth)
    call('PUT', path, auth, dict(expected_revision=9, ticket=TICKET))
    call('POST', URL, auth, TICKET | {'title': 'create_ticket without approval'})
    call('POST', URL, auth, {})
    call('POST', URL, {}, TICKET)
    call('POST', path + '/approve', auth, dict(displayed=preview, confirmed=True))
    call('POST', path + '/approve', auth, dict(displayed=preview, confirmed=True))
    call('DELETE', path, auth)
    call('GET', '/api/v1/tickets?equipment_id=SAN-LAB-2000', auth)
    call('GET', '/api/v1/ticket-equipment', auth)
    assert [r.status_code for r in calls] == [201, 200, 409, 422, 422, 401, 200, 200, 409, 200, 200]


# --- equipment list ------------------------------------------------------------------------------

def test_equipment_list_holds_only_what_the_user_may_create_on(env):
    change(env, "DELETE FROM permissions WHERE user_id='demo-tech-b' AND equipment_id='DEMO-GAZ-001' AND tool='create_ticket'")
    response = env.client.get('/api/v1/ticket-equipment', headers=bearer(env, 'bob'))
    assert response.status_code == 200 and response.json() == {'equipment': ['DEMO-GAZ-002', 'SAN-LAB-2000']}
    assert 'SAN-LAB-2000' in env.client.get('/api/v1/ticket-equipment', headers=bearer(env)).json()['equipment']
    change(env, "UPDATE principals SET active=0 WHERE user_id='demo-tech-b'")
    error(env.client.get('/api/v1/ticket-equipment', headers=bearer(env, 'bob')), 403, 'ACCESS_DENIED')
    error(env.client.get('/api/v1/ticket-equipment'), 401, 'AUTHENTICATION_REQUIRED')


def test_unavailable_ticket_storage_does_not_stop_the_rest_of_an_erasure(env, tmp_path):
    authority = tmp_path / 'authority-copy.json'
    authority.write_text(json.dumps({'subjects': {'alice': {'active': True}}}), encoding='utf-8')
    env.database.rename(env.database.with_suffix('.down'))
    with pytest.raises(Exception, match='STORAGE_UNAVAILABLE|MAINTENANCE_UNAVAILABLE'):
        erase_subject_data('alice', governance=env.gov, tickets=env.service, authority_file=authority)
    assert '"active": true' not in authority.read_text(encoding='utf-8')


def test_purge_command_without_governance_ignores_the_database_of_the_environment(env, tmp_path, monkeypatch):
    monkeypatch.setenv('MAINTIDOC_TICKET_DATABASE', str(env.database))
    assert privacy._cli(['purge', '--observability-dir', str(tmp_path)]) == 0
    with pytest.raises(SystemExit):
        privacy._cli(['purge', '--ticket-database', str(env.database)])
