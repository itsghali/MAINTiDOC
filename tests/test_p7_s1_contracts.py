"""P7-S1 contract tests: Conversation, Turn, Channel-Neutral Facade, and SessionStore isolation."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace

from cryptography.fernet import Fernet
from PIL import Image
from pydantic import ValidationError
import pytest

from maintidoc.assistant.conversations import (
    Conversation,
    ConversationStore,
    SubmitTurnRequest,
    TicketPreview,
    Turn,
    VerifiedAnswer,
)
from maintidoc.assistant.sessions import SessionStore
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.conversations import ConversationFacade
from maintidoc.security.documents import Documentary, Photos
from maintidoc.security.governance import Governance, Policy
from maintidoc.security.identity import SecurityError
from maintidoc.security.jobs import Jobs


def _sample_png() -> bytes:
    buf = io.BytesIO()
    Image.new('RGB', (24, 24), color=(10, 80, 160)).save(buf, format='PNG')
    return buf.getvalue()


def _sample_public_result(session_id: str, source_sha: str, text: str = 'Pression 2 bar.') -> dict:
    return {
        'session_id': session_id,
        'answer': {
            'decision': 'answer',
            'claims': [{'statement': text, 'source_id': 'doc-p1-e1', 'quote': text}],
            'observations': [],
            'hypotheses': [],
            'clarification': '',
            'photo_status': 'not_provided',
        },
        'evidence': [
            {
                'evidence_id': 'doc-p1-e1',
                'page': 1,
                'document_id': 'manual-a',
                'source_sha256': source_sha,
                'kind': 'text',
                'text': text,
            }
        ],
        'budget': {'model': 1, 'mcp': 0},
    }


def test_pydantic_contracts_strict_and_ordered():
    sha = 'a' * 64
    cid = '1' * 32
    tid = '2' * 32
    sid = '3' * 32
    ans = VerifiedAnswer.model_validate(_sample_public_result(sid, sha))
    t1 = Turn(
        turn_id=tid,
        sequence=1,
        request_id='req-00000001',
        channel='web',
        question='Quelle est la pression ?',
        state='complete',
        session_id=sid,
        verified_answer=ans,
        created_at=100,
        updated_at=101,
    )
    convo = Conversation(
        conversation_id=cid,
        title='Pression',
        revision=1,
        turns=[t1],
        session_refs=[sid],
        source_refs=[sha],
        created_at=100,
        updated_at=101,
        expires_at=3700,
    )
    assert convo.turns[0].sequence == 1

    # Non-contiguous turn sequence is rejected.
    with pytest.raises(ValidationError):
        Conversation(
            conversation_id=cid,
            revision=1,
            turns=[Turn(**{**t1.model_dump(), 'sequence': 2})],
            created_at=100,
            updated_at=101,
            expires_at=3700,
        )

    # Extra fields are forbidden everywhere.
    with pytest.raises(ValidationError):
        SubmitTurnRequest.model_validate({'request_id': 'req-12345678', 'question': 'Test', 'subject': 'alice'})

    # Real graph budget includes an 'events' list alongside integer counters.
    with_events = VerifiedAnswer.model_validate(
        {
            **_sample_public_result(sid, sha),
            'budget': {'model': 4, 'mcp': 0, 'events': [{'count': 1, 'kind': 'model', 'operation': 'cpu_query'}]},
        }
    )
    assert with_events.budget['model'] == 4
    with pytest.raises(ValidationError):
        VerifiedAnswer.model_validate(
            {**_sample_public_result(sid, sha), 'budget': {'model': 'four', 'mcp': 0}}
        )

    # TicketPreview is strictly read-only.
    preview = TicketPreview(
        equipment_id='DEMO-GAZ-001',
        ticket_id='T-001',
        title='Voyant rouge',
        description='Controle alimentation',
        status='open',
    )
    assert preview.read_only is True
    with pytest.raises(ValidationError):
        TicketPreview(
            equipment_id='DEMO-GAZ-001',
            title='Voyant rouge',
            description='Controle',
            status='open',
            read_only=False,
        )


def test_conversation_store_encryption_dedup_and_sessionstore_separation(tmp_path):
    key = Fernet.generate_key().decode()
    hmac_key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy(), hmac_keys=hmac_key)
    session_store = gov.store
    # Seed a synthetic SessionStore row so we can prove ConversationStore never rewrites it.
    with session_store.transaction() as conn:
        conn.execute(
            'INSERT INTO sessions(id, owner, document_sha, status, revision, runtime_stamp) VALUES (?,?,?,?,?,?)',
            ('a' * 32, session_store.owner_key('alice'), 'b' * 64, 'COMPLETE', 0, 'stamp-1'),
        )
    before_bytes = session_store.path.read_bytes()

    conv_store = ConversationStore(tmp_path / 'conv', codec=gov.codec)
    created = conv_store.create('alice', title='Test', now=1000)
    assert conv_store.owner_key('alice') != session_store.owner_key('alice')

    t1_convo, t1, dedup1 = conv_store.append_turn(
        'alice',
        created.conversation_id,
        request_id='req-alpha-01',
        channel='web',
        question='Question secret check',
        transient_image_refs=[],
        state='queued',
        job_id='c' * 32,
        now=1001,
    )
    assert dedup1 is False and t1_convo.revision == 1 and t1.sequence == 1

    # Duplicate request_id with identical payload returns same turn.
    _, t1_again, dedup2 = conv_store.append_turn(
        'alice',
        created.conversation_id,
        request_id='req-alpha-01',
        channel='web',
        question='Question secret check',
        transient_image_refs=[],
        state='queued',
        job_id='d' * 32,
        now=1002,
    )
    assert dedup2 is True and t1_again.turn_id == t1.turn_id and t1_again.job_id == 'c' * 32

    # Same request_id with different payload raises CONVERSATION_CONFLICT.
    with pytest.raises(IngestionError, match='CONVERSATION_CONFLICT'):
        conv_store.append_turn(
            'alice',
            created.conversation_id,
            request_id='req-alpha-01',
            channel='web',
            question='Different question',
            transient_image_refs=[],
            state='queued',
            now=1003,
        )

    # Foreign user gets ACCESS_DENIED (IDs carry no rights).
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        conv_store.get('bob', created.conversation_id, now=1004)
    assert conv_store.list('bob', now=1004) == []

    # Payload is encrypted on disk; plaintext question/title never appear in SQLite bytes.
    raw_conv_db = conv_store.path.read_bytes()
    assert b'Question secret check' not in raw_conv_db

    # SessionStore file was not rewritten.
    assert session_store.path.read_bytes() == before_bytes


def test_facade_reauthorizes_on_read_and_isolates_photos_and_channels(tmp_path):
    key = Fernet.generate_key().decode()
    gov = Governance(tmp_path / 'gov', key, Policy())
    photos = Photos(tmp_path / 'photos', key)
    conv_store = ConversationStore(tmp_path / 'conv', codec=gov.codec)

    alice_photo = photos.put('alice', _sample_png())
    bob_photo = photos.put('bob', _sample_png())
    allowed_sha = 'e' * 64
    revoked = {'flag': False}
    ask_calls = []

    class FakeDocumentary:
        def ask(self, app, question, photo_id=None):
            ask_calls.append((app.SUBJECT, question, photo_id))
            return _sample_public_result('f' * 32, allowed_sha)

        def load(self, app, sid):
            if revoked['flag']:
                raise IngestionError('ACCESS_DENIED')
            return _sample_public_result(sid, allowed_sha)

    facade = ConversationFacade(conv_store, FakeDocumentary(), governance=gov)

    def make_app(subject):
        return SimpleNamespace(
            SUBJECT=subject,
            check=lambda: gov.assert_not_erased(subject),
            registered_images=lambda: photos.entries(subject),
        )

    alice_app = make_app('alice')
    bob_app = make_app('bob')

    summary = facade.create_conversation(alice_app, channel='desktop_tauri')

    # Deferred channels are rejected in P7-S1.
    with pytest.raises(SecurityError, match='INVALID_ARGUMENTS'):
        facade.submit_turn(
            alice_app,
            summary.conversation_id,
            SubmitTurnRequest(request_id='req-voice-01', question='Allo', channel='voice'),
        )

    # Foreign photo_id is rejected before any model execution.
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        facade.submit_turn(
            alice_app,
            summary.conversation_id,
            SubmitTurnRequest(
                request_id='req-photo-bob',
                question='Analyse photo',
                photo_id=bob_photo['id'],
                channel='web',
            ),
        )
    assert ask_calls == []

    # Valid photo submission executes once and deduplicates on retry.
    req = SubmitTurnRequest(
        request_id='req-photo-alice',
        question='Analyse cette photo',
        photo_id=alice_photo['id'],
        channel='desktop_tauri',
    )
    res1 = facade.submit_turn(alice_app, summary.conversation_id, req)
    res2 = facade.submit_turn(alice_app, summary.conversation_id, req)
    assert res1.deduplicated is False and res2.deduplicated is True
    assert res1.turn.turn_id == res2.turn.turn_id
    assert len(ask_calls) == 1
    assert res1.turn.transient_image_refs[0].photo_sha256 == alice_photo['sha256']

    # Foreign user cannot read Alice's conversation.
    with pytest.raises(IngestionError, match='ACCESS_DENIED'):
        facade.get_conversation(bob_app, summary.conversation_id)

    # Revoking source rights hides cached answer on re-read (fail closed).
    convo_ok = facade.get_conversation(alice_app, summary.conversation_id)
    assert convo_ok.turns[0].verified_answer is not None
    revoked['flag'] = True
    convo_revoked = facade.get_conversation(alice_app, summary.conversation_id)
    assert convo_revoked.turns[0].verified_answer is None
    assert convo_revoked.turns[0].error == 'ACCESS_DENIED'
