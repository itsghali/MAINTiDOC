"""Separate SQLite demonstration store, reopened read-only on every request.

The launch identity and local administrator are trusted. No user identity is
accepted from tool arguments. Not a remote authentication implementation.
"""
import sqlite3
from contextlib import closing
from pathlib import Path

from pydantic import ValidationError

from .contracts import HistoryResult, MaintenanceError, ReadArguments, TicketsResult

READ_TOOLS = ("get_equipment_history", "get_open_tickets")


class MaintenanceStore:
    def __init__(self, database: Path, user_id: str):
        if not isinstance(user_id, str) or not user_id or len(user_id) > 100:
            raise ValueError("Invalid trusted launch identity")
        self.database = Path(database).resolve()
        self.user_id = user_id

    def read(self, tool: str, equipment_id: str) -> dict:
        if tool not in READ_TOOLS:
            raise MaintenanceError("TOOL_NOT_AVAILABLE")
        try:
            ReadArguments(equipment_id=equipment_id)
        except ValidationError:
            raise MaintenanceError("INVALID_ARGUMENTS") from None
        try:
            # mode=ro prevents missing-file creation, writes and URI interpolation.
            uri = self.database.as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                    raise MaintenanceError("STORAGE_INVALID")
                user = db.execute("SELECT active FROM principals WHERE user_id=?", (self.user_id,)).fetchone()
                if user is None or user["active"] != 1:
                    raise MaintenanceError("ACCESS_DENIED")
                allowed = db.execute(
                    "SELECT 1 FROM permissions WHERE user_id=? AND equipment_id=? AND tool=?",
                    (self.user_id, equipment_id, tool),
                ).fetchone()
                if allowed is None:
                    raise MaintenanceError("ACCESS_DENIED")
                if db.execute("SELECT 1 FROM equipment WHERE equipment_id=?", (equipment_id,)).fetchone() is None:
                    raise MaintenanceError("EQUIPMENT_NOT_FOUND")
                if tool == "get_equipment_history":
                    rows = db.execute("SELECT substr(summary,1,4001) AS summary FROM history WHERE equipment_id=? ORDER BY record_id LIMIT 101", (equipment_id,)).fetchall()
                    if len(rows) > 100:
                        raise MaintenanceError("DATA_LIMIT_EXCEEDED")
                    return HistoryResult(equipment_id=equipment_id, records=[r["summary"] for r in rows]).model_dump()
                rows = db.execute(
                    "SELECT substr(ticket_id,1,101) AS ticket_id,substr(title,1,251) AS title,"
                    "substr(description,1,4001) AS description,status FROM tickets WHERE equipment_id=? "
                    "AND status IN ('open','in_progress') ORDER BY ticket_id LIMIT 101", (equipment_id,),
                ).fetchall()
                if len(rows) > 100:
                    raise MaintenanceError("DATA_LIMIT_EXCEEDED")
                return TicketsResult(equipment_id=equipment_id, tickets=[dict(r) for r in rows]).model_dump()
        except MaintenanceError:
            raise
        except ValidationError:
            raise MaintenanceError("STORAGE_INVALID") from None
        except sqlite3.Error:
            raise MaintenanceError("STORAGE_UNAVAILABLE") from None


def initialize_demo(database: Path) -> None:
    """Explicit fictional data initialization, refuses every existing target."""
    database = Path(database).resolve()
    database.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive OS create, not an exists()+overwrite check.
    with database.open("xb"):
        pass
    with closing(sqlite3.connect(database)) as db:
        db.executescript("""
            PRAGMA user_version=1;
            CREATE TABLE principals(user_id TEXT PRIMARY KEY, active INTEGER NOT NULL CHECK(active IN (0,1)));
            CREATE TABLE permissions(user_id TEXT, equipment_id TEXT, tool TEXT,
                PRIMARY KEY(user_id,equipment_id,tool));
            CREATE TABLE equipment(equipment_id TEXT PRIMARY KEY);
            CREATE TABLE history(record_id INTEGER PRIMARY KEY, equipment_id TEXT NOT NULL, summary TEXT NOT NULL);
            CREATE TABLE tickets(ticket_id TEXT PRIMARY KEY, equipment_id TEXT NOT NULL,
                title TEXT NOT NULL, description TEXT NOT NULL, status TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO principals VALUES (?,?)", [("demo-tech", 1), ("demo-denied", 1), ("demo-disabled", 0)])
        db.executemany("INSERT INTO equipment VALUES (?)", [("DEMO-E1",), ("DEMO-EMPTY",)])
        db.executemany("INSERT INTO permissions VALUES (?,?,?)", [
            ("demo-tech", equipment, tool)
            for equipment in ("DEMO-E1", "DEMO-EMPTY") for tool in READ_TOOLS
        ])
        db.execute("INSERT INTO history VALUES (1,?,?)", ("DEMO-E1", "DEMO FICTIF : contrôle documentaire enregistré, sans intervention réelle."))
        db.executemany("INSERT INTO tickets VALUES (?,?,?,?,?)", [
            ("DEMO-T1", "DEMO-E1", "Exemple fictif", "DEMO FICTIF : demande de revue documentaire.", "open"),
            ("DEMO-T2", "DEMO-E1", "Exemple terminé", "DEMO FICTIF : ancien ticket.", "closed"),
        ])
        db.commit()
