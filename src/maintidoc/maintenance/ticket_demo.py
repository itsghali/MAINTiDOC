"""New fictional maintenance database for the authenticated HTTP ticket flow (P7-S3).

A separate file: S1-S4 databases are never migrated, reused or opened for
writing. ``http_drafts`` is both the subject binding and the capability marker
checked before the API accepts a database.
"""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from .creation import initialize_creation_demo
from .store import READ_TOOLS

# DEMO IDs do not identify physical assets (see catalogue.py for product references).
EQUIPMENT = {
    'SAN-LAB-2000': ('DEMO FICTIF : contrôle documentaire du voyant de façade, sans intervention réelle.',
                     ('DEMO-SAN-T1', 'Exemple fictif SAN-LAB-2000', 'DEMO FICTIF : revue de la procédure de voyant.')),
    'DEMO-GAZ-001': ('DEMO FICTIF : contrôle documentaire Searchline Excel, sans intervention réelle.',
                     ('DEMO-GAZ-T1', 'Exemple fictif Searchline Excel', 'DEMO FICTIF : revue de la page alimentation.')),
    'DEMO-GAZ-002': ('DEMO FICTIF : second détecteur Searchline Excel, aucun ticket ouvert.', None),
}


def initialize_ticket_demo(database, *, users=('demo-tech',)):
    """Create one NEW database (existing files refused) and grant ``users`` the three tools."""
    initialize_creation_demo(Path(database))
    with closing(sqlite3.connect(database)) as db:
        db.execute('''CREATE TABLE http_drafts(draft_id TEXT PRIMARY KEY REFERENCES drafts(id),
            subject_key TEXT NOT NULL, maintenance_user TEXT NOT NULL, groups_json TEXT NOT NULL,
            source_conversation_id TEXT, source_turn_id TEXT, expires INTEGER NOT NULL)''')
        for equipment_id, (record, ticket) in EQUIPMENT.items():
            db.execute('INSERT INTO equipment VALUES (?)', (equipment_id,))
            db.execute('INSERT INTO history(equipment_id,summary) VALUES (?,?)', (equipment_id, record))
            if ticket:
                db.execute("INSERT INTO tickets VALUES (?,?,?,?,'open')", (ticket[0], equipment_id, *ticket[1:]))
        for user in users:
            db.execute('INSERT OR IGNORE INTO principals VALUES (?,1)', (user,))
            db.executemany('INSERT INTO permissions VALUES (?,?,?)', [
                (user, equipment_id, tool) for equipment_id in EQUIPMENT for tool in (*READ_TOOLS, 'create_ticket')])
        db.commit()


def require_ticket_demo(database):
    """Read-only capability check: only a database made by ``initialize_ticket_demo`` passes."""
    path = Path(database).resolve()
    try:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
            names = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            version = db.execute('PRAGMA user_version').fetchone()[0]
            columns = {r[1] for r in db.execute('PRAGMA table_info(http_drafts)')}
    except sqlite3.Error:
        raise ValueError('Ticket database unavailable') from None
    if version != 1 or not {'approval_policy', 'drafts', 'approvals', 'creation_receipts', 'http_drafts'} <= names or 'expires' not in columns:
        raise ValueError('Not a dedicated HTTP ticket database')
    return path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Créer une NOUVELLE base de tickets HTTP fictive P7-S3')
    parser.add_argument('--database', type=Path, required=True)
    parser.add_argument('--user', action='append', help='maintenance_user autorisé (répétable ; défaut demo-tech)')
    args = parser.parse_args()
    initialize_ticket_demo(args.database, users=tuple(dict.fromkeys(args.user or ['demo-tech'])))
    print('Base de tickets HTTP fictive initialisée :', args.database)
