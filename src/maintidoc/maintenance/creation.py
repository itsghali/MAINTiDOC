"""P4-S2 trusted approval API and transactional creation of fictional tickets.

The approval methods are NOT MCP tools. Only a trusted human-interface adapter
may call them. Tests simulate that boundary; product UI integration is S3.
"""
from contextlib import closing, contextmanager
import hashlib
import json
import math
from pathlib import Path
import secrets
import sqlite3
import time
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import Field, ValidationError, field_validator

from .contracts import EquipmentId, MaintenanceError, StrictModel, Text, Ticket
from .store import initialize_demo

APPROVAL_TTL_SECONDS = 300  # Local candidate policy, not a PDF requirement.
SEALED_TITLE = 'sealed-v1'  # P7-S4 P07: title and description are one encrypted envelope in ``description``.


class TicketPayload(StrictModel):
    equipment_id: EquipmentId
    title: Annotated[str, Field(min_length=1, max_length=250)]
    description: Text

    @field_validator('title', 'description')
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError('blank ticket text')
        return value  # Preserve exact whitespace/Unicode; no hidden normalization.


class CreateArguments(TicketPayload):
    approval_token: Annotated[str, Field(min_length=1, max_length=200)]


class CreationResult(StrictModel):
    equipment_id: EquipmentId
    demo_fictional: Literal[True] = True
    ticket: Ticket
    replayed: bool


class Preview(StrictModel):
    draft_id: str
    revision: int
    ticket: TicketPayload
    content_sha256: str
    authority_epoch: int


def fingerprint(owner, draft_id, revision, payload):
    value = dict(owner=owner, draft_id=draft_id, revision=revision, ticket=payload)
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def sealed(row):
    return row['title'] == SEALED_TITLE and row['description'].startswith('fernet-v1:')


def initialize_creation_demo(database: Path):
    """New dedicated demonstration only; never migrate/overwrite S1 evidence."""
    initialize_demo(database)
    with closing(sqlite3.connect(database)) as db:
        db.executescript('''
            BEGIN IMMEDIATE;
            CREATE TABLE approval_policy(version INTEGER NOT NULL, authority_epoch INTEGER NOT NULL);
            INSERT INTO approval_policy VALUES (1,1);
            CREATE TABLE drafts(id TEXT PRIMARY KEY, owner TEXT NOT NULL, equipment_id TEXT NOT NULL,
                title TEXT NOT NULL, description TEXT NOT NULL, revision INTEGER NOT NULL, status TEXT NOT NULL);
            CREATE TABLE approvals(token_sha TEXT PRIMARY KEY, draft_id TEXT NOT NULL, owner TEXT NOT NULL,
                revision INTEGER NOT NULL, content_sha TEXT NOT NULL, authority_epoch INTEGER NOT NULL,
                expires_at REAL NOT NULL, revoked INTEGER NOT NULL);
            CREATE TABLE creation_receipts(idempotency_key TEXT PRIMARY KEY, owner TEXT NOT NULL,
                content_sha TEXT NOT NULL, ticket_id TEXT UNIQUE NOT NULL);
            INSERT INTO permissions SELECT user_id,equipment_id,'create_ticket' FROM permissions
                WHERE tool='get_equipment_history' AND user_id='demo-tech';
        ''')
        for table in ('principals', 'permissions', 'equipment'):
            for action in ('INSERT', 'UPDATE', 'DELETE'):
                db.execute(f'''CREATE TRIGGER epoch_{table}_{action} AFTER {action} ON {table}
                    BEGIN UPDATE approval_policy SET authority_epoch=authority_epoch+1; END''')
        db.commit()


class CreationService:
    """``codec`` (security.storage.StorageCodec) encrypts draft text at rest.

    With a codec, a draft stored in clear is refused, never read. Without one,
    a sealed draft cannot be displayed or approved, but ``create`` still works:
    the MCP process needs no key, because the approval holds the content hash.
    """
    def __init__(self, database: Path, user_id: str, *, clock=time.time, codec=None):
        if not isinstance(user_id, str) or not user_id or len(user_id) > 100:
            raise ValueError('Invalid trusted launch identity')
        self.database = Path(database).resolve()
        self.user_id = user_id
        self.clock = clock
        self.codec = codec

    def _seal(self, draft_id, revision, ticket):
        """Stored (title, description). The envelope is bound to its draft, owner and revision."""
        if self.codec is None:
            return ticket.title, ticket.description
        return SEALED_TITLE, self.codec.encode(dict(kind='ticket-draft-v1', draft_id=draft_id, owner=self.user_id,
                                                    revision=revision, ticket=ticket.model_dump()))

    def _ticket(self, row):
        if self.codec is None:
            if sealed(row):
                raise MaintenanceError('STORAGE_INVALID')
            return TicketPayload(**{k: row[k] for k in ('equipment_id', 'title', 'description')})
        if not sealed(row):
            raise MaintenanceError('STORAGE_INVALID')  # Never read a clear draft silently.
        from maintidoc.ingestion.model import IngestionError
        try:
            value = self.codec.decode(row['description'])
        except IngestionError:
            raise MaintenanceError('STORAGE_INVALID') from None
        bound = dict(kind='ticket-draft-v1', draft_id=row['id'], owner=row['owner'], revision=row['revision'])
        if not isinstance(value, dict) or {k: value.get(k) for k in bound} != bound:
            raise MaintenanceError('STORAGE_INVALID')
        ticket = TicketPayload.model_validate(value.get('ticket'))
        if ticket.equipment_id != row['equipment_id']:
            raise MaintenanceError('STORAGE_INVALID')
        return ticket

    @contextmanager
    def transaction(self):
        try:
            # rw, never rwc: absent storage must fail without creating a file.
            with closing(sqlite3.connect(self.database.as_uri()+'?mode=rw', uri=True, timeout=2)) as db:
                db.row_factory = sqlite3.Row
                # An edit also frees pages: overwrite them, so that a later purge leaves no earlier text.
                db.execute('PRAGMA secure_delete=ON')
                db.execute('BEGIN IMMEDIATE')
                if db.execute('PRAGMA user_version').fetchone()[0] != 1:
                    raise MaintenanceError('STORAGE_INVALID')
                policy = db.execute('SELECT * FROM approval_policy').fetchall()
                if len(policy) != 1 or policy[0]['version'] != 1:
                    raise MaintenanceError('STORAGE_INVALID')
                try:
                    yield db
                    db.commit()
                except BaseException:
                    db.rollback()
                    raise
        except sqlite3.Error:
            raise MaintenanceError('STORAGE_UNAVAILABLE') from None
        except ValidationError:
            raise MaintenanceError('STORAGE_INVALID') from None

    def authorize(self, db, equipment_id):
        user = db.execute('SELECT active FROM principals WHERE user_id=?', (self.user_id,)).fetchone()
        if user is None or user['active'] != 1:
            raise MaintenanceError('ACCESS_DENIED')
        if db.execute("SELECT 1 FROM permissions WHERE user_id=? AND equipment_id=? AND tool='create_ticket'",
                      (self.user_id, equipment_id)).fetchone() is None:
            raise MaintenanceError('ACCESS_DENIED')
        if db.execute('SELECT 1 FROM equipment WHERE equipment_id=?', (equipment_id,)).fetchone() is None:
            raise MaintenanceError('EQUIPMENT_NOT_FOUND')

    def draft(self, db, draft_id):
        row = db.execute('SELECT * FROM drafts WHERE id=? AND owner=?', (draft_id, self.user_id)).fetchone()
        if row is None:
            raise MaintenanceError('DRAFT_NOT_FOUND')
        self.authorize(db, row['equipment_id'])
        return row

    def _preview(self, db, row):
        ticket = self._ticket(row)
        return Preview(draft_id=row['id'], revision=row['revision'], ticket=ticket,
                       content_sha256=fingerprint(self.user_id, row['id'], row['revision'], ticket.model_dump()),
                       authority_epoch=db.execute('SELECT authority_epoch FROM approval_policy').fetchone()[0])

    def prepare(self, payload: dict) -> Preview:
        try:
            ticket = TicketPayload.model_validate(payload)
        except ValidationError:
            raise MaintenanceError('INVALID_ARGUMENTS') from None
        draft_id = uuid4().hex
        with self.transaction() as db:
            self.authorize(db, ticket.equipment_id)
            db.execute('INSERT INTO drafts VALUES (?,?,?,?,?,?,?)',
                       (draft_id, self.user_id, ticket.equipment_id, *self._seal(draft_id, 0, ticket), 0, 'pending'))
            return self._preview(db, self.draft(db, draft_id))

    def preview(self, draft_id: str) -> Preview:
        with self.transaction() as db:
            return self._preview(db, self.draft(db, draft_id))

    def edit(self, draft_id: str, expected_revision: int, payload: dict) -> Preview:
        try:
            ticket = TicketPayload.model_validate(payload)
        except ValidationError:
            raise MaintenanceError('INVALID_ARGUMENTS') from None
        with self.transaction() as db:
            row = self.draft(db, draft_id)
            if type(expected_revision) is not int or row['revision'] != expected_revision or row['status'] != 'pending':
                raise MaintenanceError('DRAFT_CONFLICT')
            self.authorize(db, ticket.equipment_id)
            db.execute('UPDATE drafts SET equipment_id=?,title=?,description=?,revision=revision+1 WHERE id=?',
                       (ticket.equipment_id, *self._seal(draft_id, row['revision'] + 1, ticket), draft_id))
            db.execute('UPDATE approvals SET revoked=1 WHERE draft_id=?', (draft_id,))
            return self._preview(db, self.draft(db, draft_id))

    def approve(self, displayed: Preview, *, confirmed: bool) -> str:
        """Trusted adapter only, after displaying this exact Preview and human click."""
        if confirmed is not True or not isinstance(displayed, Preview):
            raise MaintenanceError('APPROVAL_REQUIRED')
        with self.transaction() as db:
            row = self.draft(db, displayed.draft_id)
            current = self._preview(db, row)
            if row['status'] != 'pending' or current != displayed:
                raise MaintenanceError('DRAFT_CONFLICT')
            now = self.clock()
            if not math.isfinite(now):
                raise MaintenanceError('APPROVAL_INVALID')
            token = secrets.token_urlsafe(32)
            db.execute('UPDATE approvals SET revoked=1 WHERE draft_id=?', (row['id'],))
            db.execute('INSERT INTO approvals VALUES (?,?,?,?,?,?,?,0)',
                       (hashlib.sha256(token.encode()).hexdigest(), row['id'], self.user_id, row['revision'],
                        current.content_sha256, current.authority_epoch, now+APPROVAL_TTL_SECONDS))
            return token

    def revoke(self, draft_id: str):
        with self.transaction() as db:
            self.draft(db, draft_id)
            db.execute('UPDATE approvals SET revoked=1 WHERE draft_id=?', (draft_id,))

    def create(self, arguments: dict) -> dict:
        try:
            args = CreateArguments.model_validate(arguments)
        except ValidationError:
            raise MaintenanceError('INVALID_ARGUMENTS') from None
        payload = args.model_dump(exclude={'approval_token'})
        with self.transaction() as db:
            self.authorize(db, args.equipment_id)
            approval = db.execute('SELECT * FROM approvals WHERE token_sha=? AND owner=?',
                                  (hashlib.sha256(args.approval_token.encode()).hexdigest(), self.user_id)).fetchone()
            if approval is None or approval['revoked'] != 0:
                raise MaintenanceError('APPROVAL_INVALID')
            row = self.draft(db, approval['draft_id'])
            # The approval holds the hash of the exact displayed content, so a sealed draft is
            # checked without its key; a clear draft (Phase 4 workflow) is also compared directly.
            content_sha = fingerprint(self.user_id, row['id'], row['revision'], payload)
            epoch = db.execute('SELECT authority_epoch FROM approval_policy').fetchone()[0]
            unchanged = (row['equipment_id'] == args.equipment_id if sealed(row)
                         else self._ticket(row).model_dump() == payload)
            if (not unchanged or content_sha != approval['content_sha']
                    or row['revision'] != approval['revision'] or epoch != approval['authority_epoch']):
                raise MaintenanceError('APPROVAL_INVALID')
            # This stable server-side key is resolved from the token; no PDF signature change.
            key = row['id']
            receipt = db.execute('SELECT * FROM creation_receipts WHERE idempotency_key=?', (key,)).fetchone()
            if receipt is not None:
                if receipt['owner'] != self.user_id or receipt['content_sha'] != content_sha or row['status'] != 'created':
                    raise MaintenanceError('STORAGE_INVALID')
                saved = db.execute('SELECT * FROM tickets WHERE ticket_id=?', (receipt['ticket_id'],)).fetchone()
                if saved is None or any(saved[k] != payload[k] for k in payload):
                    raise MaintenanceError('STORAGE_INVALID')
                ticket = Ticket(**{k: saved[k] for k in ('ticket_id', 'title', 'description', 'status')})
                return CreationResult(equipment_id=args.equipment_id, ticket=ticket, replayed=True).model_dump()
            now = self.clock()
            if not math.isfinite(now) or now >= approval['expires_at']:
                raise MaintenanceError('APPROVAL_EXPIRED')
            if row['status'] != 'pending':
                raise MaintenanceError('STORAGE_INVALID')
            ticket_id = 'DEMO-C-'+uuid4().hex
            db.execute('INSERT INTO tickets VALUES (?,?,?,?,?)',
                       (ticket_id, args.equipment_id, args.title, args.description, 'open'))
            db.execute('INSERT INTO creation_receipts VALUES (?,?,?,?)',
                       (key, self.user_id, content_sha, ticket_id))
            db.execute("UPDATE drafts SET status='created' WHERE id=?", (key,))
            return CreationResult(equipment_id=args.equipment_id,
                                  ticket=Ticket(ticket_id=ticket_id, title=args.title, description=args.description, status='open'),
                                  replayed=False).model_dump()
