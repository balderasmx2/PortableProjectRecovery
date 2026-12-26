(()=>{
 const q=new URLSearchParams(location.search),live=location.pathname.endsWith('/live');
 const tab=live?'cuts':q.get('tab')||'home';
 const bar=document.createElement('div');bar.id='workspace';
 const tabs={home:'Studio',timeline:'Editable timeline',cuts:'Cut review',audio:'AI stems',motion:'Cuts + graphics',art:'Artwork',print:'Print QC',catalog:'Catalogs',books:'Books',doc:'Documentary'};
 for(const [id,label] of Object.entries(tabs)){
  const a=document.createElement('a');a.textContent=label;a.href=id==='timeline'?'timeline/Review.html':id==='cuts'?'live':'./?tab='+id;
  if(id===tab)a.setAttribute('aria-current','page');
  bar.append(a);
 }
 document.querySelector('header').after(bar);
 if(live)return;
 const node=id=>document.getElementById(id);
 const groups={doc:node('docPick').closest('.controls').parentNode,art:node('artForm'),books:node('pub'),print:node('press')};
 const audio=document.createElement('div');audio.id='audioForm';
 const first=node('archivePick').parentNode;first.before(audio);
 while(audio.nextElementSibling&&audio.nextElementSibling!==groups.print)audio.append(audio.nextElementSibling);
 groups.audio=audio;
 const motion=document.createElement('div');
 for(const id of ['demo','pick','split'])motion.append(node(id));
 const hint=document.createElement('p');hint.textContent='Choose one master for shot detection, or match a master with 1–12 original clips of matching rate and dimensions. Exports include XML and compositing scripts.';motion.prepend(hint);groups.motion=motion;
 groups.catalog=groups.books;
 if(tab==='books'||tab==='catalog')node((tab==='books'?'catalog':'book')+'Pick').parentElement.hidden=true;
 if(groups[tab]){
  const landing=node('landing'), group=groups[tab];
  landing.classList.add('specialty');landing.replaceChildren(group);
  const h=document.createElement('div');h.className='label';h.textContent='PROJECT RECOVERY  /  '+tabs[tab].toUpperCase();group.prepend(h);
 }
 if(tab!=='audio')return;
 const card=document.createElement('section');card.id='staged';
 card.innerHTML='<div class="label">PERPLEXITY LOCAL · STAGED MASTER</div><h2></h2><p></p><progress max="10" hidden></progress><div class="controls"><select id="stageMode" aria-label="Method for next source"><option value="archive">TIGER + Kim Vocal 2</option><option value="tiger">TIGER only</option></select><button id="stageMix">Choose source for MCP</button></div><small>Dialogue · Music · Effects · M&amp;E · Residual</small>';
 audio.prepend(card);
 const title=card.querySelector('h2'),desc=card.querySelector('p'),meter=card.querySelector('progress');
 let last='',busy=false;
 node('stageMix').onclick=async()=>{
  busy=true;
  try{
   const res=await fetch('stage-mix',{method:'POST',body:JSON.stringify({mode:node('stageMode').value})}),s=await res.json();
   if(!res.ok)throw Error(s.error);last='';
  }catch(e){node('status').textContent=e.message}finally{busy=false}
 };
 async function watch(){
  try{
   if(location.hash||busy)return;
   const res=await fetch('stem-state'),s=await res.json();
   if(!res.ok)throw Error(s.error);
   title.textContent=s.name||'Choose a local movie or mix';
   desc.textContent=(s.pipeline?s.pipeline+' · ':'')+(s.progress||'Ask Perplexity Local to start ai_stems. The mixer opens automatically. Up to 60 seconds.');
   const match=s.progress?.match(/segment (\d+) \/ (\d+)/);
   meter.hidden=!match;
   if(match){meter.max=+match[2];meter.value=+match[1]}
   node('stageMode').disabled=node('stageMix').disabled=s.status==='running';
   if(s.status==='ready'&&last===s.case_id)desc.textContent='Previous results are saved. Select a source to stage another pass.';
   if(s.case_id&&s.status==='ready'&&last!==s.case_id&&!location.hash){last=s.case_id;location.hash=s.case_id}
  }catch(e){desc.textContent=e.message}finally{setTimeout(watch,2000)}
 }
 watch()
})();
