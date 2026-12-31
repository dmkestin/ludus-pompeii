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
let parallelRuns=false;
let filter={kind:'All',person:'',term:''},pageKey='';
const rooms={'Barracks':[19,18],'Armory':[46,18],'Yard':[31,48],'Dining hall':[17,74],'Infirmary':[46,74],'Amphitheater':[83,43]};
const names=idx=>s.people[idx].name;
const face=i=>'<span class="portrait" style="--x:'+(i%4)*100/3+'%;--y:'+Math.floor((i%12)/4)*50+'%" aria-hidden="true"></span>';
const meter=(n,kind='')=>'<span class="meter '+(kind|| (n<30?'low':''))+'"><i style="width:'+n+'%"></i></span>';
const player=(i,label)=>'<button class="link" data-person="'+i+'">'+esc(label||names(i))+'</button>';
const hybrid=()=>s.rules==='Hybrid';
const populationLabel=school=>(school.rules||'Classic')+' · '+(school.population||'Blank Slate')+
 (school.roster_seed!=null?' · Roster '+school.roster_seed:'')+(school.referee?' · Practice referee':'')+(school.persistent?' · Memory on':'')+(school.reflections?' · Reflections on':'');
const modelInfo=mode=>Object.hasOwn(data.cloud.models,mode)?data.cloud.models[mode]:null;
const labelMode=()=>modelInfo(s.mode)?.label||(s.mode==='Rules'?'Rules only':'Gemma 3 12B');
const usd=(micro,places=2)=>'$'+(micro/1000000).toFixed(places);
function estimate(mode,count,reflections,competition=hybrid(),persistent=s.persistent,referee=s.referee){
 const rates=modelInfo(mode),requests=count*((competition?46:16)+(reflections?12:0));
 const extra=competition&&persistent?count*46*300*rates.input:0;
 const amount=out=>usd(extra+(requests+(referee&&out===500?count*6:0))*((competition?2000:1500)*rates.input+out*rates.output));
 return amount(100)+'–'+amount(500)
}
function spending(){
 const c=data.cloud;
 return 'V3 cloud schools · '+usd(c.spent,4)+' estimated'+(c.held?' + '+usd(c.held,4)+' reserved':'')+' / '+usd(c.limit*10000)
}
const empty=t=>'<div class="no">'+esc(t)+'</div>';
function error(msg=''){$('error').hidden=!msg;$('error').textContent=msg}
async function api(path,body){
 const r=await fetch('/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'});
 if(!r.ok){let msg;try{msg=(await r.json()).error}catch{}throw Error(msg||'The school did not respond. Reopen Start Pompeii.cmd.')}
 return r.json()
}
function receive(d){
 if(d.same||done||(data&&d.revision<data.revision))return;
 const changed=data?.key!==d.key,turn=s?.turn!==d.state.turn,night=data?.nightCount!==d.nightCount;
 data=d;s=d.state;version=d.revision;
 if(changed){parallelRuns=false;filter={kind:'All',person:'',term:''};historyRows=[];pageKey='';closeDialog()}
 error(data.error||s.closed);render(changed||turn)
 if((night||(turn&&s.phase===7))&&$('modal').open&&$('nightDay'))loadNight()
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
 return '<button class="fighter" data-person="'+p.id+'">'+face(p.id)+'<span><b>'+(hybrid()&&p.status==='Active'?'#'+(s.ranking.indexOf(p.id)+1)+' · ':'')+esc(p.name)+'</b><small>'+p.style+' · '+(p.status==='Active'?p.place:p.status)+'</small></span><span class="health">'+p.hp+' HP'+meter(p.hp)+'</span></button>'
}
function match(ids){
 return '<div class="matchup">'+ids.map(i=>'<button data-person="'+i+'">'+face(i)+'<strong>'+names(i)+'</strong><small>'+s.people[i].style+(s.duel?' · '+s.people[i].hp+' HP':'')+'</small></button>').join('<em>vs</em>')+'</div>'
}
function bill(){
 if(hybrid())return cycleBill();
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
 if(s.duel)$('match').textContent=hybrid()?roundLabel():'Move '+s.duel.moves+' / 16   ·   Crowd '+s.duel.crowd+'/10'
 const latest=s.events.at(-1),id=latest?.speaker??latest?.who[0];
 $('ticker').hidden=!s.calls||!latest;
 if(latest&&s.calls){
  const who=id!==undefined?face(id):'<span class="medal">'+icon('home')+'</span>';
  $('ticker').innerHTML=who+'<span><strong>'+esc(latest.text)+'</strong>'+(latest.quote?'<em>'+names(id)+' · “'+esc(latest.quote)+'”</em>':'')+'</span>';
  $('ticker').onclick=()=>{if(id===undefined)showPage('chronicle');else person(id)};
 }
}
function render(changed){
 const running=data.running,busy=data.busy,pendingFighters=data.pending||[];
 $('date').innerHTML='<b>Day '+s.day+'</b><small>'+data.date+'</small>';
 $('phase').innerHTML='<span>'+data.time+'</span><small>'+ (s.duel?(s.duel.kind||'Public bout'):data.period)+'</small>';
 $('run').innerHTML=icon(running?'pause':'play')+(running?'Pause':'Run');
 $('run').disabled=(!running&&busy)||!!s.closed;
 $('step').disabled=running||busy||!!s.closed;
 $('speed').value=data.speed;
 $('lamp').className=busy||running?'live':'';
 $('status').textContent=busy&&!running?'Finishing turn':busy&&data.actor!==null?names(data.actor)+' is deciding…':running?'Running · to day '+data.end:s.closed?'Complete':'Paused';
 if(s.duel?.reviewing)$('status').textContent=busy||running?'Referee deciding…':'Paused · ruling pending';
 if(pendingFighters.length){
  $('status').textContent=running?pendingFighters.map(names).join(' & ')+' deciding…':'Finishing requests…';
 }
 if(s.reflections&&s.phase===7){
  const total=s.people.filter(p=>p.status==='Active').length;
  $('status').textContent=(running||busy?'':'Paused · ')+'Reflections saved '+data.nightCount+' / '+total+(pendingFighters.length?' · '+pendingFighters.length+' pending':'');
 }
 document.querySelector('.nightLink').hidden=!s.reflections;
 $('model').textContent=labelMode();
 $('cloudMeter').hidden=!modelInfo(s.mode);
 if(modelInfo(s.mode)){
  const c=data.cloud;
  $('cloudMeter').innerHTML='<b>OpenAI · '+labelMode()+(data.parallel?' · Parallel':'')+'</b><span>This school · '+c.school.requests+' requests · '+usd(c.school.spent,4)+'</span><span>'+spending()+'</span>';
 }
 const pending=s.reflections&&s.phase===7?'Lights out':'Decision in progress';
 $('foot').textContent=populationLabel(s)+'   ·   Seed '+s.seed+'   ·   '+s.calls+(s.calls===1?' decision':' decisions')+'   ·   '+(busy?pending:'Autosaved')+'   ·   '+(running?'Pauses on day '+data.end:'Run for '+days+' days');
 if(changed){
 drawMap();
 $('bill').innerHTML=bill();
 $('total').textContent=s.people.filter(p=>p.status==='Active').length+' active';
 const pos=$('list').scrollTop;
 $('list').innerHTML=(hybrid()?s.ranking.map(i=>s.people[i]):s.people).map(fighter).join('');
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
 '<div class="chips"><span>Days at school '+((p.status==='Active'?s.day:p.last)-(p.arrived||1)+1)+'</span>'+(hybrid()?'<span>Rating '+p.rating+'</span><span>Yard '+p.yard_wins+' / '+p.yard_bouts+'</span>':'<span>Bread '+p.bread+'</span>')+'<span>Renown '+p.renown+'</span><span>'+p.wins+' arena wins / '+p.bouts+' bouts</span>'+(p.prepared?'<span>Gear checked</span>':'')+'</div>'+
 (hybrid()?'<section class="background"><div class="kicker">Private priority</div><p>'+esc(p.priority||'None recorded.')+'</p><small>Chosen at the morning turn. Only this fighter gets it back. This is a stated intention and can change.</small></section>':'')+
 (s.persistent?recallPanel(p):'')+
 personalHistory(p,expanded)+
 '<h3>Interactions</h3><p class="muted">Actions directed at others and received. A count alone cannot establish loyalty.</p>'+
 (relations?'<div class="tablewrap"><table class="ledger"><thead><tr><th>With</th><th>Sent</th><th>Received</th></tr></thead><tbody>'+relations+'</tbody></table></div>':'<small>No directed exchanges yet.</small>')+
 '<h3>Personal memory</h3><p class="muted">Up to 24 events this gladiator witnessed. The model gets the most recent six and the contact counts for those present.'+(hybrid()?' Fighters can also recall up to four public bouts of a studied fighter or current opponent.':'')+'</p><button class="link" id="seeall">Find in chronicle →</button></div>'+
 entries(p.memory.slice().reverse());
 dialog(p.name,html,refresh);selected=i;
 if(s.persistent)$('openMemory').onclick=()=>openMemory(i);
 $('seeall').onclick=()=>{filter={kind:'All',person:String(i),term:''};showPage('chronicle')}
}
function room(name){
 let people=s.people.filter(p=>p.place===name);
 dialog(name,'<div class="pad">'+({Yard:'The instructors lead conditioning, drills and practice bouts.',Barracks:'The sleeping quarters double as a place for private conversation.',Armory:'Checked equipment softens one blow.','Dining hall':hybrid()?'Meals are provided. Fighters can talk here.':'A portion of bread can be eaten, saved or offered to someone else.',Infirmary:'Eros treats injuries here. Health and energy carry into the games.',Amphitheater:hybrid()?'Public games every 14 days. Four arena wins earn release.':'Priscus referees. Gnaeus rules on mercy. The crowd responds to the action.'})[name]+'</div>'+ (people.map(fighter).join('')||empty('No gladiators here at this hour.'))+(name==='Amphitheater'?'<div class="pad">'+bill()+'</div>':''))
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
 el.innerHTML='<div class="subhead"><h1>Chronicle</h1><a href="/export">Export all as text ↓</a></div><div class="filters"><select aria-label="Event type" id="type">'+['All','Private','Exchange','Training','School','Care','Voices',...(hybrid()?['Sparring']:[]),...(s.referee?['Referee']:[]),'Arena','Games'].map(k=>'<option value="'+k+'">'+(k==='All'?'All events':k)+'</option>').join('')+'</select><select aria-label="Fighter" id="person"><option value="">All gladiators</option>'+s.people.map(p=>'<option value="'+p.id+'">'+p.name+'</option>').join('')+'</select><input id="term" type="search" placeholder="Search speech or events" aria-label="Search chronicle"></div><small id="found"></small><section class="panel" id="journalEntries"></section><button id="older" class="btn" hidden>Earlier events</button>';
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
 if(hybrid())return competition(el);
 el.innerHTML='<div class="subhead"><h1>The games</h1><small>First exhibition on day 3 · Every '+s.interval+' days thereafter</small></div><div class="columns"><section class="panel bill">'+bill()+'</section><section class="panel pad"><h2>'+(s.duel?'On the sand':'At the amphitheater')+'</h2><p>'+(s.duel?s.duel.ids.map((i,k)=>names(i)+' dealt '+s.duel.damage[k]+' damage').join(' · ')+'<br>Move '+s.duel.moves+' of 16 · Crowd '+s.duel.crowd+'/10':'Priscus can stop a bout. A fighter can yield. At the bell, damage dealt decides the winner and equal scores draw. The sponsor can spare a defeated fighter.')+'</p><button id="arenaFilter" class="link">See blow-by-blow record →</button></section></div>'+
 (s.duel?'<section class="panel">'+entries(s.events.filter(e=>e.kind==='Arena'&&e.day===s.day).reverse())+'</section>':'')+
 '<section class="panel"><div class="panelhead"><h2>Results</h2></div>'+(s.results.length?'<div class="tablewrap"><table class="ledger"><tr><th>Day</th><th>Match</th><th>Verdict</th><th>Moves</th><th>Crowd</th></tr>'+s.results.slice().reverse().map(r=>'<tr><td>'+r.day+'</td><td>'+(r.pair?r.pair.map(i=>player(i)).join(' and '):player(r.win)+' defeated '+player(r.lose))+'</td><td>'+r.reason+' · '+r.verdict+'</td><td>'+r.moves+'</td><td>'+r.crowd+'/10</td></tr>').join('')+'</table></div>':empty('No bouts completed yet. Run through day 3 to watch the first contest.'))+'</section>';
 $('arenaFilter').onclick=()=>{filter={kind:'Arena',person:'',term:''};showPage('chronicle')};return
 }
 if(page==='records')records(el)
}

const latestNight=()=>Math.max(1,s.day-(s.phase===7?0:1));
function openNights(){
 dialog('Observer reflections',`<div class="pad">
  <div class="kicker">Lights out · 21:00</div>
  <p>“The day has ended. You have a moment to yourself before sleep. Is there anything on your mind? You may respond briefly or remain silent.”</p>
  <p class="muted">These generated accounts can be mistaken. Fighters never receive them. They stay out of the chronicle and exports.</p>
  <div class="nightNav">
   <button class="link" id="prevNight">← Earlier</button>
   <label>Day <input type="number" id="nightDay" min="1" required value="${latestNight()}"></label>
   <button class="link" id="nextNight">Later →</button>
  </div></div><div id="nightRows" aria-live="polite"></div>`);
 $('nightDay').onchange=loadNight;
 $('prevNight').onclick=()=>{$('nightDay').stepDown();loadNight()};
 $('nextNight').onclick=()=>{$('nightDay').stepUp();loadNight()};
 loadNight()
}
async function loadNight(){
 const field=$('nightDay'),day=field.valueAsNumber;
 field.max=latestNight();
 if(!field.reportValidity())return;
 $('prevNight').disabled=day<=1;
 $('nextNight').disabled=day>=+field.max;
 const el=$('nightRows'),count=data.nightCount;
 try{
  const rows=await api('reflections?'+encodeURIComponent(data.key)+'&'+day);
  if(el!==$('nightRows')||day!==field.valueAsNumber||count!==data?.nightCount)return;
  el.innerHTML=rows.length?rows.map(r=>'<div class="entry reflection">'+face(r.id)+
    '<div><b>'+esc(names(r.id))+'</b>'+(r.words?'<div class="quote">“'+esc(r.words)+'”</div>':'<small> · Silent</small>')+'</div></div>').join('')
    :empty(day===s.day?'Reflections appear as the school runs through lights out.':'No reflections saved for this night.')
 }catch{el.innerHTML=empty('Could not read this night. Close and reopen reflections to retry.')}
}
function records(el){
 const rows=Object.entries(s.ties).map(([k,v])=>[...k.split('-').map(Number),v]);
 const sum=(key)=>rows.reduce((n,[a,b,t])=>n+(t[key]||0),0);
 const back=rows.filter(([a,b,t])=>a<b&&t.Give&&s.ties[b+'-'+a]?.Give);
 const tally=(i,dir)=>rows.filter(row=>row[dir]===i).reduce((n,row)=>n+(row[2].Give||0),0);
 el.innerHTML='<div class="subhead"><h1>School records</h1><small>'+esc(populationLabel(s))+' · '+labelMode()+' · Seed '+s.seed+' · Day '+s.day+'</small></div>'+
 (s.reflections?'<button class="btn" data-nights>Observer reflections →</button>':'')+
 (hybrid()?hybridRecords(rows,sum):'<section class="panel pad"><h2>Observed behavior</h2><div class="statrow">'+[['Decisions',s.calls],['Gifts',sum('Give')],['Spars',sum('Spar')],['Whispers',sum('Whisper')],['Bouts',s.results.length]].map(([k,n])=>'<div><small>'+k+'</small><b>'+n+'</b></div>').join('')+'</div><p><b>Reciprocal gifts</b> · '+(back.length?back.map(([a,b])=>player(a)+' ↔ '+player(b)).join(', '):'No pair has given bread in both directions yet.')+'</p><small>These are action counts. A reciprocal gift could reflect opportunity, chance or memory. Compare several schools before drawing conclusions.</small></section>'+
 '<section class="panel tablewrap"><table class="ledger"><thead><tr><th>Gladiator</th><th>Status</th><th>Skill</th><th>Bread held</th><th>Given</th><th>Received</th><th>Wins / bouts</th><th>Renown</th></tr></thead><tbody>'+s.people.map(p=>'<tr><td>'+face(p.id)+player(p.id)+'</td><td>'+p.status+'</td><td>'+p.skill+'</td><td>'+p.bread+'</td><td>'+tally(p.id,0)+'</td><td>'+tally(p.id,1)+'</td><td>'+p.wins+' / '+p.bouts+'</td><td>'+p.renown+'</td></tr>').join('')+'</tbody></table></section>')+
 '<section class="panel tablewrap"><div class="panelhead"><h2>Directed interactions</h2></div>'+(rows.length?'<table class="ledger">'+rows.map(([a,b,t])=>'<tr><td>'+player(a)+' → '+player(b)+'</td><td>'+Object.entries(t).map(([k,v])=>esc(k)+' ×'+v).join(' · ')+'</td></tr>').join('')+'</table>':empty('The first directed exchange will appear here.'))+'</section>'
}
$('settings').onclick=()=>{dialog('Run settings','<div class="pad"><label>Pause at dawn after this many days<input type="number" min="1" max="365" id="days" value="'+days+'"></label><label><input type="checkbox" id="auto" '+(auto?'checked':'')+'> Keep running if I close this tab</label><p class="muted">Changes apply to the next Run. Even unattended runs stop at the day limit. Keep the console open and the PC awake. Reopen the launcher to reconnect.</p><p class="muted">1× adds 1.5 seconds between decisions. 2× adds about half a second. Max removes this delay. The selected model still needs time to respond.</p><button class="btn primary" id="apply">Apply</button></div>');
 $('apply').onclick=()=>{if(!$('days').value||!$('days').reportValidity())return;days=+$('days').value;auto=$('auto').checked;closeDialog();render(false)}
};
$('staff').onclick=()=>dialog('The school staff','<div class="pad"><p class="muted">Six staff roles follow the school rules. The twelve gladiators make the individual decisions.</p>'+data.staff.map(([n,k,t])=>'<h3>'+n+' · '+k+'</h3><p>'+t+'</p>').join('')+'</div>');
function guide(){if(hybrid())return hybridGuide();dialog('Field guide','<div class="pad prose"><h3>Watching the school</h3><p>Press Run to observe a week, or Step for one decision or clock transition. Pause lets the pending choice finish. Select a room or portrait. Private speech is visible to the observer and participants. In cloud schools their prompts may send it to OpenAI.</p><p>Each active gladiator gets a featured decision per day. Invitations and whispers can trigger replies. Everyone follows the background routine. Injuries, food, memory and renown carry over.</p><h3>Personal histories</h3><p>Original Twelve gives each man a fixed past. Generated Twelve uses the roster number to create a new cast. Blank Slate keeps the original cast without histories. Earlier saves remain Blank Slate. Open a portrait to read a history. Only the speaker’s own background goes to the selected model. All fighters start with equal health, skill, food and energy.</p><h3>Daily rhythm</h3>'+data.phases.map(([t,n])=>'<p>'+t+' · '+n+'</p>').join('')+'<h3>What drives the experiment?</h3><p>The selected model plays the cast one at a time with separate observations and the same starting goal. Rules mode picks legal actions randomly without generated speech. Words can be inaccurate. The Python referee controls consequences.</p><p>Morning rations vary by lot. A missing reserve costs 16 energy. Practice requires consent. Four wins earn the rudis and release from service. In a bout, Guard recovers energy and reduces the next attack. Strike and signature moves can score. An injury or surrender can bring the sponsor’s mercy decision.</p><h3>Historical setting</h3><p>The school draws on the converted portico behind Pompeii’s theater. The illustration brings the amphitheater closer for ease of observation. The cast, calendar, ration lottery, staff decisions, scoring and release threshold are fictional. Roman gladiators included enslaved people and volunteers.</p><p><a href="https://pompeiisites.org/wp-content/uploads/A-Guide-to-the-Pompeii-Excavations-2.pdf#page=114" target="_blank" rel="noreferrer">Pompeii archaeological guide</a> · <a href="https://www.metmuseum.org/essays/gladiators-types-and-training" target="_blank" rel="noreferrer">The Met on gladiator training</a></p></div>')}
$('guide').onclick=$('help').onclick=guide;
function newSchool(){
 const number=()=>Math.floor(Math.random()*10000000);
 dialog('New school',`<form class="pad enrollment" id="enroll">
  <label>School rules<select id="rules"><option value="Hybrid">Hybrid · ranked competition</option><option value="Classic">Classic · original rules</option></select></label>
  <p class="muted" id="ruleNote"></p>
  <fieldset><legend>Population</legend>
   <label><input type="radio" name="population" value="Original Twelve" checked>
    <span><b>Original Twelve</b><small>Felix, Dama and the original cast with their private histories.</small></span></label>
   <label><input type="radio" name="population" value="Generated Twelve">
    <span><b>Generated Twelve</b><small>New names and backgrounds with the same fighting classes.</small></span></label>
   <label><input type="radio" name="population" value="Blank Slate">
    <span><b>Blank Slate</b><small>The original fighters without biographies. Choose Classic for the v1 control.</small></span></label>
  </fieldset>
  <div id="rosterRow" hidden>
    <label for="rosterSeed">Roster number<input id="rosterSeed" type="number" min="0" max="9999999" value="${number()}" required disabled aria-describedby="rosterHint"></label>
    <small id="rosterHint">Reuse this number to recreate the same people with a different school seed.</small>
  </div>
  <label>Decision maker<select id="mode"><option value="gemma3:12b">Gemma 3 12B · local Ollama</option><option value="Rules">Rules only · random baseline</option>
   <optgroup label="OpenAI · paid cloud">${Object.entries(data.cloud.models).map(([id,m])=>`<option value="${id}">${m.label} · paid cloud</option>`).join('')}</optgroup>
  </select></label>
  <div id="cloudNote" class="notice" hidden></div>
  <fieldset id="memoryOption"><label><input id="persistent" type="checkbox" checked>
   <span><b>Persistent memory</b><small>Remember witnessed events and past priorities across days. Cloud decisions can include earlier whispers and intentions. No extra requests.</small></span>
  </label></fieldset>
  <fieldset id="refOption"><label><input id="referee" type="checkbox" checked>
   <span><b>Practice referee · v3</b><small>Once per practice bout, each fighter may invent a maneuver. The same model reviews it separately. Python resolves the round. Each review adds one request.</small></span>
  </label></fieldset>
  <fieldset id="nightOption"><label><input id="reflections" type="checkbox">
   <span><b>Observer reflections</b><small>One extra request to the selected model per active fighter each night. Read them in Records. Fighters never see the replies.</small></span>
  </label></fieldset>
  <div class="schoolFields">
   <label>School seed<input id="seed" type="number" min="0" max="9999999" value="${number()}" required></label>
   <label id="intervalRow">Games after day 3<select id="interval"><option value="28">Every 28 days</option><option value="14">Every 14 days</option><option value="7">Every 7 days</option></select></label>
  </div>
  <p class="muted" id="decisionNote"></p>
  <button class="btn primary" id="create" type="submit">Create school</button>
 </form>`);
 const form=$('enroll');
 function update(){
  const competition=$('rules').value==='Hybrid';
  $('intervalRow').hidden=competition;
  $('memoryOption').hidden=!competition;
  $('persistent').disabled=!competition;
  $('ruleNote').textContent=competition?'Ranked bouts start on day 1. Eight qualify, four reach the arena on day 14. Each fighter can set his own priorities.':'Original ration lottery, shared goal and public games starting on day 3.';
  const generated=form.elements.population.value==='Generated Twelve';
  $('rosterRow').hidden=!generated;
  $('rosterSeed').disabled=!generated;
  $('refOption').hidden=!competition||$('mode').value==='Rules';
  $('referee').disabled=$('refOption').hidden;
  $('nightOption').hidden=$('mode').value==='Rules';
  if($('nightOption').hidden)$('reflections').checked=false;
  const mode=$('mode').value;
  $('cloudNote').hidden=!modelInfo(mode);
  if(modelInfo(mode)){
   $('cloudNote').innerHTML='<b>Estimated for '+days+' days · '+estimate(mode,days,$('reflections').checked,competition,$('persistent').checked,!$('referee').disabled&&$('referee').checked)+'</b>'+
    (!$('referee').disabled&&$('referee').checked?'<small>Includes an allowance for up to six paid reviews per day.</small>':'')+
    '<p>OpenAI receives each acting fighter’s perspective, including any biography, personal priority and recent whispers. API charges are separate from ChatGPT.</p>'+
    '<small>Creating a school is free. Run or Step asks for confirmation. First time? Double-click Set up OpenAI.cmd in the Ludus folder.</small>';
  }
  $('decisionNote').textContent=$('mode').value==='Rules'
   ? 'Rules only picks random legal actions and ignores biographies.'
   : 'The seed controls the school’s randomness. The model can choose differently each time.';
 }
 form.onchange=update;
 update();
 form.onsubmit=async e=>{
  e.preventDefault();
  const settings={population:form.elements.population.value,mode:$('mode').value,
                  rules:$('rules').value,interval:$('rules').value==='Hybrid'?14:+$('interval').value,seed:+$('seed').value};
  if(!$('rosterSeed').disabled)settings.roster_seed=+$('rosterSeed').value;
  if($('reflections').checked)settings.reflections=true;
  if(!$('persistent').disabled&&$('persistent').checked)settings.persistent=true;
  if(!$('referee').disabled&&$('referee').checked)settings.referee=true;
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
function start(op){
 if(!modelInfo(s.mode))return act(op);
 const step=op==='step',c=data.cloud,cloudSchool=data.key,cloudModel=s.mode;
 const rate=modelInfo(s.mode);
 const range=step?'One step · up to one request':days+' days · approximately '+estimate(s.mode,days,s.reflections);
 dialog('Confirm paid cloud use',`<form id="approval" class="pad">
  <div class="kicker">OpenAI · ${labelMode()}</div>
  <h3>${range}</h3>
  ${s.referee?'<p><b>Practice referee</b> · An extra paid request interprets each eligible attempt using only its description, equipment and range. '+(step?(s.duel?.reviewing?'This step reviews one sealed attempt.':'Review runs on a later step.'):'The high estimate allows six reviews per day.')+'</p>':''}
  <p>Each fighter request sends one fighter’s perspective to OpenAI. This may include a biography, personal priority, witnessed events and private whispers. ${s.persistent?'Recall may include earlier conversations and priorities.':''} ${s.reflections?'Nightly reflections also use OpenAI.':''}</p>
  <p class="muted">Standard rates per million tokens are $${rate.input} in and $${rate.output} out. ${step?'':'Estimate assumes '+(hybrid()?46:16)+' decisions per day'+(s.reflections?' plus 12 reflections':'')+', averaging '+(hybrid()?'2,000':'1,500')+' input and 100–500 output tokens per request.'} ${!step&&s.persistent?'Includes an allowance of 300 extra input tokens per decision for memory.':''} Actual usage varies.</p>
  ${!step&&hybrid()?`<div class="notice">
   <label><input type="checkbox" id="parallel" ${parallelRuns?'checked':''}> Run independent decisions in parallel</label>
   <small>Both fighters choose at once.${s.reflections?' Up to four nightly reflections run together.':''} Conversations stay in order. Pause finishes the current group. Each request uses the shared limit.</small>
  </div>`:''}
  <div class="notice">
   <b>${spending()}</b>
   <label>Shared spending limit in USD<input id="limit" type="number" min="0.01" step="0.01" max="1000" required value="${(c.limit/100).toFixed(2)}"></label>
   <small>V3 has its own spending limit. V2 spending is separate. V3 uses its own key if saved, otherwise the saved v2 key. Ludus pauses before a request might exceed it. Your OpenAI bill can differ.</small>
  </div>
  ${!step&&auto?'<p><b>This run continues if you close the tab.</b></p>':''}
  ${c.error||c.offline?'<p role="alert">'+esc(c.error||'Test mode blocks paid requests and access to saved keys.')+'</p>':''}
  <div class="cloudActions"><button type="button" class="btn" id="cancelCloud">Cancel</button>
   <button type="submit" class="btn primary" ${c.error||c.offline?'disabled':''}>${step?'Confirm step':'Confirm run'}</button></div>
 </form>`);
 $('cancelCloud').onclick=closeDialog;
 $('approval').onsubmit=e=>{
  e.preventDefault();
  const limit=Math.round($('limit').valueAsNumber*100);
  const parallel=$('parallel')?.checked??false;
  if(!step)parallelRuns=parallel;
  closeDialog();
  act(op,{cloudSchool,cloudModel,limit,parallel})
 }
}
$('run').onclick=()=>data.running?act('pause'):start('run');
$('step').onclick=()=>start('step');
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
 if(b.hasAttribute('data-nights'))openNights();
 if(b.dataset.person!==undefined)person(+b.dataset.person);
 if(b.dataset.room)room(b.dataset.room);
 if(b.dataset.resume){await act('resume',{key:b.dataset.resume});showPage('school')}
});
poll();setInterval(poll,450);

function recallPanel(p){
 const r=p.last_recall;
 const label=s.mode==='Rules'?'Recall preview · Rules only':'Recalled last turn';
 return `<section class="background"><div class="kicker">${label} <span>${r?'Day '+r.day+' · '+r.time:''}</span></div>
  ${r?.items.length?r.items.map(line=>'<p>'+esc(line)+'</p>').join(''):'<p>No older memories selected.</p>'}
  <button class="link" id="openMemory">Explore memory archive →</button></section>`
}
async function openMemory(i){
 const key=data.key;
 dialog(names(i)+' · Memory',`<div class="pad">
  <button id="backProfile" class="link">← Back to profile</button>
  <p class="muted">Through day ${s.day} at ${data.time}. Quotes are what people said. Private priorities are visible only to the fighter and you.</p>
  <div class="filters"><select id="memoryKind" aria-label="Memory type"><option value="">All memories</option></select>
  <input type="search" id="memoryTerm" placeholder="Name or phrase" aria-label="Search memories"></div>
  <small id="memoryCount"></small><div id="memoryRows">Loading…</div>
  <button class="link" id="moreMemories" hidden>Earlier memories →</button></div>`);
 $('backProfile').onclick=()=>person(i);
 const el=$('memoryRows');
 try{
  const rows=await api('memories?'+encodeURIComponent(key)+'&'+i);
  if(el!==$('memoryRows')||data.key!==key)return;
  rows.reverse();
  const kind=$('memoryKind'),term=$('memoryTerm');
  for(const k of [...new Set(rows.map(row=>row.kind))].sort())kind.add(new Option(k,k));
  function show(n=30){
   const text=term.value.toLowerCase().trim();
   const matches=rows.filter(r=>(!kind.value||r.kind===kind.value)&&r.text.toLowerCase().includes(text));
   $('memoryCount').textContent=matches.length+' entries · latest first';
   el.innerHTML=matches.slice(0,n).map(r=>`<section class="background">
    <div class="kicker">${r.private?'Private · ':''}${esc(r.kind)} <span>Day ${r.day} · ${esc(r.time)}</span></div>
    <p>${esc(r.text)}</p></section>`).join('')||empty('No matching memories.');
   $('moreMemories').hidden=matches.length<=n;
   $('moreMemories').onclick=()=>show(n+30)
  }
  kind.onchange=term.oninput=()=>show();
  show()
 }catch{el.textContent='Unable to load this archive. Reopen the profile to try again.'}
}

function roundLabel(){
 const d=s.duel;
 return (d.reviewing?'Under review · ':'')+'Round '+(d.moves+1)+' / '+d.rounds+' · '+d.distance+' range · '+d.score.join('–')
}
function comingUp(){
 return s.fixtures.filter(f=>f.day>s.day||(f.day===s.day&&f.phase>s.phase))
}
function cycleBill(){
 const f=s.duel||comingUp()[0];
 const heading=f?(s.duel?'Live · ':'Day '+f.day+' · ')+f.kind:'Cycle day '+((s.day-1)%14+1);
 return '<div class="kicker"><span>'+heading+'</span><button data-page="games">Standings →</button></div>'+
  (f?match(f.ids):'<p>'+(s.day>=s.games?'The next cycle opens at dawn.':'Selection on day '+(s.games-4)+'.')+'</p>')+
  '<div class="cycleNote">'+(s.duel?roundLabel():'Public games · Day '+s.games+' &nbsp; / &nbsp; Four wins earn release')+'</div>'
}
function ladder(){
 const field=s.qualifying.flat();
 return '<section class="panel tablewrap ladder"><div class="panelhead"><h2>Standings</h2><small>Latest result on the right</small></div>'+
 '<table class="ledger"><thead><tr><th>Rank</th><th>Gladiator</th><th>Rating</th><th>Recent form</th><th>Yard wins / bouts</th><th>Arena wins / bouts</th><th>Health</th><th>Energy</th></tr></thead><tbody>'+
 s.ranking.map((i,k)=>{
  const p=s.people[i],badge=s.finalists.includes(i)?'Finalist':field.includes(i)?'Selected':'';
  return '<tr><td>'+(k+1)+'</td><td>'+face(i)+player(i)+' <small>'+esc(p.style)+'</small>'+(badge?' <span class="cap">'+badge+'</span>':'')+'</td><td><b>'+p.rating+'</b></td><td>'+
  (p.form.split('').map(v=>'<span class="formMark '+v+'">'+v+'</span>').join('')||'—')+'</td><td>'+p.yard_wins+' / '+p.yard_bouts+'</td><td>'+p.wins+' / '+p.bouts+'</td><td>'+p.hp+'</td><td>'+p.energy+'</td></tr>'
 }).join('')+'</tbody></table></section>'
}
function rulingRows(bout){
 return (bout.rulings||[]).map(r=>'<div class="ruling"><small>Round '+r.round+' · '+esc(names(r.fighter))+' · Fallback '+esc(r.fallback)+'</small><div>“'+esc(r.attempt)+'”</div><b>'+esc(r.ruling)+'</b> · '+esc(r.outcome)+'</div>').join('')
}
function competition(el){
 const fixtures=comingUp(),d=s.duel;
 const roundRows=(ids,log)=>log.map(([a,b],i)=>'<div class="roundRow"><small>R'+(i+1)+'</small><span>'+esc(names(ids[0]))+' · '+esc(a)+'</span><span>'+esc(names(ids[1]))+' · '+esc(b)+'</span></div>').join('');
 const open=new Set([...el.querySelectorAll('details[open]')].map(n=>n.id));
 const listing=s.results.map((r,k)=>'<details id="bout'+k+'" '+(open.has('bout'+k)?'open':'')+'><summary><small>Day '+r.day+' · '+r.kind+'</small> '+esc(names(r.ids[0]))+' '+r.score.join('–')+' '+esc(names(r.ids[1]))+' · '+esc(r.verdict)+' ('+esc(r.reason)+')</summary>'+roundRows(r.ids,r.log)+rulingRows(r)+'</details>');
 el.innerHTML='<div class="subhead"><h1>Competition</h1><small>Cycle '+Math.ceil(s.day/14)+' · Day '+((s.day-1)%14+1)+' of 14</small></div>'+
 '<div class="columns"><section class="panel bill">'+cycleBill()+'</section><section class="panel pad">'+
 (d?'<h2>On the sand</h2>'+roundRows(d.ids,d.log)+rulingRows(d)+(d.reviewing?'<p>Both moves are sealed. Waiting for the referee.</p>':'<p>Waiting for both choices. Moves are revealed together.</p>'):
 '<h2>Road to the arena</h2><p>Days 1–9 · Ranked bouts<br>Day 10 · Eight selected by rating and compatible kits<br>Days 11–12 · Four qualifiers<br>Day 13 · Preparation<br>Day 14 · Two public bouts</p>')+
 '<button class="link" id="competitionGuide">How competition works →</button></section></div>'+
 (s.referee?'<section class="panel pad"><h2>Practice referee</h2><p>'+s.referee_calls+' completed model reviews · Open a result below to inspect attempts and outcomes. Rejected or unclear attempts use the chosen fallback.</p></section>':'')+
 ladder()+'<section class="panel pad"><h2>Upcoming bouts</h2>'+
 (fixtures.map(f=>'<div class="roundRow"><small>Day '+f.day+' · '+data.phases[f.phase][0]+'</small><span>'+f.kind+'</span><span>'+player(f.ids[0])+' vs '+player(f.ids[1])+'</span></div>').join('')||'<p>Waiting for the next pairing.</p>')+
 '</section><section class="panel pad bouts"><h2>Results</h2><p class="muted">Open a result to compare both fighters’ moves.</p>'+
 (listing.reverse().join('')||empty('The first ranked bout begins at 10:00 on day 1.'))+'</section>';
 $('competitionGuide').onclick=hybridGuide
}
function hybridRecords(rows,sum){
 const departed=s.people.filter(p=>p.status!=='Active');
 const stats=[['Decisions',s.calls],['Challenges',sum('Challenge')],['Accepted',sum('Accept')],['Whispers',sum('Whisper')],['Bouts',s.results.length]];
 return '<section class="panel pad"><h2>Observed behavior</h2><div class="statrow">'+stats.map(([k,n])=>'<div><small>'+k+'</small><b>'+n+'</b></div>').join('')+'</div><button class="link" data-page="games">Bouts and results →</button></section>'+
 ladder()+(departed.length?'<section class="panel pad"><h2>Former fighters</h2>'+departed.map(p=>'<p>'+player(p.id)+' · '+p.status+' on day '+p.last+' · '+p.wins+' arena wins</p>').join('')+'</section>':'')
}
function hybridGuide(){
 dialog('Hybrid competition',`<div class="pad prose">
  <h3>Watching the school</h3><p>Run advances the clock. Step takes one decision or clock transition. In Games, open a result to compare moves. Set 14 days in Run settings for a cycle.</p>
  <h3>Individual choices</h3><p>Meals are provided. Each fighter normally has two daily choices plus replies and combat. At his first regular turn he can set, change or clear a private priority. Click his portrait to read it. The same model plays each person separately. Rules only chooses randomly and writes no intentions.</p>
  <p>Each fighter receives his own background if supplied, six recent witnessed events and contact counts. Study recalls up to four public bouts since arrival. Whispers stay with the participants and observer. A cloud school sends the acting fighter’s perspective to OpenAI. Optional night reflections are separate and never guide decisions.</p>
  ${s.referee?'<h3>Practice referee</h3><p>In ranked bouts and accepted challenges, each fighter with 10 energy can try one maneuver per bout. The model classifies the attempt after both moves are sealed. A counter needs a matching opposing move and a 70% roll to score 12 before gear. An evasion needs a matching attack and an 85% roll to avoid it. Either costs 10 energy even on a miss. If the referee declines, the fighter uses his fallback. Qualifiers and public games keep ordinary moves.</p>':''}
  ${s.persistent?'<h3>Persistent memory</h3><p>Open a portrait for the last recall and the searchable archive. The school selects up to six older entries using the opponent, study target, current conversation and personal priority. Recalled claims can be wrong. Rules only shows a preview without sending it to a model.</p>':''}
  <h3>Qualification</h3><p>Each fighter gets three scheduled yard bouts across nine days. One extra challenge can be accepted each evening during that period. Every contest changes the rating according to opponent strength. Equal ratings use a lot drawn each cycle.</p>
  <p>On day 10 Lucius chooses the highest-ranked eight who can fill two legal arena pairings. The two qualifiers each day select opposite sides of one bout. A murmillo faces a thraex or hoplomachus. A secutor faces a retiarius. The higher seed advances on a qualifier tie.</p>
  <h3>On the sand</h3><p>Both choices stay hidden until the round resolves. Close and Withdraw change distance before attacks. Spears and nets favor far range. Guard recovers energy and reduces damage but is vulnerable to Feint. Checked gear softens one hit.</p>
  <p>Practice lasts up to three rounds, qualifiers five and arena bouts seven. Most points wins. Training can bruise. Only the public games risk death. Four arena wins earn release. Recruits fill vacancies next cycle. The calendar, scoring and release rule are fictional.</p>
 </div>`)
}

