async function start(urls,camera,shader,packets,games){
  const $=key=>document.getElementById(key);
  const canvas=$('scene'), cover=$('cover'), message=$('message');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  const images={};
  await Promise.all(Object.entries(urls).map(async ([key,url])=>{
    const im=new Image();im.src=url;await im.decode();images[key]=im;
  }));
  let paint, supported=true;
  try{paint=await renderer(canvas,images,camera,shader)}
  catch(e){
    console.error(e);supported=false;
    message.textContent='WebGL 2 unavailable. Showing a still preview.';
    const still=$('cover').getContext('2d');
    cover.style.opacity=1;
    paint=m=>{
      still.drawImage(images.night,0,0);
      still.globalAlpha=Toronto.smooth(-9,10,m.alt);
      still.drawImage(images.day,0,0);
      still.globalAlpha=1;
    };
  }
  $('replay').disabled=$('snow').disabled=!supported;
  if(supported)message.textContent='';
  let moving=!reduce.matches && supported, failed=false;
  const frameAt=!supported ? ()=>null : reel(packets,e=>{
    console.error(e);moving=false;
    message.textContent='Motion unavailable. The clock will keep updating the light.';
    failed=true;controls();
  },()=>{dirty=true});
  let mode='live', chosen=Date.now(), range, date, snow=false, tour;
  let playhead=0, lastDraw=-Infinity, lastWall=Date.now(), previous=performance.now();
  let replay=null, model, oldSnow=false, lastUpdate=-Infinity, dirty=true, blend=false;
  const button=(id,active)=>$(id).setAttribute('aria-pressed',String(active));
  const clock=ms=>Toronto.civil(ms+30000).time;
  function updateDate(day) {
    date=day;range=Toronto.day(date);
    $('date').value=date;
    $('minute').max=Math.round((range.end-range.start)/60000)-1;
    $('rise').textContent='Sunrise '+clock(range.rise);
    $('set').textContent='Sunset '+clock(range.set);
    const at=(t,offset)=>100*((t-range.start)+offset*60000)/(range.end-range.start)+'%';
    $('rail').style.background='linear-gradient(90deg,#434f81, #637ec0 '+at(range.rise,-42)+
      ', #f1b69a '+at(range.rise,0)+', #f8d496 '+at(range.rise,75)+', #f5c477 '+at(range.set,-90)+
      ', #ef8a69 '+at(range.set,0)+', #6460a0 '+at(range.set,40)+', #414978)';
  }
  function controls(){
    for(const k of ['live','dusk','cycle','game'])button(k,k===mode);
    button('snow',snow);
    button('replay',!!replay);
    $('replay').disabled=snow||!supported;
    $('replay').textContent=replay?'End replay':'Roof replay';
    button('live',mode==='live'&&!replay);
    $('motion').textContent=moving?'Pause motion':'Play motion';
    $('motion').disabled=!supported||failed;
    $('game').textContent=mode==='game'?'Stop game day':'Game day';
    $('cycle').textContent=mode==='cycle'?'Stop day':'Play 24 hours';
    $('dusk').textContent=mode==='dusk'?'Stop dusk':'Watch dusk';
  }
  function choose(ms,kind='manual'){
    replay=null;chosen=ms;mode=kind;dirty=true;controls();
  }
  function tourStart(kind){
    if(mode===kind){choose(chosen);return}
    if(kind==='game'){
      snow=false;
      // The June home date for this preview is picked for its late sunset.
      const start=Toronto.day('2026-06-12').start;
      tour={age:0,length:40000,from:start,beats:[[0,26],[1.5,231],[4,326],[6,355],[8,432],[10,639],
        [16,661],[18,840],[20,1050],[22,1165],[25,1245],[29,1300],[31,1371],[37,1393],[40,1439]]};
      choose(start,kind);
      return;
    }
    const dusk=kind==='dusk';
    tour={from:dusk?range.set-3600000:range.start,to:dusk?range.set+3000000:range.end-1000,
          age:0,length:dusk?26000:96000};
    choose(tour.from,kind);
  }
  $('minute').oninput=()=>choose(range.start+Number($('minute').value)*60000);
  $('date').onchange=()=>{
    const input=$('date');
    if(!input.value||!input.validity.valid)return;
    const next=Toronto.day(input.value);
    choose(Toronto.atTime(next,model.hour));
  };
  for(const id of ['rise','set'])$(id).onclick=()=>choose(Math.round(range[id]/60000)*60000);
  for(const id of ['cycle','dusk','game'])$(id).onclick=()=>tourStart(id);
  $('live').onclick=()=>{snow=false;blend=true;choose(Date.now(),'live')};
  $('replay').onclick=()=>{
    if(replay){replay=null;blend=true}
    else{
      if(mode!=='live')choose(chosen);
      replay={age:0,initial:model.aperture>=.5?1:0};
    }
    dirty=true;controls();
  };
  $('snow').onclick=()=>{snow=!snow;choose(chosen)};
  $('motion').onclick=()=>{
    moving=!moving;
    if(!moving && replay){replay=null;blend=true}
    if(!moving && tour && mode!=='manual' && mode!=='live')choose(chosen);
    dirty=true;controls();
  };
  $('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('art').requestFullscreen();
  if(!document.fullscreenEnabled)$('expand').hidden=true;
  reduce.onchange=()=>{
    if(reduce.matches){moving=false;replay=null;if(mode!=='live')choose(chosen);controls();dirty=true}
  };
  function wake(){
    previous=performance.now();
    if(mode==='live'&&!replay){blend=true;dirty=true}
  }
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)wake()});
  window.addEventListener('focus',wake);
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  controls();
  function tick(t){
    requestAnimationFrame(tick);
    if(document.hidden)return;
    const now=Date.now(), elapsed=t-previous;
    previous=t;
    const playing=mode==='cycle'||mode==='dusk'||mode==='game';
    if(mode==='live'&&Math.abs(now-lastWall)>60000){dirty=true;blend=true}
    lastWall=now;
    if(elapsed>=0&&elapsed<1000){
      if(moving)playhead+=elapsed;
      if(playing)tour.age+=elapsed;
      if(replay)replay.age+=elapsed;
    }
    if(!dirty && Math.floor(t*.016)===Math.floor(lastDraw*.016))return;
    if(replay){
      dirty=true;
      if(replay.age>=15000){replay=null;blend=true;controls()}
    }
    if(playing){
      if(mode==='game' && moving)playhead=35000+tour.age;
      const u=Math.min(1,tour.age/tour.length);
      if(tour.beats){
        const t=tour.length*u/1000;
        const k=tour.beats.findIndex(([end],i)=>i>0&&t<=end);
        const [a,m]=tour.beats[k-1], [b,n]=tour.beats[k];
        chosen=tour.from+(m+(n-m)*(t-a)/(b-a))*60000;
      }else chosen=tour.from+u*(tour.to-tour.from);
      if(u===1)choose(chosen);
      dirty=true;
    }
    if(!replay&&mode==='live'&&(now-lastUpdate>=10000||dirty||now<lastUpdate)){
      chosen=now;dirty=true;lastUpdate=now;
    }
    if(!moving&&!dirty)return;
    if(dirty){
      const old=model;
      model=Toronto.model(chosen);
      if(model.date!==date)updateDate(model.date);
      const starts=games[model.date]||[];
      const roof=Toronto.stadium(chosen,range,starts,snow);
      if(replay){
        const sweep=Math.max(0,Math.min(1,replay.age/6200,(15000-replay.age)/6200));
        roof.aperture=replay.initial?1-sweep:sweep;
      }
      Object.assign(model,roof,{roofFrame:Math.round((1-roof.aperture)*95)});
      const note=starts.length?' · Home game '+starts.map(t=>Toronto.civil(Date.parse(t)).time).join(' / '):'';
      $('status').textContent=!supported?'Still preview':replay?'Roof replay · '+Math.round(roof.aperture*100)+'% open':
        'Roof '+roof.label.toLowerCase()+(snow?' · Snow study':note);
      $('time').textContent=model.time;
      $('zone').textContent=model.zone;
      $('phase').textContent=model.name;
      $('degrees').textContent=model.alt.toFixed(1)+'°';
      $('minute').value=Math.floor((chosen-range.start)/60000);
      $('minute').setAttribute('aria-valuetext',model.time+' '+model.zone);
      if(blend && old && !reduce.matches && supported && (Math.abs(old.alt-model.alt)>1 || old.roofFrame!==model.roofFrame || snow!==oldSnow)){
        paint(old,oldSnow,frameAt(Math.floor(playhead*.016)));
        cover.getContext('2d').drawImage(canvas,0,0);
        cover.style.transition='none';cover.style.opacity=1;
        void cover.offsetHeight;cover.style.transition='';cover.style.opacity=0;
      }
      oldSnow=snow;blend=false;
    }
    paint(model,snow,frameAt(Math.floor(playhead*.016)));
    lastDraw=t;dirty=false;
  }
  requestAnimationFrame(tick);
}
start(/*DATA*/).catch(e=>{
  console.error(e);document.getElementById('message').textContent='The Toronto artwork could not load.';
});
