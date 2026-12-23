/**
 * P7-S3 P04 live check: photo and question, history, sourced answer, ticket preview, approval, creation, replay.
 * Real Keycloak, stores, models and MCP server; fictional accounts, equipment and tickets only.
 *
 * Run with scripts/phase7/run_p7s3_ticket_ui.py, which creates the ticket database, starts the server and
 * checks the database afterwards. Failures of the network are produced at the browser (lost response) or by
 * moving the ticket database away (maintenance service down); no server response is invented.
 */
import { expect, test, type BrowserContext, type Page } from '@playwright/test';
import * as fs from 'node:fs';
import * as path from 'node:path';

const ORIGIN = (process.env.MAINTIDOC_SMOKE_ORIGIN ?? 'http://127.0.0.1:18506').replace(/\/$/, '');
const RUN_DIR = process.env.MAINTIDOC_SMOKE_RUN_DIR ?? '';
const OUTPUT = process.env.MAINTIDOC_P7S3_OUTPUT ?? '';
const DATABASE = process.env.MAINTIDOC_P7S3_TICKET_DB ?? '';
const PHOTO = process.env.MAINTIDOC_P7S3_PHOTO ?? '';
const EQUIPMENT = 'SAN-LAB-2000';
const PHOTO_QUESTION =
  process.env.MAINTIDOC_P7S3_QUESTION ??
  'Quelles alarmes correspondent au voyant orange visible sur cette photo du SAN-LAB 2000 ?';
/** Asked only when the photograph leads to a clarification request, as the user would answer it. */
const FOLLOW_UP = 'Quelles alarmes correspondent à un voyant orange sur le SAN-LAB 2000 ?';
const TURN_TIMEOUT_MS = 600_000;
const SECRET = /approval_token|token_sha|access_token|refresh_token|id_token|client_secret|eyJ[\w-]{10,}\.[\w-]{10,}\./;

type Json = Record<string, any>;
const report: Json = { origin: ORIGIN, data: 'FICTIONAL_TEST_ONLY', started: new Date().toISOString(), turns: [], tickets: [] };
const calls: { user: string; method: string; path: string; status: number }[] = [];
const leaks: string[] = [];
const bodyReads: Promise<void>[] = [];
let inspected = 0;

let contextA: BrowserContext;
let contextB: BrowserContext;
let page: Page;

const button = (name: string, on: Page = page) => on.getByRole('button', { name, exact: true });
const draftCard = () => page.getByTestId('ticket-draft');
const shot = (name: string, on: Page = page) => on.screenshot({ path: path.join(OUTPUT, 'screenshots', `${name}.png`) });

function watch(target: Page, user: string) {
  target.on('response', (response) => {
    const url = new URL(response.url());
    if (url.origin !== ORIGIN || !/^\/(api|auth)\//.test(url.pathname)) return;
    calls.push({ user, method: response.request().method(), path: url.pathname, status: response.status() });
    if (!(response.headers()['content-type'] ?? '').includes('json')) return;
    bodyReads.push(
      response.text().then(
        (text) => {
          inspected += 1;
          if (SECRET.test(text)) leaks.push(`${url.pathname} ${response.status()}`);
        },
        () => undefined // Body gone after a navigation or an aborted request.
      )
    );
  });
}

async function login(target: Page, user: string) {
  const credentials = JSON.parse(fs.readFileSync(path.join(RUN_DIR, 'private', 'credentials.json'), 'utf8'));
  await target.goto(`${ORIGIN}/`);
  await target.getByRole('link', { name: 'Se connecter', exact: true }).click();
  await target.locator('#username').fill(user);
  await target.locator('#password').fill(credentials.users[user]);
  await target.locator('#kc-login').click();
  await target.waitForURL(`${ORIGIN}/`);
  await expect(target.locator('#workspace')).toBeVisible();
}

/** Direct call with the browser's own session, as a second tab would make it. */
async function call(context: BrowserContext, method: string, url: string, data?: unknown) {
  const { csrf } = await (await context.request.get(`${ORIGIN}/auth/session`)).json();
  const response = await context.request.fetch(ORIGIN + url, {
    method,
    headers: { Origin: ORIGIN, 'X-CSRF-Token': csrf },
    ...(data === undefined ? {} : { data }),
  });
  const text = await response.text();
  inspected += 1;
  if (SECRET.test(text)) leaks.push(`${method} ${url} ${response.status()}`);
  return { status: response.status(), body: JSON.parse(text) as Json };
}

async function ask(question: string, photo?: string): Promise<Json> {
  const started = Date.now();
  await page.locator('#turn-question').fill(question);
  if (photo) await page.locator('#turn-photo').setInputFiles(photo);
  const accepted = page.waitForResponse((r) => r.request().method() === 'POST' && /\/turns$/.test(r.url()));
  await button('Envoyer').click();
  const { turn, conversation_id } = await (await accepted).json();
  await expect(page.locator('.turn-card').nth(turn.sequence - 1).locator('.turn-meta .badge')).toHaveText(
    /^(Terminé|Interrompu|Annulé)$/,
    { timeout: TURN_TIMEOUT_MS }
  );
  const { body } = await call(contextA, 'GET', `/api/v1/conversations/${conversation_id}/turns/${turn.turn_id}`);
  const answer = body.turn.verified_answer?.answer;
  report.turns.push({
    question,
    photo: photo ? path.basename(photo) : null,
    seconds: (Date.now() - started) / 1000,
    state: body.turn.state,
    error: body.turn.error,
    decision: answer?.decision ?? null,
    clarification: answer?.clarification ?? null,
    claims: answer?.claims ?? [],
    evidence: (body.turn.verified_answer?.evidence ?? []).map((e: Json) => ({ id: e.evidence_id, document: e.document_id, page: e.page })),
  });
  return body.turn;
}

async function openTickets(): Promise<Json[]> {
  const { status, body } = await call(contextA, 'GET', `/api/v1/tickets?equipment_id=${EQUIPMENT}`);
  expect(status).toBe(200);
  return body.tickets;
}

async function propose(): Promise<Json> {
  const created = page.waitForResponse((r) => r.request().method() === 'POST' && r.url().endsWith('/api/v1/ticket-drafts'));
  await button('Proposer un ticket').click();
  const response = await created;
  expect(response.status()).toBe(201);
  // The client names the equipment and the turn only: the server writes the text from verified claims.
  expect(Object.keys(response.request().postDataJSON()).sort()).toEqual(['equipment_id', 'source_turn_id']);
  await expect(draftCard()).toBeVisible();
  return response.json();
}

test.describe.serial('P7-S3 ticket flow, live', () => {
  let turn: Json;
  let preview: Json;
  let pendingDraft = '';

  test.beforeAll(async ({ browser }) => {
    test.skip(!RUN_DIR || !OUTPUT || !DATABASE || !PHOTO, 'Run it with scripts/phase7/run_p7s3_ticket_ui.py');
    contextA = await browser.newContext({ viewport: { width: 1360, height: 1000 } });
    contextB = await browser.newContext({ viewport: { width: 1360, height: 1000 } });
    page = await contextA.newPage();
    watch(page, 'A');
  });

  test.afterAll(async () => {
    if (!OUTPUT) return;
    report.finished = new Date().toISOString();
    report.json_bodies_inspected = inspected;
    report.leaks = leaks;
    report.ticket_calls = calls.filter((c) => /ticket|equipment/.test(c.path));
    fs.writeFileSync(path.join(OUTPUT, 'browser.json'), JSON.stringify(report, null, 2), 'utf8');
    await contextA?.close();
    await contextB?.close();
  });

  test('equipment: explicit confirmation, history, open tickets, duplicate warning', async () => {
    await login(page, 'demo-tech-a');
    await expect(page.getByTestId('equipment-context')).toHaveCount(0);
    await expect(page.getByText('Création de ticket indisponible')).toHaveCount(0);
    await page.route('**/history', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 1500)); // Only delays, to capture the loading state.
      await route.continue();
    }, { times: 1 });
    await page.getByLabel('Identifiant d’équipement').fill(EQUIPMENT);
    await button('Confirmer et consulter').click();
    await expect(page.getByText('Lecture de l’historique et des tickets ouverts…')).toBeVisible();
    await expect(page.locator('progress, [role=progressbar]')).toHaveCount(0);
    await shot('01-equipment-loading');
    const context = page.getByTestId('equipment-context');
    await expect(context).toContainText(`Équipement confirmé : ${EQUIPMENT}`);
    await expect(context).toContainText('DEMO-SAN-T1');
    await expect(context).toContainText('Un ticket est déjà ouvert');
    await expect(context.locator('.timeline li')).not.toHaveCount(0);
    await shot('02-equipment-history-duplicate-warning');
  });

  test('photo and question lead to a sourced answer', async () => {
    test.setTimeout(3 * TURN_TIMEOUT_MS);
    // The models load in the background after start; questions would wait for them.
    await expect(page.getByText('Modèles prêts').or(page.getByText('Mode dégradé'))).toBeVisible({ timeout: TURN_TIMEOUT_MS });
    turn = await ask(PHOTO_QUESTION, PHOTO);
    await shot('03-photo-question');
    if (turn.verified_answer?.answer.decision !== 'answer') {
      // A clarification request must not offer a ticket.
      await expect(button('Proposer un ticket')).toHaveCount(0);
      turn = await ask(FOLLOW_UP);
    }
    expect(turn.verified_answer?.answer.decision).toBe('answer');
    const { claims } = turn.verified_answer.answer;
    expect(claims.length).toBeGreaterThan(0);
    const card = page.locator('.turn-card').nth(turn.sequence - 1);
    const source = card.locator('.evidence-btn').first();
    await expect(source).toContainText(/page \d+/);
    await source.click();
    const image = page.locator('.evidence-preview img');
    await expect.poll(() => image.evaluate((node: HTMLImageElement) => node.naturalWidth)).toBeGreaterThan(0);
    await image.scrollIntoViewIfNeeded();
    await shot('04-answer-source-page');
    await button('Fermer l’aperçu').click();
  });

  test('the server builds the draft; an edit needs a new validation', async () => {
    preview = await propose();
    const { claims } = turn.verified_answer.answer;
    expect(preview.revision).toBe(0);
    expect(preview.ticket.equipment_id).toBe(EQUIPMENT);
    expect(preview.ticket.description).toBe(claims.map((c: Json) => `${c.statement} [${c.source_id}]`).join('\n'));
    await draftCard().scrollIntoViewIfNeeded();
    await shot('05-draft');
    await page.getByLabel('Titre').fill('DEMO FICTIF : contrôle du voyant orange');
    await expect(page.getByTestId('revalidation')).toHaveText('Contenu modifié — nouvelle validation requise');
    await shot('06-edited-revalidation');
    await button('Actualiser l’aperçu').click();
    await expect(page.getByTestId('draft-revision')).toHaveText('révision 1');
    await expect(page.getByTestId('revalidation')).toBeVisible();
  });

  test('changing the equipment replaces the draft and keeps the text', async () => {
    await draftCard().getByLabel('Équipement').selectOption('DEMO-GAZ-002');
    await expect(page.getByTestId('equipment-context')).toContainText('Équipement confirmé : DEMO-GAZ-002');
    await expect(page.getByLabel('Titre')).toHaveValue('DEMO FICTIF : contrôle du voyant orange');
    expect((await call(contextA, 'GET', `/api/v1/ticket-drafts/${preview.draft_id}`)).status).toBe(404);
    await draftCard().getByLabel('Équipement').selectOption(EQUIPMENT);
    await expect(page.getByTestId('equipment-context')).toContainText(`Équipement confirmé : ${EQUIPMENT}`);
    await expect(page.getByTestId('draft-revision')).toHaveText('révision 1');
  });

  test('confirmation dialog: exact content, focus trap, Escape cancels', async () => {
    const before = calls.length;
    await button('Vérifier et approuver…').click();
    const dialog = page.getByRole('dialog', { name: 'Confirmer la création du ticket' });
    await expect(dialog).toBeVisible();
    await expect(page.getByTestId('exact-equipment')).toHaveText(EQUIPMENT);
    await expect(page.getByTestId('exact-title')).toHaveText('DEMO FICTIF : contrôle du voyant orange');
    await expect(page.getByTestId('exact-description')).toHaveText(preview.ticket.description);
    await expect(page.getByTestId('duplicate-warning')).toContainText('DEMO-SAN-T1');
    await expect(button('Revenir au brouillon')).toBeFocused();
    await shot('07-confirmation-dialog');
    for (const key of ['Tab', 'Tab', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab', 'Shift+Tab']) {
      await page.keyboard.press(key);
      expect(await page.evaluate(() => Boolean(document.activeElement?.closest('dialog')))).toBe(true);
    }
    await page.keyboard.press('Escape');
    await expect(dialog).toHaveCount(0);
    await expect(button('Vérifier et approuver…')).toBeFocused();
    expect(calls.slice(before).some((c) => c.path.endsWith('/approve'))).toBe(false);
  });

  test('a draft changed elsewhere is refused, refreshed and approved again by keyboard', async () => {
    const before = await openTickets();
    await button('Vérifier et approuver…').click();
    const approve = button('Approuver et créer le ticket');
    await expect(approve).toBeEnabled();
    // The last edit answered on this page is the one of the draft on screen.
    const draftId = calls.filter((c) => c.method === 'PUT').pop()?.path.split('/').pop() as string;
    const current = (await call(contextA, 'GET', `/api/v1/ticket-drafts/${draftId}`)).body;
    const other = await call(contextA, 'PUT', `/api/v1/ticket-drafts/${draftId}`, {
      expected_revision: current.revision,
      ticket: { ...current.ticket, title: 'DEMO FICTIF : modifié dans un autre onglet' },
    });
    expect(other.status).toBe(200);
    await approve.click();
    await expect(page.getByRole('alert')).toContainText('Le brouillon a changé');
    await expect(page.getByLabel('Titre')).toHaveValue('DEMO FICTIF : modifié dans un autre onglet');
    await expect(page.getByTestId('revalidation')).toBeVisible();
    await draftCard().scrollIntoViewIfNeeded();
    await shot('08-conflict-refreshed');
    expect(await openTickets()).toEqual(before);

    await button('Vérifier et approuver…').focus();
    await page.keyboard.press('Enter');
    await expect(approve).toBeEnabled();
    const approved = page.waitForResponse((r) => r.url().endsWith('/approve'));
    await page.keyboard.press('Tab');
    await expect(approve).toBeFocused();
    await page.keyboard.press('Enter');
    const response = await approved;
    expect(response.status()).toBe(200);
    const result = await response.json();
    expect(result.replayed).toBe(false);
    await expect(page.getByTestId('ticket-id')).toHaveText(result.ticket.ticket_id);
    await expect(page.getByTestId('ticket-receipt')).toBeFocused();
    await expect(page.getByTestId('equipment-context')).toContainText(result.ticket.ticket_id);
    await shot('09-receipt');
    report.tickets.push(result.ticket.ticket_id);

    const replay = await call(contextA, 'POST', `/api/v1/ticket-drafts/${draftId}/approve`, response.request().postDataJSON());
    expect(replay.status).toBe(200);
    expect(replay.body.replayed).toBe(true);
    expect(replay.body.ticket.ticket_id).toBe(result.ticket.ticket_id);
    expect((await openTickets()).length).toBe(before.length + 1);
  });

  test('cancel deletes the draft', async () => {
    await page.reload();
    await page.getByTestId('ticket-proposal').last().getByLabel('Équipement concerné par le ticket').selectOption(EQUIPMENT);
    const draft = await propose();
    const deleted = page.waitForResponse((r) => r.request().method() === 'DELETE');
    await button('Annuler le brouillon').click();
    expect((await deleted).status()).toBe(200);
    await expect(draftCard()).toHaveCount(0);
    expect((await call(contextA, 'GET', `/api/v1/ticket-drafts/${draft.draft_id}`)).status).toBe(404);
  });

  test('ticket database unavailable: banner, answer still visible', async () => {
    const claim = page.locator('.turn-card').last().locator('.claim-item').first();
    pendingDraft = (await propose()).draft_id;
    await button('Vérifier et approuver…').click();
    await expect(button('Approuver et créer le ticket')).toBeEnabled();
    fs.renameSync(DATABASE, `${DATABASE}.down`);
    try {
      await button('Approuver et créer le ticket').click();
      const banner = draftCard().getByRole('alert');
      await expect(banner).toContainText('Service de maintenance indisponible');
      await expect(claim).toBeVisible();
      await button('Confirmer et consulter').click();
      await expect(page.getByTestId('equipment-panel').getByRole('alert')).toContainText('Service de maintenance indisponible');
      await expect(claim).toBeVisible();
      await shot('10-maintenance-unavailable');
    } finally {
      fs.renameSync(`${DATABASE}.down`, DATABASE);
    }
  });

  test('another account is refused', async () => {
    const other = await contextB.newPage();
    watch(other, 'B');
    await login(other, 'demo-manager-b');
    await other.getByLabel('Identifiant d’équipement').fill(EQUIPMENT);
    await button('Confirmer et consulter', other).click();
    await expect(other.getByTestId('equipment-panel').getByRole('alert')).toContainText('Accès refusé');
    await expect(other.getByText('Création de ticket indisponible dans cet espace')).toBeVisible();
    await shot('11-access-denied', other);

    const url = `/api/v1/ticket-drafts/${pendingDraft}`;
    const displayed = (await call(contextA, 'GET', url)).body;
    expect((await call(contextB, 'GET', url)).status).toBe(404);
    expect((await call(contextB, 'PUT', url, { expected_revision: displayed.revision, ticket: displayed.ticket })).status).toBe(404);
    expect((await call(contextB, 'POST', `${url}/approve`, { displayed, confirmed: true })).status).toBe(404);
    expect((await call(contextB, 'DELETE', url)).status).toBe(404);
    expect((await call(contextB, 'POST', '/api/v1/ticket-drafts', { equipment_id: EQUIPMENT, source_turn_id: turn.turn_id })).status).toBe(403);
    expect((await call(contextA, 'GET', url)).body).toEqual(displayed);
    expect(await other.evaluate(() => [localStorage.length, sessionStorage.length, document.cookie])).toEqual([0, 0, '']);
    await other.close();
  });

  test('a lost response is replayed with the same ticket', async () => {
    const before = await openTickets();
    let first: Json = {};
    await page.route('**/approve', async (route) => {
      first = await (await route.fetch()).json(); // The server commits; only the browser loses the answer.
      await route.abort();
    }, { times: 1 });
    await button('Vérifier et approuver…').click();
    await button('Approuver et créer le ticket').click();
    await expect(draftCard().getByRole('alert')).toContainText('le ticket a peut-être été créé');
    await draftCard().scrollIntoViewIfNeeded();
    await shot('12-uncertain-result');
    // Until the same approval is answered, nothing may replace this draft.
    await expect(button('Annuler le brouillon')).toHaveCount(0);
    await expect(draftCard().getByLabel('Équipement')).toBeDisabled();
    await expect(page.getByLabel('Titre')).toBeDisabled();
    // The connection is lost too: everything is hidden, then the same draft comes back.
    await page.route('**/auth/session', (route) => route.abort(), { times: 1 });
    await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
    await expect(page.getByRole('link', { name: 'Se connecter', exact: true })).toBeVisible();
    await expect(draftCard()).toHaveCount(0);
    await expect(draftCard().getByRole('alert')).toContainText('le ticket a peut-être été créé', { timeout: 40_000 });
    await button('Vérifier et approuver…').click();
    await button('Approuver et créer le ticket').click();
    await expect(page.getByTestId('ticket-id')).toHaveText(first.ticket.ticket_id);
    await expect(page.getByTestId('ticket-receipt')).toContainText('aucun doublon');
    await shot('13-replay-same-ticket');
    expect((await openTickets()).length).toBe(before.length + 1);
    report.tickets.push(first.ticket.ticket_id);
  });

  test('no secret in storage or responses', async () => {
    await Promise.all(bodyReads);
    expect(inspected).toBeGreaterThan(20);
    expect(leaks).toEqual([]);
    const stored = await page.evaluate(async () => ({
      local: { ...localStorage },
      session: { ...sessionStorage },
      databases: (await indexedDB.databases()).map((d) => d.name),
      cookies: document.cookie,
    }));
    report.browser_storage = stored;
    expect(stored).toEqual({ local: {}, session: {}, databases: [], cookies: '' });
    const cookies = (await contextA.cookies(ORIGIN)).filter((c) => c.name.startsWith('maintidoc'));
    expect(cookies.length).toBeGreaterThan(0);
    expect(cookies.every((c) => c.httpOnly)).toBe(true);
  });
});
