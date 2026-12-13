// An offline fixture never asserts a live score. Only an explicit read of MLB's
// current game state can light the LIVE indicator. Times below are Toronto local.
const Events=(()=>{
  const T=typeof module!=='undefined'?require('./solar.js'):Toronto;
  const stadium=[-170.3575,102.0361,82], arena=[646,-96,52];
  function fixtures({opponents,nearby}){
    const rows=Object.entries(opponents).map(([utc,[id,code,name]])=>({
      start:Date.parse(utc),id,code,name,league:'MLB',url:'https://www.mlb.com/gameday/'+id
    }));
    for(const [local,league,code,name,arenaPage] of nearby){
      const [date,clock]=local.split('T'),[hour,minute]=clock.split(':').map(Number);
      const park=league==='Concert'&&!arenaPage;
      const info='https://www.scotiabankarena.com/events';
      rows.push({start:T.atTime(T.day(date),hour+minute/60),league,code,name,park,
        url:park?'https://www.mlb.com/bluejays/tickets/concerts':arenaPage?info+'/detail/'+arenaPage:info});
    }
    return rows.sort((a,b)=>a.start-b.start).map(row=>{
      const park=row.park??(row.league==='MLB');
      const home={MLB:'Blue Jays',NHL:'Maple Leafs',NBA:'Raptors',AHL:'Marlies'}[row.league];
      const {date,time}=T.civil(row.start);
      return {...row,park,date,time,venue:park?'Rogers Centre':'Scotiabank Arena',
        title:home?row.name+' at Toronto '+home:row.name,anchor:park?stadium:arena,
        end:row.start+(row.league==='NBA'?150:180)*60000};
    });
  }
  // Show past matches as a separate group during a search. A date by
  // itself still browses forward. Search phrases can omit accents and dashes.
  const words=s=>s.normalize('NFD').toLowerCase().replace(/[\u0300-\u036f]/g,'')
    .replace(/[^a-z0-9]+/g,' ').trim();
  function search(rows,from,venue,query=''){
    const terms=words(query).split(' ').filter(Boolean);
    const later=[],earlier=[];
    for(const r of rows){
      if(venue&&venue!==r.venue)continue;
      if(terms.length){
        const name=words([r.title,r.league,r.code,r.venue].join(' '));
        if(!terms.every(term=>name.includes(term)))continue;
      }
      if(!from||r.date>=from)later.push(r);
      else if(terms.length)earlier.push(r);
    }
    return {later,earlier};
  }
  function venues(rows,date,time,preferPark){
    // On double-booked nights a concert and the game across the tracks
    // belong to different buildings. Give a selected fixture first place.
    const today=rows.filter(r=>r.date===date);
    return [true,false].map(park=>{
      const fixtures=today.filter(r=>r.park===park);
      return fixtures.find(r=>time>=r.start&&time<r.end)||
        fixtures.find(r=>time<r.start)||fixtures.at(-1);
    }).filter(Boolean).sort((a,b)=>{
      const priority=r=>Number(r.park===preferPark)*2+Number(time>=r.start&&time<r.end);
      return priority(b)-priority(a);
    });
  }
  function phase(event,ms,report){
    if(!event)return null;
    if(report && report.id===event.id && Math.abs(ms-report.at)<120000)return report;
    const active=ms>=event.start && ms<event.end;
    return {active,label:active?'Projected':ms<event.start?'Starts '+event.time:'Scheduled '+event.time};
  }
  // Scotiabank Arena has its own signage policy. The ballpark,
  // CN Tower schedule and toggle for the speech bubbles are independent.
  function arenaProgram(choices){
    const game=choices.find(({row,state})=>!row.park&&state.active);
    return game?.row.league==='NHL'?1:game?.row.league==='NBA'?2:0;
  }
  function parse(data,id,now){
    const games=data?.dates?.flatMap(d=>d.games)??[];
    const game=games.find(g=>g.gamePk===id && g.teams?.home?.team?.id===141);
    if(!game)throw Error('Game unavailable');
    const state=game.status?.detailedState;
    if(typeof state!=='string')throw Error('Missing MLB status');
    const active=state==='In Progress';
    const away=game.teams.away?.score,home=game.teams.home.score;
    const score=[away,home].every(n=>Number.isInteger(n)&&n>=0)?away+'–'+home:'';
    return {id,active,at:now,label:active?'Live':state,score};
  }
  async function read(event,signal){
    const url='https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&date='+event.date;
    const r=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',signal,cache:'no-store'});
    if(!r.ok)throw Error('MLB unavailable');
    return parse(await r.json(),event.id,Date.now());
  }
  return {fixtures,venues,search,phase,arenaProgram,parse,read};
})();
if(typeof module!=='undefined')module.exports=Events;

// The tower is vertical in this orthographic projection. Reserve enough
// width for its observation deck, even when it is only a few pixels wide.
function towerBounds(b,width,height){
  const camera=typeof module!=='undefined'?require('./camera.js'):Camera;
  const base=camera.project(b,[0,0,0]),tip=camera.project(b,[0,0,553.33]);
  const r=Math.max(6,34*width/b.extent[0]),x=base.x*width;
  return {left:x-r,right:x+r,top:tip.y*height-r,bottom:base.y*height+r};
}

// Keep the tail on the roof's far edge and the bubble inside the picture.
// Slide the bubble sideways before trying a smaller size. Keep the pin
// fixed, eight pixels inside the bubble with a pixel of space for the rim.
function boardBounds(x,y,width,height,compact,blocked=[],rightEdge=width-5){
  if(!(x>=0&&x<=width&&y>=0&&y<=height))return;
  rightEdge=Math.floor(rightEdge);
  const badge=rightEdge<110,scale=badge?1:width<660||rightEdge<157?1.5:2;
  for(const small of (compact||badge?[true]:[false,true])){
    const w=badge?Math.max(40,Math.min(48,rightEdge-1)):(small?68:76)*scale;
    const h=(small?40:56)*scale;
    const top=Math.round(y)-h-4;
    if(top<9)continue;
    let lo=badge?1:5,hi=Math.min(width-5,rightEdge)-w;
    for(const b of blocked){
      if(top>=b.bottom+8||b.top>=top+h+8)continue;
      if(x<b.left)hi=Math.min(hi,Math.floor(b.left-w-6));
      else lo=Math.max(lo,Math.ceil(b.right+6));
    }
    if(lo>hi)continue;
    const left=Math.max(lo,Math.min(Math.round(x-w/2),hi));
    const pin=Math.round((x-left)/scale);
    if(pin<9||pin>w/scale-9)continue;
    return {left,top,right:left+w,bottom:top+h,scale,pin,small,badge};
  }
}
if(typeof module!=='undefined')Object.assign(module.exports,{boardBounds,towerBounds});

// Shared offline textures. The compact sheet is also a fallback while the
// larger club art decodes. Missing teams still get a pair of jerseys.
function eventCrests(refresh){
  if(typeof Crests==='undefined')return;
  function load(sheet){
    const image=new Image();
    image.onload=refresh;
    image.src=sheet.png;
    return image;
  }
  const atlas=load(Crests);
  if(Crests.large)atlas.large=load(Crests.large);
  return atlas;
}
function paintCrest(ctx,atlas,key,x,y,size){
  if(!atlas?.naturalWidth)return false;
  const scale=ctx.getTransform().a,pixels=size*scale;
  const detail=(pixels>Crests.size||scale>1)&&atlas.large?.naturalWidth&&Crests.large.keys.includes(key);
  const {columns,size:n,keys}=detail?Crests.large:Crests;
  const index=keys.indexOf(key);
  if(index<0)return false;
  ctx.save();
  ctx.imageSmoothingEnabled=pixels<n;
  ctx.imageSmoothingQuality='high';
  ctx.drawImage(detail?atlas.large:atlas,index%columns*n,Math.floor(index/columns)*n,n,n,
    Math.round(x*scale)/scale,Math.round(y*scale)/scale,size,size);
  ctx.restore();
  return true;
}
function eventBoard(el,atlas){
  const canvas=el.querySelector('canvas'),ctx=canvas.getContext('2d');
  const caption=el.querySelector('span'),[away,result,home]=el.querySelector('strong').children;
  let stamp='',previous,icons=[],density=1;
  function box(x,y,w,h,colour){
    ctx.fillStyle=colour;
    if(Number.isInteger(density)){ctx.fillRect(x,y,w,h);return}
    // Keep adjacent sprite pixels joined on the 1.5x phone layout.
    const l=Math.round(x*density),t=Math.round(y*density);
    ctx.fillRect(l/density,t/density,(Math.round((x+w)*density)-l)/density,
      (Math.round((y+h)*density)-t)/density);
  }
  function bubble(w,h,pin,accent,badge){
    // Three nested pixel silhouettes join the tail to the frame with no seam.
    const bottom=h-9;
    for(const [pad,colour] of ['#080f1c',accent,'#101e33'].entries()){
      box(pad,pad+4,w-2*pad,bottom-2*pad-8,colour);
      box(pad+2,pad+2,w-2*pad-4,bottom-2*pad-4,colour);
      box(pad+4,pad,w-2*pad-8,bottom-2*pad,colour);
      for(let j=0;j<4-pad;j++){
        const r=8-2*j-2*pad;
        box(pin-r,bottom-pad+2*j,r*2,2,colour);
      }
    }
    if(badge)return;
    box(3,10,w-6,1,'#34506b');
    box(6,10,4,1,accent);box(w-10,10,4,1,accent);
  }
  function jersey(cx,league,toronto){
    const tank=league==='NBA',long=league==='NHL'||league==='AHL';
    const base=toronto?(tank?'#db425a':'#397ce4'):'#e4ecf5';
    const shade=toronto?(tank?'#982741':'#2253b6'):'#9db7d1';
    const trim=toronto?'#edfcff':'#425c81';
    if(!tank){
      for(const offset of [-11,6]){
        box(cx+offset,19,5,long?12:7,shade);
        box(cx+offset,19,5,long?9:5,base);
        box(cx+offset,long?27:23,5,1,trim);
      }
    }
    box(cx-6,16,12,19,shade);
    box(cx-5,16,10,17,base);
    if(!tank)box(cx-9,17,18,4,base);
    box(cx-3,16,6,2,'#101e33');box(cx-2,18,4,1,trim);
    box(cx-4,23,8,2,trim);box(cx-2,25,4,1,trim);
    box(cx-6,31,12,1,trim);
  }
  function versus(x,y,colour){
    for(const [j,line] of ['#   #  ####','#   # #    ','#   #  ### ',' # #      #','  #   #### '].entries()){
      for(let i=0;i<line.length;i++)if(line[i]==='#')box(x-5+i,y+j,1,1,colour);
    }
  }
  function play(league,t){
    const x=29+Math.round(15*(1-Math.abs(2*t-1)));
    const y=38-Math.round(9*Math.abs(Math.sin(2*Math.PI*t)));
    box(x,42,4,1,'#35526b');
    if(league==='NHL'||league==='AHL'){
      box(x,38,5,2,'#c4ebff');box(x+(t<.5?-4:6),39,3,1,'#699bcc');
    }else{
      const hoop=league==='NBA',fill=hoop?'#ff9245':'#fffae6',trim=hoop?'#733e25':'#fa7357';
      box(x+1,y,2,4,fill);box(x,y+1,4,2,fill);
      box(x+1,y+1,1,1,trim);box(x+2,y+2,1,1,trim);
    }
  }
  return (row,state,bounds,frame)=>{
    if(!bounds){
      if(!el.hidden)el.hidden=true;
      return;
    }
    if(el.hidden)el.hidden=false;
    const {left,top,right,bottom,scale,pin,small,badge}=bounds;
    const w=(right-left)/scale,h=(bottom-top)/scale,t=frame/24;
    el.style.left=left+'px';
    el.style.top=(top-2+Math.round(2*Math.cos(t*2*Math.PI)))+'px';
    const ready=atlas?.naturalWidth>0;
    // Keep the exact CSS footprint and pixel geometry. Draw both team
    // crests into a denser backing store instead of stretching the 22 px tile.
    density=ready&&atlas.large?.naturalWidth&&!badge&&row.code?scale:1;
    const key=[row.start,row.league,row.code,row.title,state.label,state.score,ready,scale,w,density].join('/');
    const live=!!state.at&&state.active;
    if(key!==stamp){
      stamp=key;previous='';
      el.style.width=(right-left)+'px';el.style.height=(bottom-top)+'px';
      canvas.width=w*density;canvas.height=h*density;
      ctx.scale(density,density);
      icons=row.code&&ready?[row.code,'TOR'].map(code=>row.league+':'+code):[];
      if(icons.some(key=>!Crests.keys.includes(key)))icons=[];
      el.classList.toggle('compact',small);
      el.classList.toggle('letters',!!row.code&&!icons.length);
      el.classList.toggle('badge',badge);
      el.classList.toggle('mini',scale<2);
      el.classList.toggle('concert',!row.code);
      el.classList.toggle('live',live);
      el.classList.toggle('active',state.active);
      const line=row.league+' · '+state.label;
      caption.textContent=line.length>16?state.label:line;
      if(row.code)away.textContent=row.code;
      else if(badge)away.textContent=row.name.split(/[ -]/).map(w=>w[0]).join('');
      else if(small&&row.name.length>15){
        const words=row.name.split(' ');
        away.textContent=words[0].length>=14?words[0]:words[0][0]+'. '+words.at(-1);
      }else away.textContent=row.name;
      result.textContent=row.code?(state.score||'VS'):'';
      result.hidden=!state.score;
      home.textContent=row.code?'TOR':'';
      el.title=[row.title,row.venue,line,state.score].filter(Boolean).join(' · ');
      el.setAttribute('aria-label',el.title+' · Open events');
    }
    if(previous===frame+'/'+pin)return;
    previous=frame+'/'+pin;
    const accent=live?'#9effc9':state.active?'#ffcc83':'#d4ecff';
    ctx.clearRect(0,0,w,h);
    bubble(w,h,pin,accent,badge);
    if(row.code){
      if(icons.length){
        const cx=badge?Math.round(w*.23):small?14:16;
        const size=badge?w-2*cx-12:small?12:22,cy=badge?13-size/2:small?11:14;
        paintCrest(ctx,atlas,icons[0],cx-size/2,cy,size);
        paintCrest(ctx,atlas,icons[1],w-cx-size/2,cy,size);
      }else if(!small){
        jersey(16,row.league,false);jersey(w-16,row.league,true);
      }
      if(!state.score)versus(w/2,badge?10:small?15:20,accent);
      if(!small)play(row.league,t);
    }else{
      for(let i=0;i<(badge?9:13);i++){
        const height=Math.round((small?3:10)*(1+.85*Math.sin(i+Math.PI*2*t)));
        box(w/2-(badge?17:25)+i*4,small?17:31,2,-height,i%2?'#fa99ce':'#98deff');
      }
    }
  };
}

function eventControls(data,select,refresh,anchors){
  const $=key=>document.getElementById(key),rows=Events.fixtures(data);
  const dialog=$('fixtures'),list=$('eventList'),from=$('eventDate'),venue=$('venue');
  const query=$('eventSearch');
  const primary=$('board'),secondary=primary.cloneNode(true);
  secondary.id='otherBoard';primary.after(secondary);
  let featured;
  const atlas=eventCrests(()=>{
    refresh();
    if(dialog.open&&featured)showCrests(featured);
  });
  const boards=[eventBoard(primary,atlas),eventBoard(secondary,atlas)];
  const format=new Intl.DateTimeFormat('en-CA',{month:'short',day:'numeric',year:'numeric',timeZone:'America/Toronto'});
  let live=null,request=null,report=null,stamp,choices=[],preference;
  function jump(row){
    if(!row)return;
    $('showBoard').checked=true;
    preference=row.park;select(row);
    dialog.close();
  }
  function showCrests(row){
    const card=list.querySelector('.matchup');
    if(!card||!atlas?.naturalWidth)return;
    const size=54;
    for(const [i,code] of [row.code,'TOR'].entries()){
      const mark=card.querySelectorAll('canvas')[i];
      mark.width=mark.height=size;
      mark.hidden=!paintCrest(mark.getContext('2d'),atlas,row.league+':'+code,0,0,size);
    }
  }
  // Keep the selected game first on double-booked nights. The larger
  // emblems can be inspected here without covering the stadium in the city.
  function matchup(btn,row){
    btn.className='matchup';
    const side=code=>{
      const team=document.createElement('span'),mark=document.createElement('canvas');
      team.className='team';mark.hidden=true;mark.setAttribute('aria-hidden','true');
      team.append(mark,code);
      return team;
    };
    const copy=document.createElement('span'),time=document.createElement('b'),meta=document.createElement('span');
    time.textContent=row.league+' · '+row.time;
    meta.className='meta';meta.textContent=format.format(row.start)+' · '+row.venue;
    copy.append(time,row.title,meta);
    btn.append(side(row.code),copy,side('TOR'));
    btn.setAttribute('aria-label','Preview '+row.title+' · '+time.textContent+' · '+meta.textContent);
  }
  function browse(selected){
    const {later,earlier}=Events.search(rows,from.value,venue.value,query.value);
    const focus=later.indexOf(selected);
    if(focus>0)later.unshift(...later.splice(focus,1));
    const results=later.concat(earlier);
    featured=results[0]?.code?results[0]:null;
    list.replaceChildren();list.scrollTop=0;
    if(!results.length)list.textContent=query.value?'No matches. Try another name or venue.':
      'No more fixtures in this snapshot. Try an earlier date.';
    for(const row of results){
      if(row===earlier[0]){
        const divider=document.createElement('li');
        divider.className='earlier';divider.textContent='Before '+from.value;
        list.append(divider);
      }
      const li=document.createElement('li'),btn=document.createElement('button');
      const meta=document.createElement('span'),source=document.createElement('a');
      meta.className='meta';
      meta.textContent=format.format(row.start)+' · '+row.time+' · '+row.venue;
      if(row===featured)matchup(btn,row);
      else{btn.textContent=row.title;btn.append(meta)}
      btn.onclick=()=>jump(row);
      source.href=row.url;source.target='_blank';source.rel='noopener noreferrer';
      source.textContent='Info ↗';source.setAttribute('aria-label',row.title+' details');
      li.append(btn,source);list.append(li);
    }
    if(featured)showCrests(featured);
  }
  function open(selected){
    from.value=selected?.date||stamp||Toronto.civil(Date.now()).date;
    venue.value=query.value='';
    const today=Toronto.civil(Date.now()).date;
    live=rows.find(row=>row.id&&row.date===today&&Date.now()<row.end+3*3600000);
    $('scores').hidden=!live;
    $('scoreNote').hidden=true;
    browse(selected);dialog.showModal();dialog.scrollTop=0;
  }
  $('events').onclick=()=>open(choices[0]?.row);
  primary.onclick=()=>open(choices[0]?.row);
  secondary.onclick=()=>open(choices[1]?.row);
  from.onchange=venue.onchange=query.oninput=()=>browse();
  query.onkeydown=e=>{
    if(e.key==='Enter'&&!e.isComposing){
      // Closing the dialog restores focus to the originating board. Consume
      // the key so that it cannot click that button and reopen the dialog.
      e.preventDefault();
      list.querySelector('button')?.click();
    }
  };
  $('sample').onclick=()=>jump(rows.find(r=>r.id===822803)??rows.find(r=>r.id));
  $('boardStyle').onchange=$('showBoard').onchange=$('showConfetti').onchange=refresh;
  $('scores').onclick=async()=>{
    const target=live;
    if(!target||request)return;
    request=new AbortController();
    const note=$('scoreNote'),timer=setTimeout(()=>request?.abort(),8500);
    $('scores').disabled=true;note.hidden=false;note.textContent='Checking MLB…';
    try{
      report=await Events.read(target,request.signal);
      note.textContent=target.code+' '+(report.score||'at')+' TOR · '+report.label+' · '+Toronto.civil(report.at).time;
      refresh();
    }catch{note.textContent='MLB update unavailable. Showing the schedule.'}
    finally{clearTimeout(timer);request=null;$('scores').disabled=false}
  };
  dialog.addEventListener('close',()=>request?.abort());
  function update(m,time,isLive,view){
    if(stamp!==m.date&&view!=='stadium'&&view!=='arena')preference=undefined;
    stamp=m.date;
    const venue=view==='stadium'?true:view==='arena'?false:preference;
    choices=Events.venues(rows,stamp,time,venue).map(row=>({
      row,state:Events.phase(row,time,isLive?report:null)
    }));
    m.arena=Events.arenaProgram(choices);
    $('eventDot').hidden=choices.length===0;
    // Keep later fixtures in Events without covering the midnight light show.
    if(m.lights?.fireworks)choices=choices.filter(({state})=>state.active);
    m.celebrate=$('showConfetti').checked&&m.aperture>.01&&
      choices.some(({row,state})=>row.league==='MLB'&&state.active);
  }
  function draw(b,camera,seconds,moving,view){
    const enabled=$('showBoard').checked&&view!=='rail'&&choices.length;
    const host=$('art'),width=host.clientWidth,height=host.clientHeight;
    const blocked=enabled&&b?[towerBounds(b,width,height)]:[];
    if(enabled){
      // Controls float above the canvas. Use their rendered coordinates,
      // including transforms and the offset of a phone's landscape panel.
      const rect=host.getBoundingClientRect();
      const ids=['sceneTools','placeLabel','cameraBar','expand'];
      if(!host.matches('.fill,:fullscreen'))ids.push('brand','views','utilities','dock');
      for(const id of ids){
        const el=$(id);
        if(!el||el.hidden)continue;
        const r=el.getBoundingClientRect();
        if(!r.width||!r.height||r.top>=rect.bottom||r.bottom<=rect.top||
           r.left>=rect.right||r.right<=rect.left)continue;
        blocked.push({left:r.left-rect.left,top:r.top-rect.top,
                      right:r.right-rect.left,bottom:r.bottom-rect.top});
      }
    }
    for(const [i,board] of boards.entries()){
      const {row,state}=choices[i]||{};
      let bounds;
      if(row&&enabled){
        // Lift the pointer to the projected roof rim on both camera models.
        const reach=row.park?106:72;
        let x,y,rightEdge;
        if(b){
          const target=row.park?[...anchors.stadium.slice(0,2),82]:anchors.arena;
          const point=Camera.project(b,target);
          x=point.x*width;
          y=(point.y-reach*b.eye[2]/b.extent[1])*height;
        }else{
          const [east,south,z]=row.anchor,[c,s]=camera.rotation;
          const k=Math.min(width/2320,height/1316);
          // Keep the tower and observation deck visible in the left-hand crop.
          if(row.park)rightEdge=width/2+(camera.origin[0]-1160-42)*k;
          x=width/2+(camera.origin[0]+camera.zoom*(c*east-s*south)-1160)*k;
          y=height/2+(camera.origin[1]+camera.zoom*(camera.squash*(s*east+c*south-reach)-z)-658)*k;
        }
        bounds=boardBounds(x,y,width,height,$('boardStyle').value==='compact',blocked,rightEdge);
        if(bounds)blocked.push(bounds);
      }
      board(row,state,bounds,moving?Math.floor(seconds*8)%24:6);
    }
  }
  return {draw,update};
}
