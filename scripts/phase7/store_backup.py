"""Cold backup and restore of one document-store project (PostgreSQL, MinIO, Qdrant volumes).

    python scripts/phase7/store_backup.py backup  --project maintidoc-ui-local --destination E:/maintidoc-stores
    python scripts/phase7/store_backup.py restore --backup <folder> --manifest-sha256 <hash> --project <new project>
    python scripts/phase7/store_backup.py status  --project maintidoc-ui-local --destination E:/maintidoc-stores
    python scripts/phase7/store_backup.py expire  --project ... --destination ... --days 30 [--execute]

`backup` stops the running containers of the project, archives the three volumes and starts them again.
`restore` only writes to volumes that do not exist yet. Not in a backup: `.env.s1` and the encryption keys
(keep them apart, a restore needs the same `.env.s1`), and web sessions, photos and ticket drafts, whose
one-hour retention (P5-S5) a backup must not extend. The archives are not encrypted: use an encrypted disk.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

# The pinned Qdrant image is always present with these stores and has GNU tar: Qdrant files are sparse, and
# without -S a restore would write their holes to disk (about ten times the size).
IMAGE = 'qdrant/qdrant@sha256:9bfc89f9914fc14876a88c05270685921a55b8877b254a98bcc1cc2f0a424cd2'
VOLUMES = ('pgdata', 'objects', 'vectors')
DRILL = 'maintidoc-s4-p07drill'  # Isolated test projects may be archived on C:.
RPO = timedelta(hours=24)  # Owner decision, P7-S4.
MARGIN = 1024 ** 3
# Contents, then owner, mode and path of every entry.
FINGERPRINT = ("cd /v && { find . -type f -print0 | sort -z | xargs -0 -r sha256sum; "
               "find . -exec stat -c '%u:%g %a %F %n' {} + | sort; } | sha256sum | cut -d' ' -f1")


def docker(*arguments, **options):
    return subprocess.run(['docker', *arguments], check=True, **options)


def output(*arguments):
    return docker(*arguments, capture_output=True, text=True).stdout.strip()


def in_volume(volume, command, *, write=False):
    return ('run', '--rm', '-i', '--network', 'none', '--user', '0', '--entrypoint', 'bash', '-v',
            f"{volume}:/v{'' if write else ':ro'}", IMAGE, '-o', 'pipefail', '-c', command)


def exists(volume):
    result = subprocess.run(['docker', 'volume', 'inspect', volume], capture_output=True, text=True)
    if result.returncode and 'no such volume' not in result.stderr.lower():
        raise RuntimeError(f'Docker cannot tell whether {volume} exists')  # Never read as "absent".
    return result.returncode == 0


def checked_project(name):
    if not re.fullmatch(r'maintidoc-[a-z0-9-]{1,60}', name):
        raise SystemExit('Not a MAINTiDOC project name')
    return name


def checked_destination(path, project):
    path = Path(path).resolve()
    if path.drive.upper() in {'C:', 'D:'} and not project.startswith(DRILL):
        raise SystemExit('Use a separate healthy disk, not C: or D:')
    return path


def write_archive(volume, path):
    with path.open('xb') as raw:
        docker(*in_volume(volume, 'tar -C /v --numeric-owner -Scf - . | gzip -1'), stdout=raw)
    return file_sha256(path)


def file_sha256(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def backup(project, destination):
    destination = checked_destination(destination, checked_project(project))
    names = {role: f'{project}_{role}' for role in VOLUMES}
    if missing := [name for name in names.values() if not exists(name)]:
        raise SystemExit(f'Volumes not found: {missing}')
    sizes = {role: int(output(*in_volume(name, 'du -sk /v | cut -f1'))) * 1024 for role, name in names.items()}
    destination.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(destination).free < sum(sizes.values()) + MARGIN:
        raise SystemExit('Not enough free space at the destination')
    created = datetime.now(timezone.utc)
    folder = destination / f"{project}-{created.strftime('%Y%m%dT%H%M%SZ')}"
    folder.mkdir()
    # Every container that uses these volumes, not only those of this Compose project.
    users = sorted({c for name in names.values() for c in output('ps', '-q', '--filter', f'volume={name}').split()})
    volumes = {}
    try:
        if users:
            docker('stop', '-t', '60', *users, capture_output=True)
        for role, name in names.items():
            volumes[role] = dict(file=f'{role}.tar.gz', bytes=sizes[role], fingerprint=output(*in_volume(name, FINGERPRINT)),
                                 sha256=write_archive(name, folder / f'{role}.tar.gz'))
    except BaseException:
        shutil.rmtree(folder)  # Created above: no unencrypted partial archive stays behind.
        raise
    finally:
        if users:
            docker('start', *users, capture_output=True)
    manifest = folder / 'manifest.json'
    # Written last: a folder without a manifest is an interrupted backup.
    manifest.write_text(json.dumps(dict(schema=1, project=project, created=created.isoformat(), volumes=volumes,
                                        finished=datetime.now(timezone.utc).isoformat()), indent=2), encoding='utf-8')
    return folder, hashlib.sha256(manifest.read_bytes()).hexdigest()


def verify(folder, manifest_sha256):
    raw = (Path(folder) / 'manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest_sha256:
        raise SystemExit('Backup refused: manifest changed')
    manifest = json.loads(raw)
    if manifest['schema'] != 1 or set(manifest['volumes']) != set(VOLUMES):
        raise SystemExit('Backup refused: unknown content')
    for role, item in manifest['volumes'].items():
        if file_sha256(Path(folder) / f'{role}.tar.gz') != item['sha256']:
            raise SystemExit(f'Backup refused: {role} archive changed')
    return manifest


def restore(folder, manifest_sha256, project):
    manifest = verify(folder, manifest_sha256)
    names = {role: f'{checked_project(project)}_{role}' for role in VOLUMES}
    if present := [name for name in names.values() if exists(name)]:
        raise SystemExit(f'Nothing written, these volumes already exist: {present}')
    for role, name in names.items():
        docker('volume', 'create', '--label', f'com.docker.compose.project={project}',
               '--label', f'com.docker.compose.volume={role}', name, capture_output=True)
        with (Path(folder) / f'{role}.tar.gz').open('rb') as packed:
            # `volume create` also succeeds on a volume that appeared meanwhile: only an empty one is written to.
            docker(*in_volume(name, '[ -z "$(ls -A /v)" ] && tar -C /v --numeric-owner -xpzf -', write=True), stdin=packed)
        if output(*in_volume(name, FINGERPRINT)) != manifest['volumes'][role]['fingerprint']:
            raise RuntimeError(f'Restored content differs: {name}')
    return names


def backups(project, destination):
    """Complete backups of one project, oldest first."""
    found = []
    for path in Path(destination).glob(f'{checked_project(project)}-*/manifest.json'):
        manifest = json.loads(path.read_text(encoding='utf-8'))
        if manifest['project'] == project:
            found.append((datetime.fromisoformat(manifest['created']), path.parent))
    return sorted(found)


def status(project, destination, now=None):
    found = backups(project, destination)
    age = (now or datetime.now(timezone.utc)) - found[-1][0] if found else None
    return dict(project=project, latest=str(found[-1][1]) if found else None,
                age_hours=round(age.total_seconds() / 3600, 1) if found else None, within_rpo=bool(found) and age <= RPO)


def expire(project, destination, days, *, execute=False, now=None):
    """Old copies still hold documents erased or revoked since. The newest complete backup always stays."""
    limit = (now or datetime.now(timezone.utc)) - timedelta(days=days)
    expired = [folder for created, folder in backups(project, destination)[:-1] if created < limit]
    for folder in sorted(Path(destination).glob(f'{project}-*')):  # Interrupted backups hold documents too.
        stamp = re.fullmatch(r'\d{8}T\d{6}Z', folder.name.removeprefix(project + '-'))
        if stamp and not (folder / 'manifest.json').exists() \
                and datetime.strptime(stamp[0], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc) < limit:
            expired.append(folder)
    for folder in expired if execute else ():
        shutil.rmtree(folder)
    return expired


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('backup', 'restore', 'status', 'expire'))
    parser.add_argument('--project', required=True)
    parser.add_argument('--destination', type=Path)
    parser.add_argument('--backup', type=Path)
    parser.add_argument('--manifest-sha256')
    parser.add_argument('--days', type=int)
    parser.add_argument('--execute', action='store_true')
    a = parser.parse_args()
    if a.action == 'restore':
        if not (a.backup and a.manifest_sha256):
            parser.error('restore needs --backup and --manifest-sha256')
        print('Restored:', ', '.join(restore(a.backup, a.manifest_sha256, a.project).values()))
        return 0
    if not a.destination:
        parser.error('--destination is required')
    if a.action == 'backup':
        folder, sha = backup(a.project, a.destination)
        print(f'Backup: {folder}\nManifest SHA-256 (keep it elsewhere): {sha}')
        return 0
    if a.action == 'status':
        result = status(a.project, a.destination)
        print(json.dumps(result, indent=2))
        return not result['within_rpo']
    if a.days is None or a.days < 1:
        parser.error('expire needs --days >= 1')
    for folder in expire(a.project, a.destination, a.days, execute=a.execute):
        print('Deleted' if a.execute else 'Would delete', folder)
    return 0


if __name__ == '__main__':
    sys.exit(main())
