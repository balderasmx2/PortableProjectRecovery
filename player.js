let frame=0,playing=false,loop=false,clock=0,origin=0,cache=new Map(),ctx,buffer,node,audible=false,active=0,epoch=0;
function bounds(){
 const f=data.cuts[active].start,span=Math.round(data.fps);
 return loop?[Math.max(0,f-span),Math.min(data.count,f+span)]:[0,data.count]
}
function preload(n){
 if(!cache.has(n)){
  const im=new Image(); im.src=data.key+'/frame-'+n+'.jpg';
  cache.set(n,im);
  if(cache.size>90)cache.delete(cache.keys().next().value)
 }
 return cache.get(n)
}
function paint(n){
 frame=Math.max(0,Math.min(data.count-1,n));$('range').value=frame;text('frame','F'+frame);$('frame').title='Source frame. Decisions apply to '+data.cuts[active].id;
 if(!data.preview.ready)return;
 const im=preload(frame);
 $('monitor').src=im.src;
 for(let i=1;i<=10&&frame+i<data.count;i++)preload(frame+i)
}
function stop(){
 playing=false;epoch++;if(node){node.stop();node=null}text('play','▶ Play')
}
function play(){
 if(playing){stop();return}
 if(!data?.preview.ready)return;
 const [a,b]=bounds();
 if(frame<a||frame>=b-1)paint(a);
 playing=true;text('play','Ⅱ Pause');origin=frame;clock=performance.now();
 const id=++epoch;
 if(audible&&buffer&&ctx.state==='running'){
  node=ctx.createBufferSource();node.buffer=buffer;node.connect(ctx.destination);
  node.loop=loop;node.loopStart=a/data.fps;node.loopEnd=b/data.fps;
  clock=ctx.currentTime;node.start(0,origin/data.fps)
 }
 function tick(){
  if(!playing||epoch!==id)return;
  const t=node?ctx.currentTime-clock:(performance.now()-clock)/1000;
  let n=origin+Math.floor(t*data.fps);
  if(n>=b){if(!loop){paint(b-1);stop();return}n=a+(n-a)%(b-a)}
  if(n!==frame)paint(n);requestAnimationFrame(tick)
 }
 tick()
}
$('opening').onclick=()=>show(0);
function jump(i){
 stop();active=i;$('trims').hidden=true;text('feedback','');editor();
 paint(loop?bounds()[0]:data.cuts[i].start)
}
function editor(){
 const c=data.cuts[active],e=data.edits[c.id];
 text('clip','Editing '+c.id+'   ·   F'+c.start+'–'+(c.end-1));
 for(const name of ['keep','trim','flag'])$(name).classList.toggle('active',name===e?.action);
 text('saved',e?e.action.toUpperCase()+(e.action==='trim'?' −'+(e.head+e.tail)+'f':''):'Undecided');
 for(const [j,b] of [...$('strip').children].entries()){
  const edit=data.edits[data.cuts[j+1].id];if(edit)b.dataset.edit=edit.action;else delete b.dataset.edit
 }
 const total=data.count-Object.values(data.edits).reduce((v,x)=>v+x.head+x.tail,0);
 text('mode',data.preview.ready?'SOURCE  /  EDIT '+total+'f':data.preview.error||'Preparing preview…')
}
function syncPlayer(same,focus){
 const ok=data.preview.ready;
 for(const id of ['play','minus','plus','range','loop'])$(id).disabled=!ok;
 $('audio').disabled=!data.preview.audio;$('range').max=data.count-1;
 if(!same){
  stop();loop=false;$('loop').classList.remove('active');$('audio').classList.remove('active');cache.clear();buffer=null;audible=false;text('audio','Sound off');$('monitor').removeAttribute('src');
  jump(data.cuts.length>1?focus:0)
 }else{editor();if(!playing)paint(frame)}
}
$('audio').onclick=async()=>{
 const k=data.key;stop();
 try{
  ctx=ctx||new AudioContext();await ctx.resume();
  if(!buffer){
   const res=await fetch(k+'/sound.wav');const pcm=await ctx.decodeAudioData(await res.arrayBuffer());
   if(k!==data?.key)return;buffer=pcm
  }
  audible=!audible;text('audio',audible?'Sound on':'Sound off');$('audio').classList.toggle('active',audible)
 }catch(e){text('feedback','Audio unavailable. Check original sound separately.')}
}
$('range').oninput=()=>{stop();paint(+$('range').value)};
$('loop').onclick=()=>{stop();loop=!loop;$('loop').classList.toggle('active',loop);if(loop){paint(bounds()[0]);play()}};
$('play').onclick=play;
function step(n){stop();paint(frame+n)}
$('minus').onclick=()=>step(-1);$('plus').onclick=()=>step(1);
document.onkeydown=e=>{
 if(!data||e.target.tagName==='INPUT')return;
 if(e.code==='Space'){e.preventDefault();play()}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const dir=e.key==='ArrowLeft'?-1:1;if(e.shiftKey)show(selected+dir);else step(dir)}
};
$('trim').onclick=()=>{
 stop();const c=data.cuts[active],e=data.edits[c.id];$('trims').hidden=!$('trims').hidden;
 $('head').value=e?.head||0;$('tail').value=e?.tail||0;
 text('hint','Frames to remove from '+c.id+' · '+(c.end-c.start)+'f total. Full length removes the segment.')
};
async function decide(action){
 stop();const c=data.cuts[active],key=data.key;
 const head=action==='trim'?+$('head').value:0,tail=action==='trim'?+$('tail').value:0;
 if(action==='trim'&&head+tail===c.end-c.start&&!confirm('Remove all '+(head+tail)+' frames of '+c.id+' from the editor XML?'))return;
 try{
 const res=await fetch('decision',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({key,event:c.id,action,head,tail,revision:data.revision})});
 const out=await res.json();if(key!==data?.key)return;
 if(!res.ok)throw Error(out.error);
 $('trims').hidden=true;draw({...data,...out});text('feedback',c.id+' · Saved locally. Editor XML reflects trims. Playback shows source.')
 }catch(e){text('feedback',e.message)}
}
for(const id of ['keep','flag','reset'])$(id).onclick=()=>decide(id);
$('apply').onclick=()=>decide('trim');
refresh()
