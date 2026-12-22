"""P3-S1 isolated graph. Trusted service ports; no MCP transport or creation API.

Caller supplies authenticated identity. Graph/checkpointer stay server-private;
they are not an authorization boundary for arbitrary client state updates.
"""
from maintidoc.observability import observed, ACTIVE
from copy import deepcopy
from dataclasses import dataclass
from typing import Annotated, Callable, Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import Field

from maintidoc.assistant.grounding import (
    StrictModel, apply_review, validate_answer, validate_packet, safe_response, PHOTO_UNKNOWN,
)
from maintidoc.ingestion.model import IngestionError


class Request(StrictModel):
    user_id: Annotated[str, Field(min_length=1, max_length=200)]
    groups: Annotated[list[str], Field(min_length=1)]
    query: Annotated[str, Field(min_length=1, max_length=8000)]
    equipment_id: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    has_photo: bool = False


class History(StrictModel):
    equipment_id: Annotated[str, Field(min_length=1, max_length=200)]
    records: Annotated[list[str], Field(max_length=100)]


class TicketDraft(StrictModel):
    equipment_id: Annotated[str, Field(min_length=1, max_length=200)]
    title: Annotated[str, Field(min_length=1, max_length=250)]
    description: Annotated[str, Field(min_length=1, max_length=4000)]


class State(TypedDict, total=False):
    request: dict
    status: str
    evidence: list
    history: dict
    answer: dict
    ticket_draft: dict
    mcp_calls: int
    model_calls: int
    events: list[str]
    error_code: str
    approval_status: str
    approved_draft_sha256: str
    approved_user_id: str


@dataclass(frozen=True)
class ReviewedSubset:
    """Trusted adapter result after a fresh review of these original claims."""
    indices: tuple[int, ...]
    critique: dict


@dataclass(frozen=True)
class StrictDocumentaryResult:
    """Result from the trusted, budgeted R2 text verifier, not model output."""
    answer: dict


def dedupe_claims(answer):
    """R10: drop verbatim repeated claims (same statement and source) after review.

    Index-bound calculations are left untouched.
    """
    if 'calculation' in answer:
        return answer
    seen, claims = set(), []
    for claim in answer.get('claims', []):
        key = (' '.join(str(claim.get('statement', '')).split()).casefold(), claim.get('source_id'))
        if key not in seen:
            seen.add(key)
            claims.append(claim)
    return answer if len(claims) == len(answer.get('claims', [])) else dict(answer, claims=claims)


@dataclass(frozen=True)
class Ports:
    # These are trusted implementations, not functions selected by model output.
    authorize: Callable[[Request], bool]
    assess: Callable[[Request], Literal['ready', 'clarify', 'abstain', 'refused']]
    retrieve: Callable[[Request], list]
    get_equipment_history: Callable[[Request], dict]
    generate: Callable[[Request, list], dict]
    review: Callable[[Request, dict, list], dict | ReviewedSubset | StrictDocumentaryResult]


def build_graph(ports: Ports, budget=None, draft_builder=None, checkpointer=None, approval_handler=None, documentary_only=False, ticket_requested=True, *, allow_visual=False, generic_documentary=False, equipment_guard=None):
    """Build a fresh server-private graph. No resume/create operation in S1.

    Counter bounds cover ports in this graph only. S2 must meter actual nested
    model/tool invocations when wiring production adapters.

    ``equipment_guard(request, answer, evidence) -> answer`` (P02b, CHG-0461) is a
    trusted deterministic gate run on every verified answer; it may only remove
    claims or substitute a fixed clarification.
    """
    def guarded(request, answer, evidence):
        if equipment_guard is None:
            return answer
        checked_answer = equipment_guard(request, answer, evidence)
        validate_answer(checked_answer, evidence, request.has_photo, allow_visual=allow_visual and documentary_only,
                        generic_documentary=generic_documentary and documentary_only)
        if (checked_answer['claims'] and not {c['source_id'] for c in checked_answer['claims']}
                <= {c['source_id'] for c in answer['claims']}):
            raise IngestionError('CONSISTENCY_FAILED')
        return checked_answer

    def checked(state):
        request = Request.model_validate(state['request'])
        if ports.authorize(request) is not True:
            raise IngestionError('ACCESS_DENIED')
        return request

    def node(name, action):
        @observed('graph.' + name)
        def execute(state):
            events = state.get('events', []) + [name]
            try:
                update = action(deepcopy(state))
                # Recheck after each external operation before advancing.
                checked(state)
                if budget is not None:
                    update.update(model_calls=budget.model, mcp_calls=budget.mcp)
                    ACTIVE.get().count(model_calls=budget.model,mcp_calls=budget.mcp)
                return dict(update, events=events)
            except Exception as exc:
                if (active := ACTIVE.get()) is not None:
                    active.status = 'error'
                    active.inner_failure(exc)
                # No raw exceptions, tool payloads or model output in error result.
                allowed = {'ACCESS_DENIED', 'RESOURCE_LIMIT', 'MODEL_UNAVAILABLE', 'STORAGE_UNAVAILABLE', 'CONSISTENCY_FAILED',
                           'HISTORY_UNAVAILABLE', 'CPU_FALLBACK_REFUSED', 'UNSUPPORTED_CITATION',
                           'INVALID_RESPONSE', 'PHOTO_CLARIFICATION_REQUIRED','UNTRUSTED_DATA','SENSITIVE_DATA',
                           'MAINTENANCE_UNAVAILABLE', 'EQUIPMENT_NOT_FOUND', 'ENCODING_FAILED'}
                code = exc.code if isinstance(exc, IngestionError) and exc.code in allowed else 'STAGE_FAILED'
                return dict(status='error', error_code=code, evidence=[], history={},
                            answer={}, ticket_draft={}, events=events,
                            **(dict(model_calls=budget.model,mcp_calls=budget.mcp) if budget else {}))
        return execute

    def initialize(state):
        request = checked(state)
        # Discard caller-supplied derived state/counters on a new invocation.
        status = ports.assess(request)
        if status not in {'ready', 'clarify', 'abstain', 'refused'}:
            raise ValueError('invalid assessment')
        if not documentary_only and status == 'ready' and (request.equipment_id is None or not request.equipment_id.strip()):
            status = 'clarify'
        return dict(status=status, evidence=[], history={}, answer={}, ticket_draft={},
                    mcp_calls=0, model_calls=0, error_code='')

    def retrieve(state):
        evidence = ports.retrieve(checked(state))
        validate_packet(evidence)
        return dict(evidence=evidence, status='ready' if evidence else 'abstain')

    def history(state):
        request = checked(state)
        if state['mcp_calls'] >= 3:
            raise IngestionError('RESOURCE_LIMIT')
        if budget is not None:
            budget.charge('mcp', 'get_equipment_history')
        value = History.model_validate(ports.get_equipment_history(request))
        if value.equipment_id != request.equipment_id:
            raise ValueError('equipment mismatch')
        return dict(history=value.model_dump(), mcp_calls=state['mcp_calls'] + 1)

    def generate(state):
        request = checked(state)
        if state['model_calls'] >= 6:
            raise IngestionError('RESOURCE_LIMIT')
        answer = ports.generate(request, state['evidence'])
        validate_answer(answer, state['evidence'], request.has_photo,allow_visual=allow_visual and documentary_only,
                        generic_documentary=generic_documentary and documentary_only)
        if answer['decision'] != 'answer' and not answer['claims']:
            # Terminal answers do not go through the critic. Unverified visual
            # observations cannot become an alternative channel for assertions.
            answer = deepcopy(answer)
            answer['observations'] = []
            if request.has_photo and answer['photo_status'] != 'readable_identified':
                answer = safe_response(PHOTO_UNKNOWN,True,answer['photo_status']=='unreadable')
        return dict(answer=answer, model_calls=state['model_calls'] + 1,
                    status='ready' if answer['claims'] else answer['decision'])

    def verify(state):
        request = checked(state)
        if state['model_calls'] >= 6:
            raise IngestionError('RESOURCE_LIMIT')
        review = ports.review(request, state['answer'], state['evidence'])
        candidate = state['answer']
        if isinstance(review, StrictDocumentaryResult):
            if (not documentary_only or request.has_photo
                    or ('calculation' in review.answer and not generic_documentary)
                    or review.answer['observations']
                    or review.answer['hypotheses']):
                raise IngestionError('INVALID_RESPONSE')
            answer = dedupe_claims(validate_answer(review.answer, state['evidence'],
                                     allow_visual=allow_visual and documentary_only,
                                     generic_documentary=generic_documentary and documentary_only))
            answer = guarded(request, answer, state['evidence'])
            return dict(answer=answer, model_calls=state['model_calls'] + 1,
                        status='ready' if answer['decision'] == 'answer' else answer['decision'])
        subset_used = isinstance(review, ReviewedSubset)
        if subset_used:
            if (not documentary_only or request.has_photo
                    or candidate['decision'] != 'answer' or 'calculation' in candidate
                    or candidate['observations'] or candidate['hypotheses']
                    or not 0 < len(review.indices) < len(candidate['claims'])
                    or tuple(sorted(set(review.indices))) != review.indices
                    or any(type(i) is not int or not 0 <= i < len(candidate['claims']) for i in review.indices)
                    or review.critique.get('answer_coverage') not in {'partial', 'ambiguous'}
                    or (not generic_documentary and review.critique.get('answer_coverage') != 'partial')):
                raise IngestionError('INVALID_RESPONSE')
            candidate = dict(candidate, claims=[candidate['claims'][i] for i in review.indices])
            review = review.critique
        answer = dedupe_claims(apply_review(candidate, review, request.has_photo))
        evidence = state['evidence']
        if subset_used and answer['claims'] and not review.get('contradiction'):
            cited_ids = {c['source_id'] for c in answer['claims']}
            evidence = [e for e in state['evidence'] if e['evidence_id'] in cited_ids]
        validate_answer(answer, evidence, request.has_photo,allow_visual=allow_visual and documentary_only,
                        generic_documentary=generic_documentary and documentary_only)
        answer = guarded(request, answer, evidence)
        result = dict(answer=answer, model_calls=state['model_calls'] + 1,
                      status='ready' if answer['decision'] == 'answer' else answer['decision'])
        if subset_used and evidence is not state['evidence']:
            result['evidence'] = evidence
        return result

    def draft(state):
        request = checked(state)
        # Deterministic draft from verified statements only; history is separate
        # untrusted data and is not converted into documentary assertions.
        description = '\n'.join(f"{c['statement']} [{c['source_id']}]" for c in state['answer']['claims'])
        value = TicketDraft(equipment_id=request.equipment_id,
                            title='Demande de revue documentaire maintenance',
                            description=description)
        if draft_builder is not None:
            value = TicketDraft.model_validate(draft_builder(request, state['answer']))
            if value.equipment_id != request.equipment_id:
                raise IngestionError('INVALID_RESPONSE')
        return dict(ticket_draft=value.model_dump(), status='awaiting_approval')

    graph = StateGraph(State)
    for name, action in [('verifier_acces', initialize), ('recherche_rag', retrieve),
                         ('appel_mcp_historique', history), ('synthese_reponse', generate),
                         ('verification_references', verify), ('preparation_ticket', draft)]:
        graph.add_node(name, node(name, action))
    graph.add_node('interruption_approbation_humaine',
                   node('interruption_approbation_humaine',approval_handler) if approval_handler else lambda state: {})
    graph.add_edge(START, 'verifier_acces')
    sequence = ['verifier_acces', 'recherche_rag', 'appel_mcp_historique',
                'synthese_reponse', 'verification_references', 'preparation_ticket']
    for current, following in zip(sequence, sequence[1:]):
        if documentary_only and current == 'recherche_rag':
            following = 'synthese_reponse'
        if (documentary_only or not ticket_requested) and current == 'verification_references':
            graph.add_edge(current, END)
            continue
        graph.add_conditional_edges(current,
            lambda state, target=following: target if state['status'] == 'ready' else END,
            [following, END])
    graph.add_conditional_edges('preparation_ticket',
        lambda state: 'interruption_approbation_humaine' if state['status'] == 'awaiting_approval' else END,
        ['interruption_approbation_humaine', END])
    graph.add_edge('interruption_approbation_humaine', END)
    return graph.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver(),
                         interrupt_before=['interruption_approbation_humaine'])
