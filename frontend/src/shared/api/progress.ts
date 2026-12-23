import { t, type MessageKey } from '../i18n';
import type { MaintidocApiClient } from './client';
import type { JobStage, JobStatusResponse, TurnState } from './types';

export type JobProgressMode = 'polling' | 'sse';

export interface JobProgressEvent {
  jobId: string;
  stage: JobStage;
  turnState: TurnState;
  terminal: boolean;
  error?: string | null;
  transport: JobProgressMode;
}

export interface JobProgressHandlers {
  onProgress: (event: JobProgressEvent) => void;
  onError: (error: unknown) => void;
}

export interface JobProgressTransport {
  readonly mode: JobProgressMode;
  subscribe(jobId: string, handlers: JobProgressHandlers): () => void;
}

const VALID_STAGES = new Set<JobStage>([
  'queued',
  'running',
  'retrieving',
  'reranking',
  'analyzing_image',
  'generating',
  'verifying',
  'cancelling',
  'complete',
  'failed',
  'cancelled',
]);

export function stageToTurnState(stage: JobStage): TurnState {
  if (stage === 'queued') return 'queued';
  if (stage === 'cancelling') return 'cancelling';
  if (stage === 'complete') return 'complete';
  if (stage === 'failed') return 'failed';
  if (stage === 'cancelled') return 'cancelled';
  return 'running';
}

export function isTerminalStage(stage: JobStage): boolean {
  return stage === 'complete' || stage === 'failed' || stage === 'cancelled';
}

export function normalizeStage(response: JobStatusResponse): JobStage {
  if (response.stage && VALID_STAGES.has(response.stage)) {
    return response.stage;
  }
  const normalized = (response.status || '').toLowerCase() as JobStage;
  if (VALID_STAGES.has(normalized)) {
    return normalized;
  }
  return 'running';
}

export function getJobStageLabel(stage: JobStage): string {
  const key = `progress.stage.${stage}` as MessageKey;
  return t(key);
}

/**
 * Active P08 transport: polls GET /api/v1/jobs/{jid}?include_result=false.
 * Reports only honest backend statuses/stages; never fabricates percentages.
 */
export class PollingJobProgressTransport implements JobProgressTransport {
  readonly mode = 'polling' as const;
  private readonly api: Pick<MaintidocApiClient, 'getJobStatus'>;
  private readonly initialDelayMs: number;
  private readonly pollIntervalMs: number;

  constructor(
    api: Pick<MaintidocApiClient, 'getJobStatus'>,
    options?: { initialDelayMs?: number; pollIntervalMs?: number }
  ) {
    this.api = api;
    this.initialDelayMs = options?.initialDelayMs ?? 250;
    this.pollIntervalMs = options?.pollIntervalMs ?? 1250;
  }

  subscribe(jobId: string, handlers: JobProgressHandlers): () => void {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let closed = false;

    const tick = async () => {
      if (closed || controller.signal.aborted) return;
      try {
        const res = await this.api.getJobStatus(jobId, controller.signal);
        if (closed || controller.signal.aborted) return;
        const stage = normalizeStage(res);
        const terminal = isTerminalStage(stage);
        handlers.onProgress({
          jobId,
          stage,
          turnState: stageToTurnState(stage),
          terminal,
          error: res.error ?? null,
          transport: 'polling',
        });
        if (!terminal && !closed) {
          timer = setTimeout(() => void tick(), this.pollIntervalMs);
        }
      } catch (error) {
        if (closed || controller.signal.aborted) return;
        handlers.onError(error);
      }
    };

    timer = setTimeout(() => void tick(), this.initialDelayMs);

    return () => {
      closed = true;
      controller.abort();
      if (timer !== undefined) {
        clearTimeout(timer);
      }
    };
  }
}

export interface EventSourceLike {
  addEventListener(type: string, listener: (event: MessageEvent<string>) => void): void;
  onerror: ((event: Event) => void) | null;
  close(): void;
}

export type EventSourceFactory = (url: string) => EventSourceLike;

function defaultEventSourceFactory(url: string): EventSourceLike {
  return new EventSource(url, { withCredentials: true });
}

/**
 * Ready for P08b (ADR-036): subscribes to GET /api/v1/jobs/{jid}/events (text/event-stream).
 * Falls back cleanly to PollingJobProgressTransport if EventSource is unavailable or drops before terminal state.
 */
export class SseJobProgressTransport implements JobProgressTransport {
  readonly mode = 'sse' as const;
  private readonly api: Pick<MaintidocApiClient, 'jobEventsUrl' | 'getJobStatus'>;
  private readonly eventSourceFactory: EventSourceFactory;
  private readonly fallback: PollingJobProgressTransport;

  constructor(
    api: Pick<MaintidocApiClient, 'jobEventsUrl' | 'getJobStatus'>,
    options?: { eventSourceFactory?: EventSourceFactory; fallback?: PollingJobProgressTransport }
  ) {
    this.api = api;
    this.eventSourceFactory = options?.eventSourceFactory ?? defaultEventSourceFactory;
    this.fallback = options?.fallback ?? new PollingJobProgressTransport(api);
  }

  subscribe(jobId: string, handlers: JobProgressHandlers): () => void {
    if (typeof EventSource === 'undefined' && this.eventSourceFactory === defaultEventSourceFactory) {
      return this.fallback.subscribe(jobId, handlers);
    }

    let settled = false;
    let closed = false;
    let fallbackCleanup: (() => void) | null = null;
    const source = this.eventSourceFactory(this.api.jobEventsUrl(jobId));

    const handlePayload = (raw: string) => {
      if (closed || settled) return;
      try {
        const parsed = JSON.parse(raw) as JobStatusResponse;
        const stage = normalizeStage(parsed);
        const terminal = isTerminalStage(stage);
        if (terminal) {
          settled = true;
          source.close();
        }
        handlers.onProgress({
          jobId,
          stage,
          turnState: stageToTurnState(stage),
          terminal,
          error: parsed.error ?? null,
          transport: 'sse',
        });
      } catch (error) {
        handlers.onError(error);
      }
    };

    const onMessage = (event: MessageEvent<string>) => handlePayload(event.data);
    source.addEventListener('stage', onMessage);
    source.addEventListener('complete', onMessage);
    source.addEventListener('failed', onMessage);
    source.addEventListener('cancelled', onMessage);
    source.addEventListener('message', onMessage);

    source.onerror = () => {
      if (closed || settled) return;
      source.close();
      if (!fallbackCleanup) {
        fallbackCleanup = this.fallback.subscribe(jobId, handlers);
      }
    };

    return () => {
      closed = true;
      source.close();
      fallbackCleanup?.();
    };
  }
}

export function createJobProgressTransport(
  api: Pick<MaintidocApiClient, 'getJobStatus' | 'jobEventsUrl'>,
  mode: JobProgressMode = 'polling'
): JobProgressTransport {
  if (mode === 'sse') {
    return new SseJobProgressTransport(api);
  }
  return new PollingJobProgressTransport(api);
}
