"""P5-S5 privacy mechanisms: retention purge (dry-run default) and admin DSAR export/erasure."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

from .identity import SecurityError, read_json

log = logging.getLogger('maintidoc.security.privacy')

OUT_OF_SCOPE_PATTERNS = (
    'data/phase1',
    'data/phase2',
    'data/phase3',
    'data/phase4',
    'data/phase5/s1',
    'data/phase5/s2',
    'data/phase5/s3',
    'data/phase5/s4',
    'data/phase5/phase5-delivery-approval.json',
    'data/phase6',
    'data/consolidation',
    'data/presentation',
    'data/benchmarks',
)


def is_protected_evidence_path(path: Path) -> bool:
    """Return True if path points to historical evidence or Streamlit archives."""
    normalized = path.resolve().as_posix().lower()
    for marker in OUT_OF_SCOPE_PATTERNS:
        if f'/{marker}' in normalized or normalized.endswith(marker):
            return True
    name = path.name.lower()
    if name in {'review.json', 'human-approval.json', 'closure-approval.json'}:
        return True
    if name.endswith('-delivery-approval.json'):
        return True
    return False


def _wal_checkpoint(db_path: Path) -> None:
    if not db_path.exists():
        return
    conn = sqlite3.connect(db_path, timeout=5)
    try:
        conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    except sqlite3.Error:
        pass
    finally:
        conn.close()


def _validate_subject_id(subject_id: str) -> str:
    if not isinstance(subject_id, str) or not subject_id.strip() or len(subject_id) > 256:
        raise SecurityError('INVALID_ARGUMENTS', 422)
    return subject_id


def purge_runtime(
    *,
    governance=None,
    photos=None,
    sessions=None,
    conversations=None,
    tickets=None,
    observability_dir: Path | None = None,
    observability_retention_seconds: int = 86400,
    now: int | None = None,
    dry_run: bool = True,
) -> dict:
    """Inspect or purge expired runtime records across application-owned surfaces.

    Defaults to ``dry_run=True`` so nothing is deleted unless explicitly requested.
    Never touches historical phase proofs, Streamlit archives, or backups.
    """
    cutoff_now = int(time.time()) if now is None else int(now)
    surfaces: dict[str, dict[str, int]] = {}

    if governance is not None:
        audit_cutoff = cutoff_now - governance.policy.audit_seconds
        with governance.db() as conn:
            has_jobs = bool(
                conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
            )
            eligible_jobs = (
                conn.execute('SELECT count(*) FROM jobs WHERE expires<=?', (cutoff_now,)).fetchone()[0]
                if has_jobs
                else 0
            )
            eligible_audit = conn.execute('SELECT count(*) FROM audit WHERE ts<=?', (audit_cutoff,)).fetchone()[0]
            eligible_usage = conn.execute(
                'SELECT count(*) FROM usage WHERE (window+1)*?<=?',
                (governance.policy.window_seconds, audit_cutoff),
            ).fetchone()[0]
            eligible_res = conn.execute(
                'SELECT count(*) FROM reservations WHERE expires<=?', (cutoff_now,)
            ).fetchone()[0]

            deleted_jobs = deleted_audit = deleted_usage = deleted_res = 0
            if not dry_run:
                if has_jobs:
                    deleted_jobs = conn.execute('DELETE FROM jobs WHERE expires<=?', (cutoff_now,)).rowcount
                deleted_audit = conn.execute('DELETE FROM audit WHERE ts<=?', (audit_cutoff,)).rowcount
                deleted_usage = conn.execute(
                    'DELETE FROM usage WHERE (window+1)*?<=?',
                    (governance.policy.window_seconds, audit_cutoff),
                ).rowcount
                deleted_res = conn.execute('DELETE FROM reservations WHERE expires<=?', (cutoff_now,)).rowcount

        surfaces['governance_jobs'] = {'eligible': eligible_jobs, 'deleted': deleted_jobs}
        surfaces['governance_audit'] = {'eligible': eligible_audit, 'deleted': deleted_audit}
        surfaces['governance_usage'] = {'eligible': eligible_usage, 'deleted': deleted_usage}
        surfaces['governance_reservations'] = {'eligible': eligible_res, 'deleted': deleted_res}

        store = governance.store
        with store.transaction() as conn:
            has_expiry = bool(
                conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='private_expiry'").fetchone()
            )
            eligible_sessions = (
                conn.execute('SELECT count(*) FROM private_expiry WHERE expires<=?', (cutoff_now,)).fetchone()[0]
                if has_expiry
                else 0
            )
        deleted_sessions = 0
        if not dry_run and has_expiry:
            deleted_sessions = store.purge_expired(cutoff_now)
            _wal_checkpoint(store.path)
            for lock_file in store.root.glob('*.lock'):
                sid = lock_file.stem
                if re.fullmatch(r'[0-9a-f]{32}', sid):
                    with store.transaction() as conn:
                        exists = conn.execute('SELECT 1 FROM sessions WHERE id=?', (sid,)).fetchone()
                    if not exists:
                        try:
                            lock_file.unlink()
                        except OSError:
                            pass
        surfaces['documentary_sessions'] = {'eligible': eligible_sessions, 'deleted': deleted_sessions}

    if photos is not None:
        with photos.db() as conn:
            eligible_photos = conn.execute('SELECT count(*) FROM photos WHERE expires<=?', (cutoff_now,)).fetchone()[0]
        deleted_photos = 0 if dry_run else photos.purge_expired()
        surfaces['uploaded_photos'] = {'eligible': eligible_photos, 'deleted': deleted_photos}

    if sessions is not None:
        with sessions.db(write=False) as conn:
            eligible_login = conn.execute(
                'SELECT count(*) FROM login_states WHERE expires<=?', (cutoff_now,)
            ).fetchone()[0]
            eligible_web = conn.execute(
                'SELECT count(*) FROM web_sessions WHERE expires<=?', (cutoff_now,)
            ).fetchone()[0]
        deleted_web = 0 if dry_run else sessions.purge_expired()
        surfaces['web_sessions'] = {
            'eligible': eligible_login + eligible_web,
            'deleted': deleted_web,
        }

    if conversations is not None:
        eligible_conv = conversations.count_expired(cutoff_now)
        deleted_conv = 0 if dry_run else conversations.purge_expired(cutoff_now)
        if not dry_run:
            _wal_checkpoint(conversations.path)
        surfaces['conversations'] = {
            'eligible': eligible_conv,
            'deleted': deleted_conv,
        }

    if tickets is not None:
        eligible_drafts = tickets.count_expired(cutoff_now)
        surfaces['ticket_drafts'] = {
            'eligible': eligible_drafts,
            'deleted': 0 if dry_run else tickets.purge_expired(cutoff_now),
        }

    if observability_dir is not None:
        obs_path = Path(observability_dir)
        obs_cutoff = cutoff_now - max(0, int(observability_retention_seconds))
        eligible_obs = 0
        deleted_obs = 0
        blocked_obs = is_protected_evidence_path(obs_path)
        if obs_path.is_dir() and not blocked_obs:
            for trace_file in obs_path.glob('traces-*.jsonl'):
                if is_protected_evidence_path(trace_file):
                    continue
                try:
                    if trace_file.stat().st_mtime <= obs_cutoff:
                        eligible_obs += 1
                        if not dry_run:
                            trace_file.unlink()
                            deleted_obs += 1
                except OSError:
                    pass
        surfaces['observability_files'] = {
            'eligible': eligible_obs,
            'deleted': deleted_obs,
            'protected_skipped': int(blocked_obs),
        }

    report = {
        'dry_run': bool(dry_run),
        'executed_at_utc': datetime.fromtimestamp(cutoff_now, tz=timezone.utc).isoformat(),
        'surfaces': surfaces,
        'erasure_notes': {
            'logical_vs_physical': (
                'SQLite DELETE with PRAGMA secure_delete=ON overwrites freed cells; '
                'PRAGMA wal_checkpoint(TRUNCATE) flushes committed deletions from WAL on execution. '
                'SSD wear-leveling and prior offline/Docker backups remain outside immediate physical overwrite.'
            ),
            'out_of_scope': list(OUT_OF_SCOPE_PATTERNS),
        },
    }
    log.info(
        'privacy_purge dry_run=%s total_eligible=%s total_deleted=%s',
        report['dry_run'],
        sum(s['eligible'] for s in surfaces.values()),
        sum(s['deleted'] for s in surfaces.values()),
    )
    return report


def _minimize_value(value, guard):
    if isinstance(value, str):
        return guard.minimize(value)
    if isinstance(value, dict):
        return {k: _minimize_value(v, guard) for k, v in value.items()}
    if isinstance(value, list):
        return [_minimize_value(v, guard) for v in value]
    return value


def export_subject_data(
    subject_id: str,
    *,
    governance=None,
    photos=None,
    sessions=None,
    conversations=None,
    tickets=None,
    authority_file: Path | None = None,
) -> dict:
    """Export all runtime personal/subject-linked data held for ``subject_id`` (secrets excluded)."""
    subject_id = _validate_subject_id(subject_id)
    exported: dict = {
        'subject_id': subject_id,
        'exported_at_utc': datetime.now(timezone.utc).isoformat(),
        'authority': None,
        'web_sessions': [],
        'governance': {'usage': [], 'jobs': [], 'audit': [], 'erased_marker': False},
        'documentary_sessions': [],
        'conversations': [],
        'uploaded_photos': [],
        'ticket_drafts': [],
    }

    if authority_file is not None and Path(authority_file).is_file():
        data, _ = read_json(authority_file)
        grant = data.get('subjects', {}).get(subject_id)
        if grant is not None:
            exported['authority'] = {
                'revision': data.get('revision'),
                'active': grant.get('active'),
                'roles': grant.get('roles', []),
                'groups': grant.get('groups', []),
                'maintenance_user': grant.get('maintenance_user'),
            }

    if sessions is not None:
        with sessions.db(write=False) as conn:
            rows = conn.execute('SELECT id, payload, expires FROM web_sessions').fetchall()
        for row in rows:
            try:
                record = sessions.unpack(row['payload'])
            except SecurityError:
                continue
            if record.get('subject') == subject_id:
                exported['web_sessions'].append({
                    'session_fingerprint': row['id'],
                    'expires': row['expires'],
                    'policy_stamp': record.get('policy_stamp'),
                })

    if governance is not None:
        actor = governance.actor(subject_id)
        with governance.db() as conn:
            exported['governance']['erased_marker'] = governance._is_erased(conn, subject_id)
            exported['governance']['usage'] = [
                {'kind': r[0], 'window': r[1], 'amount': r[2]}
                for r in conn.execute('SELECT kind, window, amount FROM usage WHERE actor=?', (actor,)).fetchall()
            ]
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone():
                exported['governance']['jobs'] = [
                    {'job_id': r[0], 'status': r[1], 'session_id': r[2], 'error': r[3], 'expires': r[4]}
                    for r in conn.execute(
                        'SELECT id, status, session_id, error, expires FROM jobs WHERE actor=?', (actor,)
                    ).fetchall()
                ]
            exported['governance']['audit'] = [
                {'id': r[0], 'ts': r[1], 'operation': r[2], 'status': r[3]}
                for r in conn.execute(
                    'SELECT id, ts, operation, status FROM audit WHERE actor=?', (actor,)
                ).fetchall()
            ]

        store = governance.store
        owner_key = store.owner_key(subject_id)
        with store.transaction() as conn:
            s_rows = conn.execute(
                'SELECT id, document_sha, status, revision, model_calls, mcp_calls, runtime_stamp, payload '
                'FROM sessions WHERE owner=?',
                (owner_key,),
            ).fetchall()
            for r in s_rows:
                decoded_payload = None
                if r['payload']:
                    try:
                        decoded_payload = store.codec.decode(r['payload']) if store.codec else json.loads(r['payload'])
                        decoded_payload = _minimize_value(decoded_payload, governance.guard)
                    except Exception:
                        decoded_payload = '<unreadable>'
                events = [
                    {'seq': e['seq'], 'name': e['name'], 'revision': e['revision'], 'created_at': e['created_at']}
                    for e in conn.execute(
                        'SELECT seq, name, revision, created_at FROM session_events WHERE session_id=? ORDER BY seq',
                        (r['id'],),
                    ).fetchall()
                ]
                exported['documentary_sessions'].append({
                    'session_id': r['id'],
                    'document_sha': r['document_sha'],
                    'status': r['status'],
                    'revision': r['revision'],
                    'model_calls': r['model_calls'],
                    'mcp_calls': r['mcp_calls'],
                    'runtime_stamp': r['runtime_stamp'],
                    'payload': decoded_payload,
                    'events': events,
                })

    if conversations is not None:
        exported['conversations'] = conversations.export_subject(subject_id)

    if tickets is not None:
        exported['ticket_drafts'] = tickets.export_subject(subject_id)

    if photos is not None:
        owner_hash = photos.owner(subject_id)
        with photos.db() as conn:
            p_rows = conn.execute(
                'SELECT id, sha, expires, length(payload) FROM photos WHERE owner=?',
                (owner_hash,),
            ).fetchall()
        for r in p_rows:
            exported['uploaded_photos'].append({
                'photo_id': r[0],
                'sha256': r[1],
                'expires': r[2],
                'encrypted_bytes': r[3],
            })

    return exported


def erase_subject_data(
    subject_id: str,
    *,
    governance=None,
    photos=None,
    sessions=None,
    conversations=None,
    tickets=None,
    authority_file: Path | None = None,
    dry_run: bool = False,
    pseudonymize_audit: bool = True,
) -> dict:
    """Erase or pseudonymize runtime data held for ``subject_id`` and block further access."""
    subject_id = _validate_subject_id(subject_id)
    summary: dict = {
        'subject_id': subject_id,
        'dry_run': bool(dry_run),
        'executed_at_utc': datetime.now(timezone.utc).isoformat(),
        'web_sessions_deleted': 0,
        'governance_jobs_deleted': 0,
        'governance_usage_deleted': 0,
        'governance_audit_updated': 0,
        'documentary_sessions_deleted': 0,
        'conversations_deleted': 0,
        'photos_deleted': 0,
        'ticket_drafts_deleted': 0,
        'authority_deactivated': False,
        'erased_tombstone_recorded': False,
    }

    if sessions is not None:
        to_delete = []
        with sessions.db(write=False) as conn:
            for row in conn.execute('SELECT id, payload FROM web_sessions').fetchall():
                try:
                    record = sessions.unpack(row['payload'])
                except SecurityError:
                    continue
                if record.get('subject') == subject_id:
                    to_delete.append(row['id'])
        if not dry_run and to_delete:
            with sessions.db(write=True) as conn:
                for sid in to_delete:
                    summary['web_sessions_deleted'] += conn.execute(
                        'DELETE FROM web_sessions WHERE id=?', (sid,)
                    ).rowcount
        else:
            summary['web_sessions_deleted'] = len(to_delete)

    if governance is not None:
        actor = governance.actor(subject_id)
        with governance.db() as conn:
            has_jobs = bool(
                conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
            )
            if dry_run:
                if has_jobs:
                    summary['governance_jobs_deleted'] = conn.execute(
                        'SELECT count(*) FROM jobs WHERE actor=?', (actor,)
                    ).fetchone()[0]
                summary['governance_usage_deleted'] = conn.execute(
                    'SELECT count(*) FROM usage WHERE actor=?', (actor,)
                ).fetchone()[0]
                summary['governance_audit_updated'] = conn.execute(
                    'SELECT count(*) FROM audit WHERE actor=?', (actor,)
                ).fetchone()[0]
            else:
                if has_jobs:
                    summary['governance_jobs_deleted'] = conn.execute(
                        'DELETE FROM jobs WHERE actor=?', (actor,)
                    ).rowcount
                summary['governance_usage_deleted'] = conn.execute(
                    'DELETE FROM usage WHERE actor=?', (actor,)
                ).rowcount
                if pseudonymize_audit:
                    summary['governance_audit_updated'] = conn.execute(
                        "UPDATE audit SET actor='erased' WHERE actor=?", (actor,)
                    ).rowcount
                else:
                    summary['governance_audit_updated'] = conn.execute(
                        'DELETE FROM audit WHERE actor=?', (actor,)
                    ).rowcount
                conn.execute(
                    'INSERT OR REPLACE INTO erased_subjects(actor, erased_at) VALUES (?, ?)',
                    (actor, int(time.time())),
                )
                summary['erased_tombstone_recorded'] = True

        store = governance.store
        owner_key = store.owner_key(subject_id)
        with store.transaction() as conn:
            sids = [r['id'] for r in conn.execute('SELECT id FROM sessions WHERE owner=?', (owner_key,)).fetchall()]
        if dry_run:
            summary['documentary_sessions_deleted'] = len(sids)
        else:
            for sid in sids:
                with store.lock(sid), store.transaction() as conn:
                    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                    for table in ('checkpoints', 'writes'):
                        if table in tables:
                            conn.execute(f'DELETE FROM {table} WHERE thread_id=?', (sid,))
                    conn.execute('DELETE FROM session_events WHERE session_id=?', (sid,))
                    conn.execute('DELETE FROM private_expiry WHERE id=?', (sid,))
                    conn.execute('DELETE FROM private_jobs WHERE session_id=?', (sid,))
                    summary['documentary_sessions_deleted'] += conn.execute(
                        'DELETE FROM sessions WHERE id=?', (sid,)
                    ).rowcount
            _wal_checkpoint(store.path)

    if conversations is not None:
        if dry_run:
            summary['conversations_deleted'] = len(conversations.export_subject(subject_id))
        else:
            summary['conversations_deleted'] = conversations.erase_subject(subject_id)
            _wal_checkpoint(conversations.path)

    if photos is not None:
        owner_hash = photos.owner(subject_id)
        with photos.db() as conn:
            if dry_run:
                summary['photos_deleted'] = conn.execute(
                    'SELECT count(*) FROM photos WHERE owner=?', (owner_hash,)
                ).fetchone()[0]
            else:
                summary['photos_deleted'] = conn.execute(
                    'DELETE FROM photos WHERE owner=?', (owner_hash,)
                ).rowcount

    if authority_file is not None and Path(authority_file).is_file():
        from filelock import FileLock
        auth_path = Path(authority_file)
        with FileLock(str(auth_path) + '.lock', timeout=5):
            data, _ = read_json(auth_path)
            grant = data.get('subjects', {}).get(subject_id)
            if grant is not None and grant.get('active', True):
                if not dry_run:
                    grant['active'] = False
                    data['revision'] = int(data.get('revision', 1)) + 1
                    tmp = auth_path.with_name(f'{auth_path.name}.{secrets.token_hex(6)}.tmp')
                    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
                    os.replace(tmp, auth_path)
                summary['authority_deactivated'] = True

    if tickets is not None:
        # After the tombstone, so no draft can be added behind this deletion; last, so that an
        # unavailable maintenance database stops nothing else.
        summary['ticket_drafts_deleted'] = (
            tickets.count_subject(subject_id) if dry_run else tickets.erase_subject(subject_id)
        )

    log.info(
        'privacy_dsar_erase dry_run=%s web=%s sessions=%s photos=%s',
        summary['dry_run'],
        summary['web_sessions_deleted'],
        summary['documentary_sessions_deleted'],
        summary['photos_deleted'],
    )
    return summary


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='MAINTiDOC P5-S5 privacy purge and admin DSAR tool')
    sub = parser.add_subparsers(dest='command', required=True)

    for name in ('purge', 'export', 'erase'):
        p = sub.add_parser(name)
        p.add_argument('--governance-root', type=Path, required=False)
        p.add_argument('--encryption-key', default=os.getenv('MAINTIDOC_WEB_ENCRYPTION_KEY', ''))
        p.add_argument('--observability-dir', type=Path, default=None)
        p.add_argument('--authority-file', type=Path, default=None)
        p.add_argument('--ticket-database', type=Path, default=None,
                       help='Default with --governance-root: MAINTIDOC_TICKET_DATABASE')
        if name in ('export', 'erase'):
            p.add_argument('--subject', required=True)
        if name in ('purge', 'erase'):
            p.add_argument('--execute', action='store_true', help='Apply deletions (default is dry-run)')

    args = parser.parse_args(argv)
    gov = photos = tickets = None
    if args.governance_root is not None:
        if not args.encryption_key:
            raise SystemExit('MAINTIDOC_WEB_ENCRYPTION_KEY or --encryption-key is required')
        from .documents import Photos
        from .governance import Governance
        gov = Governance(args.governance_root, args.encryption_key)
        photos = Photos(gov.root, args.encryption_key, retention=gov.policy.retention_seconds)
        database = args.ticket_database or os.getenv('MAINTIDOC_TICKET_DATABASE')
        if database:
            from .tickets import TicketDrafts
            tickets = TicketDrafts(database, gov)
    elif args.ticket_database is not None:
        raise SystemExit('--ticket-database requires --governance-root')

    if args.command == 'purge':
        result = purge_runtime(
            governance=gov,
            photos=photos,
            tickets=tickets,
            observability_dir=args.observability_dir,
            dry_run=not args.execute,
        )
    elif args.command == 'export':
        result = export_subject_data(
            args.subject, governance=gov, photos=photos, tickets=tickets, authority_file=args.authority_file
        )
    else:
        result = erase_subject_data(
            args.subject,
            governance=gov,
            photos=photos,
            tickets=tickets,
            authority_file=args.authority_file,
            dry_run=not args.execute,
        )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(_cli(sys.argv[1:]))
