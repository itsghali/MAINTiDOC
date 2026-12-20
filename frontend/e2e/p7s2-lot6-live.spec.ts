/**
 * P7-S2 Lot 6 live check (CHG-0350): owner's real questions, cold then warm, wall time per turn.
 *
 * Run only when explicitly selected:
 *   MAINTIDOC_SMOKE_RUN_DIR=<run folder> MAINTIDOC_LOT6=1 npx playwright test e2e/p7s2-lot6-live.spec.ts
 * The server must already be running. Accounts/documents are fictional TEST_ONLY.
 * The report keeps answer text locally (fictional corpus) for quality review; no credentials.
 */
import { expect, test, type Page } from '@playwright/test';
import * as fs from 'node:fs';
import * as path from 'node:path';

const ORIGIN = (process.env.MAINTIDOC_SMOKE_ORIGIN ?? 'http://127.0.0.1:18506').replace(/\/$/, '');
const RUN_DIR = process.env.MAINTIDOC_SMOKE_RUN_DIR ?? '';
const USER = process.env.MAINTIDOC_SMOKE_USER ?? 'demo-tech-a';
const REPORT_PATH =
  process.env.MAINTIDOC_SMOKE_REPORT ?? path.join('test-results', 'p7s2-lot6-live.json');
const TURN_TIMEOUT_MS = 600_000;
const TERMINAL_LABELS = /^(Terminé|Interrompu|Annulé)$/;

const QUESTIONS = [
  'niveau de raid san 2000 ?',
  'causes possible voyant orange ?',
  "Quelle est la plage d'alimentation électrique du Searchline Excel ?",
  'Que signifie le message Installation Failed sur le Searchline Excel ?',
];

type TurnReport = {
  question: string;
  wall_s: number;
  state: string;
  error: string | null;
  decision: string | null;
  clarification: string | null;
  claims: { statement: string; source_id: string; quote: string }[];
  cited: string[];
  evidence: { id: string; page: number; document_id: string }[];
};

const report: { origin: string; started: string; health: string[]; turns: TurnReport[]; reload_s?: number } = {
  origin: ORIGIN,
  started: new Date().toISOString(),
  health: [],
  turns: [],
};

let page: Page;
let conversationId = '';

function writeReport() {
  fs.mkdirSync(path.dirname(REPORT_PATH), { recursive: true });
  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2), 'utf8');
}

test.describe.serial('P7-S2 Lot 6 live', () => {
  test.beforeAll(async ({ browser }) => {
    test.skip(!RUN_DIR || process.env.MAINTIDOC_LOT6 !== '1', 'Lot 6 live check not selected');
    page = await browser.newPage();
  });

  test.afterAll(async () => {
    writeReport();
    await page?.close();
  });

  test('owner questions, wall time per turn', async () => {
    test.setTimeout(QUESTIONS.length * TURN_TIMEOUT_MS + 120_000);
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
    const health = await page.request.get(`${ORIGIN}/api/v1/health`);
    report.health.push(`${new Date().toISOString()} ${(await health.json()).status}`);

    const created = page.waitForResponse(
      (r) => r.request().method() === 'POST' && r.url() === `${ORIGIN}/api/v1/conversations`
    );
    await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
    conversationId = (await (await created).json()).conversation_id;

    for (const [i, question] of QUESTIONS.entries()) {
      await page.locator('#turn-question').fill(question);
      const accepted = page.waitForResponse(
        (r) => r.request().method() === 'POST' && /\/api\/v1\/conversations\/[0-9a-f]{32}\/turns$/.test(r.url())
      );
      const started = Date.now();
      await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
      expect((await accepted).status()).toBe(202);
      await expect(page.locator('.turn-card').nth(i).locator('.turn-meta .badge')).toHaveText(TERMINAL_LABELS, {
        timeout: TURN_TIMEOUT_MS,
      });
      const wall = (Date.now() - started) / 1000;
      const convo = await (await page.request.get(`${ORIGIN}/api/v1/conversations/${conversationId}`)).json();
      const turn = convo.turns[i];
      const va = turn.verified_answer;
      const claims = (va?.answer?.claims ?? []).map((c: any) => ({
        statement: c.statement,
        source_id: c.source_id,
        quote: c.quote,
      }));
      report.turns.push({
        question,
        wall_s: Math.round(wall * 10) / 10,
        state: turn.state,
        error: turn.error ?? null,
        decision: va?.answer?.decision ?? null,
        clarification: va?.answer?.clarification ?? null,
        claims,
        cited: [...new Set<string>(claims.map((c: any) => c.source_id))],
        evidence: (va?.evidence ?? []).map((e: any) => ({ id: e.evidence_id, page: e.page, document_id: e.document_id })),
      });
      writeReport();
      const h = await page.request.get(`${ORIGIN}/api/v1/health`);
      report.health.push(`${new Date().toISOString()} ${(await h.json()).status}`);
    }

    const t0 = Date.now();
    await page.reload();
    await expect(page.locator('.turn-card')).toHaveCount(QUESTIONS.length, { timeout: 120_000 });
    for (let i = 0; i < QUESTIONS.length; i++) {
      await expect(page.locator('.turn-card').nth(i).locator('.turn-meta .badge')).toHaveText(TERMINAL_LABELS, {
        timeout: 120_000,
      });
    }
    report.reload_s = Math.round((Date.now() - t0) / 100) / 10;
  });
});
