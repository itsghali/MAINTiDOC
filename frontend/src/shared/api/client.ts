import type {
  ApproveTicketRequest,
  Channel,
  Conversation,
  ConversationSummary,
  CreateTicketDraftRequest,
  DocumentEntry,
  EditTicketDraftRequest,
  EquipmentHistory,
  EquipmentTickets,
  HealthStatus,
  RuntimeStatus,
  SavedSessionEntry,
  SessionInfo,
  TicketCreationResult,
  TicketDraftPreview,
  TicketDraftRevoked,
  TicketEquipment,
  TicketErrorCode,
  TurnSubmissionResponse,
  VerifiedAnswer,
} from './types';

export class ApiClientError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = 'UNKNOWN') {
    super(message);
    this.status = status;
    this.code = code;
  }
}

const ERROR_MESSAGES: Record<string, string> = {
  AUTHENTICATION_REQUIRED: 'Connexion nécessaire.',
  ACCESS_DENIED: 'Accès refusé sous vos droits actuels.',
  USER_REQUEST_ACTIVE: 'Une demande est déjà en cours pour votre compte.',
  USER_QUOTA_EXCEEDED: 'Quota utilisateur atteint. Réessayez plus tard.',
  RATE_LIMITED: 'Trop de demandes en une minute. Réessayez dans une minute.',
  JOB_CAPACITY_EXCEEDED: 'File de traitement pleine. Réessayez dans un instant.',
  CONVERSATION_CONFLICT: 'Conflit de requête détecté pour cet identifiant de tour.',
  INVALID_IMAGE: 'Photographie invalide (JPEG, PNG ou WEBP attendu).',
  RESOURCE_LIMIT: 'Limite de taille ou de ressource dépassée (10 Mo maximum).',
  UNTRUSTED_DATA: 'Contenu rejeté par la garde de sécurité.',
  SENSITIVE_DATA: 'Donnée sensible bloquée par la garde de sécurité.',
  EXECUTION_CANCELLED: 'Demande annulée.',
  ENCODING_FAILED: 'Erreur d’encodage ou de mémoire du worker local.',
  MODEL_UNAVAILABLE: 'Modèle local indisponible ou en cours de chargement.',
  STORAGE_UNAVAILABLE: 'Stockage documentaire temporairement indisponible.',
  EXECUTION_FAILED: 'Échec du traitement de la demande.',
  EXECUTION_INTERRUPTED: 'Traitement interrompu avant complétion.',
  CONSISTENCY_FAILED: 'Contrôle d’intégrité refusé.',
  DOCUMENT_NOT_INDEXED: 'Aucun document indexé autorisé.',
  SERVICE_UNAVAILABLE: 'Service temporairement indisponible. Réessayez.',
};

/** Ticket codes that no other route returns, or whose meaning differs in the ticket flow. */
const TICKET_ERROR_MESSAGES: Partial<Record<TicketErrorCode, string>> = {
  DRAFT_NOT_FOUND: 'Ce brouillon a expiré ou a été supprimé. Proposez un nouveau ticket.',
  EQUIPMENT_NOT_FOUND: 'Équipement inconnu du service de maintenance.',
  DRAFT_CONFLICT: 'Le brouillon a changé. Relisez l’aperçu actualisé avant de l’approuver.',
  DRAFT_BUSY: 'Une autre opération est en cours sur ce brouillon. Réessayez.',
  APPROVAL_INVALID: 'Cette approbation n’est plus valable. Relisez l’aperçu avant de l’approuver.',
  APPROVAL_EXPIRED: 'L’approbation a expiré. Relisez l’aperçu avant de l’approuver.',
  APPROVAL_REQUIRED: 'Une approbation explicite est nécessaire.',
  SOURCE_TURN_NOT_VERIFIED: 'Cette réponse ne permet pas de préparer un ticket.',
  TICKET_LIMIT_REACHED: 'Cet équipement a trop de tickets ouverts. Aucun ticket n’a été créé.',
  BODY_TOO_LARGE: 'Le texte du ticket est trop long. Raccourcissez la description.',
  INVALID_ARGUMENTS: 'Contenu du ticket invalide. Vérifiez l’équipement, le titre et la description.',
  STORAGE_INVALID: 'Service de maintenance indisponible.',
  MAINTENANCE_UNAVAILABLE: 'Service de maintenance indisponible.',
};

export function createRequestId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return 'req-' + crypto.randomUUID().replace(/-/g, '');
  }
  return 'req-' + Math.random().toString(36).slice(2, 14) + Date.now().toString(36);
}

export class MaintidocApiClient {
  private csrf = '';
  private epoch = 0;
  private onAuthLost?: () => void;

  constructor(onAuthLost?: () => void) {
    this.onAuthLost = onAuthLost;
  }

  setSession(csrf: string): void {
    this.csrf = csrf;
  }

  clearSession(): void {
    this.epoch += 1;
    this.csrf = '';
  }

  private async request<T>(url: string, options: RequestInit = {}): Promise<T> {
    const startedEpoch = this.epoch;
    let response: Response;
    try {
      response = await fetch(url, {
        credentials: 'same-origin',
        cache: 'no-store',
        ...options,
      });
    } catch (error) {
      if (options.signal?.aborted) throw error;
      throw new ApiClientError('Connexion indisponible. Réessayez.', 0, 'NETWORK_ERROR');
    }
    if (startedEpoch !== this.epoch) {
      throw new ApiClientError('Session modifiée. Reconnectez-vous.', 401, 'SESSION_CHANGED');
    }
    if (!response.ok) {
      let code = 'SERVICE_UNAVAILABLE';
      try {
        const body = (await response.json()) as { error?: { code?: string } };
        if (body?.error?.code) {
          code = body.error.code;
        }
      } catch {
        // Non-JSON error body
      }
      if (response.status === 401) {
        this.clearSession();
        this.onAuthLost?.();
      }
      const fallback =
        response.status === 401
          ? 'Connexion nécessaire.'
          : response.status === 403
            ? 'Accès refusé sous vos droits actuels.'
            : 'Traitement indisponible. Réessayez.';
      throw new ApiClientError(
        ERROR_MESSAGES[code] ?? TICKET_ERROR_MESSAGES[code as TicketErrorCode] ?? fallback,
        response.status,
        code
      );
    }
    const result = (await response.json()) as T;
    if (startedEpoch !== this.epoch || options.signal?.aborted) {
      throw new DOMException('Requête annulée.', 'AbortError');
    }
    return result;
  }

  private jsonPost<T>(url: string, body: unknown, method: 'POST' | 'PUT' = 'POST'): Promise<T> {
    return this.request<T>(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        'X-CSRF-Token': this.csrf,
      },
      body: JSON.stringify(body),
    });
  }

  getSession(): Promise<SessionInfo> {
    return this.request<SessionInfo>('/auth/session');
  }

  getHealth(): Promise<HealthStatus> {
    return this.request<HealthStatus>('/api/v1/health');
  }

  getRuntimeStatus(): Promise<RuntimeStatus> {
    return this.request<RuntimeStatus>('/api/v1/runtime/status');
  }

  async logout(): Promise<void> {
    try {
      await this.request('/auth/logout', {
        method: 'POST',
        headers: { 'X-CSRF-Token': this.csrf },
      });
    } finally {
      this.clearSession();
    }
  }

  listDocuments(): Promise<DocumentEntry[]> {
    return this.request<DocumentEntry[]>('/api/v1/documents');
  }

  listSavedSessions(): Promise<SavedSessionEntry[]> {
    return this.request<SavedSessionEntry[]>('/api/v1/sessions');
  }

  loadSavedSession(sessionId: string): Promise<VerifiedAnswer> {
    return this.request<VerifiedAnswer>('/api/v1/sessions/' + encodeURIComponent(sessionId));
  }

  listConversations(): Promise<ConversationSummary[]> {
    return this.request<ConversationSummary[]>('/api/v1/conversations');
  }

  createConversation(channel: Channel, title?: string): Promise<ConversationSummary> {
    return this.jsonPost<ConversationSummary>('/api/v1/conversations', {
      channel,
      ...(title ? { title } : {}),
    });
  }

  getConversation(
    conversationId: string,
    options?: { includeCompletedAnswers?: boolean; answerLimit?: number; signal?: AbortSignal }
  ): Promise<Conversation> {
    const params = new URLSearchParams();
    if (options?.includeCompletedAnswers === false) params.set('include_completed_answers', 'false');
    if (options?.answerLimit) params.set('answer_limit', String(options.answerLimit));
    return this.request<Conversation>(
      '/api/v1/conversations/' + encodeURIComponent(conversationId) + (params.size ? '?' + params : ''),
      { signal: options?.signal }
    );
  }

  getTurn(conversationId: string, turnId: string, signal?: AbortSignal): Promise<TurnSubmissionResponse> {
    return this.request<TurnSubmissionResponse>(
      '/api/v1/conversations/' + encodeURIComponent(conversationId) + '/turns/' + encodeURIComponent(turnId),
      { signal }
    );
  }

  getJobStatus(jobId: string, signal: AbortSignal): Promise<{ status: string }> {
    return this.request('/api/v1/jobs/' + encodeURIComponent(jobId) + '?include_result=false', { signal });
  }

  uploadPhoto(file: File): Promise<{ id: string; sha256: string }> {
    if (file.size > 10_000_000) {
      throw new ApiClientError('Photographie trop volumineuse (10 Mo maximum).', 413, 'RESOURCE_LIMIT');
    }
    return this.request<{ id: string; sha256: string }>('/api/v1/photos', {
      method: 'POST',
      headers: { 'X-CSRF-Token': this.csrf },
      body: file,
    });
  }

  submitTurn(
    conversationId: string,
    payload: {
      request_id: string;
      question: string;
      photo_id?: string | null;
      channel: Channel;
      equipment_id?: string | null;
    }
  ): Promise<TurnSubmissionResponse> {
    return this.jsonPost<TurnSubmissionResponse>(
      '/api/v1/conversations/' + encodeURIComponent(conversationId) + '/turns',
      {
        request_id: payload.request_id,
        question: payload.question,
        channel: payload.channel,
        ...(payload.photo_id ? { photo_id: payload.photo_id } : {}),
        ...(payload.equipment_id ? { equipment_id: payload.equipment_id } : {}),
      }
    );
  }

  cancelTurn(conversationId: string, turnId: string): Promise<Conversation> {
    return this.request<Conversation>(
      '/api/v1/conversations/' +
        encodeURIComponent(conversationId) +
        '/turns/' +
        encodeURIComponent(turnId) +
        '/cancel?include_completed_answers=false',
      {
        method: 'POST',
        headers: { 'X-CSRF-Token': this.csrf },
      }
    );
  }

  getEquipmentHistory(equipmentId: string): Promise<EquipmentHistory> {
    return this.request<EquipmentHistory>(
      '/api/v1/equipment/' + encodeURIComponent(equipmentId) + '/history'
    );
  }

  getEquipmentTickets(equipmentId: string): Promise<EquipmentTickets> {
    return this.request<EquipmentTickets>(
      '/api/v1/equipment/' + encodeURIComponent(equipmentId) + '/tickets'
    );
  }

  /** 404 when ticket creation is not enabled on this server. */
  getTicketEquipment(): Promise<TicketEquipment> {
    return this.request<TicketEquipment>('/api/v1/ticket-equipment');
  }

  listOpenTickets(equipmentId: string): Promise<EquipmentTickets> {
    return this.request<EquipmentTickets>('/api/v1/tickets?equipment_id=' + encodeURIComponent(equipmentId));
  }

  createTicketDraft(payload: CreateTicketDraftRequest): Promise<TicketDraftPreview> {
    return this.jsonPost<TicketDraftPreview>('/api/v1/ticket-drafts', payload);
  }

  getTicketDraft(draftId: string): Promise<TicketDraftPreview> {
    return this.request<TicketDraftPreview>('/api/v1/ticket-drafts/' + encodeURIComponent(draftId));
  }

  editTicketDraft(draftId: string, payload: EditTicketDraftRequest): Promise<TicketDraftPreview> {
    return this.jsonPost<TicketDraftPreview>('/api/v1/ticket-drafts/' + encodeURIComponent(draftId), payload, 'PUT');
  }

  /** ``displayed`` must be the exact preview shown to the user. Repeating the call never creates a second ticket. */
  approveTicketDraft(displayed: TicketDraftPreview): Promise<TicketCreationResult> {
    const payload: ApproveTicketRequest = { displayed, confirmed: true };
    return this.jsonPost<TicketCreationResult>(
      '/api/v1/ticket-drafts/' + encodeURIComponent(displayed.draft_id) + '/approve',
      payload
    );
  }

  revokeTicketDraft(draftId: string): Promise<TicketDraftRevoked> {
    return this.request<TicketDraftRevoked>('/api/v1/ticket-drafts/' + encodeURIComponent(draftId), {
      method: 'DELETE',
      headers: { 'X-CSRF-Token': this.csrf },
    });
  }

  documentPageUrl(sourceSha256: string, page: number): string {
    return '/api/v1/documents/' + encodeURIComponent(sourceSha256) + '/pages/' + page;
  }

  documentPdfUrl(sourceSha256: string): string {
    return '/api/v1/documents/' + encodeURIComponent(sourceSha256) + '/pdf';
  }
}
