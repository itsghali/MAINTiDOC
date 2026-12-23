import { useEffect, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ApiClientError,
  queryKeys,
  type Conversation,
  type JobStage,
  type Turn,
  type TurnState,
  type TurnSubmissionResponse,
} from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { useUiContextStore } from '../../../shared/store';
import { useAuth } from '../../auth';

export const ACTIVE_TURN_STATES = new Set<TurnState>(['queued', 'running', 'cancelling']);
const TRANSIENT_READ_ERRORS = new Set(['RESOURCE_LIMIT', 'AUTHORITY_UNAVAILABLE', 'STORAGE_UNAVAILABLE']);
const MAX_TRANSIENT_RECHECKS = 8;
const ACTIVE_POLL_SLOW_MS = 120_000;

export function isActiveTurn(turn: Turn): boolean {
  return ACTIVE_TURN_STATES.has(turn.state);
}

export function withoutAnswers(conversation: Conversation | null | undefined): Conversation | null {
  if (!conversation) return null;
  return {
    ...conversation,
    source_refs: [],
    turns: conversation.turns.map((turn) => ({ ...turn, verified_answer: null })),
  };
}

export function updateTurnInConversation(
  convo: Conversation | null | undefined,
  result: TurnSubmissionResponse
): Conversation | null {
  if (!convo || convo.conversation_id !== result.conversation_id || convo.revision > result.revision) {
    return convo ?? null;
  }
  const turns = convo.turns.filter((turn) => turn.turn_id !== result.turn.turn_id);
  turns.push(result.turn);
  return { ...convo, revision: result.revision, turns: turns.sort((a, b) => a.sequence - b.sequence) };
}

export function needsRecheck(turn: Turn): boolean {
  return (
    turn.state === 'complete' &&
    !turn.verified_answer &&
    turn.error !== null &&
    turn.error !== undefined &&
    TRANSIENT_READ_ERRORS.has(turn.error)
  );
}

export function settledStatus(last: Turn, recheckTimedOut = false): string {
  if (last.state === 'complete' && last.verified_answer) {
    return t('assistant.status.verified');
  }
  if (last.state === 'cancelled') {
    return t('assistant.status.cancelled', { code: last.error ?? 'EXECUTION_CANCELLED' });
  }
  if (recheckTimedOut && last.error) {
    return t('assistant.status.recheck_timeout', { code: last.error });
  }
  return t('assistant.status.unavailable', { code: last.error ?? 'EXECUTION_FAILED' });
}

export function useConversationsListQuery() {
  const { api, session } = useAuth();
  return useQuery({
    queryKey: queryKeys.conversations,
    queryFn: () => api.listConversations(),
    enabled: Boolean(session),
    staleTime: 5_000,
  });
}

export function useDocumentsListQuery() {
  const { api, session } = useAuth();
  return useQuery({
    queryKey: queryKeys.documents,
    queryFn: () => api.listDocuments(),
    enabled: Boolean(session),
    staleTime: 30_000,
  });
}

export function useActiveConversationQuery(conversationId: string | null) {
  const { api, session } = useAuth();
  const queryClient = useQueryClient();
  return useQuery<Conversation>({
    queryKey: queryKeys.conversation(conversationId ?? ''),
    queryFn: async ({ signal }) => {
      try {
        const convo = await api.getConversation(conversationId!, { answerLimit: 5, signal });
        return convo.turns.some(isActiveTurn) ? (withoutAnswers(convo) ?? convo) : convo;
      } catch (err) {
        if (err instanceof ApiClientError && (err.status === 403 || err.status === 503)) {
          queryClient.setQueryData<Conversation | null>(
            queryKeys.conversation(conversationId!),
            (prev) => withoutAnswers(prev)
          );
          useUiContextStore.getState().closeCitation();
        }
        throw err;
      }
    },
    enabled: Boolean(session && conversationId),
    staleTime: 5_000,
  });
}

/**
 * Subscribes to active job progress through the shared JobProgressTransport interface
 * (polling in P08; ready to flip to SSE in P08b) and fetches the verified turn when settled.
 */
export function useActiveTurnProgress(
  conversationId: string | null,
  conversation: Conversation | null | undefined
): { activeStage: JobStage | null } {
  const { api, progressTransport, session, setStatus, handleError } = useAuth();
  const queryClient = useQueryClient();
  const [activeStage, setActiveStage] = useState<JobStage | null>(null);

  const pendingTurn = conversation?.turns.find(isActiveTurn);
  const lastTurn = conversation?.turns[conversation.turns.length - 1];
  const pollTurnId =
    pendingTurn?.turn_id ?? (lastTurn && needsRecheck(lastTurn) ? lastTurn.turn_id : null);
  const pollJobId = pendingTurn?.job_id ?? null;
  const sessionSubject = session?.subject ?? null;

  useEffect(() => {
    if (!sessionSubject || !conversationId || !pollTurnId) {
      setActiveStage(null);
      return;
    }

    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let unsubscribeTransport: (() => void) | null = null;
    let transientRechecks = 0;
    const startedAt = Date.now();
    let stopped = false;

    const fetchTurn = async () => {
      if (stopped || controller.signal.aborted) return;
      try {
        const update = await api.getTurn(conversationId, pollTurnId, controller.signal);
        if (stopped || controller.signal.aborted) return;
        queryClient.setQueryData<Conversation | null>(
          queryKeys.conversation(conversationId),
          (prev) => updateTurnInConversation(prev, update)
        );
        const { turn } = update;
        if (!isActiveTurn(turn)) {
          setActiveStage(null);
          if (needsRecheck(turn) && transientRechecks < MAX_TRANSIENT_RECHECKS) {
            transientRechecks += 1;
            setStatus(t('assistant.status.rechecking'));
            timer = setTimeout(() => void fetchTurn(), 1250);
          } else {
            setStatus(settledStatus(turn, needsRecheck(turn)));
          }
          return;
        }
        if (Date.now() - startedAt >= ACTIVE_POLL_SLOW_MS) {
          setStatus(t('assistant.status.long_wait'));
        }
        timer = setTimeout(() => void fetchTurn(), 1250);
      } catch (err) {
        if (stopped || controller.signal.aborted) return;
        if (err instanceof ApiClientError && (err.status === 403 || err.status === 503)) {
          queryClient.setQueryData<Conversation | null>(
            queryKeys.conversation(conversationId),
            (prev) => withoutAnswers(prev)
          );
          useUiContextStore.getState().closeCitation();
        }
        handleError(err);
        if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
          setActiveStage(null);
          return;
        }
        timer = setTimeout(() => void fetchTurn(), 1250);
      }
    };

    if (pollJobId) {
      unsubscribeTransport = progressTransport.subscribe(pollJobId, {
        onProgress: (event) => {
          if (stopped || controller.signal.aborted) return;
          if (!event.terminal) {
            setActiveStage(event.stage);
            queryClient.setQueryData<Conversation | null>(
              queryKeys.conversation(conversationId),
              (prev) =>
                prev
                  ? {
                      ...prev,
                      turns: prev.turns.map((turn) =>
                        turn.turn_id === pollTurnId &&
                        isActiveTurn(turn) &&
                        turn.state !== 'cancelling'
                          ? { ...turn, state: event.turnState }
                          : turn
                      ),
                    }
                  : prev
            );
            if (Date.now() - startedAt >= ACTIVE_POLL_SLOW_MS) {
              setStatus(t('assistant.status.long_wait'));
            }
          } else {
            setActiveStage(event.stage);
            void fetchTurn();
          }
        },
        onError: (err) => {
          if (stopped || controller.signal.aborted) return;
          if (err instanceof ApiClientError && (err.status === 403 || err.status === 503)) {
            queryClient.setQueryData<Conversation | null>(
              queryKeys.conversation(conversationId),
              (prev) => withoutAnswers(prev)
            );
            useUiContextStore.getState().closeCitation();
          }
          handleError(err);
          if (err instanceof ApiClientError && (err.status === 401 || err.status === 403)) {
            setActiveStage(null);
            return;
          }
          // Fall back to checking turn directly after a short delay
          timer = setTimeout(() => void fetchTurn(), 1250);
        },
      });
    } else {
      timer = setTimeout(() => void fetchTurn(), 250);
    }

    return () => {
      stopped = true;
      controller.abort();
      unsubscribeTransport?.();
      if (timer !== undefined) {
        clearTimeout(timer);
      }
    };
  }, [
    api,
    conversationId,
    handleError,
    pollJobId,
    pollTurnId,
    progressTransport,
    queryClient,
    sessionSubject,
    setStatus,
  ]);

  return { activeStage };
}
