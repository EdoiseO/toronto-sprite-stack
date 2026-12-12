async function start(urls,camera,shader,packets,games,weatherShaders){
  const $=key=>document.getElementById(key);
  const canvas=$('scene'), cover=$('cover'), message=$('message');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  const images={};
  await Promise.all(Object.entries(urls).map(async ([key,url])=>{
    const im=new Image();im.src=url;await im.decode();images[key]=im;
  }));
  let paint, supported=true;
  try{paint=await renderer(canvas,images,camera,shader,weatherShaders)}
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
  const picker=$('weather');
  for(const [label,keys] of [
    ['Sky and visibility',['clear','partly','overcast','wind','haze','fog','low']],
    ['Rain and storms',['drizzle','rain','downpour','thunder','hail']],
    ['Winter',['freezing','mix','flurries','snow','blizzard','settled']]
  ]){
    const group=document.createElement('optgroup');group.label=label;
    for(const key of keys)group.append(new Option(Weather.presets[key].name,key));
    picker.append(group);
  }
  picker.value='clear';
  picker.disabled=!supported;
  if(supported)message.textContent='';
  let moving=!reduce.matches && supported;
  let spriteFrame=null, buffering=true;
  const frameAt=!supported ? ()=>null : reel(packets,e=>{
    console.error(e);
    message.textContent='Traffic animation unavailable. Reload to retry. Time and weather controls still work.';
  },()=>{dirty=true});
  let mode='live', chosen=Date.now(), range, date, tour;
  let playhead=0, lastDraw=-Infinity, lastWall=Date.now(), previous=performance.now();
  let replay=null, model, lastUpdate=-Infinity, dirty=true, blend=false;
  let conditions=Weather.profile('clear'), roofTravel=null;
  let weatherTime=0;
  const station=weatherStation(()=>{
    if(picker.value==='now')setWeather(station.current());
  });
  function setWeather(next){
    if(model && next.closed!==conditions.closed && moving && !reduce.matches){
      roofTravel={start:model.aperture,age:0};
    }
    if(next.closed)replay=null;
    conditions=next;blend=true;dirty=true;controls();
  }
  function manualWeather(kind){
    station.stop();picker.value=kind;setWeather(Weather.profile(kind));
  }
  picker.onchange=()=>{
    if(picker.value==='now'){
      choose(Date.now(),'live');
      station.check(chosen,Toronto.day(Toronto.civil(chosen).date));
      setWeather(station.current());
    }else manualWeather(picker.value);
  };
  const marks=sceneBookmarks(Weather.presets),dialog=$('marks'),save=$('saveMark');
  let current;
  const stamp=({time})=>{
    const local=Toronto.civil(time);
    return local.date+' · '+local.time+' '+local.zone;
  };
  function showMarks(){
    const list=$('markList');
    list.replaceChildren();
    const saved=marks.has(current);
    save.disabled=saved;
    save.textContent=saved?'Saved':'Save this scene';
    $('markNow').textContent=Weather.presets[current.kind].name+' · '+stamp(current);
    $('markNote').textContent=(marks.persistent?'Saved in this browser.':'Storage unavailable. Saved in this tab only.')+
      (picker.value==='now'?' Live weather saves as the nearest preset.':'');
    for(const item of marks.items){
      const row=document.createElement('li'),open=document.createElement('button');
      const name=Weather.presets[item.kind].name;
      open.textContent=name;
      const when=document.createElement('span');
      when.className='meta';when.textContent=stamp(item);open.append(when);
      open.onclick=()=>{
        manualWeather(item.kind);
        choose(item.time);
        dialog.close();
      };
      const remove=document.createElement('button');
      remove.textContent='Remove';
      remove.setAttribute('aria-label','Remove '+name+' '+stamp(item));
      remove.onclick=()=>{
        marks.remove(item);showMarks();
        (save.disabled?$('closeMarks'):save).focus();
      };
      row.append(open,remove);list.append(row);
    }
  }
  $('bookmarks').disabled=!supported;
  $('bookmarks').onclick=()=>{
    current={time:Math.floor(chosen/60000)*60000,kind:conditions.kind};
    marks.refresh();showMarks();dialog.showModal();
    (save.disabled?$('closeMarks'):save).focus();
  };
  save.onclick=()=>{
    marks.save(current);showMarks();$('closeMarks').focus();
  };
  $('closeMarks').onclick=()=>dialog.close();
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
    $('reading').hidden=picker.value!=='now';
    $('reading').textContent=picker.value==='now'?station.describe():'';
    $('replay').title=conditions.closed?'Roof closed for weather':'Replay the moving roof';
    button('replay',!!replay);
    $('replay').disabled=conditions.closed||!supported;
    $('replay').textContent=replay?'End replay':'Roof replay';
    button('live',mode==='live'&&!replay);
    $('motion').textContent=moving?'Pause motion':'Play motion';
    $('motion').disabled=!supported;
    $('game').textContent=mode==='game'?'Stop game day':'Game day';
    $('cycle').textContent=mode==='cycle'?'Stop day':'Play 24 hours';
    $('dusk').textContent=mode==='dusk'?'Stop dusk':'Watch dusk';
  }
  function choose(ms,kind='manual'){
    if(kind!=='live' && picker.value==='now')manualWeather(conditions.kind);
    roofTravel=null;
    replay=null;chosen=ms;mode=kind;dirty=true;controls();
  }
  function tourStart(kind){
    if(mode===kind){choose(chosen);return}
    if(kind==='game'){
      manualWeather('clear');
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
  $('live').onclick=()=>{blend=true;choose(Date.now(),'live')};
  $('replay').onclick=()=>{
    roofTravel=null;
    if(replay){replay=null;blend=true}
    else{
      if(mode!=='live')choose(chosen);
      replay={age:0,initial:model.aperture>=.5?1:0};
    }
    dirty=true;controls();
  };
  $('motion').onclick=()=>{
    moving=!moving;
    if(!moving)roofTravel=null;
    if(!moving && replay){replay=null;blend=true}
    if(!moving && tour && mode!=='manual' && mode!=='live')choose(chosen);
    dirty=true;controls();
  };
  $('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():$('art').requestFullscreen();
  if(!document.fullscreenEnabled)$('expand').hidden=true;
  reduce.onchange=()=>{
    if(reduce.matches){moving=false;roofTravel=null;replay=null;if(mode!=='live')choose(chosen);controls();dirty=true}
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
    if(picker.value==='now' && range)station.check(now,range);
    const playing=mode==='cycle'||mode==='dusk'||mode==='game';
    if(mode==='live'&&Math.abs(now-lastWall)>60000){dirty=true;blend=true}
    lastWall=now;
    if(elapsed>=0&&elapsed<1000){
      if(moving){
        if(!buffering)playhead+=elapsed;
        weatherTime+=elapsed/1000;
      }
      if(roofTravel)roofTravel.age+=elapsed;
      if(playing)tour.age+=elapsed;
      if(replay)replay.age+=elapsed;
    }
    if(!dirty && Math.floor(t*.016)===Math.floor(lastDraw*.016))return;
    if(roofTravel)dirty=true;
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
    const frame=frameAt(Math.floor(playhead*.016));
    buffering=!frame;
    if(frame)spriteFrame=frame;
    if(dirty){
      const old=model;
      model=Toronto.model(chosen);
      if(model.date!==date)updateDate(model.date);
      const starts=games[model.date]||[];
      const roof=Toronto.stadium(chosen,range,starts,conditions.closed);
      if(roofTravel){
        const u=Math.min(1,roofTravel.age/(picker.value==='now'?8000:2800));
        const gap=roof.aperture-roofTravel.start;
        if(!moving||u===1||Math.abs(gap)<.001)roofTravel=null;
        else{
          roof.label=gap<0?'Closing':'Opening';
          roof.aperture=roofTravel.start+u*gap;
        }
      }
      if(replay){
        const sweep=Math.max(0,Math.min(1,replay.age/6200,(15000-replay.age)/6200));
        roof.aperture=replay.initial?1-sweep:sweep;
      }
      Object.assign(model,roof,{weather:conditions,roofFrame:Math.round((1-roof.aperture)*95)});
      const note=starts.length?' · Home game '+starts.map(t=>Toronto.civil(Date.parse(t)).time).join(' / '):'';
      $('status').textContent=!supported?'Still preview':replay?'Roof replay · '+Math.round(roof.aperture*100)+'% open':
        'Roof '+roof.label.toLowerCase()+(conditions.closed && roof.label==='Closed'?' for weather':'')+note;
      $('time').textContent=model.time;
      $('zone').textContent=model.zone;
      $('phase').textContent=model.name;
      $('degrees').textContent=model.alt.toFixed(1)+'°';
      $('minute').value=Math.floor((chosen-range.start)/60000);
      $('minute').setAttribute('aria-valuetext',model.time+' '+model.zone);
      if(blend && old && !reduce.matches && supported && (Math.abs(old.alt-model.alt)>1 || old.roofFrame!==model.roofFrame || old.weather!==conditions)){
        paint(old,false,spriteFrame,weatherTime,moving);
        cover.getContext('2d').drawImage(canvas,0,0);
        cover.style.transition='none';cover.style.opacity=1;
        void cover.offsetHeight;cover.style.transition='';cover.style.opacity=0;
      }
      blend=false;
    }
    paint(model,false,spriteFrame,weatherTime,moving);
    if(lastDraw===-Infinity)canvas.closest('main').setAttribute('aria-busy','false');
    lastDraw=t;dirty=false;
  }
  requestAnimationFrame(tick);
}
start(/*DATA*/).catch(e=>{
  console.error(e);document.getElementById('message').textContent='The Toronto artwork could not load. Reload to try again.';
});
