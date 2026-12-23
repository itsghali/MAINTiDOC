import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { EquipmentPanel } from './features/tickets/EquipmentPanel';
import { TicketCard, type TicketFlow } from './features/tickets/TicketCard';
import { ApiClientError, MaintidocApiClient, createRequestId } from './shared/api/client';
import type {
  Conversation,
  ConversationSummary,
  DocumentEntry,
  HealthStatus,
  SessionInfo,
  Turn,
  TurnState,
  TurnSubmissionResponse,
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

function withoutAnswers(conversation: Conversation | null): Conversation | null {
  if (!conversation) return null;
  return {
    ...conversation,
    source_refs: [],
    turns: conversation.turns.map((turn) => ({ ...turn, verified_answer: null })),
  };
}

function updateTurn(convo: Conversation | null, result: TurnSubmissionResponse): Conversation | null {
  if (!convo || convo.conversation_id !== result.conversation_id || convo.revision > result.revision) {
    return convo;
  }
  const turns = convo.turns.filter((turn) => turn.turn_id !== result.turn.turn_id);
  turns.push(result.turn);
  return { ...convo, revision: result.revision, turns: turns.sort((a, b) => a.sequence - b.sequence) };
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

function settledStatus(last: Turn, recheckTimedOut = false): string {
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

function formatHealthBadge(status: HealthStatus['status'], reason: string | null): string {
  if (status === 'starting') return 'Démarrage…';
  if (status === 'warming') return 'Chargement des modèles… (les questions attendent la fin)';
  if (status === 'ready') return 'Modèles prêts';
  if (status === 'degraded') {
    switch (reason) {
      case 'MEMORY_HEADROOM_STAGED':
      case 'LOW_COMMIT_LEGACY_GUARD':
        return 'Mode dégradé (mémoire insuffisante pour la configuration normale)';
      case 'MODEL_UNAVAILABLE':
        return 'Mode dégradé (modèles ou runtime ML indisponibles)';
      case 'STORAGE_UNAVAILABLE':
        return 'Mode dégradé (stockage ou index indisponible)';
      case 'INVALID_CONFIG':
        return 'Mode dégradé (configuration runtime invalide)';
      case 'RESIDENCY_LOST':
        return 'Mode dégradé (modèles déchargés — rechargement à la demande)';
      case 'RESOURCE_LIMIT':
        return 'Mode dégradé (limite de ressources atteinte)';
      case 'PREWARM_FAILED':
        return 'Mode dégradé (échec du préchargement des modèles)';
      default:
        return reason ? `Mode dégradé (${reason})` : 'Mode dégradé';
    }
  }
  switch (reason) {
    case 'MEMORY_HEADROOM_UNAVAILABLE':
    case 'MEMORY_ADMISSION_REFUSED':
      return 'Service temporairement indisponible (mémoire insuffisante)';
    case 'RUNTIME_CLOSED':
      return 'Service arrêté';
    default:
      return reason
        ? `Service temporairement indisponible (${reason})`
        : 'Service temporairement indisponible';
  }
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
  const [equipmentReload, setEquipmentReload] = useState(0);
  // null: ticket creation is not available on this server or for this account.
  const [ticketEquipment, setTicketEquipment] = useState<string[] | null>(null);
  const [ticketFlows, setTicketFlows] = useState<Record<string, TicketFlow>>({});
  const [healthStatus, setHealthStatus] = useState<HealthStatus['status'] | null>(null);
  const [healthReason, setHealthReason] = useState<string | null>(null);
  const photoInputRef = useRef<HTMLInputElement | null>(null);
  const selectedIdRef = useRef<string | null>(null);
  const readRef = useRef<{ id: string; controller: AbortController; promise: Promise<Conversation> } | null>(null);
  const pollRef = useRef<AbortController | null>(null);
  const previousTurnRef = useRef<AbortController | null>(null);

  // Whose tickets are in memory. They survive a connection loss, not a logout or another account.
  const ticketOwnerRef = useRef<string | null>(null);
  const [reconnecting, setReconnecting] = useState(false);

  const resetAuthenticatedState = useCallback((connectionLost = false) => {
    readRef.current?.controller.abort();
    readRef.current = null;
    pollRef.current?.abort();
    previousTurnRef.current?.abort();
    selectedIdRef.current = null;
    setSession(null);
    setConversations([]);
    setSelectedId(null);
    setActiveConversation(null);
    setDocuments([]);
    setSelectedEvidence(null);
    setEquipmentId('');
    setTicketEquipment(null);
    if (!connectionLost) {
      ticketOwnerRef.current = null;
      setTicketFlows({});
    }
    setReconnecting(connectionLost && ticketOwnerRef.current !== null);
    setHealthStatus(null);
    setHealthReason(null);
  }, []);

  const api = useMemo(
    () =>
      new MaintidocApiClient(() => {
        resetAuthenticatedState();
      }),
    [resetAuthenticatedState]
  );

  const handleError = useCallback((err: unknown) => {
    if (err instanceof DOMException && err.name === 'AbortError') return;
    if (err instanceof ApiClientError) {
      if (err.status === 403 || err.status === 503) {
        setActiveConversation(withoutAnswers);
        setSelectedEvidence(null);
      }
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
      if (readRef.current?.id === conversationId) return readRef.current.promise;
      readRef.current?.controller.abort();
      pollRef.current?.abort();
      previousTurnRef.current?.abort();
      selectedIdRef.current = conversationId;
      setSelectedId(conversationId);
      setSelectedEvidence(null);
      setActiveConversation(null);
      const controller = new AbortController();
      const promise = api.getConversation(conversationId, { answerLimit: 5, signal: controller.signal });
      readRef.current = { id: conversationId, controller, promise };
      try {
        const convo = await promise;
        if (!controller.signal.aborted) {
          setActiveConversation(convo.turns.some(isActiveTurn) ? withoutAnswers(convo) : convo);
        }
        return convo;
      } finally {
        if (readRef.current?.controller === controller) readRef.current = null;
      }
    },
    [api]
  );

  const refreshSession = useCallback(
    async (loadInitialData: boolean) => {
      try {
        const info = await api.getSession();
        if (ticketOwnerRef.current !== null && ticketOwnerRef.current !== info.subject) {
          // Another account signed in from another tab: nothing of the previous one stays.
          api.clearSession();
          resetAuthenticatedState();
          loadInitialData = true;
        }
        ticketOwnerRef.current = info.subject;
        setReconnecting(false);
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
        if (err instanceof ApiClientError && err.status === 429 && ticketOwnerRef.current !== null) {
          // A rate limit says nothing about the session: keep it and check again at the next interval.
          setStatus(err.message);
          return false;
        }
        api.clearSession();
        resetAuthenticatedState(err instanceof ApiClientError && (err.status === 0 || err.status >= 500));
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

  useEffect(() => {
    if (!reconnecting) return;
    const interval = window.setInterval(() => void refreshSession(true), 15000);
    return () => window.clearInterval(interval);
  }, [reconnecting, refreshSession]);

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
        if (res.status === 'degraded' || res.status === 'unavailable') {
          try {
            const runtime = await api.getRuntimeStatus();
            if (!cancelled) {
              setHealthReason(runtime.readiness?.reason ?? null);
            }
          } catch {
            if (!cancelled) {
              setHealthReason(null);
            }
          }
        } else {
          setHealthReason(null);
        }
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
    let cancelled = false;
    api
      .getTicketEquipment()
      .then((result) => !cancelled && setTicketEquipment(result.equipment))
      .catch((err: unknown) => {
        // A maintenance outage must not hide a draft or a receipt; absence (404) or refusal does.
        if (!cancelled && err instanceof ApiClientError && (err.status === 403 || err.status === 404)) {
          setTicketEquipment(null);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [api, sessionSubject, equipmentReload]);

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

  const pendingTurn = activeConversation?.turns.find(isActiveTurn);
  const lastTurn = activeConversation?.turns[activeConversation.turns.length - 1];
  const pollTurnId = pendingTurn?.turn_id ?? (lastTurn && needsRecheck(lastTurn) ? lastTurn.turn_id : null);
  const pollJobId = pendingTurn?.job_id;
  const hasPendingTurn = Boolean(pendingTurn);

  useEffect(() => {
    if (!sessionSubject || !selectedId || !pollTurnId) return;
    const controller = new AbortController();
    pollRef.current = controller;
    let timer: number | undefined;
    let transientRechecks = 0;
    const pollStartedAt = Date.now();

    const poll = async () => {
      try {
        if (pollJobId) {
          const job = await api.getJobStatus(pollJobId, controller.signal);
          if (controller.signal.aborted) return;
          if (job.status === 'QUEUED' || job.status === 'RUNNING' || job.status === 'CANCELLING') {
            const state = job.status.toLowerCase() as TurnState;
            setActiveConversation((prev) => prev && ({
              ...prev,
              turns: prev.turns.map((turn) =>
                turn.turn_id === pollTurnId && isActiveTurn(turn) && turn.state !== 'cancelling'
                  ? { ...turn, state }
                  : turn
              ),
            }));
            if (Date.now() - pollStartedAt >= ACTIVE_POLL_SLOW_MS) {
              setStatus('Traitement long en cours. Vous pouvez actualiser ou annuler le tour.');
            }
            timer = window.setTimeout(() => void poll(), 1250);
            return;
          }
        }
        const update = await api.getTurn(selectedId, pollTurnId, controller.signal);
        if (controller.signal.aborted) return;
        const { turn } = update;
        setActiveConversation((prev) => updateTurn(prev, update));
        if (!isActiveTurn(turn)) {
          if (needsRecheck(turn) && transientRechecks < MAX_TRANSIENT_RECHECKS) {
            transientRechecks += 1;
            setStatus('Vérification de la réponse…');
          } else {
            setStatus(settledStatus(turn, needsRecheck(turn)));
            return;
          }
        } else if (Date.now() - pollStartedAt >= ACTIVE_POLL_SLOW_MS) {
          setStatus('Traitement long en cours. Vous pouvez actualiser ou annuler le tour.');
        }
      } catch (err) {
        if (controller.signal.aborted) return;
        handleError(err);
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) return;
      }
      if (!controller.signal.aborted) {
        timer = window.setTimeout(() => {
          void poll();
      }, 1250);
      }
    };

    timer = window.setTimeout(() => {
      void poll();
    }, 250);

    return () => {
      controller.abort();
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [api, handleError, pollJobId, pollTurnId, selectedId, sessionSubject]);

  const handleCreateConversation = async () => {
    if (creatingConversation) return;
    setStatus('');
    setCreatingConversation(true);
    try {
      const created = await api.createConversation(platform.channel);
      readRef.current?.controller.abort();
      readRef.current = null;
      pollRef.current?.abort();
      previousTurnRef.current?.abort();
      selectedIdRef.current = created.conversation_id;
      setSelectedId(created.conversation_id);
      setActiveConversation({ ...created, turns: [], session_refs: [], source_refs: [] });
      setSelectedEvidence(null);
      setConversations((items) => [created, ...items]);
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
    if (!trimmed || submitting || (selectedId && !activeConversation)) return;

    setSubmitting(true);
    setStatus('Enregistrement de votre demande…');
    setActiveConversation(withoutAnswers);
    setSelectedEvidence(null);
    previousTurnRef.current?.abort();
    try {
      let targetConversationId = selectedId;
      if (!targetConversationId) {
        const created = await api.createConversation(platform.channel);
        targetConversationId = created.conversation_id;
        selectedIdRef.current = targetConversationId;
        setSelectedId(targetConversationId);
        setActiveConversation({ ...created, turns: [], session_refs: [], source_refs: [] });
        setConversations((items) => [created, ...items]);
      }

      let photoId: string | null = null;
      if (photoFile) {
        const uploaded = await api.uploadPhoto(photoFile);
        photoId = uploaded.id;
      }

      const update = await api.submitTurn(targetConversationId, {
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

      if (selectedIdRef.current === targetConversationId) {
        setActiveConversation((prev) => updateTurn(prev, update));
        setStatus(isActiveTurn(update.turn) ? 'Demande en cours de traitement.' : settledStatus(update.turn));
      }
      void api.listConversations().then(setConversations).catch(handleError);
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
      if (selectedIdRef.current === conversationId) {
        setActiveConversation((prev) => prev && prev.revision > updated.revision ? prev : updated);
        setSelectedEvidence(null);
        setStatus('Annulation demandée. L’étape en cours peut se terminer.');
      }
    } catch (err) {
      handleError(err);
    } finally {
      setCancellingTurnId(null);
    }
  };

  const handleLoadAnswer = async (conversationId: string, turnId: string) => {
    previousTurnRef.current?.abort();
    const controller = new AbortController();
    previousTurnRef.current = controller;
    try {
      const update = await api.getTurn(conversationId, turnId, controller.signal);
      if (!controller.signal.aborted && selectedIdRef.current === conversationId) {
        setActiveConversation((prev) => updateTurn(prev, update));
      }
    } catch (err) {
      if (!controller.signal.aborted) handleError(err);
    }
  };

  const handleConfirmEquipment = (id: string) => {
    setEquipmentId(id);
    setEquipmentReload((key) => key + 1);
  };

  const handleTicketFlow = useCallback((turnId: string, flow: TicketFlow | null) => {
    setTicketFlows(({ [turnId]: _previous, ...others }) => (flow ? { ...others, [turnId]: flow } : others));
  }, []);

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
              title={healthReason ?? undefined}
            >
              {formatHealthBadge(healthStatus, healthReason)}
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

              <EquipmentPanel
                api={api}
                equipmentId={equipmentId}
                onConfirm={handleConfirmEquipment}
                creatable={ticketEquipment}
                reloadKey={equipmentReload}
              />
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

                    {turn.state === 'complete' && !turn.verified_answer && !hasPendingTurn && (
                      <button type="button" className="button-secondary"
                        onClick={() => void handleLoadAnswer(activeConversation.conversation_id, turn.turn_id)}>
                        Afficher la réponse
                      </button>
                    )}

                    {turn.verified_answer && (
                      <div className="answer-block">
                        {turn.verified_answer.retrieval_degraded && (
                          <p role="status" className="ranking-degraded">
                            {turn.verified_answer.decision_category === 'ranking_insufficient'
                              ? 'Classement des passages indisponible (mémoire) : aucune conclusion documentaire n’a été tirée. Réessayez la question.'
                              : 'Classement des passages indisponible (mémoire) : réponse issue de la recherche hybride non reclassée.'}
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

                        {turn.verified_answer.decision_category === 'documented_absence' && (
                          <p role="status">
                            Absence documentée : le manuel indique explicitement que cette valeur n’est pas spécifiée.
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

                    {turn.state === 'complete' && Boolean(ticketEquipment?.length) && (
                      <TicketCard
                        api={api}
                        turnId={turn.turn_id}
                        answerVisible={Boolean(turn.verified_answer)}
                        proposable={
                          turn.verified_answer?.answer.decision === 'answer' &&
                          turn.verified_answer.answer.claims.length > 0
                        }
                        creatable={ticketEquipment ?? []}
                        equipmentId={equipmentId}
                        onEquipment={handleConfirmEquipment}
                        flow={ticketFlows[turn.turn_id]}
                        onFlow={handleTicketFlow}
                        onCreated={() => setEquipmentReload((key) => key + 1)}
                        onDenied={(turnId) => void handleLoadAnswer(activeConversation.conversation_id, turnId)}
                      />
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
                  <button type="submit" disabled={submitting || creatingConversation || hasPendingTurn || Boolean(selectedId && !activeConversation)}>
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
