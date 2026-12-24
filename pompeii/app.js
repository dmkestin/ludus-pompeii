'use strict';
const $=id=>document.getElementById(id);
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons={
play:'<path fill="currentColor" stroke="none" d="M5 3L21 12 5 21Z"/>',
step:'<path d="m4 5 11 7-11 7zM19 5v14"/>',
pause:'<path stroke-width="4" d="M8 5v14M16 5v14"/>',
sun:'<circle cx="12" cy="12" r="5"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>',
book:'<path d="M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15"/>',
expand:'<path d="M8 4H4v4M16 4h4v4M4 16v4h4m12-4v4h-4"/>',
tune:'<path d="M3 7h6m4 0h8M3 17h10m4 0h4"/><circle cx="11" cy="7" r="2"/><circle cx="15" cy="17" r="2"/>',
swords:'<path d="M4 3l4 1 12 13-3 3L4 7zM14 19l5-5m-1 4 3 3M10 14l-5 6-2-3 5-5m6-4 4-4 3-1-1 4-4 4M4 14l6 6"/>',
home:'<path d="M2 9 12 3l10 6H2zm3 3v6m5-6v6m4-6v6m5-6v6M2 21h20"/>'};
function icon(k){return '<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">'+icons[k]+'</svg>'}
document.querySelectorAll('[data-icon]').forEach(n=>n.innerHTML=icon(n.dataset.icon));
let data,s,page='school',historyRows=[],limit=70,version='',selected=null,done=false,sending=false,days=7,auto=false,loading=false;
let filter={kind:'All',person:'',term:''},pageKey='';
const rooms={'Barracks':[19,18],'Armory':[46,18],'Yard':[31,48],'Dining hall':[17,74],'Infirmary':[46,74],'Amphitheater':[83,43]};
const names=idx=>s.people[idx].name;
const face=i=>'<span class="portrait" style="--x:'+(i%4)*100/3+'%;--y:'+Math.floor(i/4)*50+'%" aria-hidden="true"></span>';
const meter=(n,kind='')=>'<span class="meter '+(kind|| (n<30?'low':''))+'"><i style="width:'+n+'%"></i></span>';
const player=(i,label)=>'<button class="link" data-person="'+i+'">'+esc(label||names(i))+'</button>';
const populationLabel=school=>(school.population||'Blank Slate')+
 (school.roster_seed!=null?' · Roster '+school.roster_seed:'');
const labelMode=()=>s.mode==='Rules'?'Rules only':'Gemma 3 12B';
const empty=t=>'<div class="no">'+esc(t)+'</div>';
function error(msg=''){$('error').hidden=!msg;$('error').textContent=msg}
async function api(path,body){
 const r=await fetch('/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});
 if(!r.ok){let msg;try{msg=(await r.json()).error}catch{}throw Error(msg||'The school did not respond. Reopen Start Pompeii.cmd.')}
 return r.json()
}
function receive(d){
 if(d.same||done||(data&&d.revision<data.revision))return;
 const changed=data?.key!==d.key,turn=s?.turn!==d.state.turn;
 data=d;s=d.state;version=d.revision;
 if(changed){filter={kind:'All',person:'',term:''};historyRows=[];pageKey='';closeDialog()}
 error(data.error||s.closed);render(changed||turn)
}
async function poll(){
 if(loading||done||sending)return;
 loading=true;
 try{const r=await api('state?'+version);if(!sending)receive(r)}
 catch{if(!done){error('Connection lost. Reopen Start Pompeii.cmd to resume the last saved turn.');version='';data=null}}
 finally{loading=false}
}
async function act(op,other={}){
 if(sending||done)return;
 sending=true;
 try{
 const d=await api('control',{op,days,auto,...other});
 if(d.quit){done=true;closeDialog();document.querySelector('main').innerHTML='<section class="panel pad" style="margin-top:28px"><h2>School saved</h2><p>Close this tab. Use Start Pompeii.cmd to return.</p></section>';return}
 receive(d)
 }catch(e){error(e.message);if($('modal').open)closeDialog()}
 finally{sending=false}
}
function fighter(p){
 return '<button class="fighter" data-person="'+p.id+'">'+face(p.id)+'<span><b>'+p.name+'</b><small>'+p.style+' · '+(p.status==='Active'?p.place:p.status)+'</small></span><span class="health">'+p.hp+' HP'+meter(p.hp)+'</span></button>'
}
function match(ids){
 return '<div class="matchup">'+ids.map(i=>'<button data-person="'+i+'">'+face(i)+'<strong>'+names(i)+'</strong><small>'+s.people[i].style+(s.duel?' · '+s.people[i].hp+' HP':'')+'</small></button>').join('<em>vs</em>')+'</div>'
}
function bill(){
 return '<div class="kicker"><span>'+(s.duel?'In the arena':s.closed?'Final record':'Next games')+'</span><button data-page="games">Day '+s.games+' →</button></div>'+
 (s.pair.length?match(s.pair):'<p style="margin-top:10px">'+(s.closed?esc(s.closed):'Lucius will announce the pairing on day '+(s.games-2)+'.')+'</p>')
}
function entries(rows){
 return rows.map(e=>{
 let i=e.speaker??e.who[0],tag=i===undefined?'div':'button';
 return '<'+tag+' class="entry" '+(i===undefined?'':'data-person="'+i+'"')+'><time><small>Day '+e.day+'</small>'+e.time+'</time>'+
 (i===undefined?'<span class="medal">'+icon(e.kind==='Games'?'swords':'home')+'</span>':face(i))+
 '<div><span class="cap '+e.kind+'">'+(e.private?'Private · ':e.kind+(e.quote?' · ':''))+(e.quote?names(i):e.private?'Whisper':'')+'</span>'+esc(e.text)+
 (e.quote?'<div class="quote">“'+esc(e.quote)+'”</div>':'')+'</div></'+tag+'>'}).join('')
}
function drawMap(){
 $('pins').innerHTML=Object.entries(rooms).map(([room,[x,y]])=>{
 let here=s.people.filter(p=>p.place===room),active=here.some(p=>p.id===data.actor);
 here.sort((a,b)=>Number(b.id===data.actor)-Number(a.id===data.actor));
 return '<button class="pin '+(active?'active':'')+'" data-room="'+room+'" style="left:'+x+'%;top:'+y+'%" title="'+esc(here.map(p=>p.name).join(', ')||'No gladiators here')+'"><span class="loc">'+room+(here.length?' · '+here.length:'')+'</span>'+
 (here.length?'<span class="stack">'+here.slice(0,4).map(p=>face(p.id)).join('')+(here.length>4?'<span class="more">+'+(here.length-4)+'</span>':'')+'</span>':'')+'</button>'
 }).join('');
 $('match').hidden=!s.duel;
 if(s.duel)$('match').textContent='Move '+s.duel.moves+' / 16   ·   Crowd '+s.duel.crowd+'/10'
 const latest=s.events.at(-1),id=latest?.speaker??latest?.who[0];
 $('ticker').hidden=!s.calls||!latest;
 if(latest&&s.calls){
  const who=id!==undefined?face(id):'<span class="medal">'+icon('home')+'</span>';
  $('ticker').innerHTML=who+'<span><strong>'+esc(latest.text)+'</strong>'+(latest.quote?'<em>'+names(id)+' · “'+esc(latest.quote)+'”</em>':'')+'</span>';
  $('ticker').onclick=()=>{if(id===undefined)showPage('chronicle');else person(id)};
 }
}
function render(changed){
 const running=data.running,busy=data.busy;
 $('date').innerHTML='<b>Day '+s.day+'</b><small>'+data.date+'</small>';
 $('phase').innerHTML='<span>'+data.time+'</span><small>'+ (s.duel?'Public bout':data.period)+'</small>';
 $('run').innerHTML=icon(running?'pause':'play')+(running?'Pause':'Run');
 $('run').disabled=(!running&&busy)||!!s.closed;
 $('step').disabled=running||busy||!!s.closed;
 $('speed').value=data.speed;
 $('lamp').className=busy||running?'live':'';
 $('status').textContent=busy&&!running?'Finishing turn':busy&&data.actor!==null?names(data.actor)+' is deciding…':running?'Running · to day '+data.end:s.closed?'Complete':'Paused';
 $('model').textContent=labelMode();
 $('foot').textContent=populationLabel(s)+'   ·   Seed '+s.seed+'   ·   '+s.calls+(s.calls===1?' decision':' decisions')+'   ·   '+(busy?'Decision in progress':'Autosaved')+'   ·   '+(running?'Pauses on day '+data.end:'Run for '+days+' days');
 if(changed){
 drawMap();
 $('bill').innerHTML=bill();
 $('total').textContent=s.people.filter(p=>p.status==='Active').length+' active';
 const pos=$('list').scrollTop;
 $('list').innerHTML=s.people.map(fighter).join('');
 $('list').scrollTop=pos;
 $('recent').innerHTML=entries(s.events.slice(-5).reverse());
 if(page!=='school')secondary();
 if(selected!==null&&$('modal').open)person(selected,true)
 }
}
function showPage(next){
 if(!s||done)return;
 closeDialog();
 page=next;pageKey='';
 $('school').hidden=page!=='school';$('secondary').hidden=page==='school';
 document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('selected',b.dataset.page===page));
 if(page!=='school')secondary();
 window.scrollTo(0,0)
}
function dialog(title,html,refresh=false){
 if(!refresh)selected=null;
 let el=$('modal'),pos=el.scrollTop;
 $('title').textContent=title;$('content').innerHTML=html;
 if(!el.open)el.showModal();el.scrollTop=refresh?pos:0;
}
function closeDialog(){selected=null;$('modal').close()}
function personalHistory(p,expanded){
 const h=p.history;
 if(!h)return '<p class="muted">Blank Slate · This school has no personal histories.</p>';
 const facts=[['Born',h.birthplace],['Status at entry',h.status],['Former work',h.occupation],
              ['Languages',h.languages],['Literacy',h.literacy]];
 return `<section class="background">
   <div class="kicker">Before the school <span>Age ${esc(h.age)} at entry</span></div>
   <dl>${facts.map(([label,value])=>`<dt>${label}</dt><dd>${esc(value)}</dd>`).join('')}</dl>
   <details id="biography" ${expanded?'open':''}>
    <summary>Personal history</summary>
    <small>Only ${esc(p.name)} and you know this history at the start.</small>
    ${h.story.split('\n\n').map(t=>'<p>'+esc(t)+'</p>').join('')}
   </details>
 </section>`
}
function person(i,refresh=false){
 const expanded=refresh && selected===i && $('biography')?.open;
 const p=s.people[i];
 const relations=s.people.filter(q=>q.id!==i).map(q=>{
 const direct=s.ties[i+'-'+q.id]||{},reverse=s.ties[q.id+'-'+i]||{};
 const stats=d=>Object.entries(d).map(([k,v])=>esc(k)+' ×'+v).join(' · ')||'—';
 return Object.keys(direct).length+Object.keys(reverse).length?'<tr><td>'+player(q.id)+'</td><td>'+stats(direct)+'</td><td>'+stats(reverse)+'</td></tr>':''
 }).join('');
 let html='<div class="pad"><div class="facebox">'+face(i)+'<div><div class="kicker">'+p.style+' · '+p.status+'</div><p>'+data.kits[p.style][0]+'</p><small>'+p.place+' · '+esc(p.action)+'</small></div></div>'+
 '<div class="statrow">'+[['Health',p.hp],['Energy',p.energy],['Skill',p.skill]].map(([k,v])=>'<div><small>'+k+'</small><b>'+v+'</b>'+meter(v,k==='Health'?'':'gold')+'</div>').join('')+'</div>'+
 '<div class="chips"><span>Days at school '+(p.status==='Active'?s.day:p.last)+'</span><span>Bread '+p.bread+'</span><span>Renown '+p.renown+'</span><span>'+p.wins+' wins / '+p.bouts+' bouts</span>'+(p.prepared?'<span>Gear checked</span>':'')+'</div>'+
 personalHistory(p,expanded)+
 '<h3>Interactions</h3><p class="muted">Actions directed at others and received. A count alone cannot establish loyalty.</p>'+
 (relations?'<div class="tablewrap"><table class="ledger"><thead><tr><th>With</th><th>Sent</th><th>Received</th></tr></thead><tbody>'+relations+'</tbody></table></div>':'<small>No directed exchanges yet.</small>')+
 '<h3>Personal memory</h3><p class="muted">Up to 24 events this gladiator witnessed. Gemma gets the most recent six and the contact counts for those present.</p><button class="link" id="seeall">Find in chronicle →</button></div>'+
 entries(p.memory.slice().reverse());
 dialog(p.name,html,refresh);selected=i;
 $('seeall').onclick=()=>{filter={kind:'All',person:String(i),term:''};showPage('chronicle')}
}
function room(name){
 let people=s.people.filter(p=>p.place===name);
 dialog(name,'<div class="pad">'+({Yard:'The instructors lead conditioning, drills and practice bouts.',Barracks:'The sleeping quarters double as a place for private conversation.',Armory:'Checked equipment softens one blow in a public bout.','Dining hall':'A portion of bread can be eaten, saved or offered to someone else.',Infirmary:'Eros treats injuries here. Health and energy carry into the games.',Amphitheater:'Priscus referees. Gnaeus rules on mercy. The crowd responds to the action.'})[name]+'</div>'+ (people.map(fighter).join('')||empty('No gladiators here at this hour.'))+(name==='Amphitheater'?'<div class="pad">'+bill()+'</div>':''))
}
function chronicle(){
 const term=filter.term.toLowerCase().trim();
 const rows=historyRows.filter(e=>(filter.kind==='All'||e.kind===filter.kind)&&(filter.person===''||e.who.includes(+filter.person))&&(!term||(e.text+' '+e.quote).toLowerCase().includes(term)));
 $('journalEntries').innerHTML=rows.length?entries(rows.slice(-limit).reverse()):empty('No matching events. Try another filter.');
 $('older').hidden=limit>=rows.length;
 $('found').textContent=rows.length+' events · latest first'
}
async function secondary(){
 const el=$('secondary');
 if(page==='chronicle'){
 if(pageKey!==page){
 el.innerHTML='<div class="subhead"><h1>Chronicle</h1><a href="/export">Export all as text ↓</a></div><div class="filters"><select aria-label="Event type" id="type">'+['All','Private','Exchange','Training','School','Care','Voices','Arena','Games'].map(k=>'<option value="'+k+'">'+(k==='All'?'All events':k)+'</option>').join('')+'</select><select aria-label="Fighter" id="person"><option value="">All gladiators</option>'+s.people.map(p=>'<option value="'+p.id+'">'+p.name+'</option>').join('')+'</select><input id="term" type="search" placeholder="Search speech or events" aria-label="Search chronicle"></div><small id="found"></small><section class="panel" id="journalEntries"></section><button id="older" class="btn" hidden>Earlier events</button>';
 for(const [id,k] of [['type','kind'],['person','person'],['term','term']]){
 $(id).value=filter[k];$(id).oninput=e=>{filter[k]=e.target.value;limit=70;chronicle()}
 }
 $('older').onclick=()=>{limit+=70;chronicle()};pageKey=page
 }
 const key=data.key,seq=s.seq;
 let rows=await api('journal');
 if(page!=='chronicle'||key!==data.key||s.seq!==seq)return;
 historyRows=rows;chronicle();return
 }
 if(page==='games'){
 el.innerHTML='<div class="subhead"><h1>The games</h1><small>First exhibition on day 3 · Every '+s.interval+' days thereafter</small></div><div class="columns"><section class="panel bill">'+bill()+'</section><section class="panel pad"><h2>'+(s.duel?'On the sand':'At the amphitheater')+'</h2><p>'+(s.duel?s.duel.ids.map((i,k)=>names(i)+' dealt '+s.duel.damage[k]+' damage').join(' · ')+'<br>Move '+s.duel.moves+' of 16 · Crowd '+s.duel.crowd+'/10':'Priscus can stop a bout. A fighter can yield. At the bell, damage dealt decides the winner and equal scores draw. The sponsor can spare a defeated fighter.')+'</p><button id="arenaFilter" class="link">See blow-by-blow record →</button></section></div>'+
 (s.duel?'<section class="panel">'+entries(s.events.filter(e=>e.kind==='Arena'&&e.day===s.day).reverse())+'</section>':'')+
 '<section class="panel"><div class="panelhead"><h2>Results</h2></div>'+(s.results.length?'<div class="tablewrap"><table class="ledger"><tr><th>Day</th><th>Match</th><th>Verdict</th><th>Moves</th><th>Crowd</th></tr>'+s.results.slice().reverse().map(r=>'<tr><td>'+r.day+'</td><td>'+(r.pair?r.pair.map(i=>player(i)).join(' and '):player(r.win)+' defeated '+player(r.lose))+'</td><td>'+r.reason+' · '+r.verdict+'</td><td>'+r.moves+'</td><td>'+r.crowd+'/10</td></tr>').join('')+'</table></div>':empty('No bouts completed yet. Run through day 3 to watch the first contest.'))+'</section>';
 $('arenaFilter').onclick=()=>{filter={kind:'Arena',person:'',term:''};showPage('chronicle')};return
 }
 if(page==='records')records(el)
}

function records(el){
 const rows=Object.entries(s.ties).map(([k,v])=>[...k.split('-').map(Number),v]);
 const sum=(key)=>rows.reduce((n,[a,b,t])=>n+(t[key]||0),0);
 const back=rows.filter(([a,b,t])=>a<b&&t.Give&&s.ties[b+'-'+a]?.Give);
 const tally=(i,dir)=>rows.filter(row=>row[dir]===i).reduce((n,row)=>n+(row[2].Give||0),0);
 el.innerHTML='<div class="subhead"><h1>School records</h1><small>'+esc(populationLabel(s))+' · '+labelMode()+' · Seed '+s.seed+' · Day '+s.day+'</small></div>'+
 '<section class="panel pad"><h2>Observed behavior</h2><div class="statrow">'+[['Decisions',s.calls],['Gifts',sum('Give')],['Spars',sum('Spar')],['Whispers',sum('Whisper')],['Bouts',s.results.length]].map(([k,n])=>'<div><small>'+k+'</small><b>'+n+'</b></div>').join('')+'</div><p><b>Reciprocal gifts</b> · '+(back.length?back.map(([a,b])=>player(a)+' ↔ '+player(b)).join(', '):'No pair has given bread in both directions yet.')+'</p><small>These are action counts. A reciprocal gift could reflect opportunity, chance or memory. Compare several schools before drawing conclusions.</small></section>'+
 '<section class="panel tablewrap"><table class="ledger"><thead><tr><th>Gladiator</th><th>Status</th><th>Skill</th><th>Bread held</th><th>Given</th><th>Received</th><th>Wins / bouts</th><th>Renown</th></tr></thead><tbody>'+s.people.map(p=>'<tr><td>'+face(p.id)+player(p.id)+'</td><td>'+p.status+'</td><td>'+p.skill+'</td><td>'+p.bread+'</td><td>'+tally(p.id,0)+'</td><td>'+tally(p.id,1)+'</td><td>'+p.wins+' / '+p.bouts+'</td><td>'+p.renown+'</td></tr>').join('')+'</tbody></table></section>'+
 '<section class="panel tablewrap"><div class="panelhead"><h2>Directed interactions</h2></div>'+(rows.length?'<table class="ledger">'+rows.map(([a,b,t])=>'<tr><td>'+player(a)+' → '+player(b)+'</td><td>'+Object.entries(t).map(([k,v])=>esc(k)+' ×'+v).join(' · ')+'</td></tr>').join('')+'</table>':empty('The first directed exchange will appear here.'))+'</section>'
}
$('settings').onclick=()=>{dialog('Run settings','<div class="pad"><label>Pause at dawn after this many days<input type="number" min="1" max="365" id="days" value="'+days+'"></label><label><input type="checkbox" id="auto" '+(auto?'checked':'')+'> Keep running if I close this tab</label><p class="muted">Changes apply to the next Run. Even unattended runs stop at the day limit. Keep the console open and the PC awake. Reopen the launcher to reconnect.</p><p class="muted">1× adds 1.5 seconds between decisions. 2× adds about half a second. Max removes this delay. Gemma still needs time to respond.</p><button class="btn primary" id="apply">Apply</button></div>');
 $('apply').onclick=()=>{if(!$('days').value||!$('days').reportValidity())return;days=+$('days').value;auto=$('auto').checked;closeDialog();render(false)}
};
$('staff').onclick=()=>dialog('The school staff','<div class="pad"><p class="muted">Six staff roles follow the school rules. The twelve gladiators make the individual decisions.</p>'+data.staff.map(([n,k,t])=>'<h3>'+n+' · '+k+'</h3><p>'+t+'</p>').join('')+'</div>');
function guide(){dialog('Field guide','<div class="pad prose"><h3>Watching the school</h3><p>Press Run to observe a week, or Step for one decision or clock transition. Pause lets the pending choice finish. Select a room or portrait. Private speech is visible to you and the participants alone.</p><p>Each active gladiator gets a featured decision per day. Invitations and whispers can trigger replies. Everyone follows the background routine. Injuries, food, memory and renown carry over.</p><h3>Personal histories</h3><p>Original Twelve gives each man a fixed past. Generated Twelve uses the roster number to create a new cast. Blank Slate keeps the original cast without histories. Earlier saves remain Blank Slate. Open a portrait to read a history. Only the speaker’s own background goes to Gemma. All fighters start with equal health, skill, food and energy.</p><h3>Daily rhythm</h3>'+data.phases.map(([t,n])=>'<p>'+t+' · '+n+'</p>').join('')+'<h3>What drives the experiment?</h3><p>Gemma 3 12B plays the cast one at a time with separate observations and the same starting goal. Rules mode picks legal actions randomly without generated speech. Words can be inaccurate. The Python referee controls consequences.</p><p>Morning rations vary by lot. A missing reserve costs 16 energy. Practice requires consent. Four wins earn the rudis and release from service. In a bout, Guard recovers energy and reduces the next attack. Strike and signature moves can score. An injury or surrender can bring the sponsor’s mercy decision.</p><h3>Historical setting</h3><p>The school draws on the converted portico behind Pompeii’s theater. The illustration brings the amphitheater closer for ease of observation. The cast, calendar, ration lottery, staff decisions, scoring and release threshold are fictional. Roman gladiators included enslaved people and volunteers.</p><p><a href="https://pompeiisites.org/wp-content/uploads/A-Guide-to-the-Pompeii-Excavations-2.pdf#page=114" target="_blank" rel="noreferrer">Pompeii archaeological guide</a> · <a href="https://www.metmuseum.org/essays/gladiators-types-and-training" target="_blank" rel="noreferrer">The Met on gladiator training</a></p></div>')}
$('guide').onclick=$('help').onclick=guide;
function newSchool(){
 const number=()=>Math.floor(Math.random()*10000000);
 dialog('New school',`<form class="pad enrollment" id="enroll">
  <fieldset><legend>Population</legend>
   <label><input type="radio" name="population" value="Original Twelve" checked>
    <span><b>Original Twelve</b><small>Felix, Dama and the original cast with their private histories.</small></span></label>
   <label><input type="radio" name="population" value="Generated Twelve">
    <span><b>Generated Twelve</b><small>New names and backgrounds with the same fighting classes.</small></span></label>
   <label><input type="radio" name="population" value="Blank Slate">
    <span><b>Blank Slate</b><small>The original fighters without biographies, just as in v1.</small></span></label>
  </fieldset>
  <div id="rosterRow" hidden>
    <label for="rosterSeed">Roster number<input id="rosterSeed" type="number" min="0" max="9999999" value="${number()}" required disabled aria-describedby="rosterHint"></label>
    <small id="rosterHint">Reuse this number to recreate the same people with a different school seed.</small>
  </div>
  <label>Decision maker<select id="mode"><option value="gemma3:12b">Gemma 3 12B · local Ollama</option><option value="Rules">Rules only · random baseline</option></select></label>
  <div class="schoolFields">
   <label>School seed<input id="seed" type="number" min="0" max="9999999" value="${number()}" required></label>
   <label>Games after day 3<select id="interval"><option value="28">Every 28 days</option><option value="14">Every 14 days</option><option value="7">Every 7 days</option></select></label>
  </div>
  <p class="muted" id="decisionNote"></p>
  <button class="btn primary" id="create" type="submit">Create school</button>
 </form>`);
 const form=$('enroll');
 function update(){
  const generated=form.elements.population.value==='Generated Twelve';
  $('rosterRow').hidden=!generated;
  $('rosterSeed').disabled=!generated;
  $('decisionNote').textContent=$('mode').value==='Rules'
   ? 'Rules only picks random legal actions and ignores biographies.'
   : 'The seed controls the school’s randomness. Gemma can choose differently each time.';
 }
 form.onchange=update;
 update();
 form.onsubmit=async e=>{
  e.preventDefault();
  const settings={population:form.elements.population.value,mode:$('mode').value,
                  interval:+$('interval').value,seed:+$('seed').value};
  if(!$('rosterSeed').disabled)settings.roster_seed=+$('rosterSeed').value;
  await act('new',settings);
  showPage('school')
 };
}
$('saves').onclick=async()=>{
 if(data.running||data.busy){dialog('Schools','<div class="pad"><p>Pause and let the current turn finish before switching schools.</p><button id="hold" class="btn primary">Pause</button></div>');$('hold').onclick=()=>{act('pause');closeDialog()};return}
 let schools=await api('schools');
 dialog('Schools','<div class="pad"><p>Every completed decision is saved. Starting a new school keeps the old one available below.</p><button class="btn primary" id="new">New school</button><h3>Saved schools</h3></div>'+schools.map(o=>'<button class="save" data-resume="'+esc(o.key)+'"><b>'+(o.key===data.key?'Current · ':'')+(o.key.includes('trial')?'First live trial · ':'')+esc(populationLabel(o))+' · Day '+o.day+' · '+esc(o.mode)+' · Seed '+o.seed+'</b><small>'+o.calls+' decisions · Games every '+o.interval+' days · '+esc(o.key.slice(7,22))+'</small></button>').join(''));
 $('new').onclick=newSchool;
};
$('run').onclick=()=>act(data.running?'pause':'run');
$('step').onclick=()=>act('step');
$('speed').onchange=e=>act('speed',{speed:+e.target.value});
$('quit').onclick=async()=>{await act('pause');if(data?.busy){error('Finishing the current decision. Click Save & close again when paused.');return}await act('quit')};
$('close').onclick=closeDialog;
$('modal').onclose=()=>{if(!$('modal').open)selected=null};
$('modal').onclick=e=>{const r=$('modal').getBoundingClientRect();if(e.target===$('modal')&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))closeDialog()};
$('expand').onclick=()=>document.querySelector('.map').classList.toggle('large');
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('modal').open)document.querySelector('.map').classList.remove('large')});
document.addEventListener('click',async e=>{
 const b=e.target.closest('button');if(!b||!s||done)return;
 if(b.dataset.page)showPage(b.dataset.page);
 if(b.dataset.person!==undefined)person(+b.dataset.person);
 if(b.dataset.room)room(b.dataset.room);
 if(b.dataset.resume){await act('resume',{key:b.dataset.resume});showPage('school')}
});
poll();setInterval(poll,450);

