'use strict';
const $=id=>document.getElementById(id);
let csrf='', active=false, epoch=0, jobId='';
function clear(){epoch++;jobId='';$('cancel').hidden=true;$('jobs').replaceChildren();active=false;csrf='';$('workspace').hidden=true;$('welcome').hidden=false;$('logout').hidden=true;$('claims').replaceChildren();$('citations').replaceChildren();$('documents').replaceChildren();$('saved').replaceChildren();$('history').textContent='';$('page').removeAttribute('src');$('page').hidden=true;$('answer').hidden=true;$('photo').value='';$('question').value='';}
function message(text){$('status').textContent=text;}
async function request(url,options={}){const started=epoch;let response;try{response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options});}catch(e){clear();throw Error('Connexion indisponible. Réessayez.');}if(started!==epoch)throw Error('Session modifiée. Reconnectez-vous.');if(!response.ok){if([401,403].includes(response.status))clear();throw Error(response.status===401?'Connexion nécessaire.':response.status===403?'Accès refusé sous vos droits actuels.':'Traitement indisponible. Réessayez.');}return response.json();}
function mutation(body){return {method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify(body)};}
function show(result){$('claims').replaceChildren();$('citations').replaceChildren();$('page').hidden=true;$('page').removeAttribute('src');const a=result.answer;if(result.retrieval_degraded){const p=document.createElement('p');p.setAttribute('role','status');p.textContent='Reclassement indisponible. La recherche hybride a été utilisée.';$('claims').append(p);}for(const c of a.claims){const p=document.createElement('p');p.textContent=c.statement+' ['+c.source_id+']';$('claims').append(p);}
  if(result.calculation){
    const p=document.createElement('p');
    p.textContent=result.calculation.statement+' ['+result.calculation.source_ids.join(', ')+']';
    $('claims').append(p);
  }
  if(result.partial_answer){
    const p=document.createElement('p');
    p.textContent='Les sources permettent de répondre à une partie de la question.';
    $('claims').append(p);
  }
  for(const [label,items] of [['Observations photographiques',a.observations],['Hypothèses non confirmées',a.hypotheses]]){if(items.length){const p=document.createElement('p');p.textContent=label+' : '+items.join(' ; ');$('claims').append(p);}}if(a.clarification){const p=document.createElement('p');p.textContent=a.clarification;$('claims').append(p);}for(const e of result.evidence){const b=document.createElement('button');b.type='button';b.textContent=e.evidence_id+' · page '+e.page+(e.kind==='visual'?' · preuve visuelle':'');b.onclick=()=>{$('page').src='/api/v1/documents/'+encodeURIComponent(e.source_sha256)+'/pages/'+e.page;$('page').hidden=false;};$('citations').append(b);}$('answer').hidden=false;}
async function watch(id){
  if(jobId){if(jobId===id)return;throw Error('Une demande est déjà suivie.');}
  jobId=id;const started=epoch;$('ask').querySelector('button').disabled=true;
  try{while(active&&started===epoch){
    const value=await request('/api/v1/jobs/'+encodeURIComponent(id));
    if(value.status==='COMPLETE'){show(value.result);message('Réponse vérifiée. Consultez les pages citées.');return;}
    if(['FAILED','CANCELLED'].includes(value.status)){message(value.status==='CANCELLED'?'Demande annulée.':'Demande interrompue. Vous pouvez réessayer.');return;}
    $('cancel').hidden=false;message(value.status==='CANCELLING'?'Annulation demandée. L’étape en cours peut finir.':'Demande en cours. Vous pouvez revenir sur cette page sans la relancer.');
    await new Promise(resolve=>setTimeout(resolve,1500));
  }}finally{if(started===epoch&&jobId===id){jobId='';$('cancel').hidden=true;$('ask').querySelector('button').disabled=false;}}
}
async function lists(){const docs=await request('/api/v1/documents');$('documents').replaceChildren();for(const d of docs){const li=document.createElement('li'),a=document.createElement('a');a.textContent=d.name;a.href='/api/v1/documents/'+encodeURIComponent(d.source_sha256)+'/pdf';a.target='_blank';a.rel='noopener';li.append(a);$('documents').append(li);}const saved=await request('/api/v1/sessions');$('saved').replaceChildren();for(const s of saved){const li=document.createElement('li'),b=document.createElement('button');b.textContent='Reprendre '+s.id.slice(0,8);b.onclick=async()=>{try{show(await request('/api/v1/sessions/'+encodeURIComponent(s.id)));message('Question reprise sous vos droits actuels.');}catch(e){message(e.message);}};li.append(b);$('saved').append(li);}
const jobs=await request('/api/v1/jobs');$('jobs').replaceChildren();for(const j of jobs){const li=document.createElement('li'),b=document.createElement('button');b.textContent='Demande '+j.job_id.slice(0,8)+(j.status==='COMPLETE'?' : voir la réponse':' : consulter');b.onclick=()=>watch(j.job_id).catch(e=>message(e.message));li.append(b);$('jobs').append(li);}const pending=jobs.find(j=>['QUEUED','RUNNING','CANCELLING'].includes(j.status));if(pending&&!jobId)watch(pending.job_id).catch(e=>message(e.message));}
async function session(){try{const value=await request('/auth/session');csrf=value.csrf;active=true;$('welcome').hidden=true;$('workspace').hidden=false;$('logout').hidden=false;message('');return true;}catch(e){clear();return false;}}
$('ask').onsubmit=async event=>{event.preventDefault();const button=$('ask').querySelector('button');button.disabled=true;$('answer').hidden=true;message('Enregistrement de votre demande…');try{let photo_id=null;const file=$('photo').files[0];if(file){if(file.size>8000000)throw Error('Photographie trop volumineuse (8 Mo maximum).');const value=await request('/api/v1/photos',{method:'POST',headers:{'X-CSRF-Token':csrf},body:file});photo_id=value.id;}const value=await request('/api/v1/jobs',mutation({question:$('question').value,photo_id}));await watch(value.job_id);await lists();}catch(e){message(e.message);}finally{button.disabled=false;}};
$('cancel').onclick=async()=>{if(!jobId)return;try{await request('/api/v1/jobs/'+encodeURIComponent(jobId)+'/cancel',{method:'POST',headers:{'X-CSRF-Token':csrf}});message('Annulation demandée. L’étape en cours peut finir.');}catch(e){message(e.message);}};
$('maintenance').onsubmit=async event=>{event.preventDefault();try{const id=encodeURIComponent($('equipment').value.trim());const history=await request('/api/v1/equipment/'+id+'/history');const tickets=await request('/api/v1/equipment/'+id+'/tickets');$('history').textContent='Historique : '+(history.records.join('\n')||'aucun élément')+'\nTickets ouverts : '+(tickets.tickets.map(t=>t.title).join('\n')||'aucun');message('');}catch(e){message(e.message);}};
$('logout').onclick=async()=>{try{await request('/auth/logout',{method:'POST',headers:{'X-CSRF-Token':csrf}});clear();message('Déconnexion effectuée.');}catch(e){clear();message(e.message);}};
document.addEventListener('visibilitychange',()=>{if(!document.hidden)session();});
setInterval(()=>{if(active)session();},15000);
(async()=>{if(await session()){try{await lists();}catch(e){message(e.message);}}})();
