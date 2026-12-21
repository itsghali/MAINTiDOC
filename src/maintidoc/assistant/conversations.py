"""P7-S1 channel-neutral conversation and turn contracts and encrypted store.

Conversations are strictly separate from SessionStore checkpoints, which are
never rewritten or mutated here.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
from typing import Annotated, Any, Literal
from uuid import uuid4

from filelock import FileLock, Timeout
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from maintidoc.ingestion.model import IngestionError, canonical, digest
from maintidoc.maintenance.contracts import EquipmentId

ID_PATTERN = r'^[0-9a-f]{32}$'
SHA256_PATTERN = r'^[0-9a-f]{64}$'
REQUEST_ID_PATTERN = r'^[A-Za-z0-9_.-]{8,64}$'

ConversationId = Annotated[str, Field(pattern=ID_PATTERN)]
TurnId = Annotated[str, Field(pattern=ID_PATTERN)]
RequestId = Annotated[str, Field(pattern=REQUEST_ID_PATTERN)]
Sha256Hex = Annotated[str, Field(pattern=SHA256_PATTERN)]
PhotoId = Annotated[str, Field(pattern=ID_PATTERN)]

Channel = Literal['web', 'desktop_tauri', 'telegram', 'voice', 'avatar', 'live_video']
P7_S1_ACTIVE_CHANNELS = frozenset({'web', 'desktop_tauri'})
TurnState = Literal['queued', 'running', 'cancelling', 'complete', 'failed', 'cancelled']
# Turn states that can never change once persisted (CHG-0342 race fix).
STICKY_TERMINAL_TURN_STATES: frozenset[str] = frozenset({'failed', 'cancelled'})


class ContractModel(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid', allow_inf_nan=False)


class TransientImageRef(ContractModel):
    photo_id: PhotoId
    photo_sha256: Sha256Hex | None = None
    transient: Literal[True] = True


class VerifiedEvidence(ContractModel):
    evidence_id: Annotated[str, Field(min_length=1, max_length=128)]
    page: Annotated[int, Field(ge=1)]
    document_id: Annotated[str, Field(min_length=1, max_length=256)]
    source_sha256: Sha256Hex
    kind: Literal['text', 'visual']
    text: str | None = Field(default=None, max_length=8000)


class VerifiedAnswer(ContractModel):
    session_id: Annotated[str, Field(min_length=1, max_length=64)]
    answer: dict[str, Any]
    evidence: Annotated[list[VerifiedEvidence], Field(max_length=32)]
    budget: dict[str, Any]
    calculation: dict[str, Any] | None = None
    partial_answer: bool | None = None
    decision_category: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    retrieval_degraded: bool | None = None

    @field_validator('budget')
    @classmethod
    def _validate_budget(cls, value: dict[str, Any]) -> dict[str, Any]:
        for key, item in value.items():
            if key == 'events':
                if not isinstance(item, list) or any(not isinstance(ev, dict) for ev in item):
                    raise ValueError('budget.events must be a list of dicts')
            elif type(item) is not int:
                raise ValueError(f'budget.{key} must be an int')
        return value


class TicketPreview(ContractModel):
    equipment_id: EquipmentId
    ticket_id: Annotated[str, Field(min_length=1, max_length=100)] | None = None
    title: Annotated[str, Field(min_length=1, max_length=250)]
    description: Annotated[str, Field(min_length=1, max_length=4000)]
    status: Literal['open', 'in_progress', 'draft']
    read_only: Literal[True] = True
    demo_fictional: Literal[True] = True


class Turn(ContractModel):
    turn_id: TurnId
    sequence: Annotated[int, Field(ge=1)]
    request_id: RequestId
    channel: Channel
    question: Annotated[str, Field(min_length=1, max_length=2000)]
    transient_image_refs: Annotated[list[TransientImageRef], Field(default_factory=list, max_length=4)]
    state: TurnState
    job_id: ConversationId | None = None
    session_id: ConversationId | None = None
    error: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    error_reason: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    verified_answer: VerifiedAnswer | None = None
    ticket_preview: TicketPreview | None = None
    created_at: Annotated[int, Field(ge=0)]
    updated_at: Annotated[int, Field(ge=0)]


class Conversation(ContractModel):
    conversation_id: ConversationId
    title: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    revision: Annotated[int, Field(ge=0)]
    turns: Annotated[list[Turn], Field(default_factory=list, max_length=200)]
    session_refs: Annotated[list[ConversationId], Field(default_factory=list, max_length=200)]
    source_refs: Annotated[list[Sha256Hex], Field(default_factory=list, max_length=200)]
    created_at: Annotated[int, Field(ge=0)]
    updated_at: Annotated[int, Field(ge=0)]
    expires_at: Annotated[int, Field(ge=0)]

    @model_validator(mode='after')
    def _validate_turn_order(self):
        expected = list(range(1, len(self.turns) + 1))
        actual = [t.sequence for t in self.turns]
        if actual != expected:
            raise ValueError('Turns must have strictly contiguous 1..N sequence numbers')
        return self


class ConversationSummary(ContractModel):
    conversation_id: ConversationId
    title: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    revision: Annotated[int, Field(ge=0)]
    turn_count: Annotated[int, Field(ge=0)]
    created_at: Annotated[int, Field(ge=0)]
    updated_at: Annotated[int, Field(ge=0)]
    expires_at: Annotated[int, Field(ge=0)]


class CreateConversationRequest(ContractModel):
    title: Annotated[str, Field(min_length=1, max_length=120)] | None = None
    channel: Channel = 'web'


class SubmitTurnRequest(ContractModel):
    request_id: RequestId
    question: Annotated[str, Field(min_length=1, max_length=2000)]
    photo_id: PhotoId | None = None
    channel: Channel = 'web'
    equipment_id: EquipmentId | None = None


class TurnSubmissionResponse(ContractModel):
    conversation_id: ConversationId
    revision: Annotated[int, Field(ge=0)]
    turn: Turn
    deduplicated: bool = False


def _checksum(value: Any) -> str:
    return digest(canonical(value).encode('utf-8'))


def _request_fingerprint(channel: str, question: str, photo_id: str | None, equipment_id: str | None) -> str:
    return _checksum(dict(channel=channel, question=question, photo_id=photo_id, equipment_id=equipment_id))


def _derive_title(question: str) -> str:
    compact = ' '.join(question.split()).strip()
    if len(compact) <= 80:
        return compact or 'Conversation'
    return compact[:79].rstrip() + '…'


class ConversationStore:
    """Encrypted, owner-bound conversation store separate from SessionStore."""

    def __init__(self, root: Path | str, *, codec=None, retention: int = 3600):
        self.codec = codec
        self.retention = retention
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / 'conversations.sqlite3'
        try:
            with self.transaction() as conn:
                conn.execute('PRAGMA journal_mode=WAL')
                conn.executescript(
                    '''
                    CREATE TABLE IF NOT EXISTS conversations (
                        id TEXT PRIMARY KEY,
                        owner TEXT NOT NULL,
                        revision INTEGER NOT NULL DEFAULT 0,
                        payload TEXT NOT NULL,
                        payload_sha TEXT NOT NULL,
                        created_at INTEGER NOT NULL,
                        updated_at INTEGER NOT NULL,
                        expires INTEGER NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS conversations_owner_idx ON conversations(owner, expires);
                    CREATE TABLE IF NOT EXISTS conversation_requests (
                        conversation_id TEXT NOT NULL,
                        request_id TEXT NOT NULL,
                        turn_id TEXT NOT NULL,
                        request_sha TEXT NOT NULL,
                        PRIMARY KEY (conversation_id, request_id)
                    );
                    '''
                )
                if self.codec:
                    conn.execute(
                        'CREATE TABLE IF NOT EXISTS private_format(id INTEGER PRIMARY KEY CHECK(id=1), key_id TEXT NOT NULL)'
                    )
                    row = conn.execute('SELECT key_id FROM private_format WHERE id=1').fetchone()
                    expected = self._format_key('storage-format')
                    candidates = self._format_key_candidates('storage-format')
                    if row is None:
                        if conn.execute('SELECT count(*) FROM conversations').fetchone()[0]:
                            raise IngestionError('CONSISTENCY_FAILED')
                        conn.execute('INSERT INTO private_format VALUES (1,?)', (expected,))
                    elif row['key_id'] not in candidates:
                        raise IngestionError('CONSISTENCY_FAILED')
        except sqlite3.Error:
            raise IngestionError('STORAGE_UNAVAILABLE') from None

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=5, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA synchronous=FULL')
        if self.codec:
            conn.execute('PRAGMA secure_delete=ON')
            conn.execute('PRAGMA max_page_count=' + str(self.codec.max_store_bytes // 4096))
        return conn

    @contextmanager
    def transaction(self):
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _format_key(self, label: str) -> str:
        return hashlib.sha256((self.codec.hmac_key + label.encode())).hexdigest()

    def _format_key_candidates(self, label: str) -> tuple[str, ...]:
        return tuple(
            dict.fromkeys(
                hashlib.sha256((k + label.encode())).hexdigest() for k in self.codec.verify_hmac_keys
            )
        )

    def owner_key(self, subject: str) -> str:
        if not self.codec:
            return subject
        return hashlib.sha256((self.codec.hmac_key + b'conversation-owner:' + subject.encode())).hexdigest()

    def owner_candidates(self, subject: str) -> tuple[str, ...]:
        if not self.codec:
            return (subject,)
        return tuple(
            dict.fromkeys(
                hashlib.sha256((k + b'conversation-owner:' + subject.encode())).hexdigest()
                for k in self.codec.verify_hmac_keys
            )
        )

    def _encode(self, value: dict) -> str:
        return self.codec.encode(value) if self.codec else canonical(value)

    def _decode(self, raw: str) -> dict:
        if self.codec:
            return self.codec.decode(raw)
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            raise IngestionError('CONSISTENCY_FAILED') from None

    @staticmethod
    def valid_id(conversation_id: str) -> None:
        if not isinstance(conversation_id, str) or not re.fullmatch(ID_PATTERN, conversation_id):
            raise IngestionError('ACCESS_DENIED')

    @contextmanager
    def lock(self, conversation_id: str):
        self.valid_id(conversation_id)
        try:
            with FileLock(self.root / (conversation_id + '.lock'), timeout=5, thread_local=False):
                yield
        except Timeout:
            raise IngestionError('RESOURCE_LIMIT') from None

    def _load_row(self, conn: sqlite3.Connection, owner: str, conversation_id: str, now: int) -> tuple[sqlite3.Row, Conversation]:
        candidates = self.owner_candidates(owner)
        placeholders = ','.join('?' for _ in candidates)
        row = conn.execute(
            f'SELECT * FROM conversations WHERE id=? AND owner IN ({placeholders}) AND expires>?',
            (conversation_id, *candidates, now),
        ).fetchone()
        if row is None:
            raise IngestionError('ACCESS_DENIED')
        payload = self._decode(row['payload'])
        if _checksum(payload) != row['payload_sha']:
            raise IngestionError('CONSISTENCY_FAILED')
        convo = Conversation.model_validate(payload)
        if convo.revision != row['revision'] or convo.conversation_id != conversation_id:
            raise IngestionError('CONSISTENCY_FAILED')
        return row, convo

    def create(self, owner: str, *, title: str | None = None, now: int | None = None) -> ConversationSummary:
        ts = int(time.time()) if now is None else int(now)
        cid = uuid4().hex
        expires = ts + (self.codec.retention if self.codec else self.retention)
        convo = Conversation(
            conversation_id=cid,
            title=title,
            revision=0,
            turns=[],
            session_refs=[],
            source_refs=[],
            created_at=ts,
            updated_at=ts,
            expires_at=expires,
        )
        data = convo.model_dump()
        encoded = self._encode(data)
        sha = _checksum(data)
        with self.lock(cid), self.transaction() as conn:
            conn.execute(
                'INSERT INTO conversations(id, owner, revision, payload, payload_sha, created_at, updated_at, expires) VALUES (?,?,?,?,?,?,?,?)',
                (cid, self.owner_key(owner), 0, encoded, sha, ts, ts, expires),
            )
        return ConversationSummary(
            conversation_id=cid,
            title=title,
            revision=0,
            turn_count=0,
            created_at=ts,
            updated_at=ts,
            expires_at=expires,
        )

    def list(self, owner: str, *, now: int | None = None) -> list[ConversationSummary]:
        ts = int(time.time()) if now is None else int(now)
        candidates = self.owner_candidates(owner)
        placeholders = ','.join('?' for _ in candidates)
        try:
            with self.transaction() as conn:
                rows = conn.execute(
                    f'SELECT payload, payload_sha, revision FROM conversations WHERE owner IN ({placeholders}) AND expires>? ORDER BY updated_at DESC, rowid DESC LIMIT 50',
                    (*candidates, ts),
                ).fetchall()
        except sqlite3.Error:
            raise IngestionError('STORAGE_UNAVAILABLE') from None
        summaries: list[ConversationSummary] = []
        for row in rows:
            payload = self._decode(row['payload'])
            if _checksum(payload) != row['payload_sha']:
                raise IngestionError('CONSISTENCY_FAILED')
            convo = Conversation.model_validate(payload)
            summaries.append(
                ConversationSummary(
                    conversation_id=convo.conversation_id,
                    title=convo.title,
                    revision=convo.revision,
                    turn_count=len(convo.turns),
                    created_at=convo.created_at,
                    updated_at=convo.updated_at,
                    expires_at=convo.expires_at,
                )
            )
        return summaries

    def get(self, owner: str, conversation_id: str, *, now: int | None = None) -> Conversation:
        ts = int(time.time()) if now is None else int(now)
        with self.lock(conversation_id), self.transaction() as conn:
            _, convo = self._load_row(conn, owner, conversation_id, ts)
            return convo

    def find_turn_by_request(
        self,
        owner: str,
        conversation_id: str,
        request_id: str,
        *,
        channel: str,
        question: str,
        photo_id: str | None,
        equipment_id: str | None,
        now: int | None = None,
    ) -> tuple[Conversation, Turn | None]:
        ts = int(time.time()) if now is None else int(now)
        req_sha = _request_fingerprint(channel, question, photo_id, equipment_id)
        with self.lock(conversation_id), self.transaction() as conn:
            _, convo = self._load_row(conn, owner, conversation_id, ts)
            req = conn.execute(
                'SELECT turn_id, request_sha FROM conversation_requests WHERE conversation_id=? AND request_id=?',
                (conversation_id, request_id),
            ).fetchone()
            if req is None:
                return convo, None
            if req['request_sha'] != req_sha:
                raise IngestionError('CONVERSATION_CONFLICT')
            existing = next((t for t in convo.turns if t.turn_id == req['turn_id']), None)
            if existing is None:
                raise IngestionError('CONSISTENCY_FAILED')
            return convo, existing

    def append_turn(
        self,
        owner: str,
        conversation_id: str,
        *,
        request_id: str,
        channel: Channel,
        question: str,
        transient_image_refs: list[TransientImageRef],
        state: TurnState,
        job_id: str | None = None,
        session_id: str | None = None,
        verified_answer: VerifiedAnswer | None = None,
        ticket_preview: TicketPreview | None = None,
        equipment_id: str | None = None,
        now: int | None = None,
    ) -> tuple[Conversation, Turn, bool]:
        ts = int(time.time()) if now is None else int(now)
        photo_id = transient_image_refs[0].photo_id if transient_image_refs else None
        req_sha = _request_fingerprint(channel, question, photo_id, equipment_id)
        with self.lock(conversation_id), self.transaction() as conn:
            row, convo = self._load_row(conn, owner, conversation_id, ts)
            req = conn.execute(
                'SELECT turn_id, request_sha FROM conversation_requests WHERE conversation_id=? AND request_id=?',
                (conversation_id, request_id),
            ).fetchone()
            if req is not None:
                if req['request_sha'] != req_sha:
                    raise IngestionError('CONVERSATION_CONFLICT')
                existing = next((t for t in convo.turns if t.turn_id == req['turn_id']), None)
                if existing is None:
                    raise IngestionError('CONSISTENCY_FAILED')
                return convo, existing, True

            turn = Turn(
                turn_id=uuid4().hex,
                sequence=len(convo.turns) + 1,
                request_id=request_id,
                channel=channel,
                question=question,
                transient_image_refs=transient_image_refs,
                state=state,
                job_id=job_id,
                session_id=session_id,
                verified_answer=verified_answer,
                ticket_preview=ticket_preview,
                created_at=ts,
                updated_at=ts,
            )
            turns = [*convo.turns, turn]
            session_refs = list(convo.session_refs)
            if session_id and session_id not in session_refs:
                session_refs.append(session_id)
            source_refs = list(convo.source_refs)
            if verified_answer:
                for ev in verified_answer.evidence:
                    if ev.source_sha256 not in source_refs:
                        source_refs.append(ev.source_sha256)

            updated = Conversation(
                conversation_id=convo.conversation_id,
                title=convo.title or _derive_title(question),
                revision=convo.revision + 1,
                turns=turns,
                session_refs=session_refs,
                source_refs=source_refs,
                created_at=convo.created_at,
                updated_at=ts,
                expires_at=convo.expires_at,
            )
            data = updated.model_dump()
            encoded = self._encode(data)
            sha = _checksum(data)
            changed = conn.execute(
                'UPDATE conversations SET revision=?, payload=?, payload_sha=?, updated_at=? WHERE id=? AND revision=?',
                (updated.revision, encoded, sha, ts, conversation_id, row['revision']),
            ).rowcount
            if changed != 1:
                raise IngestionError('SESSION_CONFLICT')
            conn.execute(
                'INSERT INTO conversation_requests(conversation_id, request_id, turn_id, request_sha) VALUES (?,?,?,?)',
                (conversation_id, request_id, turn.turn_id, req_sha),
            )
            return updated, turn, False

    def update_turn(
        self,
        owner: str,
        conversation_id: str,
        turn_id: str,
        *,
        state: TurnState | None = None,
        session_id: str | None = None,
        error: str | None = None,
        error_reason: str | None = None,
        verified_answer: VerifiedAnswer | None = None,
        ticket_preview: TicketPreview | None = None,
        now: int | None = None,
    ) -> Conversation:
        ts = int(time.time()) if now is None else int(now)
        with self.lock(conversation_id), self.transaction() as conn:
            row, convo = self._load_row(conn, owner, conversation_id, ts)
            idx = next((i for i, t in enumerate(convo.turns) if t.turn_id == turn_id), None)
            if idx is None:
                raise IngestionError('ACCESS_DENIED')
            cur = convo.turns[idx]
            if cur.state in STICKY_TERMINAL_TURN_STATES:
                # failed/cancelled are final: a late or concurrent write (e.g. a stale reader that
                # saw the job complete) must never resurrect the turn. No-op, no error.
                return convo
            new_turn = Turn(
                turn_id=cur.turn_id,
                sequence=cur.sequence,
                request_id=cur.request_id,
                channel=cur.channel,
                question=cur.question,
                transient_image_refs=cur.transient_image_refs,
                state=state or cur.state,
                job_id=cur.job_id,
                session_id=session_id if session_id is not None else cur.session_id,
                error=error if error is not None else cur.error,
                error_reason=error_reason if error_reason is not None else cur.error_reason,
                verified_answer=verified_answer if verified_answer is not None else cur.verified_answer,
                ticket_preview=ticket_preview if ticket_preview is not None else cur.ticket_preview,
                created_at=cur.created_at,
                updated_at=ts,
            )
            if new_turn == cur:
                return convo
            turns = list(convo.turns)
            turns[idx] = new_turn
            session_refs = list(convo.session_refs)
            if new_turn.session_id and new_turn.session_id not in session_refs:
                session_refs.append(new_turn.session_id)
            source_refs = list(convo.source_refs)
            if new_turn.verified_answer:
                for ev in new_turn.verified_answer.evidence:
                    if ev.source_sha256 not in source_refs:
                        source_refs.append(ev.source_sha256)
            updated = Conversation(
                conversation_id=convo.conversation_id,
                title=convo.title,
                revision=convo.revision + 1,
                turns=turns,
                session_refs=session_refs,
                source_refs=source_refs,
                created_at=convo.created_at,
                updated_at=ts,
                expires_at=convo.expires_at,
            )
            data = updated.model_dump()
            changed = conn.execute(
                'UPDATE conversations SET revision=?, payload=?, payload_sha=?, updated_at=? WHERE id=? AND revision=?',
                (updated.revision, self._encode(data), _checksum(data), ts, conversation_id, row['revision']),
            ).rowcount
            if changed != 1:
                raise IngestionError('SESSION_CONFLICT')
            return updated

    def count_expired(self, now: int | None = None) -> int:
        ts = int(time.time()) if now is None else int(now)
        with self.transaction() as conn:
            return conn.execute('SELECT count(*) FROM conversations WHERE expires<=?', (ts,)).fetchone()[0]

    def purge_expired(self, now: int | None = None) -> int:
        ts = int(time.time()) if now is None else int(now)
        with self.transaction() as conn:
            ids = [r[0] for r in conn.execute('SELECT id FROM conversations WHERE expires<=?', (ts,)).fetchall()]
            if not ids:
                return 0
            placeholders = ','.join('?' for _ in ids)
            conn.execute(f'DELETE FROM conversation_requests WHERE conversation_id IN ({placeholders})', ids)
            deleted = conn.execute(f'DELETE FROM conversations WHERE id IN ({placeholders})', ids).rowcount
        for cid in ids:
            lock_file = self.root / f'{cid}.lock'
            try:
                if lock_file.exists():
                    lock_file.unlink()
            except OSError:
                pass
        return deleted

    def export_subject(self, subject: str) -> list[dict]:
        candidates = self.owner_candidates(subject)
        placeholders = ','.join('?' for _ in candidates)
        with self.transaction() as conn:
            rows = conn.execute(
                f'SELECT id, revision, created_at, updated_at, expires FROM conversations WHERE owner IN ({placeholders}) ORDER BY created_at ASC',
                candidates,
            ).fetchall()
        return [
            dict(
                conversation_id=r['id'],
                revision=r['revision'],
                created_at=r['created_at'],
                updated_at=r['updated_at'],
                expires_at=r['expires'],
            )
            for r in rows
        ]

    def erase_subject(self, subject: str) -> int:
        candidates = self.owner_candidates(subject)
        placeholders = ','.join('?' for _ in candidates)
        with self.transaction() as conn:
            ids = [
                r[0]
                for r in conn.execute(
                    f'SELECT id FROM conversations WHERE owner IN ({placeholders})', candidates
                ).fetchall()
            ]
            if not ids:
                return 0
            id_placeholders = ','.join('?' for _ in ids)
            conn.execute(f'DELETE FROM conversation_requests WHERE conversation_id IN ({id_placeholders})', ids)
            deleted = conn.execute(f'DELETE FROM conversations WHERE id IN ({id_placeholders})', ids).rowcount
        for cid in ids:
            lock_file = self.root / f'{cid}.lock'
            try:
                if lock_file.exists():
                    lock_file.unlink()
            except OSError:
                pass
        return deleted
