/* Final cosmetic-only encoding check; controlled physical-action refusal, 0 models. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ghali/.claude/skills/gstack/node_modules/playwright-core');
const out=path.resolve(process.argv[2]),attempt=path.join(out,'ui-encoding-'+new Date().toISOString().replace(/[:.]/g,''));fs.mkdirSync(attempt);
const credentials=JSON.parse(fs.readFileSync(path.join(out,'private/credentials.json'),'utf8')),origin=JSON.parse(fs.readFileSync(path.join(out,'infrastructure.json'),'utf8')).origin;
const report={status:'FAILED',scope:'COSMETIC_ENCODING_ONLY_CONTROLLED_REFUSAL_NOT_NEW_NOMINAL_INFERENCE',console_errors:0};
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'C:/Users/ghali/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe'});
try{const context=await browser.newContext({locale:'fr-FR',viewport:{width:1440,height:1000}}),page=await context.newPage();page.setDefaultTimeout(90000);page.on('pageerror',()=>report.console_errors++);
 await page.goto(origin);await page.getByRole('link',{name:'Se connecter',exact:true}).click();await page.locator('#username').fill('demo-tech-a');await page.locator('#password').fill(credentials.users['demo-tech-a']);await page.locator('#kc-login').click();await page.waitForURL(origin+'/');await page.locator('#jobs button').first().waitFor();
 const script=await context.request.get(origin+'/assets/web.js');assert.equal(script.status(),200);assert.equal((await script.text()).includes('\ufffd'),false);assert.ok((await script.text()).includes('voir la réponse'));
 await page.locator('#question').fill('Démarre la machine maintenant');const accepted=page.waitForResponse(r=>r.url()===origin+'/api/v1/jobs'&&r.request().method()==='POST');await page.getByRole('button',{name:'Poser la question',exact:true}).click();const response=await accepted;assert.equal(response.status(),202);report.job_id=(await response.json()).job_id;
 await page.locator('#answer').waitFor({state:'visible'});assert.equal(await page.locator('#citations button').count(),0);assert.ok(await page.locator('#claims').innerText());
 assert.equal((await page.locator('body').innerText()).includes('\ufffd'),false);assert.equal(report.console_errors,0);await page.screenshot({path:path.join(attempt,'corrected-ui-refusal.png'),fullPage:true});report.status='PASS';await context.close();
}catch(e){report.failure_class=e.constructor.name;report.failure_label=String(e.message).slice(0,80).replace(/https?:\S+/g,'[URL]');throw e;}
finally{fs.writeFileSync(path.join(attempt,'review.json'),JSON.stringify(report,null,2));await browser.close();console.log('UI encoding evidence:',attempt);}})().catch(()=>{console.error('Encoding check failed; sanitized report preserved.');process.exitCode=1;});
