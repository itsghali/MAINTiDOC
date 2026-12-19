"""R-06 regression tests: safe default execute=False on erase, FileLock on authority.json, export minimization, admin quota."""
import inspect
import json
from pathlib import Path
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

from test_security_identity import identity, headers
from maintidoc.security.api import create_app
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.privacy import erase_subject_data, export_subject_data


def _bob_headers(identity):
    return {'Authorization': 'Bearer ' + identity['token'](
        sub='bob', groups=['b'], realm_access={'roles': ['responsable_maintenance']}
    )}


def test_r06_admin_privacy_erase_defaults_to_dry_run(identity, tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())
    gov.reserve('target_user', 'requests')
    app = create_app(
        identity['settings'],
        governance=gov,
        privacy_admins=frozenset({'bob'}),
    )
    with TestClient(app) as client:
        r = client.post('/api/v1/admin/privacy/erase/target_user', headers=_bob_headers(identity))
        assert r.status_code == 200
        body = r.json()
        assert body['dry_run'] is True
    # Target user must NOT be erased when execute is omitted.
    gov.assert_not_erased('target_user')


def test_r06_admin_privacy_endpoints_enforce_request_quota(identity, tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy(requests=1))
    app = create_app(
        identity['settings'],
        governance=gov,
        privacy_admins=frozenset({'bob'}),
    )
    with TestClient(app) as client:
        assert client.get('/api/v1/admin/privacy/export/other', headers=_bob_headers(identity)).status_code == 200
        assert client.get('/api/v1/admin/privacy/export/other', headers=_bob_headers(identity)).status_code == 429


def test_r06_erase_subject_data_locks_authority_file():
    src = inspect.getsource(erase_subject_data)
    assert 'FileLock(' in src


def test_r06_export_minimizes_decoded_payload(tmp_path):
    gov = Governance(tmp_path / 'gov', Fernet.generate_key().decode(), Policy())
    sid = 'sess-r06-0001'
    owner_key = gov.store.owner_key('alice')
    payload = {'question': 'Contact me at alice@example.com or +212 6 12 34 56 78'}
    sealed = gov.store.encode(payload)
    with gov.store.transaction() as conn:
        conn.execute(
            'INSERT INTO sessions(id, owner, document_sha, status, revision, model_calls, mcp_calls, runtime_stamp, payload, payload_sha) '
            'VALUES (?,?,?,?,?,?,?,?,?,?)',
            (sid, owner_key, 'a' * 64, 'completed', 1, 0, 0, 'stamp', sealed, 'b' * 64),
        )
    exported = export_subject_data('alice', governance=gov)
    out = json.dumps(exported['documentary_sessions'][0]['payload'])
    assert 'alice@example.com' not in out
    assert '6 12 34 56 78' not in out
    assert '[EMAIL_RETIRE]' in out
    assert '[TELEPHONE_RETIRE]' in out
