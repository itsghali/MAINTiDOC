import { t, translateErrorCode } from '../i18n';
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
  JobStatusResponse,
  RuntimeStatus,
  SavedSessionEntry,
  SessionInfo,
  TicketCreationResult,
  TicketDraftPreview,
  TicketDraftRevoked,
  TicketEquipment,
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
      throw new ApiClientError(t('error.NETWORK_ERROR'), 0, 'NETWORK_ERROR');
    }
    if (startedEpoch !== this.epoch) {
      throw new ApiClientError(t('error.SESSION_CHANGED'), 401, 'SESSION_CHANGED');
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
      throw new ApiClientError(translateErrorCode(code, response.status), response.status, code);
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

  getJobStatus(jobId: string, signal: AbortSignal): Promise<JobStatusResponse> {
    return this.request<JobStatusResponse>(
      '/api/v1/jobs/' + encodeURIComponent(jobId) + '?include_result=false',
      { signal }
    );
  }

  jobEventsUrl(jobId: string): string {
    return '/api/v1/jobs/' + encodeURIComponent(jobId) + '/events';
  }

  uploadPhoto(file: File): Promise<{ id: string; sha256: string }> {
    if (file.size > 8_000_000) {
      throw new ApiClientError(t('error.PHOTO_TOO_LARGE'), 413, 'RESOURCE_LIMIT');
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
