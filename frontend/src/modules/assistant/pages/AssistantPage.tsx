import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import {
  ApiClientError,
  createRequestId,
  queryKeys,
  type Conversation,
} from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { NEW_CONVERSATION_DRAFT_KEY, useUiContextStore } from '../../../shared/store';
import { AccessDeniedCard, Notice, toProblem } from '../../../shared/ui';
import { useAuth } from '../../auth';
import { CitationPanel } from '../../citations';
import { EquipmentPanel, useTicketEquipmentQuery } from '../../equipment';
import { ComposerForm } from '../components/ComposerForm';
import { TurnCard } from '../components/TurnCard';
import {
  isActiveTurn,
  settledStatus,
  updateTurnInConversation,
  useActiveConversationQuery,
  useActiveTurnProgress,
  useConversationsListQuery,
  useDocumentsListQuery,
  withoutAnswers,
} from '../hooks/useConversationQueries';

const ASSISTANT_SCROLL_KEY = 'assistant:window';

export function AssistantPage() {
  const {
    api,
    platform,
    setStatus,
    handleError,
    pendingPhotoFile,
    setPendingPhotoFile,
  } = useAuth();
  const queryClient = useQueryClient();

  const activeConversationId = useUiContextStore((s) => s.activeConversationId);
  const setActiveConversationId = useUiContextStore((s) => s.setActiveConversationId);
  const selectedEquipmentId = useUiContextStore((s) => s.selectedEquipmentId);
  const setSelectedEquipmentId = useUiContextStore((s) => s.setSelectedEquipmentId);
  const contextPanelOpen = useUiContextStore((s) => s.contextPanelOpen);
  const closeCitation = useUiContextStore((s) => s.closeCitation);
  const composerDrafts = useUiContextStore((s) => s.composerDrafts);
  const setComposerDraft = useUiContextStore((s) => s.setComposerDraft);
  const clearComposerDraft = useUiContextStore((s) => s.clearComposerDraft);
  const scrollPositions = useUiContextStore((s) => s.scrollPositions);
  const setScrollPosition = useUiContextStore((s) => s.setScrollPosition);

  const [submitting, setSubmitting] = useState(false);
  const [creatingConversation, setCreatingConversation] = useState(false);
  const [cancellingTurnId, setCancellingTurnId] = useState<string | null>(null);
  const previousTurnRef = useRef<AbortController | null>(null);

  const conversationsQuery = useConversationsListQuery();
  const documentsQuery = useDocumentsListQuery();
  const ticketEquipmentQuery = useTicketEquipmentQuery();
  const activeConvoQuery = useActiveConversationQuery(activeConversationId);

  const conversations = conversationsQuery.data ?? [];
  const documents = documentsQuery.data ?? [];
  const ticketEquipment = ticketEquipmentQuery.data ?? null;
  const activeConversation = activeConvoQuery.data ?? null;

  // Select the most recent conversation on initial sign-in if none is active
  useEffect(() => {
    if (!activeConversationId && conversations.length > 0) {
      setActiveConversationId(conversations[0].conversation_id);
    }
  }, [activeConversationId, conversations, setActiveConversationId]);

  // Restore scroll position on mount / back-navigation
  useLayoutEffect(() => {
    const saved = scrollPositions[ASSISTANT_SCROLL_KEY];
    if (typeof saved === 'number' && saved > 0 && typeof window.scrollTo === 'function') {
      window.scrollTo({ top: saved, behavior: 'instant' as ScrollBehavior });
    }
  }, []); // intentionally run on mount to restore back-navigation scroll

  const saveCurrentScroll = useCallback(() => {
    setScrollPosition(ASSISTANT_SCROLL_KEY, window.scrollY || 0);
  }, [setScrollPosition]);

  useEffect(() => {
    const onScroll = () => {
      setScrollPosition(ASSISTANT_SCROLL_KEY, window.scrollY || 0);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => {
      window.removeEventListener('scroll', onScroll);
    };
  }, [setScrollPosition]);

  const { activeStage } = useActiveTurnProgress(activeConversationId, activeConversation);

  const hasPendingTurn = Boolean(activeConversation?.turns.some(isActiveTurn));
  const draftKey = activeConversationId ?? NEW_CONVERSATION_DRAFT_KEY;
  const question = composerDrafts[draftKey] ?? '';

  const handleAssistantError = useCallback(
    (err: unknown) => {
      if (err instanceof ApiClientError && (err.status === 403 || err.status === 503)) {
        if (activeConversationId) {
          queryClient.setQueryData<Conversation | null>(
            queryKeys.conversation(activeConversationId),
            (prev) => withoutAnswers(prev)
          );
        }
        closeCitation();
      }
      handleError(err);
    },
    [activeConversationId, closeCitation, handleError, queryClient]
  );

  const handleCreateConversation = async () => {
    if (creatingConversation) return;
    setStatus('');
    setCreatingConversation(true);
    try {
      const created = await api.createConversation(platform.channel);
      previousTurnRef.current?.abort();
      const emptyConvo: Conversation = {
        ...created,
        turns: [],
        session_refs: [],
        source_refs: [],
      };
      queryClient.setQueryData(queryKeys.conversation(created.conversation_id), emptyConvo);
      queryClient.setQueryData(queryKeys.conversations, [created, ...conversations]);
      setActiveConversationId(created.conversation_id);
    } catch (err) {
      handleAssistantError(err);
    } finally {
      setCreatingConversation(false);
    }
  };

  const handleSelectConversation = async (conversationId: string) => {
    setStatus('');
    previousTurnRef.current?.abort();
    setActiveConversationId(conversationId);
    await queryClient.invalidateQueries({ queryKey: queryKeys.conversation(conversationId) });
  };

  const handleRefreshConversation = async () => {
    if (!activeConversationId) return;
    setStatus('');
    await queryClient.invalidateQueries({ queryKey: queryKeys.conversation(activeConversationId) });
  };

  const handleSubmitTurn = async (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || submitting || (activeConversationId && !activeConversation)) return;

    setSubmitting(true);
    setStatus(t('assistant.status.submitting'));
    if (activeConversationId) {
      queryClient.setQueryData<Conversation | null>(
        queryKeys.conversation(activeConversationId),
        (prev) => withoutAnswers(prev)
      );
    }
    closeCitation();
    previousTurnRef.current?.abort();

    try {
      let targetConversationId = activeConversationId;
      if (!targetConversationId) {
        const created = await api.createConversation(platform.channel);
        targetConversationId = created.conversation_id;
        await queryClient.cancelQueries({ queryKey: queryKeys.conversation(targetConversationId) });
        const emptyConvo: Conversation = {
          ...created,
          turns: [],
          session_refs: [],
          source_refs: [],
        };
        queryClient.setQueryData(queryKeys.conversation(targetConversationId), emptyConvo);
        queryClient.setQueryData(queryKeys.conversations, [created, ...conversations]);
        setActiveConversationId(targetConversationId);
      }

      let photoId: string | null = null;
      if (pendingPhotoFile) {
        const uploaded = await api.uploadPhoto(pendingPhotoFile);
        photoId = uploaded.id;
      }

      const update = await api.submitTurn(targetConversationId, {
        request_id: createRequestId(),
        question: trimmed,
        photo_id: photoId,
        channel: platform.channel,
      });

      clearComposerDraft(draftKey);
      if (targetConversationId !== draftKey) {
        clearComposerDraft(targetConversationId);
      }
      setPendingPhotoFile(null);

      await queryClient.cancelQueries({ queryKey: queryKeys.conversation(targetConversationId) });
      queryClient.setQueryData<Conversation | null>(
        queryKeys.conversation(targetConversationId),
        (prev) => updateTurnInConversation(prev, update)
      );
      setStatus(
        isActiveTurn(update.turn)
          ? t('assistant.status.processing')
          : settledStatus(update.turn)
      );
      void queryClient.invalidateQueries({ queryKey: queryKeys.conversations });
    } catch (err) {
      handleAssistantError(err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelTurn = async (conversationId: string, turnId: string) => {
    setCancellingTurnId(turnId);
    try {
      const updated = await api.cancelTurn(conversationId, turnId);
      queryClient.setQueryData<Conversation | null>(
        queryKeys.conversation(conversationId),
        (prev) => (prev && prev.revision > updated.revision ? prev : updated)
      );
      closeCitation();
      setStatus(t('assistant.status.cancel_requested'));
    } catch (err) {
      handleAssistantError(err);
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
      if (!controller.signal.aborted) {
        queryClient.setQueryData<Conversation | null>(
          queryKeys.conversation(conversationId),
          (prev) => updateTurnInConversation(prev, update)
        );
      }
    } catch (err) {
      if (!controller.signal.aborted) handleAssistantError(err);
    }
  };

  const handleConfirmEquipment = (id: string) => {
    setSelectedEquipmentId(id);
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentHistory(id) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.equipmentTickets(id) });
    void queryClient.invalidateQueries({ queryKey: queryKeys.ticketEquipment });
  };

  const handleTicketCreated = () => {
    if (selectedEquipmentId) {
      void queryClient.invalidateQueries({
        queryKey: queryKeys.equipmentHistory(selectedEquipmentId),
      });
      void queryClient.invalidateQueries({
        queryKey: queryKeys.equipmentTickets(selectedEquipmentId),
      });
    }
    void queryClient.invalidateQueries({ queryKey: queryKeys.ticketEquipment });
  };

  return (
    <section
      id="workspace"
      className={contextPanelOpen ? 'workspace-grid workspace-grid-with-context' : 'workspace-grid'}
    >
      <aside className="sidebar-stack" aria-label={t('assistant.sidebar_label')}>
        <div className="panel">
          <h2>{t('assistant.conversations_heading')}</h2>
          <button
            type="button"
            className="touch-target"
            disabled={creatingConversation}
            onClick={() => void handleCreateConversation()}
          >
            {creatingConversation
              ? t('assistant.creating_conversation')
              : t('assistant.new_conversation')}
          </button>
          <ul className="conversation-list">
            {conversations.length === 0 && <li>{t('assistant.no_conversations')}</li>}
            {conversations.map((item) => (
              <li key={item.conversation_id}>
                <button
                  type="button"
                  className={
                    item.conversation_id === activeConversationId
                      ? 'conversation-item-btn touch-target is-active'
                      : 'conversation-item-btn touch-target'
                  }
                  onClick={() => void handleSelectConversation(item.conversation_id)}
                >
                  <span>
                    {item.title ||
                      t('assistant.conversation_default_title', {
                        shortId: item.conversation_id.slice(0, 8),
                      })}
                  </span>
                  <span className="conversation-item-meta">
                    {item.turn_count > 1
                      ? t('assistant.turn_count_many', { count: item.turn_count })
                      : t('assistant.turn_count_one', { count: item.turn_count })}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>

        <div className="panel">
          <h2>{t('documents.sidebar_heading')}</h2>
          <ul className="doc-list">
            {documents.length === 0 && <li>{t('documents.empty')}</li>}
            {documents.map((doc) => (
              <li key={doc.source_sha256}>
                <Link
                  to={`/app/documents/${encodeURIComponent(doc.source_sha256)}?page=1`}
                  onClick={saveCurrentScroll}
                >
                  {doc.name}
                </Link>
              </li>
            ))}
          </ul>
        </div>

        <EquipmentPanel
          equipmentId={selectedEquipmentId}
          onConfirm={handleConfirmEquipment}
          creatable={ticketEquipment}
        />
      </aside>

      <div className="panel">
        <div className="conversation-header">
          <div>
            <h1>
              {activeConversation
                ? activeConversation.title ||
                  t('assistant.conversation_default_title', {
                    shortId: activeConversation.conversation_id.slice(0, 8),
                  })
                : t('assistant.new_conversation')}
            </h1>
            {activeConversation && (
              <span className="conversation-item-meta">
                {t('assistant.conversation_meta', {
                  shortId: activeConversation.conversation_id.slice(0, 8),
                  revision: activeConversation.revision,
                })}
              </span>
            )}
          </div>
          {activeConversation && (
            <button
              type="button"
              className="button-secondary touch-target"
              onClick={() => void handleRefreshConversation()}
            >
              {t('assistant.refresh')}
            </button>
          )}
        </div>

        {activeConvoQuery.isError &&
          (activeConvoQuery.error instanceof ApiClientError &&
          activeConvoQuery.error.status === 403 ? (
            <AccessDeniedCard />
          ) : (
            <Notice problem={toProblem(activeConvoQuery.error)} />
          ))}

        <div
          className="turns-list"
          role="region"
          aria-label={t('assistant.answers_region_label')}
        >
          {(!activeConversation || activeConversation.turns.length === 0) && (
            <p>{t('assistant.empty_prompt')}</p>
          )}

          {activeConversation?.turns.map((turn) => (
            <TurnCard
              key={turn.turn_id}
              conversationId={activeConversation.conversation_id}
              turn={turn}
              hasPendingTurn={hasPendingTurn}
              activeStage={isActiveTurn(turn) ? activeStage : null}
              cancellingTurnId={cancellingTurnId}
              ticketEquipment={ticketEquipment}
              equipmentId={selectedEquipmentId}
              onConfirmEquipment={handleConfirmEquipment}
              onCancelTurn={(cid, tid) => void handleCancelTurn(cid, tid)}
              onLoadAnswer={(cid, tid) => void handleLoadAnswer(cid, tid)}
              onTicketCreated={handleTicketCreated}
            />
          ))}
        </div>

        <ComposerForm
          question={question}
          onQuestionChange={(text) => setComposerDraft(draftKey, text)}
          photoFile={pendingPhotoFile}
          onPhotoChange={setPendingPhotoFile}
          submitting={submitting}
          disabled={
            creatingConversation ||
            hasPendingTurn ||
            Boolean(activeConversationId && !activeConversation)
          }
          onSubmit={(e) => void handleSubmitTurn(e)}
        />
      </div>

      <CitationPanel onBeforeNavigate={saveCurrentScroll} />
    </section>
  );
}
