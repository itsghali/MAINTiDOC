/* Live revocation + restart control. Only the isolated fictional realm/policy. */
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const {chromium}=require('C:/Users/ghali/.claude/skills/gstack/node_modules/playwright-core');
const out=path.resolve(process.argv[2]),attempt=path.join(out,'revocation-'+new Date().toISOString().replace(/[:.]/g,''));fs.mkdirSync(attempt);
const config=JSON.parse(fs.readFileSync(path.join(out,'private/runtime.json'))),credentials=JSON.parse(fs.readFileSync(path.join(out,'private/credentials.json')));
const origin=config.MAINTIDOC_WEB_ORIGIN,policyFile=config.MAINTIDOC_AUTH_AUTHORITY_FILE;
const report={status:'FAILED',gestures:'AUTOMATED_TEST_ONLY_FICTIONAL_USERS',checks:[]};
const pause=ms=>new Promise(r=>setTimeout(r,ms));
function check(name){report.checks.push({name,status:'PASS'});console.log(name,'PASS');}
(async()=>{const browser=await chromium.launch({headless:true,executablePath:'C:/Users/ghali/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe'});
const contexts=[];try{
async function login(){const context=await browser.newContext(),page=await context.newPage();contexts.push(context);await page.goto(origin);await page.getByRole('link',{name:'Se connecter',exact:true}).click();await page.locator('#username').fill('demo-tech-a');await page.locator('#password').fill(credentials.users['demo-tech-a']);await page.locator('#kc-login').click();await page.waitForURL(origin+'/');await page.locator('#workspace').waitFor({state:'visible'});return {context,page};}
let actor=await login();const documents=await (await actor.context.request.get(origin+'/api/v1/documents')).json();assert.ok(documents.length);const sha=documents[0].source_sha256;
await actor.page.locator('#equipment').fill('DEMO-E1');await actor.page.locator('#maintenance button').click();
await actor.page.waitForFunction(()=>document.getElementById('history').textContent.includes('DEMO FICTIF'));
report.real_mcp_reads=2;report.created_tickets=0;check('keycloak_cookie_identity_reaches_real_mcp_read_ui');
await actor.page.locator('#question').focus();await actor.page.keyboard.press('Tab');assert.equal(await actor.page.evaluate(()=>document.activeElement.id),'photo');check('keyboard_form_navigation');
await actor.page.locator('#saved button').first().click();await actor.page.locator('#answer').waitFor({state:'visible'});
await actor.page.locator('#citations button').first().click();await actor.page.waitForFunction(()=>{const p=document.getElementById('page');return p.complete&&p.naturalWidth>0;});
check('guarded_saved_answer_and_cited_page_image_render');
const policy=JSON.parse(fs.readFileSync(policyFile)),subject=credentials.subjects[0],groups=policy.subjects[subject].groups;
policy.subjects[subject].groups=[];policy.revision++;fs.writeFileSync(policyFile+'.test-tmp',JSON.stringify(policy));fs.renameSync(policyFile+'.test-tmp',policyFile);
assert.equal((await actor.context.request.get(origin+'/api/v1/documents/'+sha+'/pdf')).status(),403);
await actor.page.locator('#workspace').waitFor({state:'hidden',timeout:22000});assert.equal(await actor.page.locator('#documents li').count(),0);check('live_group_revocation_refuses_source_and_clears_ui');
policy.subjects[subject].groups=groups;policy.revision++;fs.writeFileSync(policyFile+'.test-tmp',JSON.stringify(policy));fs.renameSync(policyFile+'.test-tmp',policyFile);
assert.equal((await actor.context.request.get(origin+'/api/v1/me')).status(),403);check('restoration_does_not_revive_previous_web_session');await actor.context.close();
actor=await login();assert.equal((await actor.context.request.get(origin+'/api/v1/documents')).status(),200);
const base='http://127.0.0.1:18507';const tokenResponse=await fetch(base+'/realms/master/protocol/openid-connect/token',{method:'POST',body:new URLSearchParams({grant_type:'password',client_id:'admin-cli',username:credentials.admin_user,password:credentials.admin_password})});assert.equal(tokenResponse.status,200);const adminToken=(await tokenResponse.json()).access_token;
const revoked=await fetch(base+'/admin/realms/maintidoc-p5-s2/users/'+subject+'/logout',{method:'POST',headers:{Authorization:'Bearer '+adminToken}});assert.equal(revoked.status,204);
assert.equal((await actor.context.request.get(origin+'/api/v1/me')).status(),401);check('keycloak_admin_logout_revokes_still_signed_credentials');
await actor.context.close();actor=await login();
const before=await actor.context.request.get(origin+'/api/v1/sessions');assert.equal(before.status(),200);const saved=await before.json();assert.ok(saved.length);report.session_id=saved[0].id;
fs.writeFileSync(path.join(attempt,'restart-ready.json'),JSON.stringify({ready:true,node_pid:process.pid}));console.log('RESTART_READY',attempt);
const deadline=Date.now()+120000;while(!fs.existsSync(path.join(attempt,'restart-done.json'))){if(Date.now()>deadline)throw Error('RESTART_CONTROL_TIMEOUT');await pause(500);}
assert.equal((await actor.context.request.get(origin+'/api/v1/me')).status(),200);
const restored=await actor.context.request.get(origin+'/api/v1/sessions/'+saved[0].id);assert.equal(restored.status(),200);assert.ok((await restored.json()).answer.claims.length);check('new_api_process_restores_encrypted_web_session_and_guarded_answer');
const session=await (await actor.context.request.get(origin+'/auth/session')).json();const logout=await actor.context.request.post(origin+'/auth/logout',{headers:{Origin:origin,'X-CSRF-Token':session.csrf}});assert.equal(logout.status(),200);report.provider_logout=(await logout.json()).provider_logout;assert.equal(report.provider_logout,true);
assert.equal((await actor.context.request.get(origin+'/api/v1/documents')).status(),401);check('keycloak_and_local_logout_complete');
report.status='PASS';
}catch(error){report.failure_class=error.constructor.name;report.failure_label=String(error.message).slice(0,100).replace(/https?:\S+/g,'[URL]');throw error;}
finally{for(const context of contexts)await context.close().catch(()=>{});await browser.close();fs.writeFileSync(path.join(attempt,'review.json'),JSON.stringify(report,null,2)+'\n');console.log('Evidence:',attempt);}})().catch(()=>{console.error('Revocation probe failed; sanitized evidence preserved.');process.exitCode=1;});
