export type Channel = 'web' | 'desktop_tauri' | 'telegram' | 'voice' | 'avatar' | 'live_video';

export type TurnState = 'queued' | 'running' | 'cancelling' | 'complete' | 'failed' | 'cancelled';

export type JobStage =
  | 'queued'
  | 'running'
  | 'retrieving'
  | 'reranking'
  | 'analyzing_image'
  | 'generating'
  | 'verifying'
  | 'cancelling'
  | 'complete'
  | 'failed'
  | 'cancelled';

export interface JobStatusResponse {
  job_id?: string;
  status: string;
  stage?: JobStage | null;
  error?: string | null;
}

export interface TransientImageRef {
  photo_id: string;
  photo_sha256: string | null;
  transient: true;
}

export interface VerifiedClaim {
  statement: string;
  source_id: string;
  quote: string;
}

export interface VerifiedEvidence {
  evidence_id: string;
  page: number;
  document_id: string;
  source_sha256: string;
  kind: 'text' | 'visual';
  text?: string | null;
  /** Optional fields reserved for P08b backend enrichment. */
  element_id?: string | null;
  bbox?: [number, number, number, number] | null;
  page_width?: number | null;
  page_height?: number | null;
}

export interface CalculationPresentation {
  statement: string;
  source_ids: string[];
}

export interface AnswerPayload {
  decision: 'answer' | 'clarify' | 'abstain';
  claims: VerifiedClaim[];
  observations: string[];
  hypotheses: string[];
  clarification: string;
  photo_status: 'not_provided' | 'readable_identified' | 'readable_unknown' | 'unreadable';
}

export interface VerifiedAnswer {
  session_id: string;
  answer: AnswerPayload;
  evidence: VerifiedEvidence[];
  budget: Record<string, unknown>;
  calculation?: CalculationPresentation | null;
  partial_answer?: boolean | null;
  decision_category?: string | null;
  retrieval_degraded?: boolean | null;
}

export interface TicketPreview {
  equipment_id: string;
  ticket_id?: string | null;
  title: string;
  description: string;
  status: 'open' | 'in_progress' | 'draft';
  read_only: true;
  demo_fictional: true;
}

export interface Turn {
  turn_id: string;
  sequence: number;
  request_id: string;
  channel: Channel;
  question: string;
  transient_image_refs: TransientImageRef[];
  state: TurnState;
  job_id?: string | null;
  session_id?: string | null;
  error?: string | null;
  verified_answer?: VerifiedAnswer | null;
  ticket_preview?: TicketPreview | null;
  created_at: number;
  updated_at: number;
}

export interface Conversation {
  conversation_id: string;
  title?: string | null;
  revision: number;
  turns: Turn[];
  session_refs: string[];
  source_refs: string[];
  created_at: number;
  updated_at: number;
  expires_at: number;
}

export interface ConversationSummary {
  conversation_id: string;
  title?: string | null;
  revision: number;
  turn_count: number;
  created_at: number;
  updated_at: number;
  expires_at: number;
}

export interface TurnSubmissionResponse {
  conversation_id: string;
  revision: number;
  turn: Turn;
  deduplicated: boolean;
}

export interface SessionInfo {
  subject: string;
  csrf: string;
}

export interface DocumentEntry {
  source_sha256: string;
  name: string;
  /** Optional total page count reserved for P08b backend enrichment. */
  page_count?: number | null;
}

export interface SavedSessionEntry {
  id: string;
  status: string;
}

export interface HealthStatus {
  status: 'starting' | 'warming' | 'ready' | 'degraded' | 'unavailable';
}

export interface ReadinessSummary {
  status?: HealthStatus['status'] | null;
  reason?: string | null;
  mode?: string | null;
  resident?: string[] | null;
  qwen_resident?: boolean | null;
  refused?: string[] | null;
  plan?: {
    mode?: string;
    available_mib?: number;
    headroom_mib?: number;
    required_full_mib?: number;
    full_deficit_mib?: number;
  } | null;
}

export interface RuntimeStatus {
  status?: string;
  readiness?: ReadinessSummary;
}

export interface EquipmentHistory {
  equipment_id: string;
  demo_fictional: true;
  records: string[];
}

export interface EquipmentTicket {
  ticket_id: string;
  title: string;
  description: string;
  status: 'open' | 'in_progress';
}

export interface EquipmentTickets {
  equipment_id: string;
  demo_fictional: true;
  tickets: EquipmentTicket[];
}

/** P7-S3 ticket flow. Contract: scripts/phase7/P7-S3_CONTRACTS.md. The approval token never reaches the client. */
export interface TicketPayload {
  equipment_id: string;
  title: string;
  description: string;
}

/** Send back unchanged in ApproveTicketRequest.displayed; any difference is a 409. */
export interface TicketDraftPreview {
  draft_id: string;
  revision: number;
  ticket: TicketPayload;
  content_sha256: string;
  authority_epoch: number;
}

export type CreateTicketDraftRequest =
  | (TicketPayload & { source_turn_id?: never })
  | { equipment_id: string; source_turn_id: string; title?: never; description?: never };

export interface EditTicketDraftRequest {
  expected_revision: number;
  ticket: TicketPayload;
}

export interface ApproveTicketRequest {
  displayed: TicketDraftPreview;
  confirmed: true;
}

export interface TicketCreationResult {
  equipment_id: string;
  demo_fictional: true;
  ticket: EquipmentTicket;
  replayed: boolean;
}

/** Equipment on which the signed-in user may create a ticket. */
export interface TicketEquipment {
  equipment: string[];
}

export interface TicketDraftRevoked {
  draft_id: string;
  revoked: true;
}

export type TicketErrorCode =
  | 'AUTHENTICATION_REQUIRED'
  | 'ACCESS_DENIED'
  | 'DRAFT_NOT_FOUND'
  | 'EQUIPMENT_NOT_FOUND'
  | 'DRAFT_CONFLICT'
  | 'DRAFT_BUSY'
  | 'APPROVAL_INVALID'
  | 'APPROVAL_EXPIRED'
  | 'APPROVAL_REQUIRED'
  | 'SOURCE_TURN_NOT_VERIFIED'
  | 'TICKET_LIMIT_REACHED'
  | 'BODY_TOO_LARGE'
  | 'INVALID_ARGUMENTS'
  | 'UNTRUSTED_DATA'
  | 'SENSITIVE_DATA'
  | 'USER_QUOTA_EXCEEDED'
  | 'STORAGE_UNAVAILABLE'
  | 'STORAGE_INVALID'
  | 'MAINTENANCE_UNAVAILABLE';
