import {
  getJobStageLabel,
  type JobStage,
  type Turn,
  type TurnState,
} from '../../../shared/api';
import { t, type MessageKey } from '../../../shared/i18n';
import { Loading, SafeMarkdown } from '../../../shared/ui';
import { useAuth } from '../../auth';
import { CitationBadge } from '../../citations';
import { TicketCard } from '../../tickets';
import { isActiveTurn } from '../hooks/useConversationQueries';

interface TurnCardProps {
  conversationId: string;
  turn: Turn;
  hasPendingTurn: boolean;
  activeStage: JobStage | null;
  cancellingTurnId: string | null;
  ticketEquipment: string[] | null;
  equipmentId: string;
  onConfirmEquipment: (id: string) => void;
  onCancelTurn: (conversationId: string, turnId: string) => void;
  onLoadAnswer: (conversationId: string, turnId: string) => void;
  onTicketCreated: () => void;
}

function stateBadgeClass(state: TurnState): string {
  if (state === 'failed') return 'badge badge-error';
  if (state === 'cancelled' || state === 'cancelling' || state === 'queued' || state === 'running') {
    return 'badge badge-warn';
  }
  return 'badge';
}

function turnStateLabel(state: TurnState): string {
  return t(`turn.state.${state}` as MessageKey);
}

export function TurnCard({
  conversationId,
  turn,
  hasPendingTurn,
  activeStage,
  cancellingTurnId,
  ticketEquipment,
  equipmentId,
  onConfirmEquipment,
  onCancelTurn,
  onLoadAnswer,
  onTicketCreated,
}: TurnCardProps) {
  const { api, ticketFlows, setTicketFlow } = useAuth();
  const active = isActiveTurn(turn);
  const va = turn.verified_answer;

  const citedIds = new Set<string>(
    va
      ? [...va.answer.claims.map((c) => c.source_id), ...(va.calculation?.source_ids ?? [])]
      : []
  );
  const cited = va ? va.evidence.filter((ev) => citedIds.has(ev.evidence_id)) : [];
  const others = va ? va.evidence.filter((ev) => !citedIds.has(ev.evidence_id)) : [];

  const claimQuoteBySource = new Map<string, string>();
  if (va) {
    for (const claim of va.answer.claims) {
      if (claim.quote && !claimQuoteBySource.has(claim.source_id)) {
        claimQuoteBySource.set(claim.source_id, claim.quote);
      }
    }
  }

  return (
    <article className="turn-card" data-testid={`turn-card-${turn.sequence}`}>
      <div className="turn-meta">
        <h2 className="turn-heading">{t('assistant.turn_heading', { sequence: turn.sequence })}</h2>
        <span className={stateBadgeClass(turn.state)}>{turnStateLabel(turn.state)}</span>
      </div>

      <p className="turn-question">{turn.question}</p>

      {turn.transient_image_refs.length > 0 && (
        <p className="conversation-item-meta">
          {t('assistant.photo_attached', { count: turn.transient_image_refs.length })}
        </p>
      )}

      {active && (
        <div className="turn-active-bar">
          <Loading>
            {getJobStageLabel(
              activeStage ?? (turn.state === 'queued' ? 'queued' : turn.state === 'cancelling' ? 'cancelling' : 'running')
            )}
          </Loading>
          <div className="turn-actions">
            <button
              type="button"
              className="button-danger touch-target"
              disabled={cancellingTurnId === turn.turn_id || turn.state === 'cancelling'}
              onClick={() => onCancelTurn(conversationId, turn.turn_id)}
            >
              {turn.state === 'cancelling' || cancellingTurnId === turn.turn_id
                ? t('assistant.cancelling_turn')
                : t('assistant.cancel_turn')}
            </button>
          </div>
        </div>
      )}

      {turn.error && (
        <div className="answer-block" role="alert">
          <span className="badge badge-error">{turn.error}</span>
        </div>
      )}

      {turn.state === 'complete' && !va && !hasPendingTurn && (
        <button
          type="button"
          className="button-secondary touch-target"
          onClick={() => onLoadAnswer(conversationId, turn.turn_id)}
        >
          {t('assistant.load_answer')}
        </button>
      )}

      <div aria-live="polite" aria-atomic="false">
      {va && (
        <div className="answer-block">
          {va.retrieval_degraded && (
            <p role="status" className="notice notice-warn ranking-degraded">
              {va.decision_category === 'ranking_insufficient'
                ? t('assistant.ranking_insufficient')
                : t('assistant.ranking_degraded')}
            </p>
          )}

          {/* 1. Established by sources (FR-015, PDF §8) */}
          {(va.answer.claims.length > 0 || va.calculation) && (
            <section className="epistemic-section epistemic-established" data-testid="section-established">
              <div className="epistemic-header">
                <span className="badge badge-established">{t('assistant.section_established')}</span>
              </div>
              {va.answer.claims.map((claim, idx) => (
                <div key={`${turn.turn_id}-claim-${idx}`}>
                  <p className="claim-item">
                    <SafeMarkdown content={claim.statement} inline /> [{claim.source_id}]
                  </p>
                  {claim.quote && (
                    <p className="claim-quote">
                      <SafeMarkdown content={claim.quote} inline />
                    </p>
                  )}
                </div>
              ))}
              {va.calculation && (
                <p className="claim-item">
                  <SafeMarkdown content={va.calculation.statement} inline /> [
                  {va.calculation.source_ids.join(', ')}]
                </p>
              )}
            </section>
          )}

          {va.decision_category === 'documented_absence' && (
            <p role="status" className="notice notice-info">
              {t('assistant.documented_absence')}
            </p>
          )}

          {va.partial_answer && (
            <p className="notice notice-info" role="status">
              {t('assistant.partial_answer')}
            </p>
          )}

          {/* 2. Visual observations (FR-015, PDF §8) */}
          {va.answer.observations.length > 0 && (
            <section className="epistemic-section epistemic-observations" data-testid="section-observations">
              <div className="epistemic-header">
                <span className="badge badge-info">{t('assistant.section_observations')}</span>
              </div>
              <ul className="epistemic-list">
                {va.answer.observations.map((obs, idx) => (
                  <li key={`${turn.turn_id}-obs-${idx}`}>
                    <SafeMarkdown content={obs} inline />
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* 3. Unconfirmed hypotheses (FR-015, PDF §8) */}
          {va.answer.hypotheses.length > 0 && (
            <section className="epistemic-section epistemic-hypotheses" data-testid="section-hypotheses">
              <div className="epistemic-header">
                <span className="badge badge-warn">{t('assistant.section_hypotheses')}</span>
              </div>
              <ul className="epistemic-list">
                {va.answer.hypotheses.map((hyp, idx) => (
                  <li key={`${turn.turn_id}-hyp-${idx}`}>
                    <SafeMarkdown content={hyp} inline />
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Documentary Clarification Gate (PDF §8) */}
          {(va.answer.decision === 'clarify' || Boolean(va.answer.clarification)) && (
            <section className="notice notice-warn clarification-card" role="status" data-testid="clarification-card">
              <strong>{t('assistant.section_clarification')}</strong>
              {va.answer.clarification && <SafeMarkdown content={va.answer.clarification} />}
              <p className="conversation-item-meta">{t('assistant.clarification_reply_hint')}</p>
            </section>
          )}

          {/* Documentary Abstention Gate (PDF §8) */}
          {va.answer.decision === 'abstain' &&
            va.answer.claims.length === 0 &&
            !va.answer.clarification && (
              <section className="notice notice-warn abstention-card" role="status" data-testid="abstention-card">
                <strong>{t('assistant.section_abstention')}</strong>
                <p>{t('assistant.abstention_hint')}</p>
              </section>
            )}

          {/* Cited and other evidence */}
          {cited.length > 0 && (
            <>
              <h3>{t('citations.cited_heading')}</h3>
              <div className="evidence-list">
                {cited.map((ev) => (
                  <CitationBadge
                    key={ev.evidence_id}
                    evidence={ev}
                    excerptOverride={ev.text ?? claimQuoteBySource.get(ev.evidence_id) ?? null}
                  />
                ))}
              </div>
            </>
          )}

          {others.length > 0 && (
            <details className="evidence-others">
              <summary>{t('citations.others_summary', { count: others.length })}</summary>
              <div className="evidence-list">
                {others.map((ev) => (
                  <CitationBadge key={ev.evidence_id} evidence={ev} />
                ))}
              </div>
            </details>
          )}
        </div>
      )}
      </div>

      {turn.state === 'complete' && Boolean(ticketEquipment?.length) && (
        <TicketCard
          api={api}
          turnId={turn.turn_id}
          answerVisible={Boolean(va)}
          proposable={va?.answer.decision === 'answer' && va.answer.claims.length > 0}
          creatable={ticketEquipment ?? []}
          equipmentId={equipmentId}
          onEquipment={onConfirmEquipment}
          flow={ticketFlows[turn.turn_id]}
          onFlow={setTicketFlow}
          onCreated={onTicketCreated}
          onDenied={(deniedTurnId) => onLoadAnswer(conversationId, deniedTurnId)}
        />
      )}
    </article>
  );
}
