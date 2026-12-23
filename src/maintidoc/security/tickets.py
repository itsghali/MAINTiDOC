"""P7-S3 HTTP ticket flow: draft, exact preview, edit, approval and MCP creation.

ADR-034 (accepted, CHG-0500). Approval and creation happen inside one authenticated
request; the approval token is a local variable, never returned, logged or
stored in clear. CreationService and the MCP server keep every Phase 4 check;
this layer adds the HTTP subject/group binding and public error codes.
"""
from contextlib import contextmanager, suppress
import json
import os
from pathlib import Path
import re
import time
from typing import Annotated
import unicodedata

import anyio
from fastapi import Request
from filelock import FileLock, Timeout
from pydantic import Field, ValidationError, model_validator
import yaml

from maintidoc.ingestion.model import IngestionError
from maintidoc.maintenance.client import connect, create_ticket
from maintidoc.maintenance.contracts import EquipmentId, MaintenanceError, StrictModel, Text
from maintidoc.maintenance.creation import CreationService, Preview, TicketPayload
from maintidoc.maintenance.ticket_demo import require_ticket_demo
from maintidoc.maintenance.workflow import Bridge, WorkflowService, grouped_public_code
from .identity import SecurityError
from .storage import hmac_digest

PROMPT = Path(__file__).resolve().parents[3] / 'prompts/ticket_draft_v1.yaml'
LOCK_SECONDS = 5  # A stalled MCP process must not let one user hold every HTTP slot.
APPROVE_BODY_BYTES = 8192 - 64  # GovernedHTTP limit, minus room for a growing revision and epoch.
MAX_OPEN_TICKETS = 100  # Above this, MaintenanceStore refuses the whole get_open_tickets read.
STATUS = {'ACCESS_DENIED': 403, 'DRAFT_NOT_FOUND': 404, 'EQUIPMENT_NOT_FOUND': 404, 'DRAFT_CONFLICT': 409,
          'APPROVAL_INVALID': 409, 'APPROVAL_EXPIRED': 410, 'APPROVAL_REQUIRED': 428, 'INVALID_ARGUMENTS': 422,
          'STORAGE_UNAVAILABLE': 503, 'STORAGE_INVALID': 503}


class DraftRequest(StrictModel):
    equipment_id: EquipmentId
    title: Annotated[str, Field(min_length=1, max_length=250)] | None = None
    description: Text | None = None
    source_turn_id: Annotated[str, Field(pattern=r'^[0-9a-f]{32}$')] | None = None

    @model_validator(mode='after')
    def one_origin(self):
        supplied = [self.title is not None, self.description is not None]
        if any(supplied) if self.source_turn_id is not None else not all(supplied):
            raise ValueError('either title and description, or source_turn_id')
        return self


class EditRequest(StrictModel):
    expected_revision: Annotated[int, Field(ge=0)]
    ticket: TicketPayload


class ApproveRequest(StrictModel):
    displayed: Preview
    confirmed: bool = False


@contextmanager
def public_errors():
    """Fixed codes only. Guard refusals (IngestionError) keep the API's existing mapping."""
    try:
        yield
    except (SecurityError, IngestionError):
        raise
    except Exception as error:
        code = grouped_public_code(error)
        if code in STATUS:
            raise SecurityError(code, STATUS[code]) from None
        raise SecurityError('MAINTENANCE_UNAVAILABLE', 503) from None


def draft_from_answer(equipment_id, answer):
    """Same deterministic v1 draft as the Phase 3/4 workflow: verified statements only."""
    try:
        config = yaml.safe_load(PROMPT.read_bytes())
        valid = (config['id'] == 'ticket_draft_v1' and config['version'] == 1 and config['mode'] == 'deterministic'
                 and config['description_template'] == '{statements}')
        title = config['title']
    except (OSError, yaml.YAMLError, KeyError, TypeError):
        valid = False
    if not valid:
        raise SecurityError('MAINTENANCE_UNAVAILABLE', 503)
    return dict(equipment_id=equipment_id, title=title,
                description='\n'.join(f"{c['statement']} [{c['source_id']}]" for c in answer['claims']))


class TicketDrafts:
    def __init__(self, database, governance, *, conversations=None, clock=time.time):
        self.database = require_ticket_demo(database)
        self.governance = governance
        self.conversations = conversations
        self.clock = clock
        self.locks = self.database.parent / 'ticket-locks'
        self.locks.mkdir(exist_ok=True)

    def _service(self, identity):
        return CreationService(self.database, identity.maintenance_user, clock=lambda: self.clock(),
                               codec=self.governance.codec)

    def _subject_keys(self, subject):
        return [hmac_digest(key, 'ticket-owner:', subject) for key in self.governance.verify_hmac_keys]

    def _inspect(self, ticket):
        for text in (ticket['title'], ticket['description']):
            # Control, bidi and other invisible format characters can display something else than what is approved.
            if any(unicodedata.category(c) in {'Cc', 'Cf', 'Cs'} and c not in '\n\r\t\u00ad' for c in text):
                raise MaintenanceError('INVALID_ARGUMENTS')
        displayed = dict(draft_id='0' * 32, revision=0, ticket=ticket, content_sha256='0' * 64, authority_epoch=0)
        if len(json.dumps(dict(displayed=displayed, confirmed=True), ensure_ascii=False,
                          separators=(',', ':')).encode()) > APPROVE_BODY_BYTES:
            raise SecurityError('BODY_TOO_LARGE', 413)  # It could be stored but never approved.
        self.governance.guard.inspect(ticket)
        # An instruction split between the two displayed fields is still one instruction.
        self.governance.guard.inspect(ticket['title'] + '\n' + ticket['description'])

    def _owned(self, service, identity, draft_id):
        """Subject, maintenance user, groups and current MCP permission; returns (status, source turn)."""
        if not re.fullmatch(r'[0-9a-f]{32}', draft_id):
            raise MaintenanceError('DRAFT_NOT_FOUND')
        with service.transaction() as db:
            row = db.execute('SELECT * FROM http_drafts WHERE draft_id=? AND maintenance_user=?',
                             (draft_id, identity.maintenance_user)).fetchone()
            if row is None or row['subject_key'] not in self._subject_keys(identity.subject):
                raise MaintenanceError('DRAFT_NOT_FOUND')
            if not set(json.loads(row['groups_json'])) <= identity.groups:
                raise MaintenanceError('ACCESS_DENIED')
            status = service.draft(db, draft_id)['status']
        if status == 'revoked' or row['expires'] <= time.time():
            raise MaintenanceError('DRAFT_NOT_FOUND')
        return status, row['source_turn_id'] and (row['source_conversation_id'], row['source_turn_id'])

    def _recheck_source(self, turn, source):
        """A draft built from an answer follows the current rights on that answer's documents."""
        if turn:
            self.verified_turn(source() if source is not None else None, turn[1], turn[0])

    @contextmanager
    def _drafts_lock(self):
        """Keep purge and erasure out of the short gap between a draft and its owner row."""
        try:
            with FileLock(self.locks / 'drafts.lock', timeout=LOCK_SECONDS, thread_local=False):
                yield
        except Timeout:
            raise MaintenanceError('STORAGE_UNAVAILABLE') from None

    @contextmanager
    def _exclusive(self, identity, draft_id):
        """Serialize mutations of one draft across threads and processes."""
        service = self._service(identity)
        self._owned(service, identity, draft_id)  # No lock file for foreign or unknown IDs.
        try:
            with FileLock(self.locks / (draft_id + '.lock'), timeout=LOCK_SECONDS, thread_local=False):
                yield service, *self._owned(service, identity, draft_id)
        except Timeout:
            raise SecurityError('DRAFT_BUSY', 409) from None

    def verified_turn(self, app, turn_id, conversation_id=None):
        """Conversation ID and re-authorized answer of the caller's own completed turn, or a refusal."""
        if self.conversations is None or app is None:
            raise SecurityError('SOURCE_TURN_NOT_VERIFIED', 409)
        store = self.conversations.store
        if conversation_id is None:
            conversation_id = next((s.conversation_id for s in store.list(app.SUBJECT) if any(
                t.turn_id == turn_id for t in store.get(app.SUBJECT, s.conversation_id).turns)), None)
            if conversation_id is None:
                raise SecurityError('ACCESS_DENIED', 403)
        turn = self.conversations.get_turn(app, conversation_id, turn_id).turn
        if turn.state == 'complete' and turn.error:
            raise IngestionError(turn.error)
        verified = turn.verified_answer
        if (turn.state != 'complete' or verified is None or verified.answer.get('decision') != 'answer'
                or not verified.answer.get('claims')):
            raise SecurityError('SOURCE_TURN_NOT_VERIFIED', 409)
        return conversation_id, verified.answer

    def prepare(self, identity, request, source=None):
        """``source`` returns the caller's request-scoped documentary service."""
        with public_errors():
            conversation_id = None
            if request.source_turn_id is None:
                ticket = request.model_dump(exclude={'source_turn_id'})
            else:
                conversation_id, answer = self.verified_turn(source() if source is not None else None, request.source_turn_id)
                ticket = draft_from_answer(request.equipment_id, answer)
            self._inspect(ticket)
            service = self._service(identity)
            with self._drafts_lock():
                preview = service.prepare(ticket)
                # An erasure that finished meanwhile must not be followed by a new draft of the same subject.
                self.governance.assert_not_erased(identity.subject)
                # Without this binding (crash in between) the draft is unreachable, and the next purge removes it.
                with service.transaction() as db:
                    db.execute('INSERT INTO http_drafts VALUES (?,?,?,?,?,?,?)',
                               (preview.draft_id, self._subject_keys(identity.subject)[0], identity.maintenance_user,
                                json.dumps(sorted(identity.groups)), conversation_id, request.source_turn_id,
                                int(time.time()) + self.governance.policy.retention_seconds))
            return preview

    def preview(self, identity, draft_id, source=None):
        with public_errors():
            service = self._service(identity)
            self._recheck_source(self._owned(service, identity, draft_id)[1], source)
            return service.preview(draft_id)

    def edit(self, identity, draft_id, request, source=None):
        with public_errors(), self._exclusive(identity, draft_id) as (service, _, turn):
            self._recheck_source(turn, source)
            ticket = request.ticket.model_dump()
            if ticket['equipment_id'] != service.preview(draft_id).ticket.equipment_id:
                raise MaintenanceError('INVALID_ARGUMENTS')
            self._inspect(ticket)
            return service.edit(draft_id, request.expected_revision, ticket)

    def revoke(self, identity, draft_id):
        with public_errors(), self._exclusive(identity, draft_id) as (service, status, _):
            if status != 'pending':
                raise MaintenanceError('DRAFT_CONFLICT')
            service.revoke(draft_id)
            # Approvals live only inside approve(); closing the draft is what makes DELETE final.
            with service.transaction() as db:
                if db.execute("UPDATE drafts SET status='revoked' WHERE id=? AND status='pending'",
                              (draft_id,)).rowcount != 1:
                    raise MaintenanceError('DRAFT_CONFLICT')
            return dict(draft_id=draft_id, revoked=True)

    @staticmethod
    def _check_open_tickets(service, equipment_id):
        with service.transaction() as db:
            count = db.execute("SELECT count(*) FROM tickets WHERE equipment_id=? AND status IN ('open','in_progress')",
                               (equipment_id,)).fetchone()[0]
        if count >= MAX_OPEN_TICKETS:
            raise SecurityError('TICKET_LIMIT_REACHED', 409)

    def approve(self, identity, draft_id, request, recheck, source=None):
        """One explicit gesture on the exact displayed content -> at most one ticket."""
        with public_errors():
            if request.confirmed is not True:
                raise MaintenanceError('APPROVAL_REQUIRED')
            if request.displayed.draft_id != draft_id:
                raise MaintenanceError('INVALID_ARGUMENTS')
            with self._exclusive(identity, draft_id) as (service, _, turn):
                self._recheck_source(turn, source)
                current = service.preview(draft_id)
                if request.displayed != current:
                    raise MaintenanceError('DRAFT_CONFLICT')
                bridge = Bridge(self.database, identity.maintenance_user)
                bridge.service = service  # Same encrypted view of the draft.
                receipt = WorkflowService(bridge, None, None).completed(dict(draft_id=draft_id))
                if receipt is not None:
                    return receipt
                ticket = current.ticket.model_dump()
                self._inspect(ticket)
                self._check_open_tickets(service, ticket['equipment_id'])
                recheck()  # Live identity immediately before the sensitive effect.
                token = service.approve(current, confirmed=True)

                async def effect():
                    async with connect(self.database, identity.maintenance_user, enable_creation=True) as client:
                        return await create_ticket(client, **ticket, approval_token=token)
                try:
                    return anyio.run(effect)
                except BaseException:
                    # Uncertain outcome: a late server process must not use this approval.
                    # A ticket already committed is returned by the next identical approval.
                    try:
                        service.revoke(draft_id)
                    except MaintenanceError:
                        pass
                    raise

    def equipment(self, identity):
        """Equipment on which this user may create a ticket; the client never guesses one."""
        with public_errors(), self._service(identity).transaction() as db:
            user = db.execute('SELECT active FROM principals WHERE user_id=?', (identity.maintenance_user,)).fetchone()
            if user is None or user['active'] != 1:
                raise MaintenanceError('ACCESS_DENIED')
            return dict(equipment=[r[0] for r in db.execute(
                "SELECT p.equipment_id FROM permissions p JOIN equipment e USING(equipment_id) "
                "WHERE p.user_id=? AND p.tool='create_ticket' ORDER BY p.equipment_id", (identity.maintenance_user,))])

    # --- P5-S5 privacy surface: drafts only. A created ticket is a maintenance record without subject identifier.

    _EXPIRED = ('SELECT d.id FROM drafts d LEFT JOIN http_drafts h ON h.draft_id=d.id '
                'WHERE h.draft_id IS NULL OR h.expires<=?')

    def _storage(self):
        return CreationService(self.database, 'privacy-maintenance').transaction()

    def _owned_ids(self, db, subject):
        keys = self._subject_keys(subject)
        return [r[0] for r in db.execute(
            f"SELECT draft_id FROM http_drafts WHERE subject_key IN ({','.join('?' for _ in keys)}) ORDER BY rowid", keys)]

    def _delete(self, select):
        with public_errors():
            with self._drafts_lock(), self._storage() as db:
                db.execute('PRAGMA secure_delete=ON')
                ids = select(db)
                for table, column in (('approvals', 'draft_id'), ('creation_receipts', 'idempotency_key'),
                                      ('http_drafts', 'draft_id'), ('drafts', 'id')):
                    db.executemany(f'DELETE FROM {table} WHERE {column}=?', [(i,) for i in ids])
            for draft_id in ids:
                with suppress(OSError):
                    (self.locks / (draft_id + '.lock')).unlink()
            return len(ids)

    def count_expired(self, now=None):
        with public_errors(), self._storage() as db:
            return len(db.execute(self._EXPIRED, (time.time() if now is None else now,)).fetchall())

    def purge_expired(self, now=None):
        return self._delete(lambda db: [r[0] for r in db.execute(self._EXPIRED, (time.time() if now is None else now,))])

    def count_subject(self, subject):
        with public_errors(), self._storage() as db:
            return len(self._owned_ids(db, subject))

    def erase_subject(self, subject):
        return self._delete(lambda db: self._owned_ids(db, subject))

    def export_subject(self, subject):
        def text(row):
            try:
                return CreationService(self.database, row['maintenance_user'],
                                       codec=self.governance.codec)._ticket(row).model_dump()
            except (MaintenanceError, ValidationError):
                return '<unreadable>'  # Clear (pre-P07) or damaged: reported, never exported as if verified.
        with public_errors(), self._storage() as db:
            return [dict(draft_id=r['id'], status=r['status'], revision=r['revision'], expires=r['expires'],
                         maintenance_user=r['maintenance_user'], groups=json.loads(r['groups_json']),
                         source_conversation_id=r['source_conversation_id'], source_turn_id=r['source_turn_id'],
                         ticket=text(r), ticket_id=r['ticket_id'])
                    for draft_id in self._owned_ids(db, subject)
                    for r in db.execute('SELECT * FROM drafts d JOIN http_drafts h ON h.draft_id=d.id '
                                        'LEFT JOIN creation_receipts c ON c.idempotency_key=d.id WHERE d.id=?', (draft_id,))]


def tickets_from_environment(governance, *, conversations=None):
    """MAINTIDOC_TICKET_DATABASE unset: read-only API as before, ticket routes absent."""
    path = os.getenv('MAINTIDOC_TICKET_DATABASE')
    return TicketDrafts(path, governance, conversations=conversations) if path else None


def mount(app, service, *, dependency, guard, csrf_check, read_tickets, scoped):
    governance = service.governance

    async def governed(current, operation, *, request=None, charge=True, success=200):
        """CSRF, membership, quota, effect and live revalidation.

        GovernedHTTP writes the audit row of the response. Only a mutation that
        completed and whose response is then refused adds a row, because the
        refusal alone would hide the effect.
        """
        subject = current.identity.subject
        if request is not None:
            csrf_check(request, current)
        if not current.identity.groups:
            raise SecurityError('ACCESS_DENIED', 403)
        if charge:
            await anyio.to_thread.run_sync(governance.reserve, subject, 'mcp')
        result = await operation()
        try:
            await anyio.to_thread.run_sync(guard, current)
        except Exception:
            if request is not None:
                await anyio.to_thread.run_sync(governance.audit, subject, 'maintenance', success)
            raise
        return result

    def threaded(function, *args):
        async def run():
            return await anyio.to_thread.run_sync(function, *args)
        return run

    def source(current):
        return (lambda: scoped(current)) if scoped is not None else None

    @app.post('/api/v1/ticket-drafts', status_code=201)
    async def create_draft(payload: DraftRequest, request: Request, current: dependency):
        return (await governed(current, threaded(service.prepare, current.identity, payload, source(current)),
                               request=request, success=201)).model_dump()

    @app.get('/api/v1/ticket-drafts/{draft_id}')
    async def read_draft(draft_id: str, current: dependency):
        return (await governed(current, threaded(service.preview, current.identity, draft_id,
                                                 source(current)))).model_dump()

    @app.put('/api/v1/ticket-drafts/{draft_id}')
    async def edit_draft(draft_id: str, payload: EditRequest, request: Request, current: dependency):
        return (await governed(current, threaded(service.edit, current.identity, draft_id, payload, source(current)),
                               request=request)).model_dump()

    @app.post('/api/v1/ticket-drafts/{draft_id}/approve')
    async def approve_draft(draft_id: str, payload: ApproveRequest, request: Request, current: dependency):
        return await governed(current, threaded(service.approve, current.identity, draft_id, payload,
                                                lambda: guard(current), source(current)), request=request)

    @app.delete('/api/v1/ticket-drafts/{draft_id}')
    async def revoke_draft(draft_id: str, request: Request, current: dependency):
        return await governed(current, threaded(service.revoke, current.identity, draft_id), request=request)

    @app.get('/api/v1/ticket-equipment')
    async def ticket_equipment(current: dependency):
        return await governed(current, threaded(service.equipment, current.identity), charge=False)

    @app.get('/api/v1/tickets')
    async def open_tickets(equipment_id: str, current: dependency):
        # read_tickets is the existing guarded MCP read; it reserves its own quota.
        return await governed(current, lambda: read_tickets(current, equipment_id, 'get_open_tickets'), charge=False)
