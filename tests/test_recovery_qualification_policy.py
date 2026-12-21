"""The elevated policy applies only to an isolated qualification runtime."""
import json
import sqlite3
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from maintidoc.security.governance import Policy
from maintidoc.security.identity import SecurityError
from scripts.phase7.recovery.r1b_live_support import runtime_copy


def test_qualification_policy_isolated_and_defaults_unchanged(tmp_path):
    original = tmp_path / 'original'
    original.mkdir()
    session_db = original / 'web.sqlite3'
    maintenance_db = original / 'fictional.sqlite3'
    with sqlite3.connect(maintenance_db) as db:
        db.execute('CREATE TABLE fictional (value TEXT)')
        db.execute('INSERT INTO fictional VALUES (?)', ('fixture',))
    source = tmp_path / 'source.json'
    source.write_text(json.dumps({'MAINTIDOC_WEB_SESSION_DB': str(session_db),
                                  'MAINTIDOC_MCP_DATABASE': str(maintenance_db)}))
    run = tmp_path / 'run'
    target = run / 'private' / 'runtime.json'
    runtime_copy(source, target, run, [])
    effective = json.loads(target.read_text())
    policy = Policy.model_validate_json((run / 'private' / 'qualification-policy.json').read_text())
    assert policy.model_dump() == {**Policy().model_dump(), 'window_seconds': 3600,
                                   'requests': 240, 'models': 1920, 'gpu': 480, 'photos': 120}
    assert Policy().requests == 12 and Policy().models == 96
    assert effective['MAINTIDOC_GOVERNANCE_POLICY'].startswith(str(run))
    assert effective['MAINTIDOC_WEB_SESSION_DB'] != str(session_db)
    assert effective['MAINTIDOC_MCP_DATABASE'] != str(maintenance_db)
    assert effective['MAINTIDOC_OBSERVABILITY_MODE'] == 'local'
    with sqlite3.connect(effective['MAINTIDOC_MCP_DATABASE']) as db:
        assert db.execute('SELECT value FROM fictional').fetchone() == ('fixture',)
    with pytest.raises(SystemExit):
        runtime_copy(source, run / 'other.json', run, ['MAINTIDOC_WEB_SESSION_DB=shared.sqlite3'])


def test_normal_quota_still_enforced(tmp_path):
    from maintidoc.security.governance import Governance
    governance = Governance(tmp_path / 'normal', Fernet.generate_key().decode(), Policy())
    for _ in range(Policy().requests):
        governance.reserve('fictional-user', 'requests')
    with pytest.raises(SecurityError) as error:
        governance.reserve('fictional-user', 'requests')
    assert error.value.code == 'USER_QUOTA_EXCEEDED'


def test_preserve_quota_keeps_existing_ledger_and_normal_limits(tmp_path):
    from maintidoc.security.governance import Governance

    source = tmp_path / 'runtime.json'
    session_db = tmp_path / 'web.sqlite3'
    source.write_text(json.dumps({'MAINTIDOC_WEB_SESSION_DB': str(session_db)}))
    run = tmp_path / 'run'
    target = run / 'private' / 'runtime.json'
    key = Fernet.generate_key().decode()
    governor = Governance(tmp_path / 'governance-v3', key)
    governor.reserve('reader', 'requests', Policy().requests)

    runtime_copy(source, target, run, [], preserve_quota=True)

    effective = json.loads(target.read_text())
    assert 'MAINTIDOC_GOVERNANCE_POLICY' not in effective
    runtime_ledger = Path(effective['MAINTIDOC_WEB_SESSION_DB']).parent / 'governance-v3'
    with pytest.raises(SecurityError, match='USER_QUOTA_EXCEEDED'):
        Governance(runtime_ledger, key).reserve('reader', 'requests')
