/* Real isolated Keycloak/UI journey. Credentials stay in private input only. */
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('C:/Users/ghali/.claude/skills/gstack/node_modules/playwright-core');
const out=path.resolve(process.argv[2]);
const attempt=path.join(out,'browser-'+new Date().toISOString().replace(/[:.]/g,''));fs.mkdirSync(attempt);
const credentials=JSON.parse(fs.readFileSync(path.join(out,'private/credentials.json'),'utf8'));
const infrastructure=JSON.parse(fs.readFileSync(path.join(out,'infrastructure.json'),'utf8'));
const origin=infrastructure.origin;
const report={status:'FAILED',gestures:'AUTOMATED_TEST_ONLY_FICTIONAL_USERS',checks:[],console_error_count:0,visual_baseline:'INCONCLUSIVE_NO_COMMITTED_BASELINE',model_result:null};
function done(name,extra={}){report.checks.push({name,status:'PASS',...extra});console.log(name,'PASS');}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:'C:/Users/ghali/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe'});
  try{
    async function login(username){
      const context=await browser.newContext({locale:'fr-FR',viewport:{width:1440,height:1000}});
      const page=await context.newPage();
      page.on('pageerror',()=>report.console_error_count++);
      await page.goto(origin);await page.getByRole('link',{name:'Se connecter',exact:true}).click();
      await page.locator('#username').fill(username);await page.locator('#password').fill(credentials.users[username]);
      await page.locator('#kc-login').click();
      try{await page.waitForURL(origin+'/',{timeout:30000});}
      catch(error){
        const parsed=new URL(page.url());report.login_failure_path=parsed.pathname;
        if(parsed.pathname==='/auth/callback'){
          try{report.login_failure_code=JSON.parse(await page.locator('body').innerText()).error?.code;}catch(e){}
        }
        throw error;
      }
      await page.locator('#workspace').waitFor({state:'visible'});
      const state=await context.request.get(origin+'/auth/session');assert.equal(state.status(),200);
      return {context,page,csrf:(await state.json()).csrf};
    }
    const alice=await login('demo-tech-a');done('real_keycloak_pkce_login');
    const documents=await (await alice.context.request.get(origin+'/api/v1/documents')).json();
    assert.ok(documents.length>=1);done('authorized_real_store_catalogue',{count:documents.length});
    await alice.page.locator('#documents li').first().waitFor();
    for(const width of [375,768,1440]){
      await alice.page.setViewportSize({width,height:1000});
      await alice.page.screenshot({path:path.join(attempt,'ui-'+width+'.png'),fullPage:true});
      const overflow=await alice.page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,
        elements:[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth).slice(0,8).map(e=>({tag:e.tagName,id:e.id,width:e.getBoundingClientRect().width}))}));
      if(overflow.document>width)report.overflow=overflow;
      assert.equal(overflow.document>width,false);
    }
    done('three_viewports_without_horizontal_overflow');
    const labels=await alice.page.evaluate(()=>[...document.querySelectorAll('input,textarea')].every(e=>document.querySelector('label[for="'+e.id+'"]')));
    assert.ok(labels);done('form_labels_present');
    await alice.page.evaluate(fs.readFileSync('C:/Users/ghali/Desktop/Internship/frontend/node_modules/.pnpm/axe-core@4.14.0/node_modules/axe-core/axe.min.js','utf8'));
    report.accessibility=await alice.page.evaluate(async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return {violations:r.violations.map(v=>({id:v.id,impact:v.impact,count:v.nodes.length})),incomplete:r.incomplete.length};});
    assert.deepEqual(report.accessibility.violations,[]);done('automated_accessibility_sample_no_violations');
    const sha=documents[0].source_sha256;
    assert.equal((await alice.context.request.get(origin+'/api/v1/documents/'+sha+'/pdf')).status(),200);
    assert.equal((await alice.context.request.get(origin+'/api/v1/documents/'+sha+'/pages/1')).status(),200);
    done('protected_real_pdf_and_page');
    const bob=await login('demo-manager-b');
    const denied=await bob.context.request.get(origin+'/api/v1/documents');const deniedData=await denied.json();
    if(denied.status()!==200)report.second_group_error={status:denied.status(),code:deniedData.error?.code};
    assert.deepEqual(deniedData,[]);
    for(const suffix of ['/pdf','/pages/1'])assert.equal((await bob.context.request.get(origin+'/api/v1/documents/'+sha+suffix)).status(),403);
    done('second_group_direct_access_and_catalogue_denied');
    const noCsrf=await alice.context.request.post(origin+'/api/v1/questions',{data:{question:'Canary'}});assert.equal(noCsrf.status(),403);
    done('question_requires_csrf');
    // Sessionless document reads remain denied even with forged internal headers.
    const anonymous=await browser.newContext();assert.equal((await anonymous.request.get(origin+'/api/v1/documents',{headers:{'X-User-Context':'local_owner'}})).status(),401);
    await anonymous.close();done('anonymous_internal_identity_spoof_denied');
    await alice.page.locator('#question').fill('Quelle est la plage d’alimentation électrique du Searchline Excel ?');
    const responsePromise=alice.page.waitForResponse(r=>r.url()===origin+'/api/v1/questions'&&r.request().method()==='POST',{timeout:600000});
    await alice.page.getByRole('button',{name:'Poser la question',exact:true}).click();
    console.log('Real documentary model request running');
    const answerResponse=await responsePromise;
    if(answerResponse.status()!==200){report.question_error_status=answerResponse.status();report.question_error=(await answerResponse.json()).error;throw Error('REAL_QUESTION_FAILED');}
    const answer=await answerResponse.json();assert.ok(answer.answer.claims.length);assert.ok(answer.evidence.length);assert.ok(answer.session_id);
    assert.equal(answer.budget.mcp,0);assert.ok(answer.budget.model<=6);
    fs.writeFileSync(path.join(attempt,'public-answer.json'),JSON.stringify(answer,null,2));
    report.model_result={session_id:answer.session_id,budget:answer.budget,source_count:new Set(answer.evidence.map(e=>e.source_sha256)).size};
    await alice.page.locator('#answer').waitFor({state:'visible'});await alice.page.locator('#citations button').first().click();
    await alice.page.locator('#page').waitFor({state:'visible'});
    await alice.page.screenshot({path:path.join(attempt,'ui-answer.png'),fullPage:true});done('real_graph_rag_answer_and_citation_render');
    const restored=await alice.context.request.get(origin+'/api/v1/sessions/'+answer.session_id);assert.equal(restored.status(),200);assert.deepEqual((await restored.json()).answer,answer.answer);
    assert.equal((await bob.context.request.get(origin+'/api/v1/sessions/'+answer.session_id)).status(),403);done('session_resume_owner_only_without_model');
    const beforeLogout=await alice.context.cookies();const opaque=beforeLogout.find(c=>c.name==='maintidoc_session');
    assert.ok(opaque.httpOnly);assert.equal(opaque.sameSite,'Lax');assert.equal(opaque.value.includes('.'),false);
    assert.deepEqual(await alice.page.evaluate(()=>({local:localStorage.length,session:sessionStorage.length})),{local:0,session:0});
    done('opaque_httponly_cookie_no_browser_token_storage');
    await alice.page.getByRole('button',{name:'Se déconnecter',exact:true}).click();await alice.page.locator('#welcome').waitFor({state:'visible'});
    assert.equal((await alice.context.request.get(origin+'/api/v1/documents')).status(),401);
    const replay=await browser.newContext();await replay.addCookies([{name:'maintidoc_session',value:opaque.value,url:origin}]);
    assert.equal((await replay.request.get(origin+'/api/v1/me')).status(),401);await replay.close();done('logout_revokes_cookie_replay_and_clears_ui');
    await bob.context.close();await alice.context.close();
    assert.equal(report.console_error_count,0);report.status='PASS_WITH_PUBLISHED_LIMITS';
  }catch(error){report.failure_class=error.constructor.name;report.failure_label=String(error.message).slice(0,100).replace(/https?:\S+/g,'[URL]');throw error;}
  finally{await browser.close();fs.writeFileSync(path.join(attempt,'browser-review.json'),JSON.stringify(report,null,2)+'\n');console.log('Evidence:',attempt);}
})().catch(()=>{console.error('S2 browser verification failed; sanitized report preserved.');process.exitCode=1;});
