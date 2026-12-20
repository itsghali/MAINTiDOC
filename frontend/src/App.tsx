import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ApiClientError, MaintidocApiClient, createRequestId } from './shared/api/client';
import type {
  Conversation,
  ConversationSummary,
  DocumentEntry,
  HealthStatus,
  SessionInfo,
  Turn,
  TurnState,
  VerifiedEvidence,
} from './shared/api/types';
import { detectPlatform } from './shared/platform/platform';

const ACTIVE_TURN_STATES = new Set<TurnState>(['queued', 'running', 'cancelling']);

const TURN_STATE_LABELS: Record<TurnState, string> = {
  queued: 'En file',
  running: 'En cours',
  cancelling: 'Annulation…',
  complete: 'Terminé',
  failed: 'Interrompu',
  cancelled: 'Annulé',
};

function isActiveTurn(turn: Turn): boolean {
  return ACTIVE_TURN_STATES.has(turn.state);
}

/** Server re-authorization codes that may clear on the next read (lock contention, store outage). */
const TRANSIENT_READ_ERRORS = new Set(['RESOURCE_LIMIT', 'AUTHORITY_UNAVAILABLE', 'STORAGE_UNAVAILABLE']);
/** Extra reads allowed for a complete turn whose answer could not be re-authorized transiently. */
const MAX_TRANSIENT_RECHECKS = 8;
/** Elapsed polling duration after which an active turn displays a clear long-wait hint. */
const ACTIVE_POLL_SLOW_MS = 120_000;

function mergePolledConversation(prev: Conversation | null, next: Conversation): Conversation {
  if (!prev || prev.conversation_id !== next.conversation_id) return next;
  const prevById = new Map(prev.turns.map((t) => [t.turn_id, t]));
  return {
    ...next,
    turns: next.turns.map((t) => {
      if (t.state === 'complete' && !t.verified_answer && !t.error && t.session_id) {
        const prior = prevById.get(t.turn_id);
        if (prior && prior.session_id === t.session_id && prior.verified_answer) {
          return { ...t, verified_answer: prior.verified_answer };
        }
      }
      return t;
    }),
  };
}

function needsRecheck(turn: Turn): boolean {
  return (
    turn.state === 'complete' &&
    !turn.verified_answer &&
    turn.error !== null &&
    turn.error !== undefined &&
    TRANSIENT_READ_ERRORS.has(turn.error)
  );
}

/** Status banner text once no turn is active: success only for a verified, complete last turn. */
function settledStatus(convo: Conversation, recheckTimedOut = false): string {
  const last = convo.turns.length > 0 ? convo.turns[convo.turns.length - 1] : null;
  if (!last) return '';
  if (last.state === 'complete' && last.verified_answer) {
    return 'Réponse vérifiée disponible.';
  }
  if (last.state === 'cancelled') {
    return `Demande annulée (${last.error ?? 'EXECUTION_CANCELLED'}).`;
  }
  if (recheckTimedOut && last.error) {
    return `Vérification expirée (${last.error}). Cliquez sur Actualiser pour réessayer.`;
  }
  return `Réponse indisponible (${last.error ?? 'EXECUTION_FAILED'}).`;
}

function stateBadgeClass(state: TurnState): string {
  if (state === 'failed') return 'badge badge-error';
  if (state === 'cancelled' || state === 'cancelling' || state === 'queued' || state === 'running') {
    return 'badge badge-warn';
  }
  return 'badge';
}

export function App() {
  const platform = useMemo(() => detectPlatform(), []);
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [status, setStatus] = useState('');
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeConversation, setActiveConversation] = useState<Conversation | null>(null);
  const [documents, setDocuments] = useState<DocumentEntry[]>([]);
  const [question, setQuestion] = useState('');
  const [photoFile, setPhotoFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [creatingConversation, setCreatingConversation] = useState(false);
  const [cancellingTurnId, setCancellingTurnId] = useState<string | null>(null);
  const [selectedEvidence, setSelectedEvidence] = useState<VerifiedEvidence | null>(null);
  const [equipmentId, setEquipmentId] = useState('');
  const [equipmentResult, setEquipmentResult] = useState('');
  const [healthStatus, setHealthStatus] = useState<HealthStatus['status'] | null>(null);
  const photoInputRef = useRef<HTMLInputElement | null>(null);
  const selectedIdRef = useRef<string | null>(null);
  selectedIdRef.current = selectedId;

  const resetAuthenticatedState = useCallback(() => {
    setSession(null);
    setConversations([]);
    setSelectedId(null);
    setActiveConversation(null);
    setDocuments([]);
    setSelectedEvidence(null);
    setEquipmentResult('');
    setHealthStatus(null);
  }, []);

  const api = useMemo(
    () =>
      new MaintidocApiClient(() => {
        resetAuthenticatedState();
      }),
    [resetAuthenticatedState]
  );

  const handleError = useCallback((err: unknown) => {
    if (err instanceof ApiClientError) {
      setStatus(err.message);
      return;
    }
    if (err instanceof Error && err.message) {
      setStatus(err.message);
      return;
    }
    setStatus('Traitement indisponible. Réessayez.');
  }, []);

  const loadSidebar = useCallback(async () => {
    const [docs, convos] = await Promise.all([api.listDocuments(), api.listConversations()]);
    setDocuments(docs);
    setConversations(convos);
    return convos;
  }, [api]);

  const openConversation = useCallback(
    async (conversationId: string) => {
      setSelectedId(conversationId);
      setSelectedEvidence(null);
      const convo = await api.getConversation(conversationId);
      setActiveConversation(convo);
      return convo;
    },
    [api]
  );

  const refreshSession = useCallback(
    async (loadInitialData: boolean) => {
      try {
        const info = await api.getSession();
        api.setSession(info.csrf);
        setSession((prev) =>
          prev && prev.subject === info.subject && prev.csrf === info.csrf ? prev : info
        );
        setAuthChecked(true);
        if (loadInitialData) {
          const convos = await loadSidebar();
          if (convos.length > 0 && !selectedIdRef.current) {
            await openConversation(convos[0].conversation_id);
          }
        }
        return true;
      } catch (err) {
        api.clearSession();
        resetAuthenticatedState();
        setAuthChecked(true);
        if (err instanceof ApiClientError && err.status !== 401) {
          setStatus(err.message);
        }
        return false;
      }
    },
    [api, loadSidebar, openConversation, resetAuthenticatedState]
  );

  useEffect(() => {
    void refreshSession(true);
  }, [refreshSession]);

  const sessionSubject = session?.subject ?? null;

  useEffect(() => {
    if (!sessionSubject) return;
    let cancelled = false;
    let timer: number | undefined;
    const checkHealth = async () => {
      try {
        const res = await api.getHealth();
        if (cancelled) return;
        setHealthStatus(res.status);
        // R1-B: poll quickly while the runtime prepares; slowly while degraded or
        // unavailable so a server-side bounded retry and recovery become visible.
        if (res.status === 'starting' || res.status === 'warming') {
          timer = window.setTimeout(() => {
            void checkHealth();
          }, 5000);
        } else if (res.status === 'degraded' || res.status === 'unavailable') {
          timer = window.setTimeout(() => {
            void checkHealth();
          }, 30000);
        }
      } catch {
        // Ignore transient health probe errors; regular requests enforce auth/availability.
      }
    };
    void checkHealth();
    return () => {
      cancelled = true;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [api, sessionSubject]);

  useEffect(() => {
    if (!sessionSubject) return;
    const onVisibility = () => {
      if (!document.hidden) {
        void refreshSession(false);
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    const interval = window.setInterval(() => {
      void refreshSession(false);
    }, 15000);
    return () => {
      document.removeEventListener('visibilitychange', onVisibility);
      window.clearInterval(interval);
    };
  }, [sessionSubject, refreshSession]);

  const hasPendingTurn = Boolean(activeConversation?.turns.some(isActiveTurn));
  const hasRecheckTurn = Boolean(activeConversation?.turns.some(needsRecheck));
  const shouldPoll = hasPendingTurn || hasRecheckTurn;

  useEffect(() => {
    if (!sessionSubject || !selectedId || !shouldPoll) return;
    let cancelled = false;
    let timer: number | undefined;
    let transientRechecks = 0;
    const pollStartedAt = Date.now();

    const poll = async () => {
      try {
        const lightPoll = hasPendingTurn;
        let convo = await api.getConversation(
          selectedId,
          lightPoll ? { includeCompletedAnswers: false } : undefined
        );
        if (cancelled) return;
        if (lightPoll && !convo.turns.some(isActiveTurn)) {
          // The settled job view already re-authorized its answer. Render it now,
          // then re-authorize every older turn before treating the read as final.
          setActiveConversation((prev) => mergePolledConversation(prev, convo));
          try {
            convo = await api.getConversation(selectedId);
          } catch (error) {
            if (error instanceof ApiClientError && error.status === 403) {
              setActiveConversation(null);
            }
            throw error;
          }
          if (cancelled) return;
        }
        setActiveConversation((prev) =>
          lightPoll ? mergePolledConversation(prev, convo) : convo
        );
        if (!convo.turns.some(isActiveTurn)) {
          // A finished turn whose answer hit a transient read error is read again (bounded)
          // instead of freezing the banner on that error.
          if (convo.turns.some(needsRecheck) && transientRechecks < MAX_TRANSIENT_RECHECKS) {
            transientRechecks += 1;
            setStatus('Vérification de la réponse…');
          } else {
            const timedOut =
              convo.turns.some(needsRecheck) && transientRechecks >= MAX_TRANSIENT_RECHECKS;
            setStatus(settledStatus(convo, timedOut));
            void loadSidebar().catch(() => {});
            return;
          }
        } else if (Date.now() - pollStartedAt >= ACTIVE_POLL_SLOW_MS) {
          setStatus('Traitement long en cours. Vous pouvez actualiser ou annuler le tour.');
        }
      } catch (err) {
        if (cancelled) return;
        handleError(err);
      }
      if (!cancelled) {
        timer = window.setTimeout(() => {
          void poll();
        }, 1500);
      }
    };

    timer = window.setTimeout(() => {
      void poll();
    }, 1500);

    return () => {
      cancelled = true;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [api, handleError, hasPendingTurn, shouldPoll, loadSidebar, selectedId, sessionSubject]);

  const handleCreateConversation = async () => {
    if (creatingConversation) return;
    setStatus('');
    setCreatingConversation(true);
    try {
      const created = await api.createConversation(platform.channel);
      setSelectedId(created.conversation_id);
      setActiveConversation(null);
      setSelectedEvidence(null);
      await loadSidebar();
      await openConversation(created.conversation_id);
    } catch (err) {
      handleError(err);
    } finally {
      setCreatingConversation(false);
    }
  };

  const handleSelectConversation = async (conversationId: string) => {
    setStatus('');
    try {
      await openConversation(conversationId);
    } catch (err) {
      handleError(err);
    }
  };

  const handleSubmitTurn = async (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || submitting) return;

    setSubmitting(true);
    setStatus('Enregistrement de votre demande…');
    try {
      let targetConversationId = selectedId;
      if (!targetConversationId) {
        const created = await api.createConversation(platform.channel);
        targetConversationId = created.conversation_id;
        setSelectedId(targetConversationId);
      }

      let photoId: string | null = null;
      if (photoFile) {
        const uploaded = await api.uploadPhoto(photoFile);
        photoId = uploaded.id;
      }

      await api.submitTurn(targetConversationId, {
        request_id: createRequestId(),
        question: trimmed,
        photo_id: photoId,
        channel: platform.channel,
      });

      setQuestion('');
      setPhotoFile(null);
      if (photoInputRef.current) {
        photoInputRef.current.value = '';
      }

      const [convo] = await Promise.all([
        api.getConversation(targetConversationId),
        loadSidebar(),
      ]);
      setActiveConversation(convo);
      setStatus(convo.turns.some(isActiveTurn) ? 'Demande en cours de traitement.' : settledStatus(convo));
    } catch (err) {
      handleError(err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelTurn = async (conversationId: string, turnId: string) => {
    setCancellingTurnId(turnId);
    try {
      const updated = await api.cancelTurn(conversationId, turnId);
      setActiveConversation(updated);
      setStatus('Annulation demandée. L’étape en cours peut se terminer.');
      await loadSidebar();
    } catch (err) {
      handleError(err);
    } finally {
      setCancellingTurnId(null);
    }
  };

  const handleEquipmentLookup = async (event: React.FormEvent) => {
    event.preventDefault();
    const id = equipmentId.trim();
    if (!id) return;
    setStatus('');
    try {
      const [history, tickets] = await Promise.all([
        api.getEquipmentHistory(id),
        api.getEquipmentTickets(id),
      ]);
      const histText = history.records.join('\n') || 'aucun élément';
      const ticketText = tickets.tickets.map((t) => `${t.ticket_id} — ${t.title} (${t.status})`).join('\n') || 'aucun';
      setEquipmentResult(`Historique :\n${histText}\n\nTickets ouverts :\n${ticketText}`);
    } catch (err) {
      handleError(err);
    }
  };

  const handleLogout = async () => {
    try {
      await api.logout();
      resetAuthenticatedState();
      setStatus('Déconnexion effectuée.');
    } catch (err) {
      resetAuthenticatedState();
      handleError(err);
    }
  };

  return (
    <>
      <header className="app-header">
        <strong className="app-header-brand">MAINTiDOC</strong>
        <span className="app-header-subtitle">Assistance documentaire maintenance</span>
        <div className="app-header-meta">
          <span className="badge">{platform.platformLabel}</span>
          {session && healthStatus && (
            <span
              className={
                healthStatus === 'warming' || healthStatus === 'starting'
                  ? 'badge badge-warn'
                  : healthStatus === 'degraded' || healthStatus === 'unavailable'
                    ? 'badge badge-error'
                    : 'badge'
              }
            >
              {healthStatus === 'starting'
                ? 'Démarrage…'
                : healthStatus === 'warming'
                  ? 'Chargement des modèles… (les questions attendent la fin)'
                  : healthStatus === 'degraded'
                    ? 'Mode dégradé (mémoire insuffisante pour la configuration normale)'
                    : healthStatus === 'unavailable'
                      ? 'Service temporairement indisponible (mémoire)'
                      : 'Modèles prêts'}
            </span>
          )}
          {session && (
            <>
              <span>{session.subject}</span>
              <button type="button" className="button-secondary" onClick={() => void handleLogout()}>
                Se déconnecter
              </button>
            </>
          )}
        </div>
      </header>

      <main className="app-main">
        <div className="status-banner" role="status" aria-live="polite">
          {status}
        </div>

        {!authChecked && <p>Vérification de la session…</p>}

        {authChecked && !session && (
          <section id="welcome" className="welcome-section">
            <p className="eyebrow">ESPACE DOCUMENTAIRE</p>
            <h1>Vos manuels. Des réponses sourcées.</h1>
            <p>Consultez les documents autorisés pour votre compte et suivez vos conversations.</p>
            <a className="button" href={platform.loginHref}>
              Se connecter
            </a>
          </section>
        )}

        {session && (
          <section id="workspace" className="workspace-grid">
            <aside className="sidebar-stack">
              <div className="panel">
                <h2>Conversations</h2>
                <button type="button" disabled={creatingConversation} onClick={() => void handleCreateConversation()}>
                  {creatingConversation ? 'Création…' : 'Nouvelle conversation'}
                </button>
                <ul className="conversation-list">
                  {conversations.length === 0 && <li>Aucune conversation active.</li>}
                  {conversations.map((item) => (
                    <li key={item.conversation_id}>
                      <button
                        type="button"
                        className={
                          item.conversation_id === selectedId
                            ? 'conversation-item-btn is-active'
                            : 'conversation-item-btn'
                        }
                        onClick={() => void handleSelectConversation(item.conversation_id)}
                      >
                        <span>{item.title || `Conversation ${item.conversation_id.slice(0, 8)}`}</span>
                        <span className="conversation-item-meta">
                          {item.turn_count} tour{item.turn_count > 1 ? 's' : ''}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="panel">
                <h2>Vos documents</h2>
                <ul className="doc-list">
                  {documents.length === 0 && <li>Aucun document autorisé.</li>}
                  {documents.map((doc) => (
                    <li key={doc.source_sha256}>
                      <a
                        href={api.documentPdfUrl(doc.source_sha256)}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        {doc.name}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="panel">
                <h2>Maintenance (lecture seule)</h2>
                <form className="maintenance-form" onSubmit={(e) => void handleEquipmentLookup(e)}>
                  <label htmlFor="equipment-id">Identifiant d’équipement</label>
                  <input
                    id="equipment-id"
                    maxLength={80}
                    value={equipmentId}
                    onChange={(e) => setEquipmentId(e.target.value)}
                    placeholder="Identifiant autorisé"
                  />
                  <div className="composer-actions">
                    <button type="submit" className="button-secondary">
                      Consulter
                    </button>
                  </div>
                </form>
                {equipmentResult && <div className="maintenance-output">{equipmentResult}</div>}
                <p className="note">
                  Service de démonstration. Aucun pilotage ni diagnostic garanti. Création de ticket indisponible dans cet espace.
                </p>
              </div>
            </aside>

            <div className="panel">
              <div className="conversation-header">
                <div>
                  <h2>
                    {activeConversation
                      ? activeConversation.title || `Conversation ${activeConversation.conversation_id.slice(0, 8)}`
                      : 'Nouvelle conversation'}
                  </h2>
                  {activeConversation && (
                    <span className="conversation-item-meta">
                      ID {activeConversation.conversation_id.slice(0, 8)} · révision {activeConversation.revision}
                    </span>
                  )}
                </div>
                {activeConversation && (
                  <button
                    type="button"
                    className="button-secondary"
                    onClick={() => void handleSelectConversation(activeConversation.conversation_id)}
                  >
                    Actualiser
                  </button>
                )}
              </div>

              <div className="turns-list">
                {(!activeConversation || activeConversation.turns.length === 0) && (
                  <p>Posez une question documentaire ou joignez une photographie pour démarrer la conversation.</p>
                )}

                {activeConversation?.turns.map((turn) => (
                  <article key={turn.turn_id} className="turn-card">
                    <div className="turn-meta">
                      <strong>Tour #{turn.sequence}</strong>
                      <span className={stateBadgeClass(turn.state)}>{TURN_STATE_LABELS[turn.state]}</span>
                    </div>

                    <p className="turn-question">{turn.question}</p>

                    {turn.transient_image_refs.length > 0 && (
                      <p className="conversation-item-meta">
                        Photographie jointe ({turn.transient_image_refs.length})
                      </p>
                    )}

                    {isActiveTurn(turn) && (
                      <div className="turn-actions">
                        <button
                          type="button"
                          className="button-danger"
                          disabled={cancellingTurnId === turn.turn_id || turn.state === 'cancelling'}
                          onClick={() => void handleCancelTurn(activeConversation.conversation_id, turn.turn_id)}
                        >
                          {turn.state === 'cancelling' || cancellingTurnId === turn.turn_id
                            ? 'Annulation demandée…'
                            : 'Annuler le tour'}
                        </button>
                      </div>
                    )}

                    {turn.error && (
                      <div className="answer-block">
                        <span className="badge badge-error">{turn.error}</span>
                      </div>
                    )}

                    {turn.verified_answer && (
                      <div className="answer-block">
                        {turn.verified_answer.retrieval_degraded && (
                          <p role="status">
                            Reclassement indisponible. La recherche hybride a été utilisée.
                          </p>
                        )}

                        {turn.verified_answer.answer.claims.map((claim, idx) => (
                          <div key={`${turn.turn_id}-claim-${idx}`}>
                            <p className="claim-item">
                              {claim.statement} [{claim.source_id}]
                            </p>
                            {claim.quote && <p className="claim-quote">{claim.quote}</p>}
                          </div>
                        ))}

                        {turn.verified_answer.calculation && (
                          <p className="claim-item">
                            {turn.verified_answer.calculation.statement} [
                            {turn.verified_answer.calculation.source_ids.join(', ')}]
                          </p>
                        )}

                        {turn.verified_answer.partial_answer && (
                          <p>Les sources permettent de répondre à une partie de la question.</p>
                        )}

                        {turn.verified_answer.answer.observations.length > 0 && (
                          <p>
                            Observations photographiques :{' '}
                            {turn.verified_answer.answer.observations.join(' ; ')}
                          </p>
                        )}

                        {turn.verified_answer.answer.hypotheses.length > 0 && (
                          <p>
                            Hypothèses non confirmées :{' '}
                            {turn.verified_answer.answer.hypotheses.join(' ; ')}
                          </p>
                        )}

                        {turn.verified_answer.answer.clarification && (
                          <p>{turn.verified_answer.answer.clarification}</p>
                        )}

                        {(() => {
                          // P7-S2 Lot 6: "Preuves citées" lists only evidence referenced by a claim
                          // or calculation; other retrieved passages stay available, collapsed.
                          const va = turn.verified_answer;
                          const citedIds = new Set<string>([
                            ...va.answer.claims.map((c) => c.source_id),
                            ...(va.calculation?.source_ids ?? []),
                          ]);
                          const cited = va.evidence.filter((ev) => citedIds.has(ev.evidence_id));
                          const others = va.evidence.filter((ev) => !citedIds.has(ev.evidence_id));
                          const renderEvidence = (ev: (typeof va.evidence)[number]) => (
                            <button
                              key={ev.evidence_id}
                              type="button"
                              className="evidence-btn"
                              onClick={() => setSelectedEvidence(ev)}
                            >
                              {ev.evidence_id} · page {ev.page}
                              {ev.kind === 'visual' ? ' · preuve visuelle' : ''}
                            </button>
                          );
                          return (
                            <>
                              {cited.length > 0 && (
                                <>
                                  <h3>Preuves citées</h3>
                                  <div className="evidence-list">{cited.map(renderEvidence)}</div>
                                </>
                              )}
                              {others.length > 0 && (
                                <details className="evidence-others">
                                  <summary>Autres passages consultés ({others.length})</summary>
                                  <div className="evidence-list">{others.map(renderEvidence)}</div>
                                </details>
                              )}
                            </>
                          );
                        })()}
                      </div>
                    )}
                  </article>
                ))}
              </div>

              {selectedEvidence && (
                <div className="evidence-preview">
                  <div className="evidence-preview-header">
                    <span>
                      {selectedEvidence.document_id} · {selectedEvidence.evidence_id} · page{' '}
                      {selectedEvidence.page}
                    </span>
                    <button
                      type="button"
                      className="button-secondary"
                      onClick={() => setSelectedEvidence(null)}
                    >
                      Fermer l’aperçu
                    </button>
                  </div>
                  <img
                    src={api.documentPageUrl(selectedEvidence.source_sha256, selectedEvidence.page)}
                    alt={`Page ${selectedEvidence.page} de ${selectedEvidence.document_id}`}
                  />
                </div>
              )}

              <form className="composer-form" onSubmit={(e) => void handleSubmitTurn(e)}>
                <label htmlFor="turn-question">Votre question</label>
                <textarea
                  id="turn-question"
                  maxLength={2000}
                  required
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Quelle est la plage d’alimentation électrique du Searchline Excel ?"
                />

                <label htmlFor="turn-photo">Photographie (facultatif)</label>
                <input
                  ref={photoInputRef}
                  id="turn-photo"
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  onChange={(e) => setPhotoFile(e.target.files?.[0] ?? null)}
                />

                <div className="composer-actions">
                  <button type="submit" disabled={submitting || creatingConversation || hasPendingTurn}>
                    {submitting ? 'Envoi…' : 'Envoyer'}
                  </button>
                </div>
              </form>
            </div>
          </section>
        )}
      </main>
    </>
  );
}
