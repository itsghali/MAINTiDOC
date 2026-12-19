/**
 * P7-S1 live smoke (CHG-0342): real Keycloak login, real conversation API, real models.
 *
 *   Case 1 — login, new conversation, text turn → 'complete' with verified_answer + evidence.
 *   Case 2 — follow-up turn in the same conversation → 'complete' (300 s budget).
 *   Case 3 — page reload → conversation re-read (re-authorized), turns still shown, CSP unchanged.
 *
 * Run (from frontend/):  MAINTIDOC_SMOKE_RUN_DIR=<run folder> npm run test:e2e
 * The server must already be running (scripts/phase5/serve_s2.py --runtime <run>/private/runtime.json).
 * Accounts and documents are fictional / TEST_ONLY. No credential is written to the report.
 */
import { expect, test, type Page, type Response } from '@playwright/test';
import * as fs from 'node:fs';
import * as path from 'node:path';

const EXPECTED_CSP =
  "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; " +
  "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";

const ORIGIN = (process.env.MAINTIDOC_SMOKE_ORIGIN ?? 'http://127.0.0.1:18506').replace(/\/$/, '');
const RUN_DIR = process.env.MAINTIDOC_SMOKE_RUN_DIR ?? '';
const USER = process.env.MAINTIDOC_SMOKE_USER ?? 'demo-tech-a';
const REPORT_PATH =
  process.env.MAINTIDOC_SMOKE_REPORT ?? path.join('test-results', 'p7s1-live-smoke.json');

const CASE1_TURN_TIMEOUT_MS = 600_000; // first turn includes cold model start
const CASE2_TURN_TIMEOUT_MS = 300_000;
const CASE3_TIMEOUT_MS = 60_000;

const QUESTION_1 = "Quelle est la plage d'alimentation électrique du Searchline Excel ?";
const QUESTION_2 = 'Que signifie le message Installation Failed sur le Searchline Excel ?';

const TERMINAL_LABELS = /^(Terminé|Interrompu|Annulé)$/;

type CaseReport = {
  name: string;
  status: 'passed' | 'failed';
  started_at: number;
  ended_at: number;
  duration_s: number;
  turn_states: {
    sequence: number;
    state: string;
    error: string | null;
    verified: boolean;
    evidence: number;
    claims: number;
    clarification: boolean;
  }[];
  http: Record<string, number>;
  csp?: string | null;
  note?: string;
};

const report: { origin: string; user: string; conversation_id: string | null; cases: CaseReport[] } = {
  origin: ORIGIN,
  user: USER,
  conversation_id: null,
  cases: [],
};

let page: Page;
let conversationId = '';
let httpLog: string[] = [];
let firstCsp: string | null = null;

function normalizePath(url: string): string {
  const { pathname } = new URL(url);
  return pathname.replace(/[0-9a-f]{32,64}/g, ':id');
}

function recordResponse(response: Response) {
  const url = response.url();
  if (!url.startsWith(ORIGIN)) return;
  const p = normalizePath(url);
  if (!p.startsWith('/api/') && !p.startsWith('/auth/')) return;
  httpLog.push(`${response.request().method()} ${p} ${response.status()}`);
}

function tally(lines: string[]): Record<string, number> {
  const out: Record<string, number> = {};
  for (const line of lines) out[line] = (out[line] ?? 0) + 1;
  return out;
}

function writeReport() {
  fs.mkdirSync(path.dirname(REPORT_PATH), { recursive: true });
  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2), 'utf8');
}

async function fetchConversation() {
  const resp = await page.request.get(`${ORIGIN}/api/v1/conversations/${conversationId}`);
  expect(resp.status()).toBe(200);
  return resp.json();
}

function assertVerifiedAnswerWithCitations(turn: any) {
  expect(turn.state).toBe('complete');
  expect(turn.verified_answer).not.toBeNull();
  const answer = turn.verified_answer.answer;
  const evidence = turn.verified_answer.evidence;
  expect(answer.decision).toBe('answer');
  expect(answer.clarification).toBe('');
  expect(answer.claims.length).toBeGreaterThan(0);
  expect(evidence.length).toBeGreaterThan(0);
  const evidenceIds = new Set(evidence.map((e: any) => e.evidence_id));
  for (const claim of answer.claims) {
    expect(evidenceIds.has(claim.source_id)).toBe(true);
    expect(typeof claim.quote).toBe('string');
  }
}

function summarizeTurns(convo: any): CaseReport['turn_states'] {
  return (convo.turns ?? []).map((t: any) => ({
    sequence: t.sequence,
    state: t.state,
    error: t.error ?? null,
    verified: Boolean(t.verified_answer),
    evidence: t.verified_answer?.evidence?.length ?? 0,
    // Diagnostics only (counts/flags, no answer text): tells an abstention or clarification apart.
    claims: t.verified_answer?.answer?.claims?.length ?? 0,
    clarification: Boolean(t.verified_answer?.answer?.clarification),
  }));
}

async function runCase(name: string, body: (c: CaseReport) => Promise<void>) {
  httpLog = [];
  const started = Date.now();
  const entry: CaseReport = {
    name,
    status: 'failed',
    started_at: Math.floor(started / 1000),
    ended_at: 0,
    duration_s: 0,
    turn_states: [],
    http: {},
  };
  report.cases.push(entry);
  try {
    await body(entry);
    entry.status = 'passed';
  } finally {
    const ended = Date.now();
    entry.ended_at = Math.ceil(ended / 1000);
    entry.duration_s = Math.round((ended - started) / 100) / 10;
    entry.http = tally(httpLog);
    if (conversationId) {
      try {
        entry.turn_states = summarizeTurns(await fetchConversation());
      } catch {
        entry.note = 'conversation re-read failed after case';
      }
    }
    writeReport();
  }
}

async function waitTurnSettled(index: number, timeoutMs: number) {
  const badge = page.locator('.turn-card').nth(index).locator('.turn-meta .badge');
  await expect(badge).toHaveText(TERMINAL_LABELS, { timeout: timeoutMs });
}

async function submitQuestion(text: string) {
  await page.locator('#turn-question').fill(text);
  const accepted = page.waitForResponse(
    (r) => r.request().method() === 'POST' && /\/api\/v1\/conversations\/[0-9a-f]{32}\/turns$/.test(r.url())
  );
  await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
  expect((await accepted).status()).toBe(202);
}

test.describe.serial('P7-S1 live smoke', () => {
  test.beforeAll(async ({ browser }) => {
    test.skip(!RUN_DIR, 'MAINTIDOC_SMOKE_RUN_DIR is not set');
    page = await browser.newPage();
    page.on('response', recordResponse);
  });

  test.afterAll(async () => {
    writeReport();
    await page?.close();
  });

  test('Case 1 — login, new conversation, text turn completes with verified evidence', async () => {
    const credentials = JSON.parse(
      fs.readFileSync(path.join(RUN_DIR, 'private', 'credentials.json'), 'utf8')
    ) as { users: Record<string, string> };
    const password = credentials.users[USER];
    expect(password, `fictional account ${USER} missing from credentials.json`).toBeTruthy();

    await runCase('case1_login_new_conversation_text_turn', async (entry) => {
      const home = await page.goto(`${ORIGIN}/`);
      expect(home?.status()).toBe(200);
      firstCsp = home?.headers()['content-security-policy'] ?? null;
      entry.csp = firstCsp;
      expect(firstCsp).toBe(EXPECTED_CSP);

      await page.getByRole('link', { name: 'Se connecter', exact: true }).click();
      await page.locator('#username').fill(USER);
      await page.locator('#password').fill(password);
      await page.locator('#kc-login').click();
      await page.waitForURL(`${ORIGIN}/`);
      await expect(page.locator('#workspace')).toBeVisible();

      const created = page.waitForResponse(
        (r) => r.request().method() === 'POST' && r.url() === `${ORIGIN}/api/v1/conversations`
      );
      await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
      const createdResp = await created;
      expect(createdResp.status()).toBe(201);
      conversationId = (await createdResp.json()).conversation_id;
      report.conversation_id = conversationId;

      await submitQuestion(QUESTION_1);
      await waitTurnSettled(0, CASE1_TURN_TIMEOUT_MS);

      const convo = await fetchConversation();
      expect(convo.turns).toHaveLength(1);
      assertVerifiedAnswerWithCitations(convo.turns[0]);
      await expect(page.locator('.status-banner')).toHaveText('Réponse vérifiée disponible.');
      await expect(page.locator('.turn-card').nth(0).getByRole('heading', { name: 'Preuves citées' })).toBeVisible();
    });
  });

  test('Case 2 — follow-up turn in the same conversation completes within 300 s', async () => {
    test.setTimeout(CASE2_TURN_TIMEOUT_MS + 120_000);
    await runCase('case2_follow_up_turn', async () => {
      await submitQuestion(QUESTION_2);
      await waitTurnSettled(1, CASE2_TURN_TIMEOUT_MS);

      const convo = await fetchConversation();
      expect(convo.conversation_id).toBe(conversationId);
      expect(convo.turns).toHaveLength(2);
      assertVerifiedAnswerWithCitations(convo.turns[1]);
      expect(convo.turns[0].state).toBe('complete');
      await expect(page.locator('.status-banner')).toHaveText('Réponse vérifiée disponible.');
    });
  });

  test('Case 3 — reload re-reads the conversation, turns still shown, CSP unchanged', async () => {
    test.setTimeout(CASE3_TIMEOUT_MS + 30_000);
    await runCase('case3_reload_reread_csp', async (entry) => {
      const reloaded = await page.reload();
      expect(reloaded?.status()).toBe(200);
      const csp = reloaded?.headers()['content-security-policy'] ?? null;
      entry.csp = csp;
      expect(csp).toBe(EXPECTED_CSP);
      expect(csp).toBe(firstCsp);

      await expect(page.locator('#workspace')).toBeVisible({ timeout: CASE3_TIMEOUT_MS });
      const cards = page.locator('.turn-card');
      await expect(cards).toHaveCount(2, { timeout: CASE3_TIMEOUT_MS });
      for (const i of [0, 1]) {
        await expect(cards.nth(i).locator('.turn-meta .badge')).toHaveText('Terminé');
        await expect(cards.nth(i).getByRole('heading', { name: 'Preuves citées' })).toBeVisible();
      }

      // Completed turns are re-authorized on every read (Documentary.load), never served from cache.
      const convo = await fetchConversation();
      expect(convo.turns).toHaveLength(2);
      for (const turn of convo.turns) {
        assertVerifiedAnswerWithCitations(turn);
      }
    });
  });
});
