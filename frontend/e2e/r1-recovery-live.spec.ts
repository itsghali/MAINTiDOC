/**
 * R1 Recovery live authenticated browser capture.
 *
 * Separates browser execution smoke from functional correctness:
 * - Records precise browser timings (accepted_ms, terminal_ms, display_ms, reload_ms),
 *   X-Correlation-ID, CSP/console errors, /api/v1/health, and /api/v1/runtime/status.
 * - Does NOT mark an answer as correct merely because a terminal badge appears.
 * - Writes structured JSON for scripts/phase7/recovery/eval_protocol.py.
 */
import { expect, test, type Page } from '@playwright/test';
import * as fs from 'node:fs';
import * as path from 'node:path';

const ORIGIN = (process.env.MAINTIDOC_SMOKE_ORIGIN ?? 'http://127.0.0.1:18506').replace(/\/$/, '');
const RUN_DIR = process.env.MAINTIDOC_SMOKE_RUN_DIR ?? '';
const USER = process.env.MAINTIDOC_SMOKE_USER ?? 'demo-tech-a';
const CASES_PATH = process.env.MAINTIDOC_R1_CASES ?? '';
const REPORT_PATH =
  process.env.MAINTIDOC_SMOKE_REPORT ?? path.join('test-results', 'r1-recovery-live.json');
const TURN_TIMEOUT_MS = Number(process.env.MAINTIDOC_R1_TURN_TIMEOUT_MS ?? 420_000);
const R4_LIVE = process.env.MAINTIDOC_R4_LIVE === '1';
const R4_SCENARIO = R4_LIVE ? process.env.MAINTIDOC_R4_SCENARIO : undefined;
const LOW_MEMORY = R4_SCENARIO === 'low-memory';
function progress(message: string) {
  if (R4_SCENARIO) console.log(`[R4] ${new Date().toISOString()} ${message}`);
}
const TERMINAL_LABELS = /^(Terminé|Interrompu|Annulé)$/;

type CaseSpec = {
  id: string;
  question: string;
  category?: string;
  perf_phase?: string;
  expected_decision?: string;
  conversation_group?: string;
  /** R1-B idle/reuse test: wait this many seconds (idle) before submitting. */
  pause_before_s?: number;
  expected_readiness?: 'ready' | 'degraded' | 'unavailable' | 'recoverable';
  photo_control?: boolean;
  /** P02: repository-relative photo attached to this turn (any scenario). */
  photo_path?: string;
  fail_idle_worker?: boolean;
};

type ReloadCheck = {
  case_id: string;
  conversation_id: string;
  turn_index: number;
  state_before: string;
  state_after: string;
  decision_before: string | null;
  decision_after: string | null;
  claims_before: number;
  claims_after: number;
  reopened: boolean | null;
  error_after: string | null;
  http_status: number;
};

type TurnCapture = {
  case_id: string;
  question: string;
  perf_phase: string;
  conversation_id: string;
  submit_ts_utc: string;
  accepted_status: number;
  accepted_ms: number;
  terminal_ms: number;
  display_ms: number;
  wall_s: number;
  correlation_id: string | null;
  state: string;
  error: string | null;
  error_reason: string | null;
  photo_attached?: boolean;
  decision: string | null;
  clarification: string | null;
  decision_category?: string | null;
  retrieval_degraded?: boolean;
  claims: { statement: string; source_id: string; quote: string }[];
  evidence: { id: string; page: number; document_id: string; text?: string }[];
  csp_violations: string[];
};

const report: {
  schema_version: string;
  origin: string;
  started_utc: string;
  finished_utc?: string;
  health: { ts: string; status: string }[];
  runtime_status_start?: Record<string, unknown>;
  runtime_status_end?: Record<string, unknown>;
  csp_violations: string[];
  console_errors: string[];
  page_errors: string[];
  turns: TurnCapture[];
  reload_s?: number;
  reload_ms?: number;
  reload_correlation_id?: string | null;
  reload_turns?: ReloadCheck[];
  pauses?: { case_id: string; seconds: number }[];
  r4_readiness?: { case_id: string; stage: string; ts: string; readiness: Record<string, unknown> }[];
} = {
  schema_version: 'r1-browser-capture-v2',
  origin: ORIGIN,
  started_utc: new Date().toISOString(),
  health: [],
  csp_violations: [],
  console_errors: [],
  page_errors: [],
  turns: [],
};

let page: Page;

function writeReport() {
  fs.mkdirSync(path.dirname(REPORT_PATH), { recursive: true });
  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2), 'utf8');
}

function loadCases(): CaseSpec[] {
  if (!CASES_PATH) return [];
  const raw = JSON.parse(fs.readFileSync(CASES_PATH, 'utf8'));
  return Array.isArray(raw) ? raw : raw.cases ?? [];
}

test.describe.serial('R1 Recovery live baseline', () => {
  test.beforeAll(async ({ browser }) => {
    test.skip(!RUN_DIR || !CASES_PATH || process.env.MAINTIDOC_R1_LIVE !== '1', 'R1 live capture not selected');
    page = await browser.newPage();
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        const text = msg.text();
        report.console_errors.push(text.slice(0, 300));
        if (/content security policy|csp/i.test(text)) {
          report.csp_violations.push(text.slice(0, 300));
        }
      }
    });
    page.on('pageerror', (err) => {
      report.page_errors.push(String(err).slice(0, 300));
    });
  });

  test.afterAll(async () => {
    report.finished_utc = new Date().toISOString();
    writeReport();
    await page?.close();
  });

  test('capture authenticated baseline timings and outputs', async () => {
    const cases = loadCases();
    const idleMs = R4_LIVE ? cases.reduce((total, item) => total + (item.pause_before_s ?? 0) * 1000, 0) : 0;
    test.setTimeout(Math.max(1, cases.length) * TURN_TIMEOUT_MS + 180_000 + idleMs + (R4_LIVE ? 900_000 : 0));
    const credentials = JSON.parse(
      fs.readFileSync(path.join(RUN_DIR, 'private', 'credentials.json'), 'utf8')
    ) as { users: Record<string, string> };

    await page.goto(`${ORIGIN}/`);
    await page.getByRole('link', { name: 'Se connecter', exact: true }).click();
    await page.locator('#username').fill(USER);
    await page.locator('#password').fill(credentials.users[USER]);
    await page.locator('#kc-login').click();
    await page.waitForURL(`${ORIGIN}/`);
    await expect(page.locator('#workspace')).toBeVisible();

    const r4Readiness = async (caseId: string, stage: string) => {
      const response = await page.request.get(`${ORIGIN}/api/v1/runtime/status`);
      expect(response.ok()).toBeTruthy();
      const readiness = (await response.json()).readiness;
      expect(readiness).toBeTruthy();
      report.r4_readiness = [...(report.r4_readiness ?? []),
        { case_id: caseId, stage, ts: new Date().toISOString(), readiness }];
      writeReport();
      return readiness;
    };
    if (R4_LIVE) {
      progress('Checking startup and memory admission');
      let lastHealth: string | undefined;
      await expect.poll(async () => {
        const response = await page.request.get(`${ORIGIN}/api/v1/health`);
        expect(response.ok()).toBeTruthy();
        const status = (await response.json()).status;
        if (status !== lastHealth) progress(`Startup status: ${status}`);
        lastHealth = status;
        report.health.push({ ts: new Date().toISOString(), status });
        writeReport();
        return status;
      }, { timeout: 900_000, intervals: [1000, 2000, 5000] }).toBe(LOW_MEMORY ? 'unavailable' : 'ready');
      const startup = await r4Readiness('startup', 'full_prewarm');
      if (LOW_MEMORY) {
        expect(startup.status).toBe('unavailable');
        expect(startup.reason).toBe('MEMORY_HEADROOM_UNAVAILABLE');
        expect(startup.resident ?? []).not.toContain('bge');
      } else {
        expect(startup.status).toBe('ready');
        expect(startup.resident).toEqual(expect.arrayContaining(['torch_runtime', 'bge', 'reranker']));
        expect(startup.qwen_resident).toBe(true);
      }
    }

    const healthStart = await page.request.get(`${ORIGIN}/api/v1/health`);
    report.health.push({ ts: new Date().toISOString(), status: (await healthStart.json()).status });
    const rtStart = await page.request.get(`${ORIGIN}/api/v1/runtime/status`);
    if (rtStart.ok()) {
      report.runtime_status_start = await rtStart.json();
    }

    let currentGroup = '';
    let conversationId = '';
    let turnIndexInConvo = 0;

    for (const item of cases) {
      const group = item.conversation_group ?? 'default';
      if (group !== currentGroup || !conversationId) {
        const created = page.waitForResponse(
          (r) => r.request().method() === 'POST' && r.url() === `${ORIGIN}/api/v1/conversations`
        );
        await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
        conversationId = (await (await created).json()).conversation_id;
        currentGroup = group;
        turnIndexInConvo = 0;
      }

      if (typeof item.pause_before_s === 'number' && item.pause_before_s > 0) {
        // Idle/reuse: the runtime must keep warm residency across this idle gap.
        report.pauses = [...(report.pauses ?? []), { case_id: item.id, seconds: item.pause_before_s }];
        writeReport();
        const deadline = performance.now() + item.pause_before_s * 1000;
        while (performance.now() < deadline) {
          const remaining = deadline - performance.now();
          progress(`Intentional idle, ${Math.ceil(remaining / 1000)} seconds remaining`);
          await page.waitForTimeout(Math.max(1, Math.ceil(Math.min(remaining, 60_000))));
        }
      }
      if (R4_LIVE) {
        if (item.fail_idle_worker) {
          expect(R4_SCENARIO).toBe('recovery');
          const control = path.dirname(REPORT_PATH);
          fs.writeFileSync(path.join(control, 'fail-idle-worker.request'), '1', { flag: 'wx' });
          await expect.poll(() => fs.existsSync(path.join(control, 'fail-idle-worker.done')),
            { timeout: 30_000 }).toBe(true);
        }
        if (item.photo_control) {
          expect(R4_SCENARIO).toBe('photo');
          await page.locator('#turn-photo').setInputFiles(process.env.MAINTIDOC_R4_PHOTO!);
        }
        const before = await r4Readiness(item.id, 'before_submit');
        if (item.expected_readiness === 'recoverable') {
          expect(['degraded', 'ready']).toContain(before.status);
        } else {
          expect(before.status).toBe(item.expected_readiness ?? 'ready');
        }
        if (item.expected_readiness === 'degraded') {
          expect(before.resident ?? []).not.toContain('bge');
        }
        if (before.status === 'ready') {
          expect(before.resident).toEqual(expect.arrayContaining(['torch_runtime', 'bge', 'reranker']));
          expect(before.qwen_resident).toBe(true);
        }
      }
      if (item.photo_path && !R4_LIVE) {
        await page.locator('#turn-photo').setInputFiles(path.resolve(process.cwd(), '..', item.photo_path));
      }
      const cspBefore = report.csp_violations.length;
      progress(`Submitting turn ${report.turns.length + 1} of ${cases.length}`);
      await page.locator('#turn-question').fill(item.question);
      const acceptedPromise = page.waitForResponse(
        (r) => r.request().method() === 'POST' && /\/api\/v1\/conversations\/[0-9a-f]{32}\/turns$/.test(r.url())
      );
      const submitTsUtc = new Date().toISOString();
      const t0 = performance.now();
      await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
      const acceptedResp = await acceptedPromise;
      const acceptedMs = performance.now() - t0;
      const acceptedStatus = acceptedResp.status();
      const correlationId = acceptedResp.headers()['x-correlation-id'] ?? null;
      if (acceptedStatus !== 202) {
        // R1-B: a refused submission (e.g. 429 quota, 503) never produces a turn card.
        // Record it explicitly and continue instead of waiting for a badge.
        let code: string | null = null;
        try {
          code = (await acceptedResp.json())?.error?.code ?? null;
        } catch {
          code = null;
        }
        report.turns.push({
          case_id: item.id, question: item.question,
          perf_phase: item.perf_phase ?? (turnIndexInConvo === 0 ? 'first_request' : 'warm'),
          conversation_id: conversationId, submit_ts_utc: submitTsUtc, accepted_status: acceptedStatus,
          accepted_ms: Math.round(acceptedMs * 10) / 10, terminal_ms: 0, display_ms: 0, wall_s: 0,
          correlation_id: correlationId, state: 'rejected', error: code, error_reason: null, decision: null,
          clarification: null, claims: [], evidence: [], csp_violations: report.csp_violations.slice(cspBefore),
        });
        writeReport();
        continue;
      }

      await expect(page.locator('.turn-card').nth(turnIndexInConvo).locator('.turn-meta .badge')).toHaveText(
        TERMINAL_LABELS,
        { timeout: TURN_TIMEOUT_MS }
      );
      const terminalMs = performance.now() - t0;
      // Wait one animation frame for DOM paint completion.
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => resolve(undefined))));
      const displayMs = performance.now() - t0;

      const convoResp = await page.request.get(`${ORIGIN}/api/v1/conversations/${conversationId}`);
      const convo = await convoResp.json();
      const turn = convo.turns[turnIndexInConvo];
      const va = turn?.verified_answer;
      const claims = (va?.answer?.claims ?? []).map((c: any) => ({
        statement: String(c.statement ?? ''),
        source_id: String(c.source_id ?? ''),
        quote: String(c.quote ?? ''),
      }));
      const evidence = (va?.evidence ?? []).map((e: any) => ({
        id: String(e.evidence_id ?? ''),
        page: Number(e.page ?? 0),
        document_id: String(e.document_id ?? ''),
        text: typeof e.text === 'string' ? e.text : undefined,
      }));

      report.turns.push({
        case_id: item.id,
        question: item.question,
        perf_phase: item.perf_phase ?? (turnIndexInConvo === 0 ? 'first_request' : 'warm'),
        conversation_id: conversationId,
        submit_ts_utc: submitTsUtc,
        accepted_status: acceptedStatus,
        accepted_ms: Math.round(acceptedMs * 10) / 10,
        terminal_ms: Math.round(terminalMs * 10) / 10,
        display_ms: Math.round(displayMs * 10) / 10,
        wall_s: Math.round((displayMs / 1000) * 100) / 100,
        correlation_id: correlationId,
        state: String(turn?.state ?? 'unknown'),
        error: turn?.error ?? null,
        error_reason: turn?.error_reason ?? null,
        ...(R4_LIVE || item.photo_path ? { photo_attached: Boolean(turn?.transient_image_refs?.length) } : {}),
        decision: va?.answer?.decision ?? null,
        clarification: va?.answer?.clarification ?? null,
        decision_category: va?.decision_category ?? null,
        retrieval_degraded: Boolean(va?.retrieval_degraded),
        claims,
        evidence,
        csp_violations: report.csp_violations.slice(cspBefore),
      });
      turnIndexInConvo += 1;
      writeReport();
      if (R4_LIVE) {
        const after = await r4Readiness(item.id, 'after_terminal');
        progress(`Turn ${report.turns.length} took ${(displayMs / 1000).toFixed(1)} s, readiness: ${after.status}`);
        if (LOW_MEMORY) {
          expect(turn.state).toBe('failed');
          expect(turn.error).toBe('RESOURCE_LIMIT');
          expect(after.status).toBe('unavailable');
        } else {
          expect(turn.state).toBe('complete');
          expect(turn.error ?? null).toBeNull();
          expect(Boolean(turn.transient_image_refs?.length)).toBe(Boolean(item.photo_control));
          if (!item.photo_control) expect(after.status).toBe('ready');
        }
      }

      const h = await page.request.get(`${ORIGIN}/api/v1/health`);
      report.health.push({ ts: new Date().toISOString(), status: (await h.json()).status });
    }

    // Measure full conversation reload latency and capture its correlation ID.
    const reloadRespPromise = page.waitForResponse(
      (r) =>
        r.request().method() === 'GET' &&
        r.url().includes(`/api/v1/conversations/${conversationId}`) &&
        !r.url().includes('include_completed_answers=false')
    );
    const r0 = performance.now();
    await page.reload();
    const reloadResp = await reloadRespPromise;
    await expect(page.locator('.turn-card')).toHaveCount(turnIndexInConvo, { timeout: 120_000 });
    for (let i = 0; i < turnIndexInConvo; i++) {
      await expect(page.locator('.turn-card').nth(i).locator('.turn-meta .badge')).toHaveText(TERMINAL_LABELS, {
        timeout: 120_000,
      });
    }
    const reloadMs = performance.now() - r0;
    report.reload_ms = Math.round(reloadMs * 10) / 10;
    report.reload_s = Math.round((reloadMs / 1000) * 100) / 100;
    report.reload_correlation_id = reloadResp.headers()['x-correlation-id'] ?? null;

    // R1-B: reopen every captured turn through the authenticated API after the
    // reload and compare it with what was displayed before (decision, claims).
    report.reload_turns = [];
    const turnIndexByConvo = new Map<string, number>();
    for (const captured of report.turns) {
      if (captured.state === 'rejected') continue;  // no persisted turn exists
      const idx = turnIndexByConvo.get(captured.conversation_id) ?? 0;
      turnIndexByConvo.set(captured.conversation_id, idx + 1);
      const resp = await page.request.get(`${ORIGIN}/api/v1/conversations/${captured.conversation_id}`);
      let after: any = null;
      if (resp.ok()) {
        after = (await resp.json()).turns?.[idx] ?? null;
      }
      const decisionAfter = after?.verified_answer?.answer?.decision ?? null;
      const claimsAfter = (after?.verified_answer?.answer?.claims ?? []).length;
      const stateAfter = String(after?.state ?? 'unknown');
      report.reload_turns.push({
        case_id: captured.case_id,
        conversation_id: captured.conversation_id,
        turn_index: idx,
        state_before: captured.state,
        state_after: stateAfter,
        decision_before: captured.decision,
        decision_after: decisionAfter,
        claims_before: captured.claims.length,
        claims_after: claimsAfter,
        reopened:
          captured.state === 'complete'
            ? stateAfter === 'complete' &&
              decisionAfter === captured.decision &&
              claimsAfter === captured.claims.length &&
              !after?.error
            : null,
        error_after: after?.error ?? null,
        http_status: resp.status(),
      });
    }
    writeReport();

    const rtEnd = await page.request.get(`${ORIGIN}/api/v1/runtime/status`);
    if (rtEnd.ok()) {
      report.runtime_status_end = await rtEnd.json();
    }
    writeReport();

    // SMOKE ONLY: zero CSP violations and every request was admitted with 202.
    // Functional correctness is NEVER asserted here — see eval_protocol.py.
    expect(report.csp_violations).toEqual([]);
    for (const t of report.turns) {
      expect(t.accepted_status, `Case ${t.case_id} was not admitted with 202`).toBe(202);
    }
  });
});
