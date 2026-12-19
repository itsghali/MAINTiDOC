"""P7-S1 channel-neutral application facade over Documentary, Jobs, and ConversationStore.

IDs carry no rights; every operation validates the current scoped identity and
re-authorizes completed answers from SessionStore via Documentary.load.
"""
from __future__ import annotations

from maintidoc.assistant.conversations import (
    Conversation,
    ConversationStore,
    ConversationSummary,
    P7_S1_ACTIVE_CHANNELS,
    SubmitTurnRequest,
    TicketPreview,
    TransientImageRef,
    Turn,
    TurnState,
    TurnSubmissionResponse,
    VerifiedAnswer,
)
from maintidoc.ingestion.model import IngestionError
from maintidoc.security.identity import SecurityError

_JOB_TO_TURN_STATE: dict[str, TurnState] = {
    'QUEUED': 'queued',
    'RUNNING': 'running',
    'CANCELLING': 'cancelling',
    'COMPLETE': 'complete',
    'FAILED': 'failed',
    'CANCELLED': 'cancelled',
}


class ConversationFacade:
    """Channel-neutral facade over Documentary.scoped / ask_workflow / public_result / Jobs."""

    def __init__(self, store: ConversationStore, documentary, *, jobs=None, governance=None):
        self.store = store
        self.documentary = documentary
        self.jobs = jobs
        self.governance = governance

    def _minimize_question(self, text: str) -> str:
        if self.governance is not None:
            minimized = self.governance.guard.minimize(text)
            self.governance.guard.inspect(minimized)
            return minimized
        return text

    def _minimize_title(self, title: str | None) -> str | None:
        if title is None:
            return None
        clean = ' '.join(title.split()).strip()
        if not clean:
            return None
        if self.governance is not None:
            clean = self.governance.guard.minimize(clean)
            self.governance.guard.inspect(clean)
        return clean[:120]

    def create_conversation(self, app, *, title: str | None = None, channel: str = 'web') -> ConversationSummary:
        app.check()
        if channel not in P7_S1_ACTIVE_CHANNELS:
            raise SecurityError('INVALID_ARGUMENTS', 422)
        safe_title = self._minimize_title(title)
        summary = self.store.create(app.SUBJECT, title=safe_title)
        app.check()
        return summary

    def list_conversations(self, app) -> list[ConversationSummary]:
        app.check()
        items = self.store.list(app.SUBJECT)
        app.check()
        return items

    def _reauthorize_turn(self, app, conversation_id: str, turn: Turn) -> Turn:
        if turn.state in {'queued', 'running', 'cancelling'} and turn.job_id and self.jobs is not None:
            try:
                job_view = self.jobs.view(app, turn.job_id)
            except (SecurityError, IngestionError) as error:
                code = getattr(error, 'code', 'ACCESS_DENIED')
                return Turn(
                    **{**turn.model_dump(), 'state': 'failed', 'error': code, 'verified_answer': None}
                )
            mapped = _JOB_TO_TURN_STATE.get(job_view.get('status', ''), 'failed')
            if mapped == 'complete':
                raw_result = job_view.get('result')
                verified = VerifiedAnswer.model_validate(raw_result)
                self.store.update_turn(
                    app.SUBJECT,
                    conversation_id,
                    turn.turn_id,
                    state='complete',
                    session_id=verified.session_id,
                    verified_answer=None,
                )
                return Turn(
                    **{
                        **turn.model_dump(),
                        'state': 'complete',
                        'session_id': verified.session_id,
                        'verified_answer': verified,
                    }
                )
            if mapped in {'failed', 'cancelled'}:
                err = job_view.get('error') or ('EXECUTION_CANCELLED' if mapped == 'cancelled' else 'EXECUTION_FAILED')
                self.store.update_turn(
                    app.SUBJECT,
                    conversation_id,
                    turn.turn_id,
                    state=mapped,
                    error=err,
                    verified_answer=None,
                )
                return Turn(**{**turn.model_dump(), 'state': mapped, 'error': err, 'verified_answer': None})
            if mapped != turn.state:
                self.store.update_turn(app.SUBJECT, conversation_id, turn.turn_id, state=mapped)
                return Turn(**{**turn.model_dump(), 'state': mapped})
            return turn

        if turn.state == 'complete' and turn.session_id:
            # Always re-authorize completed runs against current user rights and authority stamp.
            try:
                loaded = self.documentary.load(app, turn.session_id)
                verified = VerifiedAnswer.model_validate(loaded)
                return Turn(**{**turn.model_dump(), 'verified_answer': verified, 'error': None})
            except IngestionError as error:
                return Turn(**{**turn.model_dump(), 'verified_answer': None, 'error': error.code})
        return turn

    def get_conversation(self, app, conversation_id: str) -> Conversation:
        app.check()
        convo = self.store.get(app.SUBJECT, conversation_id)
        turns = [self._reauthorize_turn(app, conversation_id, t) for t in convo.turns]
        session_refs: list[str] = []
        source_refs: list[str] = []
        for t in turns:
            if t.session_id and t.session_id not in session_refs:
                session_refs.append(t.session_id)
            if t.verified_answer:
                for ev in t.verified_answer.evidence:
                    if ev.source_sha256 not in source_refs:
                        source_refs.append(ev.source_sha256)
        app.check()
        return Conversation(
            conversation_id=convo.conversation_id,
            title=convo.title,
            revision=convo.revision,
            turns=turns,
            session_refs=session_refs,
            source_refs=source_refs,
            created_at=convo.created_at,
            updated_at=convo.updated_at,
            expires_at=convo.expires_at,
        )

    def submit_turn(self, app, conversation_id: str, request: SubmitTurnRequest) -> TurnSubmissionResponse:
        app.check()
        if request.channel not in P7_S1_ACTIVE_CHANNELS:
            raise SecurityError('INVALID_ARGUMENTS', 422)
        question = self._minimize_question(request.question)
        if not question or not question.strip():
            raise SecurityError('INVALID_ARGUMENTS', 422)

        transient_refs: list[TransientImageRef] = []
        if request.photo_id is not None:
            photo = next((p for p in app.registered_images() if p['id'] == request.photo_id), None)
            if photo is None:
                raise IngestionError('ACCESS_DENIED')
            transient_refs.append(
                TransientImageRef(photo_id=photo['id'], photo_sha256=photo['sha256'], transient=True)
            )

        convo, existing = self.store.find_turn_by_request(
            app.SUBJECT,
            conversation_id,
            request.request_id,
            channel=request.channel,
            question=question,
            photo_id=request.photo_id,
            equipment_id=request.equipment_id,
        )
        if existing is not None:
            refreshed = self._reauthorize_turn(app, conversation_id, existing)
            app.check()
            return TurnSubmissionResponse(
                conversation_id=convo.conversation_id,
                revision=convo.revision,
                turn=refreshed,
                deduplicated=True,
            )

        if self.jobs is not None:
            job = self.jobs.submit(app, question, request.photo_id)
            try:
                updated, turn, deduplicated = self.store.append_turn(
                    app.SUBJECT,
                    conversation_id,
                    request_id=request.request_id,
                    channel=request.channel,
                    question=question,
                    transient_image_refs=transient_refs,
                    state=_JOB_TO_TURN_STATE.get(job['status'], 'queued'),
                    job_id=job['job_id'],
                    equipment_id=request.equipment_id,
                )
            except Exception:
                try:
                    self.jobs.cancel(app, job['job_id'])
                except Exception:
                    pass
                raise
            app.check()
            return TurnSubmissionResponse(
                conversation_id=updated.conversation_id,
                revision=updated.revision,
                turn=turn,
                deduplicated=deduplicated,
            )

        result = self.documentary.ask(app, question, request.photo_id)
        verified = VerifiedAnswer.model_validate(result)
        updated, turn, deduplicated = self.store.append_turn(
            app.SUBJECT,
            conversation_id,
            request_id=request.request_id,
            channel=request.channel,
            question=question,
            transient_image_refs=transient_refs,
            state='complete',
            session_id=verified.session_id,
            verified_answer=None,
            equipment_id=request.equipment_id,
        )
        app.check()
        return TurnSubmissionResponse(
            conversation_id=updated.conversation_id,
            revision=updated.revision,
            turn=Turn(**{**turn.model_dump(), 'verified_answer': verified}),
            deduplicated=deduplicated,
        )

    def cancel_turn(self, app, conversation_id: str, turn_id: str) -> Conversation:
        app.check()
        convo = self.store.get(app.SUBJECT, conversation_id)
        target = next((t for t in convo.turns if t.turn_id == turn_id), None)
        if target is None:
            raise IngestionError('ACCESS_DENIED')
        if target.job_id and target.state in {'queued', 'running', 'cancelling'} and self.jobs is not None:
            job_view = self.jobs.cancel(app, target.job_id)
            mapped = _JOB_TO_TURN_STATE.get(job_view.get('status', ''), 'cancelled')
            err = job_view.get('error') or ('EXECUTION_CANCELLED' if mapped == 'cancelled' else None)
            self.store.update_turn(
                app.SUBJECT,
                conversation_id,
                turn_id,
                state=mapped,
                error=err,
            )
        return self.get_conversation(app, conversation_id)
