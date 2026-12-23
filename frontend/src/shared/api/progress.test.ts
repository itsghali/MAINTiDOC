import { describe, expect, it, vi } from 'vitest';
import {
  PollingJobProgressTransport,
  SseJobProgressTransport,
  createJobProgressTransport,
  getJobStageLabel,
  type EventSourceLike,
  type JobProgressEvent,
} from './progress';

describe('JobProgressTransport', () => {
  it('polls backend status with honest stage labels and stops on terminal status', async () => {
    vi.useFakeTimers();
    const getJobStatus = vi
      .fn()
      .mockResolvedValueOnce({ job_id: 'j1', status: 'QUEUED' })
      .mockResolvedValueOnce({ job_id: 'j1', status: 'RUNNING', stage: 'retrieving' })
      .mockResolvedValueOnce({ job_id: 'j1', status: 'COMPLETE' });

    const transport = new PollingJobProgressTransport(
      { getJobStatus },
      { initialDelayMs: 10, pollIntervalMs: 20 }
    );
    const events: JobProgressEvent[] = [];
    const onError = vi.fn();

    const stop = transport.subscribe('j1', {
      onProgress: (e) => events.push(e),
      onError,
    });

    await vi.advanceTimersByTimeAsync(10);
    await vi.advanceTimersByTimeAsync(20);
    await vi.advanceTimersByTimeAsync(20);
    await vi.advanceTimersByTimeAsync(100);

    expect(events.map((e) => [e.stage, e.terminal])).toEqual([
      ['queued', false],
      ['retrieving', false],
      ['complete', true],
    ]);
    expect(getJobStageLabel('retrieving')).toContain('manuels autorisés');
    expect(getJobStageLabel('retrieving')).not.toMatch(/%/);
    expect(onError).not.toHaveBeenCalled();
    stop();
    vi.useRealTimers();
  });

  it('supports SSE stage events and falls back to polling on stream error', async () => {
    vi.useFakeTimers();
    const listeners: Record<string, (event: MessageEvent<string>) => void> = {};
    const close = vi.fn();
    const fakeSource: EventSourceLike = {
      addEventListener: (type, cb) => {
        listeners[type] = cb;
      },
      onerror: null,
      close,
    };

    const getJobStatus = vi.fn().mockResolvedValue({ job_id: 'j2', status: 'COMPLETE' });
    const fallback = new PollingJobProgressTransport(
      { getJobStatus },
      { initialDelayMs: 10, pollIntervalMs: 20 }
    );
    const sse = new SseJobProgressTransport(
      { jobEventsUrl: (id) => `/api/v1/jobs/${id}/events`, getJobStatus },
      { eventSourceFactory: () => fakeSource, fallback }
    );

    const events: JobProgressEvent[] = [];
    const stop = sse.subscribe('j2', {
      onProgress: (e) => events.push(e),
      onError: vi.fn(),
    });

    listeners.stage(new MessageEvent('stage', { data: JSON.stringify({ status: 'RUNNING', stage: 'verifying' }) }));
    expect(events[0]).toMatchObject({ stage: 'verifying', transport: 'sse', terminal: false });

    // Simulate stream drop before terminal state → falls back to polling
    fakeSource.onerror?.(new Event('error'));
    await vi.advanceTimersByTimeAsync(15);

    expect(close).toHaveBeenCalled();
    expect(events[1]).toMatchObject({ stage: 'complete', transport: 'polling', terminal: true });
    stop();
    vi.useRealTimers();
  });

  it('creates polling transport by default and sse when selected', () => {
    const api = { getJobStatus: vi.fn(), jobEventsUrl: (id: string) => `/api/v1/jobs/${id}/events` };
    expect(createJobProgressTransport(api).mode).toBe('polling');
    expect(createJobProgressTransport(api, 'sse').mode).toBe('sse');
  });
});
