'use strict';
const byId=id=>document.getElementById(id);
const esc=value=>String(value??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;','"':'&#39;'}[ch]));
const statusNames={new:'Nieuw',planned:'Gepland',doing:'In uitvoering',blocked:'Geblokkeerd',done:'Afgerond',cancelled:'Vervallen'};
const priorityNames={high:'Hoog',normal:'Normaal',low:'Laag'};
const state={user:null,groups:[],tasks:[],decisions:[],tab:'timeline',scale:'year',anchor:new Date(2027,0,1),edit:null,imports:[],preview:null,mode:'login'};
const dateOnly=s=>s?new Date(s+'T12:00:00'):null;
const iso=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-');
const plusDays=(d,n)=>{let x=new Date(d);x.setDate(x.getDate()+n);return x};
const today=()=>iso(new Date());
function toast(message){const t=byId('toast');t.textContent=message;t.classList.remove('hidden');clearTimeout(toast.timer);toast.timer=setTimeout(()=>t.classList.add('hidden'),4200)}
async function api(url,options={}){let init={credentials:'same-origin',...options};if(init.body&&!(init.body instanceof FormData)){init.headers={'Content-Type':'application/json',...(init.headers||{})};init.body=JSON.stringify(init.body)}const response=await fetch(url,init);let result;try{result=await response.json()}catch{result={error:'Ongeldig antwoord van de server'}}if(!response.ok){let e=new Error(result.error||'Serverfout ('+response.status+')');e.status=response.status;throw e}return result}
function setAuthMode(mode){
 state.mode=mode;const isSetup=mode==='setup',isInvite=mode==='invite',isMfa=mode==='mfa';
 byId('authTitle').textContent=isMfa?'Tweestapsverificatie':isSetup?'Beheerder activeren':isInvite?'Uitnodiging accepteren':'Inloggen';
 byId('authIntro').textContent=isMfa?'Gebruik de zescijferige code uit je authenticator-app.':isSetup?'Beveiligde eerste inrichting van het PR-portaal.':isInvite?'Maak een persoonlijk account met je uitnodigingslink.':'Alleen voor uitgenodigde PR-leden van BJK.';
 byId('secretField').classList.toggle('hidden',!isSetup);byId('nameField').classList.toggle('hidden',!isSetup&&!isInvite);
 byId('emailField').classList.toggle('hidden',isMfa);byId('passwordField').classList.toggle('hidden',isMfa);
 byId('mfaField').classList.toggle('hidden',!isMfa);byId('mfaSetupInfo').classList.add('hidden');
 byId('authEmail').required=!isMfa;byId('authPassword').required=!isMfa;byId('authCode').required=isMfa;
 byId('authSubmit').textContent=isMfa?'Verifieer beveiligingscode':isSetup?'Activeer beheeraccount':isInvite?'Account aanmaken':'Inloggen';
 byId('authPassword').setAttribute('autocomplete',isSetup||isInvite?'new-password':'current-password');byId('authError').textContent='';
}
async function mfaPrompt(enrolled){
 setAuthMode('mfa');
 if(!enrolled){
  try{
   const info=await api('/api/mfa/setup');
   byId('mfaSetupInfo').classList.remove('hidden');
   byId('mfaSetupInfo').textContent='Koppel een authenticator-app (bijvoorbeeld Google Authenticator of Microsoft Authenticator). Kies Handmatig account toevoegen en voer deze geheime sleutel in: '+info.secret+'. Bevestig daarna hieronder de zescijferige code. Deel deze sleutel met niemand.';
  }catch(err){byId('authError').textContent=err.message}
 }
 byId('authCode').value='';byId('authCode').focus();
}
async function initialize(){
 try{
  const url=new URL(location.href),invite=url.searchParams.get('invite');
  if(invite){setAuthMode('invite');const details=await api('/api/invite-details?token='+encodeURIComponent(invite));byId('authEmail').value=details.email;byId('authEmail').readOnly=true;return}
  const me=await api('/api/me');state.user=me.user;
  if(me.needs_mfa)await mfaPrompt(me.user.mfa_enrolled);else await showApp();
 }catch(err){
  const setup=await api('/api/setup-state').catch(()=>null);
  setAuthMode(setup?.needs_setup?'setup':'login');
  if(!setup)byId('authError').textContent='Er is nog geen verbinding met de database.';
 }
}
byId('authForm').addEventListener('submit',async e=>{
 e.preventDefault();byId('authError').textContent='';const mode=state.mode;
 if(mode==='mfa'){
  try{await api('/api/mfa/verify',{method:'POST',body:{code:byId('authCode').value}});const me=await api('/api/me');state.user=me.user;await showApp()}
  catch(err){byId('authError').textContent=err.message}
  return;
 }
 let base={email:byId('authEmail').value,password:byId('authPassword').value},url='/api/login';
 if(mode==='setup'){url='/api/setup';base.name=byId('authName').value;base.secret=byId('setupSecret').value}
 if(mode==='invite'){url='/api/accept-invite';base.name=byId('authName').value;base.token=new URL(location.href).searchParams.get('invite')}
 try{
  await api(url,{method:'POST',body:base});
  if(mode==='login'){
   const me=await api('/api/me');state.user=me.user;
   if(me.needs_mfa)await mfaPrompt(me.user.mfa_enrolled);else await showApp();
  }else{
   history.replaceState(null,'','/');byId('authPassword').value='';byId('setupSecret').value='';
   byId('authEmail').readOnly=false;setAuthMode('login');
   toast(mode==='setup'?'Beheerder aangemaakt. Log in en koppel je authenticator.':'Account aangemaakt. Log nu in.');
  }
 }catch(err){byId('authError').textContent=err.message}
});
async function showApp(){byId('auth').classList.add('hidden');byId('app').classList.remove('hidden');byId('accountName').textContent=state.user.name;byId('accountRole').textContent=state.user.role==='admin'?'Portaalbeheerder':'PR-lid';document.querySelectorAll('.admin-only').forEach(e=>e.classList.toggle('hidden',state.user.role!=='admin'));await loadAll();setTab('timeline')}

// Personal account security. This form never sends credentials to any third party.
byId('changePassword').addEventListener('click',()=>{
 byId('passwordError').textContent='';
 byId('passwordForm').reset();
 byId('passwordModal').classList.remove('hidden');
 byId('currentPassword').focus();
});
byId('closePasswordModal').addEventListener('click',()=>byId('passwordModal').classList.add('hidden'));
byId('passwordForm').addEventListener('submit',async e=>{
 e.preventDefault();
 const current=byId('currentPassword').value, next=byId('newPassword').value;
 if(next!==byId('confirmPassword').value){
  byId('passwordError').textContent='De nieuwe wachtwoorden komen niet overeen.';
  return;
 }
 try{
  await api('/api/password/change',{method:'POST',body:{current_password:current,new_password:next}});
  byId('passwordForm').reset();
  location.reload();
 }catch(err){
  byId('passwordError').textContent=err.message;
 }
});
byId('logout').onclick=async()=>{try{await api('/api/logout',{method:'POST'})}catch{}location.reload()};
byId('refresh').onclick=()=>loadAll();
async function loadAll(){try{const [g,t,d]=await Promise.all([api('/api/groups'),api('/api/tasks'),api('/api/decisions')]);state.groups=g.groups;state.tasks=t.tasks;state.decisions=d.decisions;const gf=byId('groupFilter'),current=gf.value;gf.innerHTML='<option value="">Alle werkgroepen</option>'+state.groups.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.name)+'</option>').join('');gf.value=current;byId('taskGroup').innerHTML=state.groups.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.name)+'</option>').join('');let needs=state.tasks.filter(x=>x.validation==='needs_review').length;byId('banner').classList.toggle('hidden',!needs);if(needs)byId('banner').textContent=needs+' geïmporteerde acties wachten op een inhoudelijke controle. De planningsstatus is niet automatisch actueel.';render();if(state.user.role==='admin')await loadAdmin()}catch(err){toast(err.message)}}
function selected(){let s=byId('search').value.toLowerCase(),group=byId('groupFilter').value,status=byId('statusFilter').value,p=byId('priorityFilter').value,only=byId('onlyUnvalidated').checked;return state.tasks.filter(x=>(!s||[x.title,x.description,x.owner,x.source_id].join(' ').toLowerCase().includes(s))&&(!group||x.workgroup_id===group)&&(!status||x.status===status)&&(!p||x.priority===p)&&(!only||x.validation==='needs_review')).sort((a,b)=>(a.start_date||'9999').localeCompare(b.start_date||'9999'))}
function overdue(x){return x.validation!=='needs_review'&&x.end_date&&x.end_date<today()&&!['done','cancelled'].includes(x.status)}
function metric(title,n){return '<div class="metric"><span>'+title+'</span><b>'+n+'</b></div>'}
function showMetrics(){let x=state.tasks;byId('metrics').innerHTML=metric('Acties',x.length)+metric('In uitvoering',x.filter(t=>t.status==='doing').length)+metric('Afgerond',x.filter(t=>t.status==='done').length)+metric('Achterstallig',x.filter(overdue).length)}
function period(){let a=state.anchor,s,e,labels=[];if(state.scale==='year'){s=new Date(a.getFullYear(),0,1);e=new Date(a.getFullYear()+1,0,1);for(let m=0;m<12;m++)labels.push(new Date(a.getFullYear(),m,1).toLocaleDateString('nl-NL',{month:'short'}))}else if(state.scale==='quarter'){s=new Date(a.getFullYear(),Math.floor(a.getMonth()/3)*3,1);e=new Date(s.getFullYear(),s.getMonth()+3,1);for(let d=new Date(s);d<e;d=plusDays(d,7))labels.push(d.toLocaleDateString('nl-NL',{day:'numeric',month:'short'}))}else if(state.scale==='month'){s=new Date(a.getFullYear(),a.getMonth(),1);e=new Date(a.getFullYear(),a.getMonth()+1,1);for(let d=new Date(s);d<e;d=plusDays(d,1))labels.push(d.getDate())}else{let wd=(a.getDay()+6)%7;s=plusDays(a,-wd);e=plusDays(s,7);for(let d=new Date(s);d<e;d=plusDays(d,1))labels.push(d.toLocaleDateString('nl-NL',{weekday:'short',day:'numeric'}))}return {s,e,labels}}
function renderTimeline(){let r=period(),chosen=selected(),span=r.e-r.s;byId('periodTitle').textContent=r.s.toLocaleDateString('nl-NL',{day:'numeric',month:'short',year:'numeric'})+' – '+plusDays(r.e,-1).toLocaleDateString('nl-NL',{day:'numeric',month:'short',year:'numeric'});let header='<div class="g-row heading"><div class="g-title">Werkgroep / actie</div><div class="g-track ticks">'+r.labels.map(a=>'<span>'+esc(a)+'</span>').join('')+'</div></div>',mobile='';for(const group of state.groups){const arr=chosen.filter(x=>x.workgroup_id===group.id);if(!arr.length)continue;header+='<div class="g-row group"><div class="g-title">'+esc(group.name)+' ('+arr.length+')</div><div class="g-track"></div></div>';for(const x of arr){const start=x.start_date?Math.max(0,Math.min(100,(dateOnly(x.start_date)-r.s)/span*100)):0,end=x.end_date?Math.max(0,Math.min(100,(dateOnly(x.end_date).getTime()+86400000-r.s)/span*100)):0,width=Math.max(0,end-start);const cls=overdue(x)?'overdue':x.status;header+='<div class="g-row"><div class="g-title"><button class="click" data-task="'+esc(x.id)+'">'+esc(x.title)+'</button>'+(x.validation==='needs_review'?' <span class="tag warn">Controleren</span>':'')+'</div><div class="g-track">'+(width>0?'<button class="bar status-'+cls+'" style="left:'+start+'%;width:'+width+'%;--progress:'+x.progress+'%" data-task="'+esc(x.id)+'" title="'+esc(x.title)+'">'+esc(x.title)+'</button>':'')+'</div></div>';mobile+='<div class="item"><button class="click" data-task="'+esc(x.id)+'">'+esc(x.title)+'</button><div class="muted">'+esc(group.name)+' · '+esc(x.end_date||'Geen deadline')+' · '+esc(statusNames[x.status])+'</div><div class="progress-line"><span style="width:'+x.progress+'%"></span></div></div>'}}byId('gantt').innerHTML=header;byId('mobileTasks').innerHTML=mobile||'<p class="muted">Geen acties gevonden.</p>'}
function renderList(){const tasks=selected();byId('tableBody').innerHTML=tasks.map(x=>'<tr><td><button class="click" data-task="'+esc(x.id)+'">'+esc(x.title)+'</button>'+(x.validation==='needs_review'?' <span class="tag warn">Controleren</span>':'')+'</td><td>'+esc(x.group_name)+'</td><td>'+esc(x.owner)+'</td><td>'+esc(x.start_date||'–')+'</td><td>'+esc(x.end_date||'–')+'</td><td><span class="tag '+(overdue(x)?'danger':'')+'">'+esc(overdue(x)?'Achterstallig':statusNames[x.status])+'</span></td><td>'+x.progress+'%</td></tr>').join('')||'<tr><td colspan="7">Geen acties gevonden.</td></tr>'}
function renderDashboard(){const tasks=selected();byId('groupProgress').innerHTML=state.groups.map(g=>{const a=tasks.filter(x=>x.workgroup_id===g.id);if(!a.length)return '';const pct=Math.round(a.reduce((s,t)=>s+t.progress,0)/a.length);return '<div class="item"><b>'+esc(g.name)+'</b><span class="muted"> · '+a.length+' acties · '+a.filter(t=>t.status==='done').length+' afgerond</span><div class="progress-line"><span style="width:'+pct+'%"></span></div><div class="muted">'+pct+'% gemiddelde voortgang</div></div>'}).join('')||'<p>Geen gegevens</p>';const deadline=plusDays(new Date(),14);byId('soon').innerHTML=tasks.filter(x=>x.end_date&&x.end_date>=today()&&x.end_date<=iso(deadline)&&!['done','cancelled'].includes(x.status)).sort((a,b)=>a.end_date.localeCompare(b.end_date)).map(t=>'<div class="item"><button data-task="'+esc(t.id)+'" class="click">'+esc(t.title)+'</button> · '+esc(t.end_date)+'</div>').join('')||'<p class="muted">Geen naderende deadlines.</p>'}
function renderDecisions(){byId('decisionList').innerHTML=state.decisions.map(d=>'<div class="item"><strong>'+esc(d.title)+'</strong><span class="tag">'+esc(d.status)+'</span><div class="muted">'+esc(d.detail||'')+'</div>'+(d.due_date?'<small>Deadline: '+esc(d.due_date)+'</small>':'')+(state.user.role==='admin'?'<div class="controls"><button class="btn" data-decision="'+esc(d.id)+'" data-status="approved">Goedkeuren</button><button class="btn" data-decision="'+esc(d.id)+'" data-status="rejected">Afwijzen</button></div>':'')+'</div>').join('')||'<p class="muted">Er zijn nog geen besluiten geregistreerd.</p>'}
function renderGroups(){byId('groupList').innerHTML=state.groups.map(g=>'<div class="item"><h3>'+esc(g.name)+'</h3><div class="muted">'+esc(g.description||'')+'</div><small>'+state.tasks.filter(t=>t.workgroup_id===g.id).length+' acties</small></div>').join('')}
function render(){showMetrics();renderTimeline();renderList();renderDashboard();renderDecisions();renderGroups();document.querySelectorAll('[data-task]').forEach(x=>x.onclick=()=>openTask(x.dataset.task));document.querySelectorAll('[data-decision]').forEach(x=>x.onclick=()=>changeDecision(x.dataset.decision,x.dataset.status))}
function setTab(tab){state.tab=tab;for(const id of ['timeline','list','dashboard','decisions','groups','management'])byId(id).classList.toggle('hidden',id!==tab);document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x.dataset.tab===tab));byId('heading').textContent={timeline:'Gezamenlijke tijdlijn',list:'Alle PR-acties',dashboard:'Dashboard',decisions:'Besluiten',groups:'Werkgroepen',management:'Portaalbeheer'}[tab];byId('timelineTools').classList.toggle('hidden',tab!=='timeline');byId('filters').classList.toggle('hidden',!['timeline','list','dashboard'].includes(tab));byId('newTask').classList.toggle('hidden',!['timeline','list','dashboard'].includes(tab));render()}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>setTab(b.dataset.tab));
document.querySelectorAll('[data-scale]').forEach(b=>b.onclick=()=>{state.scale=b.dataset.scale;document.querySelectorAll('[data-scale]').forEach(x=>x.classList.toggle('active',x===b));renderTimeline();bindTaskButtons()});
function move(n){let a=state.anchor;if(state.scale==='year')state.anchor=new Date(a.getFullYear()+n,0,1);else if(state.scale==='quarter')state.anchor=new Date(a.getFullYear(),a.getMonth()+3*n,1);else if(state.scale==='month')state.anchor=new Date(a.getFullYear(),a.getMonth()+n,1);else state.anchor=plusDays(a,7*n);renderTimeline();bindTaskButtons()}
function bindTaskButtons(){document.querySelectorAll('[data-task]').forEach(b=>b.onclick=()=>openTask(b.dataset.task))}
byId('prev').onclick=()=>move(-1);byId('next').onclick=()=>move(1);byId('thisPeriod').onclick=()=>{state.anchor=new Date();renderTimeline();bindTaskButtons()};
for(const f of ['search','groupFilter','statusFilter','priorityFilter','onlyUnvalidated'])byId(f).addEventListener(f==='search'?'input':'change',render);
byId('taskProgress').addEventListener('input',e=>byId('percentage').value=e.target.value+'%');
const fields={title:'taskTitle',workgroup_id:'taskGroup',owner:'taskOwner',start_date:'taskStart',end_date:'taskEnd',status:'taskStatus',priority:'taskPriority',progress:'taskProgress',description:'taskDescription',evidence:'taskEvidence'};
async function openTask(id){state.edit=id||null;byId('formError').textContent='';byId('modalHeading').textContent=id?'Actie bewerken':'Nieuwe actie';const empty={title:'',workgroup_id:state.groups[0]?.id||'',owner:'',start_date:today(),end_date:iso(plusDays(new Date(),14)),status:'planned',priority:'normal',progress:0,description:'',evidence:'',validation:'confirmed',dependencies:[],milestone:false,version:0};let task=empty,detail=null;if(id){try{detail=await api('/api/tasks/'+id);task=detail.task}catch(err){toast(err.message);return}}for(const [field,input] of Object.entries(fields))byId(input).value=task[field]??'';byId('taskId').value=id||'';byId('taskVersion').value=task.version||0;byId('percentage').value=(task.progress||0)+'%';byId('taskMilestone').checked=!!task.milestone;byId('taskValidated').checked=task.validation!=='needs_review';byId('taskDepends').innerHTML=state.tasks.filter(t=>t.id!==id).map(t=>'<option value="'+esc(t.id)+'">'+esc(t.title)+'</option>').join('');for(const opt of byId('taskDepends').options)opt.selected=(task.dependencies||[]).includes(opt.value);byId('archiveTask').classList.toggle('hidden',!id||state.user.role!=='admin');byId('extraDetail').classList.toggle('hidden',!id);
if(detail){byId('commentList').innerHTML=detail.comments.map(c=>'<div class="comment"><b>'+esc(c.author)+'</b> · <small>'+esc(new Date(c.created_at).toLocaleString('nl-NL'))+'</small><p>'+esc(c.body)+'</p></div>').join('')||'<p class="muted">Nog geen opmerkingen.</p>';byId('fileList').innerHTML=detail.files.map(f=>'<div class="item"><a href="/api/files/'+encodeURIComponent(f.id)+'">'+esc(f.filename)+'</a> <span class="muted">'+Math.round(f.size/1024)+' kB</span></div>').join('')||'<p class="muted">Nog geen bijlagen.</p>';byId('historyList').innerHTML=detail.history.map(h=>'<div class="comment"><b>'+esc(h.actor||'Systeem')+'</b> · '+esc(h.operation)+' · '+esc(new Date(h.at).toLocaleString('nl-NL'))+'</div>').join('')||'<p class="muted">Nog geen wijzigingen.</p>'}byId('modal').classList.remove('hidden');byId('taskTitle').focus()}
byId('newTask').onclick=()=>openTask(null);
byId('closeModal').onclick=()=>byId('modal').classList.add('hidden');
byId('modal').onclick=e=>{if(e.target===byId('modal'))byId('modal').classList.add('hidden')};
document.addEventListener('keydown',e=>{if(e.key==='Escape')byId('modal').classList.add('hidden')});
byId('taskForm').addEventListener('submit',async e=>{e.preventDefault();let id=byId('taskId').value,data={version:Number(byId('taskVersion').value),dependencies:[...byId('taskDepends').selectedOptions].map(x=>x.value),milestone:byId('taskMilestone').checked,validation:byId('taskValidated').checked?'confirmed':'needs_review'};for(const [k,v] of Object.entries(fields))data[k]=byId(v).value;if(!data.start_date)data.start_date=null;if(!data.end_date)data.end_date=null;data.progress=Number(data.progress);try{await api(id?'/api/tasks/'+id:'/api/tasks',{method:id?'PATCH':'POST',body:data});byId('modal').classList.add('hidden');await loadAll();toast('Actie opgeslagen')}catch(err){byId('formError').textContent=err.message}});
byId('archiveTask').onclick=async()=>{if(!state.edit||!confirm('Actie archiveren? Alleen een beheerder kan dit herstellen.'))return;try{await api('/api/tasks/'+state.edit+'/archive',{method:'POST'});byId('modal').classList.add('hidden');await loadAll();toast('Actie gearchiveerd')}catch(err){toast(err.message)}};
byId('commentForm').addEventListener('submit',async e=>{e.preventDefault();if(!state.edit)return;try{await api('/api/tasks/'+state.edit+'/comments',{method:'POST',body:{body:byId('commentText').value}});byId('commentText').value='';await loadAll();await openTask(state.edit)}catch(err){toast(err.message)}});
byId('fileForm').addEventListener('submit',async e=>{e.preventDefault();if(!state.edit)return;const file=byId('fileInput').files[0];if(!file)return toast('Kies een bestand');let fd=new FormData();fd.append('file',file);try{await api('/api/tasks/'+state.edit+'/files',{method:'POST',body:fd});byId('fileInput').value='';await loadAll();await openTask(state.edit)}catch(err){toast(err.message)}});
byId('newDecision').onclick=async()=>{const title=prompt('Titel van het besluitvoorstel');if(!title)return;const detail=prompt('Toelichting (optioneel)')||'';try{await api('/api/decisions',{method:'POST',body:{title,detail}});await loadAll()}catch(err){toast(err.message)}};
async function changeDecision(id,status){if(!confirm('Wijzig de formele besluitstatus naar '+status+'?'))return;try{await api('/api/decisions/'+id,{method:'PATCH',body:{status}});await loadAll()}catch(err){toast(err.message)}}
byId('newGroup').onclick=async()=>{const name=prompt('Officiële naam van de PR-werkgroep');if(!name)return;const description=prompt('Omschrijving (optioneel)')||'';try{await api('/api/groups',{method:'POST',body:{name,description}});await loadAll()}catch(err){toast(err.message)}};
async function loadAdmin(){if(state.user.role!=='admin')return;try{let [users,imports,audit]=await Promise.all([api('/api/users'),api('/api/imports'),api('/api/audit')]);byId('userList').innerHTML=users.users.map(u=>'<div class="item">'+esc(u.name)+' <span class="tag">'+esc(u.role)+'</span><div class="muted">'+esc(u.email)+' · '+(u.active?'Actief':'Geblokkeerd')+'</div>'+(u.id!==state.user.id?'<div class="controls"><button class="btn" data-user="'+esc(u.id)+'" data-active="'+String(!u.active)+'" data-role="'+esc(u.role)+'">'+(u.active?'Blokkeren':'Heractiveren')+'</button></div>':'')+'</div>').join('');document.querySelectorAll('[data-user]').forEach(b=>b.onclick=async()=>{if(!confirm('Accountstatus aanpassen?'))return;try{await api('/api/users/'+b.dataset.user,{method:'PATCH',body:{active:b.dataset.active==='true',role:b.dataset.role}});await loadAdmin()}catch(err){toast(err.message)}});byId('importHistory').innerHTML=imports.imports.map(i=>'<div class="item"><b>'+esc(i.title)+'</b><div class="muted">'+esc(i.source)+' · '+i.count+' acties</div>'+(i.rolled_back_at?'Teruggedraaid':'<button class="btn" data-rollback="'+esc(i.id)+'">Import terugdraaien</button>')+'</div>').join('')||'<p class="muted">Nog geen imports.</p>';document.querySelectorAll('[data-rollback]').forEach(b=>b.onclick=async()=>{if(!confirm('Import terugdraaien?'))return;try{await api('/api/imports/'+b.dataset.rollback+'/rollback',{method:'POST'});await loadAll()}catch(err){toast(err.message)}});byId('auditList').innerHTML=audit.events.slice(0,30).map(a=>'<div class="item"><small>'+esc(new Date(a.at).toLocaleString('nl-NL'))+' · '+esc(a.actor||'Systeem')+' · '+esc(a.entity)+' / '+esc(a.operation)+'</small></div>').join('')}catch(err){toast(err.message)}}
byId('inviteForm').addEventListener('submit',async e=>{e.preventDefault();try{const result=await api('/api/invitations',{method:'POST',body:{email:byId('inviteEmail').value,role:byId('inviteRole').value}});byId('inviteResult').innerHTML='<p class="muted">Eenmalige uitnodiging voor '+esc(result.email)+'. Kopieer en verstuur via een privébericht.</p><input id="generatedLink" readonly value="'+esc(result.link)+'"><button class="btn" id="copyInvite">Kopieer link</button>';byId('copyInvite').onclick=()=>{navigator.clipboard.writeText(result.link).then(()=>toast('Uitnodigingslink gekopieerd')).catch(()=>{byId('generatedLink').select();document.execCommand('copy')})}}catch(err){toast(err.message)}});
byId('previewImport').onclick=async()=>{const file=byId('importFile').files[0];if(!file)return toast('Selecteer een CSV- of JSON-bestand');let fd=new FormData();fd.append('file',file);try{const result=await api('/api/import/preview',{method:'POST',body:fd});state.preview={...result,source:file.name};byId('importPreview').innerHTML='<p><b>'+result.ready+' gereed voor import</b>, '+result.issues+' regels met aandachtspunten.</p><div class="import-items">'+result.rows.slice(0,25).map(r=>'<div class="item">'+esc(r.title)+' · '+esc(r.group_name)+(r.issues.length?' <span class="tag warn">'+esc(r.issues.join('; '))+'</span>':'')+'</div>').join('')+'</div>'+(result.ready?'<div class="field"><label for="importLabel">Importnaam</label><input id="importLabel" value="'+esc(file.name)+'"></div><button id="commitImport" class="btn primary">Importeer '+result.ready+' gecontroleerde regels</button>':'');const b=byId('commitImport');if(b)b.onclick=async()=>{if(!confirm('Deze acties importeren als NOG TE CONTROLEREN?'))return;try{const out=await api('/api/import/commit',{method:'POST',body:{rows:state.preview.rows,label:byId('importLabel').value,source:state.preview.source}});byId('importPreview').innerHTML='';state.preview=null;await loadAll();toast(out.count+' acties geïmporteerd')}catch(err){toast(err.message)}}}catch(err){toast(err.message)}};
byId('exportJson').onclick=async()=>{try{const d=await api('/api/export');const blob=new Blob([JSON.stringify(d,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='bjk-pr-data-export-'+today()+'.json';a.click();URL.revokeObjectURL(url)}catch(err){toast(err.message)}};
initialize();
