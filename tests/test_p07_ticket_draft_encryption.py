"""P7-S4 P07: ticket drafts are encrypted at rest. TEST_ONLY fictional data."""
import json

from cryptography.fernet import Fernet
import pytest

from maintidoc.maintenance.contracts import MaintenanceError
from maintidoc.maintenance.creation import CreationService, SEALED_TITLE
from maintidoc.security.governance import Governance
from maintidoc.security.privacy import erase_subject_data, export_subject_data
from maintidoc.security.storage import StorageCodec
from maintidoc.security.tickets import TicketDrafts
from test_p7s3_ticket_http import TICKET, URL, approve, bearer, change, created_count, draft, env, put, rows  # noqa: F401
from test_security_identity import error, identity  # noqa: F401

SECRET = 'DEMO FICTIF phrase témoin 51c7'


def files(env):
    return b''.join(p.read_bytes() for p in env.database.parent.glob(env.database.name + '*'))


def clear(env, preview, text=SECRET):
    """A draft as P7-S3 stored it: readable title and description."""
    change(env, 'UPDATE drafts SET title=?,description=? WHERE id=?', ('Titre en clair', text, preview['draft_id']))


def test_draft_text_is_never_in_clear_on_disk_before_or_after_an_edit(env):
    preview = draft(env, title=SECRET + ' titre', description=SECRET)
    assert SECRET.encode() not in files(env)
    [(title, description)] = rows(env, 'SELECT title,description FROM drafts')
    assert title == SEALED_TITLE and description.startswith('fernet-v1:')
    assert env.client.get(f"{URL}/{preview['draft_id']}", headers=bearer(env)).json() == preview
    edited = put(env, preview, description=SECRET + ' modifié')
    assert edited.status_code == 200 and edited.json()['ticket']['description'] == SECRET + ' modifié'
    assert SECRET.encode() not in files(env)


def test_mcp_process_creates_the_approved_ticket_without_the_key(env, monkeypatch):
    from maintidoc.maintenance import client as mcp_client
    launches = []
    original = mcp_client.StdioServerParameters
    monkeypatch.setattr(mcp_client, 'StdioServerParameters', lambda **k: launches.append(k) or original(**k))
    preview = draft(env)
    created = approve(env, preview)
    assert created.status_code == 200 and created.json()['ticket']['description'] == TICKET['description']
    assert approve(env, preview).json()['replayed'] is True
    keys = [k.decode() for k in env.gov.codec.encryption_keys]
    assert launches and not any(key in json.dumps(launch) for launch in launches for key in keys)


def test_a_clear_draft_is_refused_on_every_route_and_never_shown(env):
    preview = draft(env)
    clear(env, preview)
    path = f"{URL}/{preview['draft_id']}"
    for response in (env.client.get(path, headers=bearer(env)), put(env, preview, title='Autre'), approve(env, preview)):
        error(response, 503, 'STORAGE_INVALID')
        assert SECRET not in response.text and 'Titre en clair' not in response.text
    assert created_count(env) == 0 and rows(env, 'SELECT count(*) FROM approvals') == [(0,)]


def test_export_marks_a_clear_draft_unreadable_and_erasure_still_removes_it(env):
    preview = draft(env)
    clear(env, preview)
    [item] = export_subject_data('alice', governance=env.gov, tickets=env.service)['ticket_drafts']
    assert item['ticket'] == '<unreadable>'
    assert erase_subject_data('alice', governance=env.gov, tickets=env.service)['ticket_drafts_deleted'] == 1
    assert SECRET.encode() not in files(env)


def test_envelopes_cannot_be_swapped_replayed_or_damaged(env):
    first, second = draft(env), draft(env, title='Second brouillon fictif')
    [(old,)] = rows(env, 'SELECT description FROM drafts WHERE id=?', (first['draft_id'],))
    path = f"{URL}/{first['draft_id']}"

    def refused(value):
        change(env, 'UPDATE drafts SET description=? WHERE id=?', (value, first['draft_id']))
        error(env.client.get(path, headers=bearer(env)), 503, 'STORAGE_INVALID')

    [(other,)] = rows(env, 'SELECT description FROM drafts WHERE id=?', (second['draft_id'],))
    refused(other)
    refused(old[:-4] + 'AAA=')
    change(env, 'UPDATE drafts SET description=? WHERE id=?', (old, first['draft_id']))
    assert put(env, first, title='Révision un').status_code == 200
    refused(old)  # The envelope of revision 0 does not open as revision 1.


def test_key_rotation_reads_old_drafts_and_a_removed_key_refuses_them(env, tmp_path):
    preview = draft(env)
    old = env.gov.codec.encryption_keys[0].decode()
    new = Fernet.generate_key().decode()
    rotated = CreationService(env.database, 'demo-tech', codec=StorageCodec(new + ',' + old))
    assert rotated.preview(preview['draft_id']).ticket.model_dump() == TICKET
    rotated.edit(preview['draft_id'], 0, TICKET | {'title': 'Après rotation'})
    only_new = CreationService(env.database, 'demo-tech', codec=StorageCodec(new))
    assert only_new.preview(preview['draft_id']).ticket.title == 'Après rotation'
    with pytest.raises(MaintenanceError, match='STORAGE_INVALID'):
        CreationService(env.database, 'demo-tech', codec=StorageCodec(old)).preview(preview['draft_id'])


def test_approved_hash_still_binds_the_content_of_a_sealed_draft(env):
    preview = draft(env)
    trusted = CreationService(env.database, 'demo-tech', codec=env.gov.codec)
    keyless = CreationService(env.database, 'demo-tech')
    token = trusted.approve(trusted.preview(preview['draft_id']), confirmed=True)
    for changed in ({'description': 'Jamais affiché'}, {'title': 'Autre'}, {'equipment_id': 'DEMO-GAZ-001'}):
        with pytest.raises(MaintenanceError, match='APPROVAL_INVALID'):
            keyless.create(TICKET | changed | {'approval_token': token})
    with pytest.raises(MaintenanceError, match='STORAGE_INVALID'):
        keyless.preview(preview['draft_id'])
    assert created_count(env) == 0
    assert keyless.create(TICKET | {'approval_token': token})['replayed'] is False
