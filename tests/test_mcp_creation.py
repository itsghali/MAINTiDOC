"""P4-S2 fictional tests. Approval gestures below are TEST_ONLY, never a real user."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import hashlib
import json
import sqlite3

import anyio
import pytest

from maintidoc.maintenance.client import connect, create_ticket
from maintidoc.maintenance.contracts import MaintenanceError
from maintidoc.maintenance.creation import CreationService, initialize_creation_demo

PAYLOAD = dict(equipment_id='DEMO-E1', title='  Revue fictive électricité  ', description='DEMO FICTIF\r\n18–32 V, revue documentaire uniquement.')


@pytest.fixture
def setup(tmp_path):
    db = tmp_path / 's2.sqlite3'
    initialize_creation_demo(db)
    return db, CreationService(db, 'demo-tech')


def change(path, sql, args=()):
    with closing(sqlite3.connect(path)) as db:
        db.execute(sql, args)
        db.commit()


def count(path, table):
    with closing(sqlite3.connect(path)) as db:
        return db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]


def approved(service):
    preview = service.prepare(PAYLOAD)
    return preview, service.approve(preview, confirmed=True)


def arguments(token, **changes):
    return dict(PAYLOAD, approval_token=token) | changes


def test_real_stdio_three_exact_tools_and_restart_idempotence(setup):
    path, service = setup
    preview, token = approved(service)
    async def scenario():
        async with connect(path, enable_creation=True) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}
            assert set(tools) == {'get_equipment_history', 'get_open_tickets', 'create_ticket'}
            schema = tools['create_ticket'].input_schema
            assert set(schema['properties']) == {'equipment_id', 'title', 'description', 'approval_token'}
            assert set(schema['required']) == set(schema['properties'])
            assert schema['additionalProperties'] is False
            assert not tools['create_ticket'].annotations.read_only_hint
            first = await create_ticket(client, **arguments(token))
            assert first['demo_fictional'] and not first['replayed']
        async with connect(path, enable_creation=True) as client:
            second = await create_ticket(client, **arguments(token))
            assert second['replayed'] and second['ticket'] == first['ticket']
    anyio.run(scenario)
    assert count(path, 'tickets') == 3 and count(path, 'creation_receipts') == 1
    assert service.preview(preview.draft_id).ticket.model_dump() == PAYLOAD


@pytest.mark.parametrize('confirmed', [False, None, 1, 'yes'])
def test_no_token_without_explicit_gesture(setup, confirmed):
    path, service = setup
    preview = service.prepare(PAYLOAD)
    with pytest.raises(MaintenanceError, match='APPROVAL_REQUIRED'):
        service.approve(preview, confirmed=confirmed)
    assert count(path, 'approvals') == 0 and count(path, 'tickets') == 2


@pytest.mark.parametrize('field,value', [('equipment_id','DEMO-EMPTY'), ('title','altered'), ('description', PAYLOAD['description']+' ')])
def test_exact_content_alteration_rejected(setup, field, value):
    path, service = setup
    preview, token = approved(service)
    with pytest.raises(MaintenanceError, match='APPROVAL_INVALID'):
        service.create(arguments(token, **{field:value}))
    assert count(path, 'tickets') == 2


def test_cross_user_token_rejected_even_with_creation_permission(setup):
    path, service = setup
    change(path, 'INSERT INTO permissions VALUES (?,?,?)', ('demo-denied','DEMO-E1','create_ticket'))
    _, token = approved(service)
    with pytest.raises(MaintenanceError, match='APPROVAL_INVALID'):
        CreationService(path,'demo-denied').create(arguments(token))


@pytest.mark.parametrize('args', [arguments('forged'), arguments(''), arguments('x', user_id='demo-tech'), arguments('x', title=12)])
def test_invalid_or_forged_token(setup, args):
    path, service = setup
    with pytest.raises(MaintenanceError):
        service.create(args)
    assert count(path,'tickets') == 2


def test_expiry_before_creation_and_reapproval(setup):
    path, _ = setup
    now = [1000.0]
    service = CreationService(path,'demo-tech',clock=lambda:now[0])
    preview, token = approved(service)
    now[0] = 1300.0
    with pytest.raises(MaintenanceError, match='APPROVAL_EXPIRED'):
        service.create(arguments(token))
    token2 = service.approve(service.preview(preview.draft_id), confirmed=True)
    assert service.create(arguments(token2))['replayed'] is False


def test_expired_completed_retry_returns_same_without_new_effect(setup):
    path, _ = setup
    now=[1000.0]
    service=CreationService(path,'demo-tech',clock=lambda:now[0])
    _,token=approved(service)
    first=service.create(arguments(token));now[0]=1600
    again=service.create(arguments(token))
    assert again['ticket']==first['ticket'] and again['replayed']
    assert count(path,'tickets')==3


def test_edit_and_revert_still_require_new_approval(setup):
    path, service=setup
    preview,token=approved(service)
    changed=service.edit(preview.draft_id,0,dict(PAYLOAD,title='changed'))
    restored=service.edit(preview.draft_id,1,PAYLOAD)
    assert changed.revision==1 and restored.revision==2
    with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):
        service.create(arguments(token))
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):
        service.approve(preview,confirmed=True)
    assert service.create(arguments(service.approve(restored,confirmed=True)))['replayed'] is False


def test_modified_preview_and_stale_edit_refused(setup):
    _,service=setup
    preview=service.prepare(PAYLOAD)
    forged=preview.model_copy(deep=True);forged.ticket.title='invisible change'
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):
        service.approve(forged,confirmed=True)
    service.edit(preview.draft_id,0,PAYLOAD)
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):
        service.edit(preview.draft_id,0,PAYLOAD)


def test_reapproval_rotates_and_revocation_refuses(setup):
    _,service=setup
    preview,token=approved(service)
    token2=service.approve(preview,confirmed=True)
    assert token2!=token
    with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):service.create(arguments(token))
    service.revoke(preview.draft_id)
    with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):service.create(arguments(token2))


def test_rights_revoked_then_restored_do_not_resurrect_token(setup):
    path,service=setup
    preview,token=approved(service)
    change(path,"DELETE FROM permissions WHERE user_id='demo-tech' AND tool='create_ticket'")
    with pytest.raises(MaintenanceError,match='ACCESS_DENIED'):service.create(arguments(token))
    change(path,'INSERT INTO permissions VALUES (?,?,?)',('demo-tech','DEMO-E1','create_ticket'))
    with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):service.create(arguments(token))
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):service.approve(preview,confirmed=True)
    current=service.preview(preview.draft_id)
    service.create(arguments(service.approve(current,confirmed=True)))


def test_disabled_restored_user_and_replay_rights_rechecked(setup):
    path,service=setup
    _,token=approved(service);service.create(arguments(token))
    change(path,"UPDATE principals SET active=0 WHERE user_id='demo-tech'")
    with pytest.raises(MaintenanceError,match='ACCESS_DENIED'):service.create(arguments(token))
    change(path,"UPDATE principals SET active=1 WHERE user_id='demo-tech'")
    with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):service.create(arguments(token))


def test_concurrent_duplicate_requests_create_one_ticket(setup):
    path,service=setup
    _,token=approved(service)
    def call(_):return CreationService(path,'demo-tech').create(arguments(token))
    with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(call,range(8)))
    assert len({r['ticket']['ticket_id'] for r in results})==1
    assert sum(not r['replayed'] for r in results)==1
    assert count(path,'tickets')==3 and count(path,'creation_receipts')==1


def test_transaction_failure_rolls_back_ticket_and_receipt(setup):
    path,service=setup
    _,token=approved(service)
    change(path,"CREATE TRIGGER fail_receipt BEFORE INSERT ON creation_receipts BEGIN SELECT RAISE(ABORT,'TEST_ONLY'); END")
    with pytest.raises(MaintenanceError,match='STORAGE_UNAVAILABLE'):service.create(arguments(token))
    assert count(path,'tickets')==2 and count(path,'creation_receipts')==0
    change(path,'DROP TRIGGER fail_receipt')
    assert not service.create(arguments(token))['replayed']


def test_token_hash_only_and_completed_draft_locked(setup):
    path,service=setup
    preview,token=approved(service)
    assert token.encode() not in path.read_bytes()
    with closing(sqlite3.connect(path)) as db:
        assert db.execute('SELECT token_sha FROM approvals').fetchone()[0]==hashlib.sha256(token.encode()).hexdigest()
    service.create(arguments(token))
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):service.edit(preview.draft_id,0,PAYLOAD)
    with pytest.raises(MaintenanceError,match='DRAFT_CONFLICT'):service.approve(preview,confirmed=True)


def test_missing_storage_never_created(tmp_path):
    path=tmp_path/'missing.sqlite'
    with pytest.raises(MaintenanceError,match='STORAGE_UNAVAILABLE'):
        CreationService(path,'demo-tech').create(arguments('x'))
    assert not path.exists()


def test_receipt_or_ticket_tampering_fails_closed(setup):
    path,service=setup
    _,token=approved(service);created=service.create(arguments(token))
    change(path,'UPDATE tickets SET title=? WHERE ticket_id=?',('changed',created['ticket']['ticket_id']))
    with pytest.raises(MaintenanceError,match='STORAGE_INVALID'):service.create(arguments(token))


def test_mcp_cannot_issue_approval_and_unapproved_creation_refused(setup):
    path,_=setup
    async def scenario():
        async with connect(path,enable_creation=True) as client:
            result=await client.call_tool('approve',{})
            assert result.is_error
            with pytest.raises(MaintenanceError,match='APPROVAL_INVALID'):
                await create_ticket(client,**arguments('forged'))
    anyio.run(scenario)
    assert count(path,'tickets')==2


@pytest.mark.parametrize('field,value',[('title','  '),('description','\n'),('title','x'*251),('description','x'*4001)])
def test_invalid_draft_refused_before_storage(setup,field,value):
    path,service=setup
    with pytest.raises(MaintenanceError,match='INVALID_ARGUMENTS'):service.prepare(PAYLOAD|{field:value})
    assert count(path,'drafts')==0
