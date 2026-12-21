import {expect, test} from '@playwright/test';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';

test('compare authenticated synchronous and Web document turns', async ({page}) => {
  const origin = process.env.MAINTIDOC_SMOKE_ORIGIN || 'http://127.0.0.1:18506';
  const run = process.env.MAINTIDOC_SMOKE_RUN_DIR;
  const manifest = process.env.MAINTIDOC_R1_CASES;
  const output = process.env.MAINTIDOC_R2_PARITY_REPORT;
  test.skip(!process.env.MAINTIDOC_R2_LIVE_PARITY, 'Explicit isolated live run only');
  if (!run || !manifest || !output || origin !== 'http://127.0.0.1:18506') throw new Error('Isolated loopback configuration required');
  const user = 'demo-tech-a';
  const creds = JSON.parse(fs.readFileSync(path.join(run, 'private', 'credentials.json'), 'utf8'));
  const caseBytes = fs.readFileSync(manifest);
  const cases: {id:string; question:string}[] = JSON.parse(caseBytes.toString('utf8')).cases;
  test.setTimeout((cases.length > 11 ? 36 : 24) * 60_000);
  const hash = (x: string | Buffer) => createHash('sha256').update(x).digest('hex');
  const report: any = {version:1, manifest_sha256:hash(caseBytes), started_at:new Date().toISOString(), cases:[]};
  const write = () => fs.writeFileSync(output, JSON.stringify(report,null,2), {encoding:'utf8'});
  const object = async (url: string) => {
    const response = await page.request.get(origin + url);
    expect(response.ok(), url).toBeTruthy();
    return response.json();
  };
  const evidence = (value: any, allowed: Set<string>) => {
    const rows = new Map((value.evidence || []).map((r:any) => [r.evidence_id, r]));
    const refs = (value.answer?.claims || []).flatMap((claim:any) =>
      [claim.source_id].map((sourceId:any) => {
        const row:any = rows.get(sourceId);
        return row ? {sha:row.source_sha256, page:row.page} : {missing:true};
      }));
    return {decision:value.answer?.decision ?? null, claim_count:(value.answer?.claims || []).length,
            evidence_pages:[...new Set((value.evidence || []).map((r:any) => r.source_sha256 + ':' + r.page))].sort(),
            outside_authorized_corpus:(value.evidence || []).some((r:any) => !allowed.has(r.source_sha256)),
            budget:value.budget ?? null, citation_references:refs,
            published_claims:(value.answer?.claims || []).map((c:any) =>
              ({statement:c.statement, source_id:c.source_id, quote:c.quote}))};
  };
  try {
    await page.goto(origin + '/');
    await page.getByRole('link',{name:'Se connecter',exact:true}).click();
    await page.locator('#username').fill(user);
    await page.locator('#password').fill(creds.users[user]);
    await page.locator('#kc-login').click();
    await page.waitForURL(origin + '/');
    await expect(page.locator('#workspace')).toBeVisible();
    await expect.poll(async () => (await object('/api/v1/health')).status,
      {timeout:480000, intervals:[1000,3000,5000]}).toBe('ready');
    const session = await object('/auth/session');
    const docs = () => object('/api/v1/documents');
    const getShas = async () => (await docs()).map((r:any) => String(r.source_sha256)).sort();
    const before: string[] = await getShas();
    expect(before.length).toBeGreaterThan(0);
    const allowed = new Set(before);
    const stamp = await object('/api/v1/runtime/status');
    const headers = {'Origin':origin,'X-CSRF-Token':session.csrf};
    report.runtime_start = stamp;
    report.authorized_sources_sha256 = hash(JSON.stringify(before));
    report.authorized_source_count = before.length;
    for (const item of cases) {
      const row:any = {case_id:item.id};
      report.cases.push(row);
      const t0 = performance.now();
      const direct = await page.request.post(origin + '/api/v1/questions',
        {headers,data:{question:item.question},timeout:480000});
      row.direct = {http:direct.status(), wall_ms:Math.round(performance.now()-t0),
                    correlation_id:direct.headers()['x-correlation-id'] ?? null};
      if (direct.ok()) Object.assign(row.direct,evidence(await direct.json(),allowed));
      write();
      const created = page.waitForResponse(r => r.request().method()==='POST' && r.url()===origin+'/api/v1/conversations');
      await page.getByRole('button',{name:'Nouvelle conversation'}).click();
      const cid = (await (await created).json()).conversation_id;
      const field = page.locator('#turn-question');
      await field.fill(item.question);
      const accepted = page.waitForResponse(r => r.request().method()==='POST' && r.url()===origin+'/api/v1/conversations/'+cid+'/turns');
      const t1 = performance.now();
      await page.getByRole('button',{name:'Envoyer',exact:true}).click();
      const response = await accepted;
      row.web = {http:response.status(), correlation_id:response.headers()['x-correlation-id'] ?? null};
      if (response.status() === 202) {
        await expect(page.locator('.turn-card').first().locator('.turn-meta .badge')).toHaveText(/^(Terminé|Interrompu|Annulé)$/, {timeout:480000});
        row.web.wall_ms = Math.round(performance.now()-t1);
        const result = await object('/api/v1/conversations/'+cid);
        const turn = result.turns[0];
        row.web.state = turn.status ?? turn.state;
        const payload = turn.verified_answer;
        if (payload) Object.assign(row.web,evidence(payload,allowed));
        row.web.result_fields = Object.keys(turn);
      }
      write();
    }
    expect(await getShas()).toEqual(before);
    report.runtime_end = await object('/api/v1/runtime/status');
    expect(report.runtime_end.drift_detected).toBe(false);
    expect(report.runtime_start.runtime_stamp).toMatch(/^[0-9a-f]{64}$/);
    expect(report.runtime_end.runtime_stamp).toBe(report.runtime_start.runtime_stamp);
    report.finished_at = new Date().toISOString();
  } finally { write(); }
});
