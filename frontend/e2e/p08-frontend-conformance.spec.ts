/**
 * P7-S4 P08 frontend conformance suite:
 *   - 7 critical flows (multimodal submit, citation navigation + back-nav preservation,
 *     clarification reply, 403 access denied card, HITL ticket approval, tamper reset,
 *     cross-platform Web/Mobile/Tauri smoke)
 *   - Strict WEB_CSP enforcement on the real built frontend/dist bundle
 *   - Automated WCAG 2.1 AA accessibility checks via @axe-core/playwright
 *   - Zero browser storage (localStorage / sessionStorage / IndexedDB / document.cookie)
 *   - After screenshots when MAINTIDOC_P08_SCREENSHOTS is set
 */
import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';
import * as fs from 'node:fs';
import * as http from 'node:http';
import * as path from 'node:path';

const WEB_CSP =
  "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; " +
  "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'";

const DIST_DIR = path.resolve(process.cwd(), 'dist');
const SCREENSHOTS_DIR = process.env.MAINTIDOC_P08_SCREENSHOTS ?? '';

const SHA = 'a'.repeat(64);
const CID = '1'.repeat(32);
const TURN1_ID = '2'.repeat(32);
const TURN2_ID = '3'.repeat(32);
const JOB1_ID = '4'.repeat(32);
const DRAFT_ID = '5'.repeat(32);
const EQUIPMENT = 'SAN-LAB-2000';

// Valid 1x1 PNG image bytes for deterministic page thumbnails & photo upload
const SAMPLE_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64'
);

const MIME: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
};

let server: http.Server;
let origin = '';

async function assertZeroAxeViolations(page: Page, contextName: string) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();
  expect(
    results.violations,
    `Axe WCAG 2.1 AA violations on ${contextName}: ${JSON.stringify(results.violations, null, 2)}`
  ).toEqual([]);
}

async function saveShot(page: Page, filename: string) {
  if (!SCREENSHOTS_DIR) return;
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
  await page.screenshot({ path: path.join(SCREENSHOTS_DIR, filename), fullPage: true });
}

function makeVerifiedAnswer(overrides?: Record<string, unknown>) {
  return {
    session_id: '9'.repeat(32),
    budget: {},
    answer: {
      decision: 'answer',
      claims: [
        {
          statement:
            'Le voyant orange indique les alarmes **AL-01** et **AL-02** <script>window.__xss=1</script> [Lien malveillant](javascript:alert(1)).',
          source_id: 'E1',
          quote: 'Voyant orange : AL-01 surchauffe, AL-02 filtre colmaté.',
        },
      ],
      observations: ['Voyant orange fixe identifié sur la façade avant de la photographie.'],
      hypotheses: ['Vérifier l’encrassement du filtre d’entrée avant réarmement.'],
      clarification: '',
      photo_status: 'readable_identified',
    },
    evidence: [
      {
        evidence_id: 'E1',
        page: 5,
        document_id: 'SAN-LAB-2000-MAN',
        source_sha256: SHA,
        kind: 'visual',
        text: 'Voyant orange : AL-01 surchauffe, AL-02 filtre colmaté.',
        element_id: 'FIG-04',
        bbox: [0.15, 0.25, 0.75, 0.65],
      },
    ],
    ...overrides,
  };
}

function attachGuards(page: Page) {
  const cspOrRuntimeErrors: string[] = [];
  page.on('pageerror', (err) => cspOrRuntimeErrors.push(`pageerror: ${err.message}`));
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      const txt = msg.text();
      if (/Content Security Policy|CSP|Refused to/i.test(txt)) {
        cspOrRuntimeErrors.push(`csp: ${txt}`);
      }
    }
  });
  return cspOrRuntimeErrors;
}

test.describe('P08 frontend conformance & accessibility', () => {
  test.beforeAll(async () => {
    test.skip(!fs.existsSync(path.join(DIST_DIR, 'index.html')), 'Run npm run build first');
    server = http.createServer((req, res) => {
      const url = new URL(req.url ?? '/', 'http://127.0.0.1');
      if (url.pathname === '/') {
        res.writeHead(200, {
          'Content-Type': 'text/html; charset=utf-8',
          'Content-Security-Policy': WEB_CSP,
        });
        res.end(fs.readFileSync(path.join(DIST_DIR, 'index.html')));
        return;
      }
      const rel = url.pathname.replace(/^\/+/, '');
      const full = path.resolve(DIST_DIR, rel);
      if (full.startsWith(DIST_DIR) && fs.existsSync(full) && fs.statSync(full).isFile()) {
        const ext = path.extname(full).toLowerCase();
        res.writeHead(200, { 'Content-Type': MIME[ext] ?? 'application/octet-stream' });
        res.end(fs.readFileSync(full));
        return;
      }
      res.writeHead(404);
      res.end('Not Found');
    });
    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
    const addr = server.address();
    if (!addr || typeof addr === 'string') throw new Error('Failed to bind local dist server');
    origin = `http://127.0.0.1:${addr.port}`;
  });

  test.afterAll(async () => {
    await new Promise<void>((resolve) => server?.close(() => resolve()));
  });

  test('Flow 1 + 2 + 5 + 6: multimodal submit, FR-015, citation deep-link & back-nav preservation, ticket tamper & approval, axe', async ({
    browser,
  }) => {
    const context = await browser.newContext({ viewport: { width: 1360, height: 900 } });
    const page = await context.newPage();
    const errors = attachGuards(page);

    let turnState: 'running' | 'complete' = 'running';
    let jobCalls = 0;
    let photoUploaded = false;
    let draftRevision = 0;
    let draftTitle = 'Alarme voyant orange SAN-LAB 2000';
    let draftDesc = 'Le voyant orange indique les alarmes AL-01 et AL-02 [E1]';
    let openTicketsList = [
      {
        ticket_id: 'DEMO-SAN-T1',
        title: 'Inspection périodique capteur',
        description: 'Vérification programmée',
        status: 'open',
      },
    ];

    const turns: Record<string, unknown>[] = [];

    await page.route('**/auth/session', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ subject: 'demo-tech-a', csrf: 'csrf-p08' }),
      })
    );
    await page.route('**/api/v1/health', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'ready' }) })
    );
    await page.route('**/api/v1/documents', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([{ source_sha256: SHA, name: 'Manuel SAN-LAB 2000 (fictif)', page_count: 14 }]),
      })
    );
    await page.route(`**/api/v1/documents/${SHA}/pages/*`, (r) =>
      r.fulfill({ status: 200, contentType: 'image/png', body: SAMPLE_PNG })
    );
    await page.route('**/api/v1/ticket-equipment', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ equipment: [EQUIPMENT, 'DEMO-GAZ-001'] }),
      })
    );
    await page.route(`**/api/v1/equipment/${EQUIPMENT}/history`, (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          equipment_id: EQUIPMENT,
          demo_fictional: true,
          records: ['2026-10-02 — Remplacement filtre entrée', '2026-11-18 — Contrôle voyants façade'],
        }),
      })
    );
    await page.route(`**/api/v1/equipment/${EQUIPMENT}/tickets`, (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ equipment_id: EQUIPMENT, demo_fictional: true, tickets: openTicketsList }),
      })
    );
    await page.route('**/api/v1/tickets?*', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ equipment_id: EQUIPMENT, demo_fictional: true, tickets: openTicketsList }),
      })
    );
    await page.route('**/api/v1/conversations', (r) => {
      if (r.request().method() === 'POST') {
        return r.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({
            conversation_id: CID,
            title: 'Nouvelle analyse SAN-LAB 2000',
            revision: 0,
            turn_count: 0,
            created_at: 1766500000,
            updated_at: 1766500000,
            expires_at: 1766503600,
          }),
        });
      }
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(
          turns.length > 0
            ? [
                {
                  conversation_id: CID,
                  title: 'Nouvelle analyse SAN-LAB 2000',
                  revision: 2,
                  turn_count: turns.length,
                  created_at: 1766500000,
                  updated_at: 1766500100,
                  expires_at: 1766503600,
                },
              ]
            : []
        ),
      });
    });
    await page.route('**/api/v1/photos', (r) => {
      photoUploaded = true;
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ id: 'photo-1', sha256: 'b'.repeat(64) }),
      });
    });
    await page.route(`**/api/v1/conversations/${CID}/turns`, (r) => {
      const reqBody = r.request().postDataJSON();
      const activeTurn = {
        turn_id: TURN1_ID,
        sequence: 1,
        request_id: reqBody.request_id,
        channel: reqBody.channel,
        question: reqBody.question,
        transient_image_refs: reqBody.photo_id
          ? [{ photo_id: reqBody.photo_id, photo_sha256: 'b'.repeat(64), transient: true }]
          : [],
        state: 'running',
        job_id: JOB1_ID,
        created_at: 1766500001,
        updated_at: 1766500001,
      };
      turns.splice(0, turns.length, activeTurn);
      return r.fulfill({
        status: 202,
        contentType: 'application/json',
        body: JSON.stringify({ conversation_id: CID, revision: 1, turn: activeTurn, deduplicated: false }),
      });
    });
    await page.route(`**/api/v1/jobs/${JOB1_ID}*`, (r) => {
      jobCalls += 1;
      if (jobCalls === 1) {
        return r.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ job_id: JOB1_ID, status: 'RUNNING', stage: 'retrieving' }),
        });
      }
      turnState = 'complete';
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ job_id: JOB1_ID, status: 'COMPLETE' }),
      });
    });
    await page.route(`**/api/v1/conversations/${CID}/turns/${TURN1_ID}`, (r) => {
      const doneTurn = {
        ...turns[0],
        state: turnState,
        verified_answer: turnState === 'complete' ? makeVerifiedAnswer() : null,
      };
      turns[0] = doneTurn;
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ conversation_id: CID, revision: 2, turn: doneTurn, deduplicated: false }),
      });
    });
    await page.route(`**/api/v1/conversations/${CID}?*`, (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          conversation_id: CID,
          title: 'Nouvelle analyse SAN-LAB 2000',
          revision: 2,
          turns,
          session_refs: ['9'.repeat(32)],
          source_refs: [SHA],
          created_at: 1766500000,
          updated_at: 1766500100,
          expires_at: 1766503600,
        }),
      })
    );
    await page.route('**/api/v1/ticket-drafts', (r) =>
      r.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify({
          draft_id: DRAFT_ID,
          revision: draftRevision,
          ticket: { equipment_id: EQUIPMENT, title: draftTitle, description: draftDesc },
          content_sha256: 'c'.repeat(64),
          authority_epoch: 1,
        }),
      })
    );
    await page.route(`**/api/v1/ticket-drafts/${DRAFT_ID}`, (r) => {
      if (r.request().method() === 'PUT') {
        const body = r.request().postDataJSON();
        draftRevision += 1;
        draftTitle = body.ticket.title;
        draftDesc = body.ticket.description;
      }
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          draft_id: DRAFT_ID,
          revision: draftRevision,
          ticket: { equipment_id: EQUIPMENT, title: draftTitle, description: draftDesc },
          content_sha256: 'd'.repeat(64),
          authority_epoch: 1,
        }),
      });
    });
    await page.route(`**/api/v1/ticket-drafts/${DRAFT_ID}/approve`, (r) => {
      const created = {
        ticket_id: 'DEMO-SAN-T2',
        title: draftTitle,
        description: draftDesc,
        status: 'open',
      };
      openTicketsList = [...openTicketsList, created];
      return r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          equipment_id: EQUIPMENT,
          demo_fictional: true,
          ticket: created,
          replayed: false,
        }),
      });
    });

    // Load app & verify permanent disclaimer
    await page.goto(`${origin}/`);
    await expect(page.locator('#workspace')).toBeVisible();
    await expect(page.getByTestId('permanent-disclaimer')).toContainText(
      'Outil d’aide documentaire — ne se substitue pas aux consignes de sécurité ni aux habilitations'
    );

    // Confirm equipment context
    await page.getByLabel('Identifiant d’équipement').fill(EQUIPMENT);
    await page.getByRole('button', { name: 'Confirmer et consulter', exact: true }).click();
    await expect(page.getByTestId('equipment-context')).toContainText('DEMO-SAN-T1');

    // Flow 1: Multimodal submit (question + photo)
    await page.locator('#turn-question').fill('Quelles alarmes pour ce voyant orange ?');
    await page.locator('#turn-photo').setInputFiles({
      name: 'voyant-orange.png',
      mimeType: 'image/png',
      buffer: SAMPLE_PNG,
    });
    await expect(page.getByTestId('photo-selected-bar')).toContainText('voyant-orange.png');
    await page.getByRole('button', { name: 'Envoyer', exact: true }).click();

    // Honest indeterminate progress (zero progressbar elements)
    await expect(page.locator('progress, [role=progressbar]')).toHaveCount(0);
    await expect(page.locator('.turn-card .turn-meta .badge')).toHaveText('Terminé', { timeout: 10_000 });
    expect(photoUploaded).toBe(true);

    // FR-015 visual distinction + XSS immunity
    await expect(page.getByTestId('section-established')).toBeVisible();
    await expect(page.getByTestId('section-observations')).toBeVisible();
    await expect(page.getByTestId('section-hypotheses')).toBeVisible();
    expect(await page.evaluate(() => (window as unknown as Record<string, unknown>).__xss)).toBeUndefined();
    expect(await page.locator('a[href^="javascript:"]').count()).toBe(0);

    // Flow 2: Citation badge → side panel → deep link → back-navigation preservation
    await page.locator('#turn-question').fill('Brouillon non envoyé à conserver');
    await page.evaluate(() => window.scrollTo(0, 260));
    await page.waitForTimeout(100);
    const scrollBeforeNav = await page.evaluate(() => window.scrollY);
    await page.locator('.evidence-btn').first().click();
    await expect(page.getByTestId('citation-panel')).toBeVisible();
    await expect(page.getByTestId('citation-panel')).toContainText('AL-01 surchauffe');
    await saveShot(page, '02-after-assistant-citation-desktop.png');
    await assertZeroAxeViolations(page, 'assistant-with-citation');

    await page.getByTestId('open-in-manual-btn').click();
    await expect(page.getByTestId('document-viewer')).toBeVisible();
    await expect(page.getByTestId('viewer-page-badge')).toHaveText('Page 5 / 14');
    await expect(page.getByTestId('viewer-element-badge')).toContainText('FIG-04');
    await expect(page.getByTestId('document-bbox-overlay')).toBeVisible();
    // Strict WEB_CSP: zero inline style attributes
    expect(await page.locator('[style]').count()).toBe(0);
    await saveShot(page, '03-after-document-viewer-bbox.png');
    await assertZeroAxeViolations(page, 'document-viewer');

    // Back-navigation preserves conversation, scroll position, equipment context, and unsent input
    await page.getByTestId('viewer-back-btn').click();
    await expect(page.locator('#workspace')).toBeVisible();
    await expect(page.locator('#turn-question')).toHaveValue('Brouillon non envoyé à conserver');
    await expect(page.getByTestId('equipment-context')).toContainText(`Équipement confirmé : ${EQUIPMENT}`);
    await expect(page.getByTestId('section-established')).toBeVisible();
    if (scrollBeforeNav > 0) {
      await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
    }

    // Flow 6: Ticket draft & tamper reset on edit
    await page.getByRole('button', { name: 'Proposer un ticket', exact: true }).click();
    await expect(page.getByTestId('ticket-draft')).toBeVisible();
    await page.getByLabel('Titre').fill('DEMO FICTIF : contrôle filtre et voyant orange');
    await expect(page.getByTestId('revalidation')).toHaveText(
      'Contenu modifié — nouvelle validation requise'
    );
    await page.getByRole('button', { name: 'Actualiser l’aperçu', exact: true }).click();
    await expect(page.getByTestId('draft-revision')).toHaveText('révision 1');

    // Flow 5: HITL confirmation dialog focus trap + approval → receipt
    await page.getByRole('button', { name: 'Vérifier et approuver…', exact: true }).click();
    const dialog = page.getByRole('dialog', { name: 'Confirmer la création du ticket' });
    await expect(dialog).toBeVisible();
    await expect(page.getByTestId('exact-title')).toHaveText('DEMO FICTIF : contrôle filtre et voyant orange');
    await saveShot(page, '04-after-ticket-confirm-dialog.png');
    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => Boolean(document.activeElement?.closest('dialog')))).toBe(true);
    await page.getByRole('button', { name: 'Approuver et créer le ticket', exact: true }).click();
    await expect(page.getByTestId('ticket-id')).toHaveText('DEMO-SAN-T2');

    // Verify all secondary routes + WCAG 2.1 AA axe audit on every screen
    for (const [route, testId] of [
      ['#/app/documents', 'documents-catalog'],
      [`#/app/equipment/${EQUIPMENT}`, 'equipment-page'],
      ['#/app/history', 'history-page'],
      ['#/app/tickets', 'tickets-page'],
      ['#/app/tickets/DEMO-SAN-T2', 'ticket-detail-page'],
      ['#/app/settings', 'settings-page'],
    ] as const) {
      await page.goto(`${origin}/${route}`);
      await expect(page.getByTestId(testId)).toBeVisible();
      await assertZeroAxeViolations(page, route);
    }

    // Verify zero browser storage & zero CSP/runtime errors
    const storage = await page.evaluate(async () => ({
      local: { ...localStorage },
      session: { ...sessionStorage },
      databases: (await indexedDB.databases()).map((d) => d.name),
      cookies: document.cookie,
    }));
    expect(storage).toEqual({ local: {}, session: {}, databases: [], cookies: '' });
    expect(errors).toEqual([]);
    await context.close();
  });

  test('Flow 3 + 4: clarification reply and 403 Access Denied card', async ({ browser }) => {
    const context = await browser.newContext({ viewport: { width: 1360, height: 900 } });
    const page = await context.newPage();
    const errors = attachGuards(page);

    const turns: Record<string, unknown>[] = [];
    let submitCount = 0;

    await page.route('**/auth/session', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ subject: 'demo-manager-b', csrf: 'csrf-b' }),
      })
    );
    await page.route('**/api/v1/health', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'ready' }) })
    );
    await page.route('**/api/v1/documents', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) })
    );
    await page.route('**/api/v1/ticket-equipment', (r) =>
      r.fulfill({
        status: 403,
        contentType: 'application/json',
        body: JSON.stringify({ error: { code: 'ACCESS_DENIED' } }),
      })
    );
    await page.route(`**/api/v1/equipment/${EQUIPMENT}/*`, (r) =>
      r.fulfill({
        status: 403,
        contentType: 'application/json',
        body: JSON.stringify({ error: { code: 'ACCESS_DENIED' } }),
      })
    );
    await page.route('**/api/v1/conversations', (r) => {
      if (r.request().method() === 'POST') {
        return r.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify({
            conversation_id: CID,
            title: 'Clarification',
            revision: 0,
            turn_count: 0,
            created_at: 1,
            updated_at: 1,
            expires_at: 3600,
          }),
        });
      }
      return r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) });
    });
    await page.route(`**/api/v1/conversations/${CID}/turns`, (r) => {
      submitCount += 1;
      const body = r.request().postDataJSON();
      const turn =
        submitCount === 1
          ? {
              turn_id: TURN1_ID,
              sequence: 1,
              request_id: body.request_id,
              channel: body.channel,
              question: body.question,
              transient_image_refs: [],
              state: 'complete',
              created_at: 1,
              updated_at: 2,
              verified_answer: {
                session_id: '8'.repeat(32),
                budget: {},
                answer: {
                  decision: 'clarify',
                  claims: [],
                  observations: [],
                  hypotheses: [],
                  clarification: 'La photo est floue : confirmez-vous qu’il s’agit du SAN-LAB 2000 ?',
                  photo_status: 'unreadable',
                },
                evidence: [],
              },
            }
          : {
              turn_id: TURN2_ID,
              sequence: 2,
              request_id: body.request_id,
              channel: body.channel,
              question: body.question,
              transient_image_refs: [],
              state: 'complete',
              created_at: 3,
              updated_at: 4,
              verified_answer: makeVerifiedAnswer(),
            };
      turns.push(turn);
      return r.fulfill({
        status: 202,
        contentType: 'application/json',
        body: JSON.stringify({ conversation_id: CID, revision: submitCount, turn, deduplicated: false }),
      });
    });

    await page.goto(`${origin}/`);
    await expect(page.locator('#workspace')).toBeVisible();

    // Flow 4: 403 Access Denied card on unauthorized equipment
    await page.getByLabel('Identifiant d’équipement').fill(EQUIPMENT);
    await page.getByRole('button', { name: 'Confirmer et consulter', exact: true }).click();
    const deniedAlert = page.getByTestId('equipment-panel').getByRole('alert');
    await expect(deniedAlert).toContainText('Accès refusé');
    await expect(deniedAlert).toHaveAttribute('data-kind', 'denied');

    // Flow 3: Clarification request → user reply → verified answer
    await page.locator('#turn-question').fill('Voyant orange ?');
    await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
    await expect(page.getByTestId('clarification-card')).toContainText('La photo est floue');
    await expect(page.getByRole('button', { name: 'Proposer un ticket' })).toHaveCount(0);

    await page.locator('#turn-question').fill('Oui, il s’agit du SAN-LAB 2000.');
    await page.getByRole('button', { name: 'Envoyer', exact: true }).click();
    await expect(page.getByTestId('section-established')).toBeVisible();
    await assertZeroAxeViolations(page, 'clarification-and-403');
    expect(errors).toEqual([]);
    await context.close();
  });

  test('Flow 7: cross-platform smoke (Login, Mobile 390px + 48px touch targets, Tauri adapter)', async ({
    browser,
  }) => {
    // 1. Unauthenticated Login screen + axe + screenshot
    const ctxLogin = await browser.newContext({ viewport: { width: 1360, height: 900 } });
    const pageLogin = await ctxLogin.newPage();
    const loginErrors = attachGuards(pageLogin);
    await pageLogin.route('**/auth/session', (r) =>
      r.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ error: { code: 'AUTHENTICATION_REQUIRED' } }),
      })
    );
    await pageLogin.goto(`${origin}/#/login`);
    await expect(pageLogin.locator('#welcome')).toBeVisible();
    await expect(pageLogin.getByTestId('permanent-disclaimer')).toBeVisible();
    await saveShot(pageLogin, '01-after-login-desktop.png');
    await assertZeroAxeViolations(pageLogin, 'login');
    expect(loginErrors).toEqual([]);
    await ctxLogin.close();

    // 2. Mobile 390x844 + 48px touch targets + bottom 3-item nav + Tauri detection
    const ctxMobile = await browser.newContext({ viewport: { width: 390, height: 844 } });
    await ctxMobile.addInitScript(() => {
      (window as unknown as Record<string, unknown>).__TAURI_INTERNALS__ = {};
    });
    const pageMobile = await ctxMobile.newPage();
    const mobileErrors = attachGuards(pageMobile);
    await pageMobile.route('**/auth/session', (r) =>
      r.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ subject: 'demo-tech-a', csrf: 'csrf-m' }),
      })
    );
    await pageMobile.route('**/api/v1/health', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ status: 'ready' }) })
    );
    await pageMobile.route('**/api/v1/documents', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) })
    );
    await pageMobile.route('**/api/v1/conversations', (r) =>
      r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify([]) })
    );
    await pageMobile.route('**/api/v1/ticket-equipment', (r) =>
      r.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ error: { code: 'NOT_FOUND' } }) })
    );

    await pageMobile.goto(`${origin}/#/app/assistant`);
    await expect(pageMobile.locator('#workspace')).toBeVisible();
    await expect(pageMobile.getByText('Desktop Windows (Tauri 2)')).toBeVisible();
    const mobileNav = pageMobile.getByRole('navigation', { name: 'Navigation mobile' });
    await expect(mobileNav).toBeVisible();
    const mobileLinks = mobileNav.locator('a');
    await expect(mobileLinks).toHaveCount(3);
    for (let i = 0; i < 3; i++) {
      const box = await mobileLinks.nth(i).boundingBox();
      expect(box?.height ?? 0).toBeGreaterThanOrEqual(48);
      expect(box?.width ?? 0).toBeGreaterThanOrEqual(48);
    }
    const submitBox = await pageMobile.getByRole('button', { name: 'Envoyer', exact: true }).boundingBox();
    expect(submitBox?.height ?? 0).toBeGreaterThanOrEqual(48);
    await saveShot(pageMobile, '05-after-assistant-mobile.png');
    await assertZeroAxeViolations(pageMobile, 'mobile-assistant');
    expect(mobileErrors).toEqual([]);
    await ctxMobile.close();
  });
});
