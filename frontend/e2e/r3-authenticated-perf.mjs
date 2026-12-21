import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium, expect } from '@playwright/test';

const [loginDir, output, casesPath, arm] = process.argv.slice(2);
const origin = 'http://127.0.0.1:18506';
const user = 'demo-tech-a';
const credentials = JSON.parse(fs.readFileSync(path.join(loginDir, 'private', 'credentials.json'), 'utf8'));
const fixtures = JSON.parse(fs.readFileSync(casesPath, 'utf8')).cases;
const fixture = fixtures.find(({ id }) => id === 'voltage');
const pipe = readline.createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined });
const page = await browser.newPage();
const report = { arm, case: fixture.id, history: [] };
const save = () => fs.writeFileSync(path.join(output, 'browser.json'), JSON.stringify(report, null, 2));

async function get(url) {
  const started = performance.now();
  const response = await page.request.get(origin + url);
  if (!response.ok()) throw new Error(`Authenticated GET failed with ${response.status()}`);
  const body = await response.json();
  return { body, ms: performance.now() - started, correlation_id: response.headers()['x-correlation-id'] };
}

async function seed(id, turns) {
  const cookie = (await page.context().cookies(origin)).find(({ name }) => name === 'maintidoc_session');
  if (!cookie?.httpOnly) throw new Error('Expected an authenticated browser session');
  process.stdout.write(JSON.stringify({ cookie: cookie.value, id, turns }) + '\n');
  const result = await pipe.next();
  if (result.done) throw new Error('Fixture runner exited');
  const reply = JSON.parse(result.value);
  if (!reply.ok) throw new Error(`Fixture denied with ${reply.error}`);
}

let stage = 'startup';
try {
  const deadline = Date.now() + 120_000;
  while (true) {
    try {
      if ((await page.request.get(origin, { timeout: 5000 })).ok()) break;
    } catch { /* Wait for server. */ }
    if (Date.now() > deadline) throw new Error('Startup timeout');
    await delay(500);
  }
  stage = 'login';
  await page.goto(origin + '/');
  await page.getByRole('link', { name: 'Se connecter', exact: true }).click();
  await page.locator('#username').fill(user);
  await page.locator('#password').fill(credentials.users[user]);
  await page.locator('#kc-login').click();
  await page.waitForURL(origin + '/');
  await expect(page.locator('#workspace')).toBeVisible();
  stage = 'prewarm';
  await expect.poll(async () => (await get('/api/v1/health')).body.status, {
    timeout: 480_000, intervals: [1000, 3000],
  }).toMatch(/^(ready|degraded)$/);
  report.sources = (await get('/api/v1/documents')).body.map(({ source_sha256 }) => source_sha256).sort();
  if (report.sources.length !== 4) throw new Error('Expected four approved manuals');

  stage = 'documentary question';
  const created = page.waitForResponse((r) => r.request().method() === 'POST' && r.url() === origin + '/api/v1/conversations');
  await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
  const { conversation_id: id } = await (await created).json();
  await page.locator('#turn-question').fill(fixture.question);
  const accepted = page.waitForResponse((r) => r.request().method() === 'POST' && r.url() === `${origin}/api/v1/conversations/${id}/turns`);
  const started = performance.now();
  let answerResponseAt;
  let answerResponseId;
  let readCount = 0;
  let jobPolls = 0;
  const observe = async (response) => {
    if (response.request().method() === 'GET' && response.url().startsWith(origin + '/api/v1/jobs/')) jobPolls += 1;
    if (response.request().method() !== 'GET' || !response.url().startsWith(`${origin}/api/v1/conversations/${id}`)) return;
    readCount += 1;
    const arrived = performance.now();
    try {
      const value = await response.json();
      if (answerResponseAt === undefined && (value.turn?.verified_answer || value.turns?.some((turn) => turn.verified_answer))) {
        answerResponseAt = arrived;
        answerResponseId = response.headers()['x-correlation-id'];
      }
    } catch { /* Browser may navigate away from a superseded read. */ }
  };
  page.on('response', observe);
  await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
  const submission = await accepted;
  if (submission.status() !== 202) throw new Error(`Submission failed with ${submission.status()}`);
  const { turn } = await submission.json();
  await expect(page.locator('.turn-card .answer-block')).toBeVisible({ timeout: 480_000 });
  const visible = performance.now();
  const terminal = await get(`/api/v1/conversations/${id}`);
  const answer = terminal.body.turns[0]?.verified_answer;
  if (!answer?.session_id || answer.answer.decision !== 'answer') throw new Error('Expected a verified answer');
  page.off('response', observe);
  report.question = {
    correlation_id: submission.headers()['x-correlation-id'],
    terminal_correlation_id: answerResponseId,
    display_ms: visible - started,
    response_to_dom_ms: visible - answerResponseAt,
    conversation_reads: readCount,
    status_only_job_polls: jobPolls,
  };
  save();

  for (const turns of [1, 5, 10, 20]) {
    stage = `history ${turns}`;
    await seed(id, turns);
    const session = await get(arm === 'r3'
      ? `/api/v1/conversations/${id}/turns/${turn.turn_id}`
      : `/api/v1/sessions/${answer.session_id}`);
    if (!(session.body.turn?.verified_answer ?? session.body).answer) throw new Error('Completed answer missing');
    const full = await get(`/api/v1/conversations/${id}`);
    if (full.body.turns.length !== turns || !full.body.turns.every((entry) => entry.verified_answer)) {
      throw new Error('Full history lost an authorized answer');
    }
    const reload = page.waitForResponse((response) => response.request().method() === 'GET'
      && response.url().startsWith(`${origin}/api/v1/conversations/${id}`));
    const start = performance.now();
    await page.reload({ waitUntil: 'domcontentloaded' });
    const reloadResponse = await reload;
    const expected = arm === 'r3' ? Math.min(5, turns) : turns;
    await expect(page.locator('.turn-card')).toHaveCount(turns, { timeout: 120_000 });
    await expect(page.locator('.turn-card .answer-block')).toHaveCount(expected, { timeout: 120_000 });
    report.history.push({
      turns, rendered_answers: expected, browser_reload_ms: performance.now() - start,
      browser_correlation_id: reloadResponse.headers()['x-correlation-id'],
      completed_answer_ms: session.ms, completed_answer_correlation_id: session.correlation_id,
      full_history_ms: full.ms, full_history_correlation_id: full.correlation_id,
    });
    save();
  }
  report.status = 'PASS';
  if (arm === 'r3') {
    stage = 'older answer reveal';
    await page.locator('.turn-card').first().getByRole('button', { name: 'Afficher la réponse' }).click();
    await expect(page.locator('.turn-card .answer-block')).toHaveCount(6);
    report.older_answer_reveal = 'PASS';
    save();

    stage = 'shared R1-B and R2 question';
    const shared = fixtures.find(({ id }) => id === 'voltage-range');
    const created = page.waitForResponse((r) => r.request().method() === 'POST' && r.url() === origin + '/api/v1/conversations');
    await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
    const { conversation_id: bridgeId } = await (await created).json();
    await page.locator('#turn-question').fill(shared.question);
    const accepted = page.waitForResponse((r) => r.request().method() === 'POST'
      && r.url() === `${origin}/api/v1/conversations/${bridgeId}/turns`);
    const start = performance.now();
    await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
    const submission = await accepted;
    if (submission.status() !== 202) throw new Error('Shared question admission failed');
    await expect(page.locator('.turn-card .answer-block')).toBeVisible({ timeout: 480_000 });
    const displayMs = performance.now() - start;
    const verified = (await get(`/api/v1/conversations/${bridgeId}`)).body.turns[0].verified_answer;
    if (verified?.answer.decision !== 'answer') throw new Error('Shared question had no verified answer');
    report.shared_case = { id: shared.id, display_ms: displayMs, correlation_id: submission.headers()['x-correlation-id'] };
  }
} catch (error) {
  report.status = 'FAILED';
  report.stage = stage;
  report.error = error.message;
  process.exitCode = 1;
} finally {
  save();
  await browser.close();
  process.stdin.destroy();
}
