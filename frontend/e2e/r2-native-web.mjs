// Invoked by the local Python parity harness. Stdout is a private inherited pipe.
import fs from 'node:fs';
import path from 'node:path';
import readline from 'node:readline/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { chromium, expect } from '@playwright/test';

const [loginDir, casesPath, output] = process.argv.slice(2);
const origin = 'http://127.0.0.1:18506';
const user = 'demo-tech-a';
const credentials = JSON.parse(fs.readFileSync(path.join(loginDir, 'private', 'credentials.json'), 'utf8'));
const fixtures = JSON.parse(fs.readFileSync(casesPath, 'utf8')).cases;
const pipe = readline.createInterface({ input: process.stdin })[Symbol.asyncIterator]();
const browser = await chromium.launch({ executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined });
const page = await browser.newPage();
const report = { cases: [] };
const save = () => fs.writeFileSync(path.join(output, 'browser-comparison.json'), JSON.stringify(report, null, 2));

async function native(action, id) {
  const cookie = (await page.context().cookies(origin)).find(entry => entry.name === 'maintidoc_session');
  if (!cookie || !cookie.httpOnly) throw new Error('Missing authenticated browser session');
  process.stdout.write(JSON.stringify({ action, id, cookie: cookie.value }) + '\n');
  const line = await pipe.next();
  if (line.done) throw new Error('Native runner closed the pipe');
  const reply = JSON.parse(line.value);
  if (reply.error) throw new Error(`Native ${action} failed with ${reply.error}`);
  return reply;
}

async function get(url) {
  const response = await page.request.get(origin + url);
  if (!response.ok()) throw new Error(`Browser ${url} returned ${response.status()}`);
  return response.json();
}

async function webTurn(question) {
  const created = page.waitForResponse(r => r.request().method() === 'POST' && r.url() === `${origin}/api/v1/conversations`);
  await page.getByRole('button', { name: 'Nouvelle conversation' }).click();
  const { conversation_id: id } = await (await created).json();
  await page.locator('#turn-question').fill(question);
  const accepted = page.waitForResponse(r => r.request().method() === 'POST' && r.url() === `${origin}/api/v1/conversations/${id}/turns`);
  const started = performance.now();
  await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
  const response = await accepted;
  if (response.status() !== 202) throw new Error(`Web turn rejected with ${response.status()}`);
  await expect(page.locator('.turn-card').first().locator('.turn-meta .badge')).toHaveText(
    /^(Terminé|Interrompu|Annulé)$/, { timeout: 480_000 },
  );
  const displayMs = Math.round(performance.now() - started);
  const conversation = await get(`/api/v1/conversations/${id}`);
  if (conversation.turns[0].state !== 'complete' || !conversation.turns[0].verified_answer) {
    throw new Error('Web turn did not produce a verified terminal result');
  }
  return { displayMs, payload: conversation.turns[0].verified_answer };
}

let stage = 'server availability';
try {
  const startDeadline = Date.now() + 120_000;
  while (true) {
    try {
      const response = await page.request.get(origin, { timeout: 5_000 });
      if (response.ok()) break;
    } catch { /* Wait for the server to bind. */ }
    if (Date.now() > startDeadline) throw new Error('Loopback server startup timed out');
    await delay(500);
  }
  stage = 'Keycloak login';
  await page.goto(origin + '/');
  await page.getByRole('link', { name: 'Se connecter', exact: true }).click();
  await page.locator('#username').fill(user);
  await page.locator('#password').fill(credentials.users[user]);
  await page.locator('#kc-login').click();
  await page.waitForURL(origin + '/');
  await expect(page.locator('#workspace')).toBeVisible();
  stage = 'measured prewarm';
  await expect.poll(async () => (await get('/api/v1/health')).status,
    { timeout: 480_000, intervals: [1_000, 3_000] }).toBe('ready');
  stage = 'corpus and quota preflight';
  report.authorized_sources = (await get('/api/v1/documents')).map(item => item.source_sha256).sort();
  if (report.authorized_sources.length !== 4) throw new Error('Expected four authorized sources');
  report.runtime_start = await get('/api/v1/runtime/status');
  // Wait for the unmodified real quota window. No test request is made while it is full.
  const quotaDeadline = Date.now() + 3_660_000;
  while (!(await native('prepare')).ready) {
    if (Date.now() > quotaDeadline) throw new Error('Normal quota did not become available');
    await delay(15_000);
  }
  for (const [index, fixture] of fixtures.entries()) {
    stage = `paired turn ${fixture.id}`;
    const row = {id: fixture.id, question: fixture.question, first: index % 2 ? 'web' : 'native'};
    const callNative = async () => { row.native = await native('ask', fixture.id); };
    const callWeb = async () => {
      const value = await webTurn(fixture.question);
      row.web = value.payload;
      row.browser_visible_ms = value.displayMs;
    };
    for (const action of index % 2 ? [callWeb, callNative] : [callNative, callWeb]) await action();
    report.cases.push(row);
    save();
  }
  stage = 'final authorization and runtime identity';
  const finalSources = (await get('/api/v1/documents')).map(item => item.source_sha256).sort();
  if (JSON.stringify(finalSources) !== JSON.stringify(report.authorized_sources)) throw new Error('Corpus changed');
  report.runtime_end = await get('/api/v1/runtime/status');
  await native('finish');
} catch (error) {
  const message = stage === 'Keycloak login' ? error.name : String(error.message).split('\n')[0];
  console.error(`R2 stopped during ${stage}. ${message}`);
  process.exitCode = 1;
} finally {
  save();
  await browser.close();
  process.stdin.destroy();
}
