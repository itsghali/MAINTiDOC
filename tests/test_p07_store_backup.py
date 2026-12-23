"""P7-S4 backup tool without Docker. The real check is scripts/phase7/restore_drill.py."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/phase7'))
import store_backup as tool  # noqa: E402

PROJECT = 'maintidoc-s4-p07drill-test'
NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)


def saved(root, age_hours, project=PROJECT):
    created = NOW - timedelta(hours=age_hours)
    folder = root / f"{project}-{created.strftime('%Y%m%dT%H%M%SZ')}"
    folder.mkdir(parents=True)
    volumes = {}
    for role in tool.VOLUMES:
        (folder / f'{role}.tar.gz').write_bytes(role.encode())
        volumes[role] = dict(sha256=hashlib.sha256(role.encode()).hexdigest(), fingerprint='f')
    (folder / 'manifest.json').write_text(json.dumps(dict(schema=1, project=project, created=created.isoformat(), volumes=volumes)))
    return folder, hashlib.sha256((folder / 'manifest.json').read_bytes()).hexdigest()


@pytest.fixture
def docker(monkeypatch):
    """Record docker calls; ``present`` lists the volumes that already exist."""
    state = dict(calls=[], present=set())
    monkeypatch.setattr(tool, 'exists', lambda name: name in state['present'])
    monkeypatch.setattr(tool, 'docker', lambda *a, **k: state['calls'].append(a))
    monkeypatch.setattr(tool, 'output', lambda *a: state.get('output', lambda *x: 'f')(*a))
    return state


@pytest.mark.parametrize('path', ['C:/backup', 'D:/backup', 'c:/backup'])
@pytest.mark.skipif(sys.platform != 'win32', reason='drive letters')
def test_real_projects_never_go_to_the_two_unsuitable_disks(path):
    with pytest.raises(SystemExit):
        tool.checked_destination(path, 'maintidoc-ui-local')
    assert tool.checked_destination(path, PROJECT)


@pytest.mark.parametrize('name', ['marketpulse', 'maintidoc-x;rm', 'maintidoc-../x', '', 'maintidoc-X'])
def test_only_maintidoc_project_names(name):
    with pytest.raises(SystemExit):
        tool.checked_project(name)


@pytest.mark.parametrize('changed', ['manifest.json', 'pgdata.tar.gz', 'objects.tar.gz', 'vectors.tar.gz'])
def test_a_changed_backup_is_refused_before_any_volume_is_created(tmp_path, docker, changed):
    folder, sha = saved(tmp_path, 1)
    with (folder / changed).open('ab') as target:
        target.write(b' ')
    with pytest.raises(SystemExit):
        tool.restore(folder, sha, PROJECT)
    assert docker['calls'] == []


@pytest.mark.parametrize('role', tool.VOLUMES)
def test_restore_never_writes_to_an_existing_volume(tmp_path, docker, role):
    folder, sha = saved(tmp_path, 1)
    docker['present'] = {f'{PROJECT}_{role}'}
    with pytest.raises(SystemExit):
        tool.restore(folder, sha, PROJECT)
    assert docker['calls'] == []


def test_restored_content_is_compared_with_the_source(tmp_path, docker):
    folder, sha = saved(tmp_path, 1)
    assert set(tool.restore(folder, sha, PROJECT)) == set(tool.VOLUMES)
    docker['output'] = lambda *a: 'other'
    with pytest.raises(RuntimeError):
        tool.restore(folder, sha, PROJECT + '2')


def test_containers_start_again_when_the_archive_fails(tmp_path, docker, monkeypatch):
    docker['present'] = {f'{PROJECT}_{role}' for role in tool.VOLUMES}
    docker['output'] = lambda *a: 'abc' if a[0] == 'ps' else '1'

    def broken(*_):
        raise subprocess.CalledProcessError(1, 'tar')
    monkeypatch.setattr(tool, 'write_archive', broken)
    with pytest.raises(subprocess.CalledProcessError):
        tool.backup(PROJECT, tmp_path)
    assert [call[0] for call in docker['calls']] == ['stop', 'start']
    assert list(tmp_path.iterdir()) == []  # No unencrypted leftover, nothing offered as a backup.


def test_status_applies_the_24_hour_objective(tmp_path):
    assert tool.status(PROJECT, tmp_path, NOW)['within_rpo'] is False
    saved(tmp_path, 25)
    assert tool.status(PROJECT, tmp_path, NOW)['within_rpo'] is False
    saved(tmp_path, 23)
    assert tool.status(PROJECT, tmp_path, NOW) | {'latest': None} == dict(
        project=PROJECT, latest=None, age_hours=23.0, within_rpo=True)


def test_expiry_lists_first_and_keeps_the_newest_and_other_projects(tmp_path):
    old, middle, newest = (saved(tmp_path, h)[0] for h in (24 * 50, 24 * 40, 24 * 35))
    other, _ = saved(tmp_path, 24 * 90, project=PROJECT + '-b')
    assert tool.expire(PROJECT, tmp_path, 30, now=NOW) == [old, middle] and old.exists()
    assert tool.expire(PROJECT, tmp_path, 30, execute=True, now=NOW) == [old, middle]
    assert not old.exists() and not middle.exists() and newest.exists() and other.exists()


def test_expiry_also_removes_old_interrupted_backups(tmp_path):
    newest = saved(tmp_path, 24)[0]
    old, recent, other = (saved(tmp_path, h, project=p)[0] for h, p in (
        (24 * 40, PROJECT), (24 * 2, PROJECT), (24 * 40, PROJECT + '-b')))
    for folder in (old, recent, other):
        (folder / 'manifest.json').unlink()
    (tmp_path / f'{PROJECT}-notes').mkdir()
    assert tool.expire(PROJECT, tmp_path, 30, now=NOW) == [old] and old.exists()
    assert tool.expire(PROJECT, tmp_path, 30, execute=True, now=NOW) == [old]
    assert not old.exists() and newest.exists() and recent.exists() and other.exists()


@pytest.mark.parametrize('code,error,expected', [
    (0, '', True), (1, 'Error response from daemon: get x: no such volume', False),
    (1, 'error during connect: the docker daemon is not running', None)])
def test_a_docker_error_is_not_an_absent_volume(monkeypatch, code, error, expected):
    monkeypatch.setattr(tool.subprocess, 'run', lambda *a, **k: subprocess.CompletedProcess(a, code, '', error))
    if expected is None:
        with pytest.raises(RuntimeError):
            tool.exists('maintidoc-x_pgdata')
    else:
        assert tool.exists('maintidoc-x_pgdata') is expected


def test_restore_checks_that_the_new_volume_is_empty_before_it_extracts(tmp_path, docker):
    folder, sha = saved(tmp_path, 1)
    tool.restore(folder, sha, PROJECT)
    commands = [call[-1] for call in docker['calls'] if call[0] == 'run']
    assert len(commands) == 3 and all(c.startswith('[ -z "$(ls -A /v)" ] && tar ') for c in commands)


@pytest.mark.skipif(shutil.which('powershell') is None, reason='Windows PowerShell')
@pytest.mark.parametrize('excluded,copied', [("@('private')", ['a.txt', 'private.txt']),
                                             ('@()', ['a.txt', 'k.txt', 'private.txt'])])
def test_local_backup_leaves_private_runtime_folders_out(tmp_path, excluded, copied):
    source = tmp_path / 'data'
    (source / 'run/private/deep').mkdir(parents=True)
    (source / 'run/a.txt').write_text('a')
    (source / 'run/private.txt').write_text('p')
    (source / 'run/private/deep/k.txt').write_text('k')
    script = (ROOT / 'scripts/ops/Backup-LocalState.ps1').read_text(encoding='utf-8')
    function = script[script.index('function Copy-AndVerifyTree'):script.index('# --- Discover Docker volumes')]
    command = (f"Set-StrictMode -Version Latest; $ErrorActionPreference='Stop'; $isSimulation=$false\n{function}\n"
               f"(Copy-AndVerifyTree -SourceDir '{source}' -DestDir '{tmp_path / 'out'}' "
               f"-ManifestPath '{tmp_path / 'm.tsv'}' -ExcludeDirs {excluded}).status")
    result = subprocess.run(['powershell', '-NoProfile', '-Command', command], capture_output=True, text=True, timeout=60)
    assert result.stdout.strip().endswith('VERIFIED'), result.stderr
    assert sorted(p.name for p in (tmp_path / 'out').rglob('*.txt')) == copied
    assert ('k.txt' in (tmp_path / 'm.tsv').read_text(encoding='utf-8-sig')) is ('k.txt' in copied)
