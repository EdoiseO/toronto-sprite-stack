async function start(urls,camera,shader,packets,games,weatherShaders,worldData,eventData,trainData){
  const $=key=>document.getElementById(key);
  const canvas=$('scene'), cover=$('cover'), message=$('message');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  const world=$('world');
  const marks=sceneBookmarks(Weather.presets);
  const linked=marks.fromLink(location.hash);
  const initial=linked?.view||location.hash.slice(1);
  const firstView=$('views').querySelector('[data-view]').dataset.view;
  const skyline=$('views').querySelector('[data-view="city"],[data-view="portfolio"]');
  const angle=$('skylineAngle');
  angle.value=skyline.dataset.view;
  const orbit=await orbitRenderer(world,worldData).catch(e=>{console.error(e);return null});
  let paint,classicTask,supported=true;
  async function loadClassic(){
    const images={};
    const files=Object.entries(urls);
    for(let i=0;i<files.length;i+=3){
      await Promise.all(files.slice(i,i+3).map(async ([key,url])=>{
        images[key]=await sceneImage(url);
      }));
    }
    try{
      paint=await renderer(canvas,images,camera,shader,weatherShaders);
      for(const image of Object.values(images))image.removeAttribute('src');
    }catch(e){
      console.error(e);supported=!!orbit;
      const still=cover.getContext('2d');
      cover.style.opacity=1;
      paint=m=>{
        still.drawImage(images.night,0,0);
        still.globalAlpha=Toronto.smooth(-9,10,m.alt);
        still.drawImage(images.day,0,0);
        still.globalAlpha=1;
      };
      message.textContent='Classic graphics unavailable. Showing a still preview.';
    }
  }
  if(!orbit||initial==='classic')await loadClassic();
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
  let weatherTime=0,roadTime=0,roadSpeed=1;
  const refresh=()=>{dirty=true};
  const nav=navigator3D(world,()=>{refresh();motionButton()},reduce);
  const water=()=>({level:$('level').value,ice:$('ice').value});
  const places=placeControls(worldData.meta.anchors,worldData.streets,place=>{
    view('city',place.pose,place,true);
  },!!worldData.meta.facades);
  angle.disabled=!orbit;
  angle.onchange=()=>{view(angle.value);$('guide').close()};
  function view(name,pose,place,fly=false){
    if(mode==='ride')choose(chosen);
    if(!orbit)name='classic';
    if(name==='portfolio'||(name==='city'&&!place)){
      skyline.dataset.view=angle.value=name;
      skyline.title=name==='portfolio'?'Skyline · Tower on the left':'Skyline · Downtown';
    }
    const locked=name==='classic';
    if(locked&&!paint){
      message.textContent='Loading Classic…';
      classicTask??=loadClassic().then(()=>{
        if(message.textContent==='Loading Classic…')message.textContent='';
        refresh();
      }).catch(e=>{
        console.error(e);classicTask=null;
        if(nav.view==='classic')view('harbour');
        message.textContent='Classic could not load. Choose Classic to retry.';
      });
    }else if(orbit)message.textContent='';
    nav.go(name,pose,fly);
    places.select(locked?null:place);
    $('sceneTools').hidden=!supported;
    $('places').hidden=locked;
    $('art').classList.toggle('classic',locked);
    $('art').classList.toggle('portfolio',name==='portfolio');
    canvas.hidden=cover.hidden=!locked;
    world.hidden=$('cameraBar').hidden=locked;
    $('water').disabled=!orbit;
    const active=['water','midnight'].includes(name)?'harbour':
      ['city','portfolio','tower','deck','arena'].includes(name)?skyline.dataset.view:name;
    for(const btn of document.querySelectorAll('[data-view]')){
      btn.disabled=!orbit&&btn.dataset.view!=='classic';
      btn.setAttribute('aria-pressed',String(btn.dataset.view===active));
    }
    $('hint').textContent=locked?'Original portfolio camera · Illustrative traffic and roof':
      'Drag to orbit · Shift-drag to pan · Scroll to zoom';
    refresh();
  }
  for(const btn of document.querySelectorAll('[data-view]'))btn.onclick=()=>view(btn.dataset.view);
  const events=eventControls(eventData,(row,action)=>{
    if(action==='live')choose(Date.now(),'live');
    else if(action==='result')choose(row.start,'result');
    else{manualWeather('clear');choose(row.start+10*60000)}
    view(row.park?'stadium':'arena');
  },refresh,worldData.meta.anchors);
  function stopRide(){if(mode==='ride')choose(chosen)}
  const trains=railControls(trainData,worldData.meta.rail,(row,[from,to])=>{
    view('rail');
    tour={row,from,to,age:0,length:21000};
    choose(from,'ride');
  },stopRide,refresh);
  for(const event of ['pointerdown','wheel','keydown'])world.addEventListener(event,stopRide);
  $('cameraBar').addEventListener('click',stopRide,true);
  $('spin').onclick=nav.spin;
  $('minus').onclick=()=>nav.zoom(1.28);
  $('plus').onclick=()=>nav.zoom(1/1.28);
  $('reset').onclick=()=>view(nav.view,places.current?.pose,places.current,true);
  $('help').onclick=()=>$('guide').showModal();
  $('tourButton').onclick=()=>$('tourPanel').showModal();
  $('tourPanel').querySelector('.tours').addEventListener('click',e=>{
    if(e.target.closest('button:enabled'))$('tourPanel').close();
  });
  const quality=$('orbitQuality');
  quality.disabled=!orbit;
  quality.onchange=()=>{
    if(!orbit)return;
    orbit.smooth=quality.value==='smooth';
    refresh();
  };
  function previewWater(year,month,compare=false){
    const day=year+'-'+String(month+1).padStart(2,'0')+'-15';
    // Compare the same stretch of quay with matching clear skies. A month
    // selected from the chart otherwise keeps the chosen weather and ice.
    if(compare){manualWeather('clear');$('ice').value='open'}
    choose(Toronto.atTime(Toronto.day(day),12));
    $('level').value='auto';
    view('water',[210,570,20,15,40,390],null,true);
    updateWater();
    $('lakePanel').close();
  }
  $('waterLow').onclick=()=>previewWater(2012,11,true);
  $('waterHigh').onclick=()=>previewWater(2019,5,true);
  $('water').onclick=()=>{
    const {year,month,levels,recorded}=Lake.chart(date);
    const names=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    $('yearLabel').textContent=recorded?year+' monthly means':'1991–2020 average';
    $('monthLevel').textContent=names[month]+' · '+levels[month].toFixed(2)+' m';
    $('months').replaceChildren(...levels.map((height,i)=>{
      const bar=document.createElement('button');
      const label=names[i]+' '+year+' · '+height.toFixed(2)+' m';
      bar.textContent=names[i][0];
      bar.style.setProperty('--level',Math.max(4,Math.min(100,(height-74.2)/1.8*100))+'%');
      bar.title=label;
      bar.setAttribute('aria-label','Preview '+label+(recorded?'':' seasonal average'));
      if(i===month)bar.setAttribute('aria-current','date');
      bar.onclick=()=>previewWater(year,i);
      return bar;
    }));
    $('lakePanel').showModal();
  };
  const lightView=$('lightView'),sharkLights=$('sharkLights');
  sharkLights.onchange=refresh;
  sharkLights.disabled=$('sharkView').disabled=!orbit;
  $('sharkView').onclick=()=>{
    $('lightPanel').close();
    if(model.alt>=-6)choose(Toronto.atTime(Toronto.day(model.date),22));
    const [name,point,pose]=Marquees.aquarium;
    view('city',pose,{name,point,pose},true);
  };
  $('lights').onclick=()=>{
    const {name,program,show}=model.lights;
    const preview=program==='rose'&&show!==2?' · illustrated':'';
    $('lightNow').textContent=model.alt>=0?'The CN Tower lights up at sunset. Pick a night to see it.':
      'CN Tower · '+name+(show===1?' · hourly chase':'')+preview;
    lightView.value=nav.view==='classic'?'keep':['harbour','tower','deck'].includes(nav.view)?nav.view:'tower';
    lightView.disabled=!orbit;
    $('lightPanel').showModal();
  };
  for(const [date,hour,title,when] of [
    ['2026-12-12',20.25,'Ice & violet','12 Dec · 20:15'],
    ['2026-12-13',21.25,'Red','13 Dec · 21:15'],
    ['2026-12-21',19,'Winter solstice','21 Dec · 19:00'],
    ['2026-12-25',20.25,'Christmas','25 Dec · 20:15'],
    ['2026-12-31',23.5,'Rainbow','31 Dec · 23:30'],
    ['2027-01-01',1/60,'Fireworks','1 Jan · 00:01']
  ]){
    const {palette,fireworks,show}=Toronto.illumination(date,hour);
    const b=document.createElement('button');
    const label=document.createElement('span'),meta=document.createElement('span');
    label.textContent=title;meta.textContent=when;meta.className='meta';
    const icon=document.createElement('canvas');
    icon.width=15;icon.height=23;icon.setAttribute('aria-hidden','true');
    const g=icon.getContext('2d');
    const dot=(x,y,w,h,colour)=>{g.fillStyle=colour;g.fillRect(x,y,w,h)};
    const spectrum=['#ff5063','#ffba46','#efe943','#41e282','#50cffe','#777eff','#b975ff'];
    if(fireworks){
      for(let k=0;k<12;k++)for(const d of [3,5,7]){
        const a=Math.PI*k/6;
        dot(7+Math.round(d*Math.sin(a)),10+Math.round(d*Math.cos(a)),1,1,spectrum[k%7]);
      }
      dot(7,10,1,1,'white');
    }else{
      for(let y=0;y<22;y++){
        const w=y<15?0:y<20?1:2;
        const c=show===2?spectrum[Math.floor(y*7/22)]:palette[y<5?3:y<10?2:0];
        dot(7-w,y,2*w+1,1,c);
      }
      dot(6,5,3,1,palette[2]);dot(4,9,7,2,palette[1]);dot(5,11,5,1,palette[1]);
      dot(5,10,5,1,'#edf9ff');dot(7,0,1,1,'#ff665d');
    }
    label.append(meta);b.append(icon,label);
    b.disabled=fireworks&&!orbit;
    b.onclick=()=>{
      $('lightPanel').close();
      choose(Toronto.atTime(Toronto.day(date),hour));
      if(fireworks)view('midnight');
      else if(lightView.value!=='keep')view(lightView.value);
      blend=true;
    };
    $('lightGrid').append(b);
  }
  for(const close of document.querySelectorAll('dialog .close'))close.onclick=()=>close.closest('dialog').close();
  for(const dialog of document.querySelectorAll('dialog'))dialog.onclick=e=>{
    if(e.target!==dialog)return;
    const r=dialog.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();
  };
  function updateWater(){
    if(!['water','harbour'].includes(nav.view))view('water');
    $('water').setAttribute('aria-pressed',String($('ice').value!=='auto'||$('level').value!=='auto'));
    refresh();
  }
  $('ice').onchange=$('level').onchange=updateWater;
  $('waterView').onclick=()=>{view('water');$('lakePanel').close()};
  $('waterReset').onclick=()=>{$('ice').value=$('level').value='auto';updateWater()};
  new ResizeObserver(refresh).observe($('art'));
  world.addEventListener('webglcontextrestored',()=>location.reload());
  const opening=initial==='classic'||Object.hasOwn(Camera.presets,initial)?initial:firstView;
  view(opening,linked?.pose||Camera.presets[opening]);
  if(!orbit&&supported)message.textContent='3D unavailable. Showing Classic. Reload to retry.';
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
    const selection=picker.value;
    if(selection==='loop'){
      picker.value=conditions.kind;
      tourStart('weather');
      return;
    }
    if(mode==='weather'&&selection!=='now')choose(chosen);
    if(selection==='now'){
      choose(Date.now(),'live');
      station.check(chosen,Toronto.day(Toronto.civil(chosen).date));
      setWeather(station.current());
    }else manualWeather(picker.value);
  };
  const dialog=$('marks'),save=$('saveMark');
  let current;
  const stamp=({time,view='classic',level='auto',ice='auto'})=>{
    const local=Toronto.civil(time);
    return local.date+' · '+local.time+' '+local.zone+' · '+view+[level,ice].filter(x=>x!=='auto').map(x=>' · '+x).join('');
  };
  function recall(item,fragment=''){
    // Keep both Bay Street towers visible when opening a map study.
    // Use the normal switch so choosing a game can still show its board.
    if(fragment&&new URLSearchParams(fragment.split('?')[1]).get('boards')==='off'){
      $('showBoard').checked=false;
    }
    manualWeather(item.kind);
    choose(item.time);
    $('level').value=item.level||'auto';$('ice').value=item.ice||'auto';
    $('water').setAttribute('aria-pressed',String($('ice').value!=='auto'||$('level').value!=='auto'));
    const name=item.view||'classic';
    view(name,item.pose||Camera.presets[name],places.find(item.place));
  }
  function openLink(fragment,first=false){
    const item=marks.fromLink(fragment);
    const name=item?.view||fragment.slice(1);
    if(name==='events'||name==='teams'||name==='scores'){
      if(!$('fixtures').open)$('events').click();
      const tab=$(name==='teams'?'seeTeams':name==='scores'?'seeScores':'seeSchedule');
      tab.click();tab.focus({preventScroll:true});
      return;
    }
    if($('fixtures').open)$('fixtures').close();
    if(item&&!first)recall(item,fragment);
    else if(!first&&(name==='classic'||Object.hasOwn(Camera.presets,name)||!name)){
      if(mode==='weather')choose(chosen);
      view(name||firstView);
    }
    const requested=item&&new URLSearchParams(fragment.split('?')[1]).get('tour');
    if(supported&&(name==='weather'||requested==='weather')&&mode!=='weather')tourStart('weather');
  }
  window.addEventListener('hashchange',()=>openLink(location.hash));
  function showMarks(){
    const list=$('markList');
    list.replaceChildren();
    const saved=marks.has(current);
    const url=marks.link(current);
    $('sceneLink').hidden=!url;
    if(url)$('sceneLink').setAttribute('href',url);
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
      open.onclick=()=>{recall(item);dialog.close()};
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
    current={time:Math.floor(chosen/60000)*60000,kind:conditions.kind,view:nav.view,...water()};
    if(places.current)current.place=places.current.name;
    if(nav.view!=='classic')current.pose=nav.pose.map(v=>Math.round(v*100)/100);
    marks.refresh();showMarks();dialog.showModal();
    (save.disabled?$('closeMarks'):save).focus();
  };
  save.onclick=()=>{
    marks.save(current);showMarks();$('closeMarks').focus();
  };
  $('closeMarks').onclick=()=>dialog.close();
  const button=(id,active)=>$(id).setAttribute('aria-pressed',String(active));
  const clock=ms=>Toronto.civil(ms+30000).time;
  const dayLabel=new Intl.DateTimeFormat('en-CA',{
    weekday:'short',month:'short',day:'numeric',year:'numeric',timeZone:'UTC'
  });
  function updateDate(day) {
    date=day;range=Toronto.day(date);
    $('date').value=date;
    $('dateText').textContent=dayLabel.format(new Date(date+'T12:00Z'));
    $('minute').max=Math.round((range.end-range.start)/60000)-1;
    $('rise').textContent='Sunrise '+clock(range.rise);
    $('set').textContent='Sunset '+clock(range.set);
    const at=(t,offset)=>100*((t-range.start)+offset*60000)/(range.end-range.start)+'%';
    $('rail').style.background='linear-gradient(90deg,#434f81, #637ec0 '+at(range.rise,-42)+
      ', #f1b69a '+at(range.rise,0)+', #f8d496 '+at(range.rise,75)+', #f5c477 '+at(range.set,-90)+
      ', #ef8a69 '+at(range.set,0)+', #6460a0 '+at(range.set,40)+', #414978)';
  }
  function touring(){return mode==='cycle'||mode==='dusk'||mode==='game'||mode==='ride'||mode==='weather'}
  function running(){
    return moving||nav.spinning||!!(replay&&!replay.paused)||!!(touring()&&!tour.paused);
  }
  function motionButton(){
    const active=running();
    $('motion').title=active?'Pause motion':'Play motion';
    $('motion').setAttribute('aria-label',$('motion').title);
    $('motion').querySelector('use').setAttribute('href',active?'#i-pause':'#i-play');
    $('motion').disabled=!supported;
  }
  function controls(){
    for(const k of ['live','dusk','cycle','game'])button(k,k===mode);
    $('reading').hidden=picker.value!=='now';
    $('reading').textContent=picker.value==='now'?station.describe():'';
    $('replay').title=conditions.closed?'Roof closed for weather':'Replay the moving roof';
    button('replay',!!replay);
    $('replay').disabled=conditions.closed||!supported;
    $('replayLabel').textContent=replay?'End replay':'Roof replay';
    $('weatherLabel').textContent=picker.selectedOptions[0].textContent;
    const cycling=mode==='weather';
    $('weatherCycle').disabled=!supported;
    button('weatherCycle',cycling);
    $('weatherCycleLabel').textContent=cycling?'Stop weather cycle':'Weather cycle';
    $('weatherLoop').textContent=cycling?'Stop weather cycle':'Cycle all 18';
    const progress=cycling?(Weather.sequence.indexOf(conditions.kind)+1)+' / '+Weather.sequence.length:'';
    const playing=replay?'Replay':progress||({cycle:'24 hours',game:'Game day',dusk:'Dusk'})[mode];
    $('tourName').textContent=playing||'Tours';
    $('tourButton').classList.toggle('active',!!playing);
    $('tourButton').setAttribute('aria-label',cycling?'Weather cycle · '+progress+' · Tours and replays':
      playing?playing+' · Tours and replays':'Tours and replays');
    button('live',mode==='live'&&!replay);
    motionButton();
    $('gameLabel').textContent=mode==='game'?'Stop game day':'Game day';
    $('cycleLabel').textContent=mode==='cycle'?'Stop day':'24 hours';
    $('duskLabel').textContent=mode==='dusk'?'Stop dusk':'Watch dusk';
  }
  function choose(ms,kind='manual'){
    if(mode==='weather'&&kind!=='weather')conditions=Weather.profile(conditions.kind);
    if(kind!=='live' && picker.value==='now')manualWeather(conditions.kind);
    roofTravel=null;
    replay=null;chosen=ms;mode=kind;dirty=true;controls();
  }
  function tourStart(kind){
    if(mode===kind){choose(chosen);return}
    if(kind==='weather'){
      station.stop();
      picker.value=conditions.kind;
      tour={age:0,start:conditions};
      if(!reduce.matches)moving=true;
      choose(chosen,kind);
      updateCycle();
      return;
    }
    if(kind==='game'){
      manualWeather('clear');
      if(nav.view!=='classic')view('stadium');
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
  function updateCycle(){
    const next=Weather.cycle(tour.age,tour.start,reduce.matches);
    if(picker.value!==next.kind||conditions.closed!==next.closed){
      picker.value=next.kind;
      setWeather(next);
      blend=false;
    }else conditions=next;
    dirty=true;
  }
  $('weatherCycle').onclick=()=>tourStart('weather');
  $('minute').oninput=()=>choose(range.start+Number($('minute').value)*60000);
  $('date').onchange=()=>{
    const input=$('date');
    if(!input.value||!input.validity.valid){input.value=date;return}
    const next=Toronto.day(input.value);
    choose(Toronto.atTime(next,model.hour));
  };
  for(const id of ['rise','set'])$(id).onclick=()=>choose(Math.round(range[id]/60000)*60000);
  for(const id of ['cycle','dusk','game'])$(id).onclick=()=>tourStart(id);
  $('live').onclick=()=>{blend=true;choose(Date.now(),'live')};
  $('replay').onclick=()=>{
    roofTravel=null;
    if(replay){
      replay=null;
      if(!reduce.matches)roofTravel={start:model.aperture,age:0};
      else blend=true;
    }
    else{
      if(mode!=='live')choose(chosen);
      replay={age:0,initial:model.aperture};
      if(nav.view!=='classic'&&nav.view!=='stadium')view('stadium');
    }
    dirty=true;controls();
  };
  $('motion').onclick=()=>{
    // Pause at the actual panel or carriage position. Ending the tour
    // is a separate action, so resuming never jumps to a schedule pose.
    moving=!running();
    if(replay)replay.paused=!moving;
    if(touring())tour.paused=!moving;
    if(roofTravel)roofTravel.paused=!moving;
    if(!moving)nav.stop();
    dirty=true;controls();
  };
  // Keep the waterline clear during long orbits and in full screen.
  // Tabbing to a control or moving the pointer always brings it back.
  const art=$('art');
  let touched=performance.now();
  function reveal(){touched=performance.now();art.classList.remove('immersive')}
  for(const e of ['pointerdown','pointermove','keydown','focusin','wheel'])
    art.addEventListener(e,reveal,{passive:true});
  const expand=$('expand');
  const expanded=()=>document.fullscreenElement===art||art.classList.contains('fill');
  function syncDisplay(){
    const on=expanded();
    button('expand',on);
    expand.title=on?'Exit full screen':'Full screen';
    expand.setAttribute('aria-label',expand.title);
    expand.querySelector('use').setAttribute('href',on?'#i-contract':'#i-full');
    reveal();refresh();
  }
  function fillWindow(on){
    art.classList.toggle('fill',on);
    document.body.classList.toggle('filled',on);
    for(const element of document.querySelectorAll('main > header,main > .console,main > footer')){
      element.inert=on;
    }
    syncDisplay();
    expand.focus({preventScroll:true});
  }
  document.addEventListener('fullscreenchange',syncDisplay);
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&art.classList.contains('fill')&&!document.querySelector('dialog[open]')){
      e.preventDefault();fillWindow(false);
    }
  });
  expand.onclick=async()=>{
    if(art.classList.contains('fill'))return fillWindow(false);
    if(document.fullscreenElement===art)return document.exitFullscreen();
    if(document.fullscreenEnabled&&art.requestFullscreen){
      try{await art.requestFullscreen();return}
      catch{/* Embedded previews can decline native full screen. */}
    }
    fillWindow(true);
  };
  reduce.onchange=()=>{
    if(reduce.matches){moving=false;nav.stop();roofTravel=null;replay=null;if(mode!=='live')choose(chosen);controls();dirty=true}
  };
  function wake(){
    previous=performance.now();
    if(mode==='live'&&!replay){blend=true;dirty=true}
  }
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)wake()});
  window.addEventListener('focus',wake);
  canvas.addEventListener('webglcontextrestored',()=>location.reload());
  if(linked)recall(linked,location.hash);
  controls();
  let wasMoving=false,trainTime=chosen;
  function tick(t){
    requestAnimationFrame(tick);
    if(document.hidden)return;
    const idle=(nav.spinning||expanded())&&t-touched>2900;
    if(art.classList.contains('immersive')!==idle)art.classList.toggle('immersive',idle);
    const now=Date.now(), elapsed=t-previous;
    previous=t;
    if(picker.value==='now' && range)station.check(now,range);
    const playing=touring()&&!tour.paused;
    if(mode==='live'&&Math.abs(now-lastWall)>60000){dirty=true;blend=true}
    lastWall=now;
    if(elapsed>=0&&elapsed<1000){
      if(moving){
        if(!buffering)playhead+=elapsed;
        weatherTime+=elapsed/1000;
        // Integrate speed changes instead of rescaling elapsed time. A
        // shower must never rewind vehicles to a different intersection.
        roadSpeed+=(conditions.roadSpeed-roadSpeed)*(1-Math.exp(-elapsed/1050));
        roadTime=(roadTime+elapsed*.001*roadSpeed)%60;
      }
      if(roofTravel&&!roofTravel.paused)roofTravel.age+=elapsed;
      if(playing)tour.age+=elapsed;
      if(replay&&!replay.paused)replay.age+=elapsed;
    }
    const classic=nav.view==='classic';
    if(classic&&!paint)return;
    // During a smooth orbit, present each new camera angle at up to 60 Hz.
    // Idle scenes and the lower-cost setting retain their usual cadence.
    const smoothTurn=!classic&&orbit.smooth&&nav.active;
    const speed=smoothTurn ? .06 : classic&&!replay&&!roofTravel&&!playing ? .016 : .03;
    if(!dirty && Math.floor(t*speed)===Math.floor(lastDraw*speed))return;
    let pose=nav.tick(Math.max(0,Math.min(90,t-lastDraw)));
    const cameraMoving=nav.active||wasMoving;
    wasMoving=nav.active;
    if(roofTravel&&!roofTravel.paused)dirty=true;
    if(replay&&!replay.paused){
      dirty=true;
      if(replay.age>=15000){replay=null;blend=true;controls()}
    }
    if(playing&&mode==='weather')updateCycle();
    else if(playing){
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
    if(!replay&&mode==='live'){
      // The sun can wait ten seconds between readings. A twenty-minute
      // roof movement would jump several metres at a time on that timer.
      // Keep the status, weather locks and confetti threshold in sync at
      // transitions. Between them only the panel transforms need to move.
      if(moving&&!dirty&&!roofTravel&&model?.timedRoof){
        const next=Toronto.roofAt(now,model.open,model.close),a=model.aperture;
        if(next!==a){
          if(!a||a===1||!next||next===1||(a>.01)!==(next>.01))dirty=true;
          else model.aperture=next;
        }
      }
      if(dirty||now<lastUpdate||Math.floor(now/10000)!==Math.floor(lastUpdate/10000)){
        chosen=now;dirty=true;lastUpdate=now;
      }
    }
    if(!moving&&!dirty&&!cameraMoving)return;
    const frame=classic&&supported&&frameAt(Math.floor(playhead*.016));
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
        if(u===1||Math.abs(gap)<.001)roofTravel=null;
        else{
          roof.label=gap<0?'Closing':'Opening';
          roof.aperture=roofTravel.start+u*gap;
        }
      }
      if(replay){
        const sweep=Math.max(0,Math.min(1,replay.age/6200,(15000-replay.age)/6200));
        roof.aperture=replay.initial+((replay.initial>=.5?0:1)-replay.initial)*sweep;
      }
      Object.assign(model,roof,{weather:conditions});
      events.update(model,chosen,replay?'replay':mode,nav.view);
      trains.update(model.date,chosen,mode,mode==='ride'?tour.row:null);
      if(mode!=='live'||moving||!old||old.time!==model.time)trainTime=chosen;
      const note=starts.length?' · Home game '+starts.map(t=>Toronto.civil(Date.parse(t)).time).join(' / '):'';
      $('status').textContent=!supported?'Still preview':replay?'Roof replay · '+Math.round(roof.aperture*100)+'% open':
        'Roof '+roof.label.toLowerCase()+(conditions.closed && roof.label==='Closed'?' for weather':'')+note;
      $('time').textContent=model.time;
      $('zone').textContent=model.zone;
      $('phase').textContent=replay?'Roof':model.name;
      const glyph=conditions.kind==='clear'?(model.alt<0?'light':'sun'):
        conditions.storm?'storm':conditions.snow||conditions.ice||conditions.hail||conditions.kind==='settled'?'snow':
        conditions.rain?'rain':conditions.kind==='wind'?'wind':conditions.mist>.4?'mist':'cloud';
      const icon=$('weatherIcon');
      if(icon.getAttribute('href')!=='#i-'+glyph)icon.setAttribute('href','#i-'+glyph);
      $('degrees').textContent=replay?Math.round(roof.aperture*100)+'% open':model.alt.toFixed(1)+'°';
      $('tourButton').title=$('status').textContent;
      $('minute').value=Math.floor((chosen-range.start)/60000);
      $('minute').setAttribute('aria-valuetext',model.time+' '+model.zone);
      if(classic && blend && old && !reduce.matches && supported && (Math.abs(old.alt-model.alt)>1 || old.aperture!==model.aperture || old.weather!==conditions)){
        paint(old,false,spriteFrame,weatherTime,moving);
        cover.getContext('2d').drawImage(canvas,0,0);
        cover.style.transition='none';cover.style.opacity=1;
        void cover.offsetHeight;cover.style.transition='';cover.style.opacity=0;
      }
      blend=false;
    }
    let b;
    if(moving&&mode==='live'&&!replay)trainTime=now;
    trains.draw(model,nav.view,trainTime,weatherTime);
    if(mode==='ride'&&orbit?.paths){
      const lane=tour.row.lane;
      nav.follow(Rail.follow(orbit.paths[lane],model.trains[lane]));
      pose=nav.pose;
    }
    if(classic)paint(model,false,spriteFrame,weatherTime,moving);
    else{
      model.roadTime=roadTime;
      model.sharks=sharkLights.selectedIndex;
      model.framing=nav.framing;
      b=orbit(model,pose,weatherTime,moving,water(),model.celebrate);
      if(!orbit.smooth&&quality.value==='smooth')quality.value='native';
    }
    events.draw(b,camera,weatherTime,moving,nav.view);
    places.draw(b);
    const first=lastDraw===-Infinity;
    lastDraw=t;dirty=false;
    if(first){
      canvas.closest('main').setAttribute('aria-busy','false');
      openLink(location.hash,true);
    }
  }
  requestAnimationFrame(tick);
}
start(/*DATA*/).catch(e=>{
  console.error(e);document.getElementById('message').textContent='The Toronto artwork could not load. Reload to try again.';
});
