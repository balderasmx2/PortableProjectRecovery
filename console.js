(()=>{
const el=id=>document.getElementById(id),landing=el('landing'),tab=new URLSearchParams(location.search).get('tab')||'home';
if(tab==='home'){
 landing.className='consoleHome';
 landing.innerHTML=`<div class="intro"><div class="label">RECOVERY CONSOLE &nbsp; / &nbsp; ON DEVICE</div><h1>What do you want to <strong>recover?</strong></h1><p>Turn finished files into editable assets. Perplexity Local inspects the evidence and records what still needs a human decision.</p></div>
 <div class="spotlight"><div><small>TRY THE WORKFLOW &nbsp; / &nbsp; SAMPLE POSTER</small><h2>The price changed. The PSD is gone.</h2><p>Start with a flat PNG. Ask Perplexity to replace $999 with $799 and check every pixel outside the price.</p><a href="?tab=art&sample=1">Open sample poster ↗</a></div><div class="priceDemo" aria-hidden="true"><span>SUMMIT &nbsp; / &nbsp; 07</span><del>$999</del><strong>$799</strong></div></div>
 <div class="channels"><b>Design &amp; publishing</b><small>PDF &nbsp; PSD &nbsp; PSB &nbsp; AI &nbsp; IMAGE</small></div><div class="shelves" id="designShelf"></div>
 <div class="channels"><b>Video &amp; sound</b><small>PICTURE &nbsp; AUDIO &nbsp; TIMELINE</small></div><div class="shelves" id="mediaShelf"></div>
 <div class="lastJobs"><div class="channels"><b>Recent work</b><small>LOCAL CASES</small></div><div id="jobs"></div></div>`;
 const pictures=[
 '<rect x="20" y="10" width="56" height="64" rx="4"/><path d="M29 60h30M29 66h18M87 15h27M87 23h18M87 67h23"/><rect x="41" y="27" width="16" height="25" rx="4"/><path d="M44 26v-6h10v6M85 37h31v18H85z"/>',
 '<path d="M66 24Q44 11 14 18v48q30-6 52 6 22-12 52-6V18Q88 11 66 24v48M24 30l29 3M24 40l29 3M24 50l21 2M78 33l26-3M78 43l26-3M78 53l15-2"/>',
 '<path d="M16 16v54h83V16zM8 24h16M8 61h16M90 8v16M90 62v15M31 33h43M31 45h21M31 55h13"/><circle cx="95" cy="53" r="18"/><path d="M86 52l6 6 12-13"/>',
 '<path d="M65 8l47 20-47 20-47-20zM18 42l47 20 47-20M18 56l47 20 47-20M54 27h22M65 20v15"/>',
 '<rect x="16" y="15" width="100" height="54" rx="6"/><path d="M16 27h100M16 57h100M30 16v10M46 16v10M63 16v10M80 16v10M96 16v10M53 34l22 8-22 8z"/>',
 Array.from({length:23},(_,i)=>{const h=3+25*Math.pow(Math.sin(i*.48),2)*Math.abs(Math.cos(i*1.03));return '<path d="M'+(12+i*5)+' '+(42-h)+'v'+(2*h)+'"/>'}).join(''),
 '<path d="M14 17h26v12H14zM45 17h61v12H45zM14 36h100v12H14zM28 55h86v12H28zM73 7v69M68 7h10"/>',
 '<rect x="27" y="9" width="20" height="38" rx="10"/><path d="M20 35q0 19 17 19t17-19M37 54v13M23 67h28M68 23h42M68 35h30M68 47h42M68 59h23"/>'
 ];
 const actions=[
 ['Product catalog','Extract photos, product copy and SKU prices. Find conflicting amounts.','catalog','Catalog PDF','catalogSample'],
 ['Books & reports','Recover page text and headings. Flag repeated pages and reading-order risks.','books','Book PDF','bookSample'],
 ['Print QC','Check spelling, prices, fonts, bleed and margins. Compare revisions.','print','Marked PDF','pressDemo'],
 ['Layers & copy','Inspect PSD layers and OCR. Preview one requested text change.','art','Artwork','poster'],
 ['Cuts & graphics','Split a master into shots or match rushes and rebuild moving titles.','motion','Picture','demo'],
 ['Audio restoration','Separate voice, music and effects. Audition cues or export a mix.','audio','AI stems'],
 ['Editable timeline','Assemble detected cuts and stereo stems for Premiere Pro or Resolve.','timeline','XML + WAV'],
 ['Documentary','Search interviews, compare takes and build a timed paper edit.','doc','Transcript']
 ];
 actions.forEach(([name,desc,to,format,sample],i)=>{
 const card=document.createElement('article');
 card.innerHTML='<div class="stamp"><svg aria-hidden="true" viewBox="0 0 132 84">'+pictures[i]+'</svg><small>'+format+'</small></div><h3>'+name+'</h3><p>'+desc+'</p><div><a href="'+(to==='timeline'?'timeline/Review.html':'?tab='+to)+'">Open ↗</a>'+(sample?'<button>Try sample</button>':'')+'</div>';
 if(sample)card.querySelector('button').onclick=()=>location.href='?tab='+to+'&sample=1';
 el(i<4?'designShelf':'mediaShelf').append(card)
 });
 fetch('studio-history').then(r=>r.json()).then(rows=>{
 for(const row of rows){
  const a=document.createElement('a');a.href='./#'+row.id;
  for(const value of [row.kind.toUpperCase(),row.name,row.review?'Review saved':'Awaiting review']){const t=document.createElement('span');t.textContent=value;a.append(t)}
  el('jobs').append(a)
 }
 }).catch(()=>el('jobs').textContent='Use Recent projects to reopen an earlier case.');
}
// A submitted import pins only its own completed case. Reopening history requires an explicit choice.
const bar=el('sendBar'),pin=document.createElement('button'),copy=document.createElement('button'),log=document.createElement('div'),save=document.createElement('a');
pin.textContent='Connect this case to MCP';copy.textContent='Copy task';save.textContent='Review JSON ↓';save.download='Review.json';log.id='mcpLog';
bar.prepend(pin);bar.append(copy,save,log);
for(const item of [pin,copy,save,log])item.hidden=true;
let activeTask='';
async function connect(k){
 const res=await fetch('studio-pin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({case_id:k})});
 const body=await res.json();if(!res.ok)throw Error(body.error);
}
pin.onclick=async()=>{try{await connect(key);clearTimeout(timer);refresh()}catch(e){log.textContent=e.message}};
copy.onclick=async()=>{
 try{await navigator.clipboard.writeText(activeTask());copy.textContent='Copied';setTimeout(()=>copy.textContent='Copy task',1600)}
 catch{let t=el('copyManual');if(!t){t=document.createElement('textarea');t.id='copyManual';t.readOnly=true;bar.append(t)}t.value=activeTask();t.select()}
};
window.consoleStatus=async(s,k)=>{
 const info=s.studio;
 if(!info){pin.hidden=copy.hidden=log.hidden=save.hidden=true;return}
 if(window.newStudioCase===k){window.newStudioCase='';try{await connect(k);info.pinned=true}catch(e){el('status').textContent=e.message}}
 if(k!==key)return;
 activeTask=()=>s.task+(s.mode==='documentary'&&el('briefGoal')?.value.trim()?' Editor goal: '+el('briefGoal').value.trim():'');
 const ready=info.pinned&&!s.review;
 el('agent').hidden=copy.hidden=el('instructions').hidden=!ready;
 pin.hidden=info.pinned||!!s.review;save.hidden=!s.review;save.href=k+'/recommendation.json';
 log.hidden=false;log.textContent=(s.review?'REVIEW SAVED':info.pinned?'STAGED FOR MCP':'LOCAL ONLY')+'   /   '+info.kind.toUpperCase()+'   ·   '+info.inspected+' of '+info.total+' inspected   ·   '+info.calls+' MCP calls'+(info.last?'   /   '+info.last:'');
 if(info.steps?.length){
  const flow=document.createElement('div');flow.className='traceLine';
  for(const step of info.steps){const mark=document.createElement('span');mark.textContent=({brief:'Read brief',inspect:'Inspect evidence',proof:'Generate proof',advise:'Save review',find:'Search',measure:'Measure',select:'Select',text:'Read page'})[step]||step;flow.append(mark)}
  log.append(flow)
 }
 if(s.proof){const badge=document.createElement('div');badge.className='proofBadge';badge.textContent=s.proof.changed_pixels.toLocaleString('en-US')+' pixels changed inside   /   '+s.proof.outside_changed+' outside   ·   RGB proof';log.append(badge)}
 el('agent').ondragstart=e=>e.dataTransfer.setData('text/plain',activeTask());
 el('instructions').textContent='Drop into Perplexity Local and send. Results appear here.';
};
if(!location.hash&&new URLSearchParams(location.search).get('sample')==='1'){
 history.replaceState(null,'','?tab='+tab);
 const demo={catalog:'catalogSample',books:'bookSample',art:'poster',motion:'demo',print:'pressDemo'}[tab];
 if(demo)el(demo).click();
}
})();
