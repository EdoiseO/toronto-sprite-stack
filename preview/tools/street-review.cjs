// Build review links from the same street centrelines used by Places.
// No map tiles or panoramas are requested. See CONTRIBUTING.md.
'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {createHash}=require('node:crypto');
const path=require('node:path');
const streetQueue=require('./street-queue.cjs');
const streetSky=require('./street-sky.cjs');
const streets = require('../../clock/data/streets.json');
const { coords } = require('../../clock/places.js');
const bookmarks = require('../../clock/bookmarks.js')({clear:{}}, () => ({getItem:()=>null}));
const publicPlayer = 'https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site/';
const localPlayer = 'http://127.0.0.1:8053/';
const angle = n => (Math.round(n) % 360 + 360) % 360;
const at = (x,y,z) => x + ',' + y + ',' + z;
const roads = Object.entries(streets).map(([name,[, ...lines]]) => ({name,lines}));
const names = new Map();
for(const {name,lines} of roads){
  for(const [x,y,u,v,z] of lines){
    for(const key of [at(x,y,z),at(u,v,z)]){
      if(!names.has(key)) names.set(key,new Set());
      names.get(key).add(name);
    }
  }
}

// Follow connected segments between shared nodes. Split at junctions and
// changes of elevation, preserving disconnected portions of the same road.
function stops(road){
  const {name,lines} = road;
  const graph = new Map(), seen = new Set(), result = [];
  const points = lines.map(([x,y,u,v,z])=>[[x,y,z],[u,v,z]]);
  for(const [id,pair] of points.entries()) for(const p of pair){
    const k = at(...p);
    if(!graph.has(k)) graph.set(k,[]);
    graph.get(k).push(id);
  }
  const boundary = k => graph.get(k).length !== 2 || names.get(k).size > 1;
  const xy = [...graph.keys()].map(k=>k.split(',').map(Number));
  const span = i => Math.max(...xy.map(p=>p[i])) - Math.min(...xy.map(p=>p[i]));
  const axis = span(0)>=span(1)?0:1;
  function trace(key,first){
    const chain = [];
    let total = 0, id = first, from = key;
    while(id !== undefined && !seen.has(id)){
      seen.add(id);
      let [a,b] = points[id];
      if(at(...a)!==from) [a,b]=[b,a];
      const length = Math.hypot(b[0]-a[0],b[1]-a[1]);
      if(length) chain.push({a,b,begin:total,length});
      total+=length;
      from=at(...b);
      if(boundary(from)) break;
      id=graph.get(from).find(i=>!seen.has(i));
    }
    if(!total) return;
    const cross=[...new Set([...names.get(key),...names.get(from)])].filter(n=>n!==name);
    const count = Math.ceil(total/80);
    for(let i=0;i<count;i++){
      const d=total*(i+.5)/count;
      const {a,b,begin,length}=chain.find(e=>e.begin+e.length>=d);
      const t=(d-begin)/length,dx=b[0]-a[0],dy=b[1]-a[1];
      const heading=angle(Math.atan2(dx,-dy)*180/Math.PI);
      const pos={x:Math.round(a[0]+t*dx),y:Math.round(a[1]+t*dy),z:a[2],cross,
        heading:angle(heading+(b[axis]<a[axis]?180:0))};
      // Two parallel carriageways can have almost the same review point.
      if(!result.some(p=>p.z===pos.z && Math.hypot(p.x-pos.x,p.y-pos.y)<15 &&
          Math.abs(Math.sin((p.heading-pos.heading)*Math.PI/180))<.34))result.push(pos);
    }
  }
  for(const [key,ids] of graph)if(boundary(key))for(const id of ids)trace(key,id);
  for(const [key,ids] of graph)for(const id of ids)trace(key,id);
  assert.equal(seen.size,lines.length);
  const primary = axis?'y':'x', secondary=axis?'x':'y';
  return result.sort((a,b)=>a[primary]-b[primary] || a[secondary]-b[secondary]);
}

const maps='https://www.google.com/maps/@?api=1&map_action=';
function review(road,p,index){
  const location=coords([p.x,p.y]);
  const encoded=encodeURIComponent(location);
  const pano=h=>maps+'pano&viewpoint='+encoded+'&heading='+h+'&pitch=12&fov=86';
  const satellite=maps+'map&center='+encoded+'&zoom=19&basemap=satellite';
  const mapPin='https://www.google.com/maps/search/?api=1&query='+encoded;
  const scene=(pose,time)=>bookmarks.link({view:'city',kind:'clear',time:Date.parse(time),pose});
  const day='2026-12-13T18:00:00Z',night='2026-12-14T00:10:00Z';
  const sides=[-90,90].map(turn=>{
    const heading=angle(p.heading+turn),rad=heading*Math.PI/180;
    // Camera yaw describes the eye looking back toward the target.
    const pose=[p.x+Math.round(32*Math.sin(rad)),p.y-Math.round(32*Math.cos(rad)),p.z+50,
      -heading,38,310];
    return {heading,streetView:pano(heading),day:scene(pose,day),night:scene(pose,night)};
  });
  const key=createHash('sha256').update(JSON.stringify([road.name,location,p.z,p.heading])).digest('hex').slice(0,16);
  return {key,street:road.name,stop:index+1,position:[p.x,p.y,p.z],location,cross:p.cross,
    satellite,mapPin,along:pano(p.heading),roof:scene([p.x,p.y,p.z+40,0,74,365],day),sides};
}
for(const road of roads)road.stops=stops(road).map((p,i)=>review(road,p,i));
const all=roads.flatMap(r=>r.stops);
assert.equal(new Set(all.map(p=>p.key)).size,all.length,'Duplicate street review location');

// A README edit should not invalidate the entire city survey. A new mesh,
// texture or building shader must not inherit the previous model's verdicts.
function modelId(){
  const digest=createHash('sha256');
  for(const file of ['orbit.js','orbit.glsl','landmarks.js','landmarks.glsl','camera.js','solar.js',
    'data/orbit.gz','data/orbit.json',...['ground','dark','water','day','night'].map(n=>'data/orbit-'+n+'.png')]){
    digest.update(fs.readFileSync(path.join(__dirname,'../../clock',file)));
  }
  return digest.digest('hex').slice(0,16);
}

function check(){
  skyImage();
  const {upper}=streetSky();
  for(const road of roads){
    assert.ok(road.stops.length,road.name);
    for(const s of road.stops){
      const [a,b]=s.sides;
      assert.equal(angle(b.heading-a.heading),180);
      const pin=new URL(s.mapPin);
      assert.equal(pin.origin+pin.pathname,'https://www.google.com/maps/search/');
      assert.equal(pin.searchParams.get('query'),s.location);
      assert.equal(pin.searchParams.get('api'),'1');
      assert.equal(new URL(s.satellite).searchParams.get('basemap'),'satellite');
      for(const side of s.sides){
        assert.equal(Number(new URL(side.streetView).searchParams.get('heading')),side.heading);
        assert.equal(angle(-bookmarks.fromLink(side.day).pose[3]),side.heading);
        for(const link of [side.day,side.night]){
          const low=bookmarks.fromLink(link),high=bookmarks.fromLink(upper(link));
          assert.deepEqual(high,{...low,pose:[...low.pose.slice(0,2),s.position[2]+155,low.pose[3],30,420]});
        }
      }
      for(const url of [s.satellite,s.along,a.streetView,b.streetView]){
        const {origin,searchParams:q}=new URL(url);
        assert.equal(origin,'https://www.google.com');
        assert.equal(q.get('api'),'1');
        assert.equal(q.get('viewpoint')||q.get('center'),s.location);
        assert.equal(q.get('map_action'),url===s.satellite?'map':'pano');
      }
      for(const id of [s.roof,a.day,a.night,b.day,b.night]){
        const item=bookmarks.fromLink(id);
        assert.ok(item && item.view==='city',s.street+' '+s.stop);
        assert.equal(bookmarks.link(item),id);
      }
      for(const side of s.sides)assert.deepEqual(bookmarks.fromLink(side.day).pose,bookmarks.fromLink(side.night).pose);
      const [x,y,z]=s.position;
      assert.ok(road.lines.some(([u,v,x2,y2,h])=>{
        const dx=x2-u,dy=y2-v;
        const t=Math.max(0,Math.min(1,((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy)));
        return z===h && Math.hypot(u+t*dx-x,v+t*dy-y)<.72;
      }),s.street+' '+s.stop);
    }
  }
  console.log(roads.length+' street entries, '+all.length+' stops, '+all.length*2+' opposing views checked');
}

// Runs in the standalone review page. All notes remain in the current tab.
function reviewer(roads,publicPlayer,localPlayer,model,options,queue,kit,readReports){
  const $=id=>document.getElementById(id);
  const notes=new Map();
  const street=$('street'), slider=$('stop'), sides=[$('faceA'),$('faceB')];
  const map=$('map'), ctx=map.getContext('2d');
  const stops=roads.flatMap(r=>r.stops);
  const colours={claimed:'#b6a8ff',match:'#89ecbc',fix:'#ff8573',unclear:'#8dccff'};
  let shared;
  $('tracker').href=queue.url;
  const prompt='Review one unclaimed stop in https://github.com/'+queue.repo+'/tree/feature/toronto-solar-clock. '+
    'Read AGENTS.md and preview/tools/STREET-REVIEW.md. Use my signed-in GitHub CLI to post one public claim in '+
    queue.url+' and edit that same comment with the findings. Inspect the model roof and both sides by day and night. '+
    'Check each building against real daytime and after-dark sources. Record ordinary lighting, dark areas, '+
    'viewpoint and date in afterDark for each side. Flag partial views, event lighting and missing evidence. '+
    'Send me the comment link and local contact sheet, then stop. '+
    'Leave city files untouched and do not upload screenshots.';
  // The user can give a friend one precise stop. Never put external report
  // text, free-form notes or landmark labels into the shareable prompt.
  function agentPrompt(){
    if(!current)return;
    const selected=$('useStop').checked;
    const stop=sky.targetStop()||current;
    const name=stop.street+', stop '+stop.stop;
    const busy=shared?.claims.has(stop.key),done=shared?.reports.has(stop.key);
    $('selectedStop').textContent=name+(busy?' · In progress':done?' · Recheck':'');
    const task=(done?'Recheck ':'Review ')+name+' ('+stop.location+') only. '+
      'Check the queue before claiming. If unavailable, stop without claiming another location. '+
      (done?'Use --recheck for this completed stop. ':'');
    $('agentText').value=selected?task+prompt.replace('Review one unclaimed stop in','Use'):prompt;
    $('agentCopy').textContent=selected&&busy?'Already in progress':'Copy prompt';
    $('agentCopy').disabled=!!(selected&&busy);
  }
  $('useStop').onchange=agentPrompt;
  $('agentCopy').onclick=async()=>{
    try{
      await navigator.clipboard.writeText($('agentText').value);
      $('agentCopy').textContent='Prompt copied';
    }catch{
      $('agentText').select();
      $('agentCopy').textContent='Copy the selected prompt';
    }
  };
  function teamNote(){
    agentPrompt();
    const area=$('finding');
    area.replaceChildren();
    if(!shared)return;
    const claim=shared.claims.get(current.key),report=shared.reports.get(current.key);
    const older=shared.previous.get(current.key);
    for(const item of [claim,report,older]){
      if(!item)continue;
      const a=document.createElement('a');
      a.href=item.link;a.target='_blank';a.rel='noopener noreferrer';
      a.textContent=(item===older?'Earlier model · ':'')+queue.labels[item.state]+' ↗';
      const p=document.createElement('p');
      p.append(a,item.next?'  '+item.next:'  Until '+new Date(item.expires).toLocaleTimeString());
      area.append(p);
      if(item===report){
        const night=document.createElement('p');
        night.textContent=item.nightDue!==false?'☾ Night check open · Verify ordinary lighting on both sides.':
          '☾ Both sides have real night references.';
        area.append(night);
      }
    }
    if(!area.childElementCount)area.textContent='Available for a review';
  }
  function route(hash){
    key=hash;
    if(location.hash.slice(1)!==key)location.replace('#'+key);
  }
  const base=()=>$('player').value==='local'?localPlayer:publicPlayer;
  const sky=kit.mount({box:options.box,model,stops,notes,followups:options.followups,select:jump,base,
    onFollow:p=>{route('sky/flag/'+(options.followups.indexOf(p)+1));agentPrompt()}});
  function jump(s){
    if(s)show(roads.findIndex(r=>r.name===s.street),s.stop);
  }
  function listUpdates(items){
    $('activity').replaceChildren(new Option(options.followups.length?'Jump to a location…':'Jump to an update…',''));
    for(const item of items){
      const p=stops.find(s=>s.key===item.key);
      const old=shared.previous.get(p.key)===item?'Earlier model · ':'';
      $('activity').add(new Option(old+queue.labels[item.state]+' · '+p.street+' · '+p.stop,p.key));
    }
    if(options.followups.length){
      const group=document.createElement('optgroup');
      group.label='Local follow-ups';
      options.followups.forEach((p,i)=>group.append(new Option(p.label,'flag/'+(i+1))));
      $('activity').append(group);
    }
    $('activity').disabled=!items.length&&!options.followups.length;
  }
  listUpdates([]);
  $('activity').onchange=()=>{
    const value=$('activity').value;
    if(!value)return;
    if(value.startsWith('flag/')){
      mode(true);
      openFlag(options.followups[Number(value.slice(5))-1]);
    }else jump(stops.find(p=>p.key===value));
    $('activity').selectedIndex=0;
  };
  let expiry;
  function loadReports(snapshot){
    clearTimeout(expiry);
    shared=kit.restore(snapshot);
    const claims=[...shared.claims.values()];
    if(claims.length){
      const next=Math.min(...claims.map(c=>c.expires));
      expiry=setTimeout(()=>loadReports(snapshot),Math.min(queue.lease,next-Date.now()+1));
    }
    const items=[...claims,...shared.reports.values(),...shared.previous.values()].sort((a,b)=>b.updated-a.updated);
    const open=stops.filter(p=>!shared.claims.has(p.key)&&!shared.reports.has(p.key)).length;
    const stamp=new Date(shared.asOf).toLocaleString([], {month:'short',day:'numeric',hour:'numeric',minute:'2-digit'});
    $('shared').textContent=shared.reports.size+' reviewed · '+claims.length+' in progress · '+open.toLocaleString()+' open';
    $('asOf').textContent='Updated '+stamp;
    listUpdates(items);
    if(current){teamNote();draw()}
  }
  $('sync').onclick=async()=>{
    $('sync').disabled=true;$('shared').textContent='Reading public reports…';
    try{
      const comments=await readReports(queue.path);
      loadReports(kit.snapshot(queue.ledger(stops,model,comments)));
    }catch{
      $('shared').textContent=shared?'Refresh failed. Showing the last report snapshot.':'Could not refresh. Open the issue to see the latest reports.';
    }finally{$('sync').disabled=false}
  };
  let active=0, current, display=[], key,skyMode=false;
  const direction=h=>['N','NE','E','SE','S','SW','W','NW'][Math.round(h/45)%8];
  const code=()=>current.street+' · '+current.stop+' · '+current.location;
  function links(){
    const pose=$('upper').checked?kit.upper:link=>link;
    $('roof').href=base()+current.roof;
    $('satellite').href=current.satellite;
    $('pin').href=current.mapPin;
    $('along').href=current.along;
    current.sides.forEach((s,i)=>{
      sides[i].textContent='View '+direction(s.heading)+' · '+s.heading+'° ↗';
      sides[i].href=s.streetView;
      $('day'+i).href=base()+pose(s.day);
      $('night'+i).href=base()+pose(s.night);
    });
  }
  function draw(){
    if(skyMode){sky.refresh(current,shared);return}
    const w=map.clientWidth,h=map.clientHeight,s=Math.min(w/455,h/350);
    const dpr=Math.min(devicePixelRatio||1,2);
    map.width=Math.round(w*dpr);map.height=Math.round(h*dpr);
    ctx.scale(dpr,dpr);
    const [cx,cy]=current.position,pt=(x,y)=>[w/2+(x-cx)*s,h/2+(y-cy)*s];
    ctx.fillStyle='#102638';ctx.fillRect(0,0,w,h);
    function line(x,y,u,v,color,width){
      ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);
      ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
    }
    ctx.lineCap='round';ctx.lineJoin='round';
    for(let n=-10;n<=10;n++){
      line(0,h/2+n*50*s,w,h/2+n*50*s,'#183348',1);
      line(w/2+n*50*s,0,w/2+n*50*s,h,'#183348',1);
    }
    const labels=[];
    for(const r of roads){
      let best;
      ctx.beginPath();
      for(const [x1,y1,x2,y2] of r.lines){
        const [x,y]=pt(x1,y1),[u,v]=pt(x2,y2);
        ctx.moveTo(x,y);ctx.lineTo(u,v);
        const a=(x+u)/2,b=(y+v)/2,length=Math.hypot(x-u,y-v);
        if(a<70||a>w-70||b<45||b>h-42||Math.hypot(a-w/2,b-h/2)<83)continue;
        if(!best||length>best.length)best={a,b,length,name:r.name};
      }
      ctx.strokeStyle='#36556b';ctx.lineWidth=4;ctx.stroke();
      if(best&&r!==roads[active])labels.push(best);
    }
    const r=roads[active];
    for(const [x,y,u,v] of r.lines)line(...pt(x,y),...pt(u,v),'#ffbc51',5);
    ctx.font='500 11px system-ui';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.lineWidth=4;ctx.strokeStyle='#102638';ctx.fillStyle='#b2cdda';
    const placed=[];
    for(const {a,b,name} of labels.sort((a,b)=>b.length-a.length)){
      const len=ctx.measureText(name).width;
      if(a<len/2+10||a>w-len/2-10||placed.some(([x,y,l])=>Math.abs(x-a)<(l+len)/2+16&&Math.abs(y-b)<35))continue;
      ctx.strokeText(name,a,b);ctx.fillText(name,a,b);
      placed.push([a,b,len]);if(placed.length===5)break;
    }
    display=[];
    function dot(x,y,r,fill){
      ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();
      ctx.strokeStyle='#102638';ctx.lineWidth=2;ctx.stroke();
    }
    for(const p of r.stops){
      const [x,y]=pt(...p.position);
      if(x<8||x>w-8||y<8||y>h-8||p===current)continue;
      const status=shared?.claims.get(p.key)||shared?.reports.get(p.key);
      dot(x,y,6,colours[status?.state]||(notes.has(p)?'#fff':'#ffde99'));display.push({x,y,p});
    }
    const x=w/2,y=h/2;
    for(const [i,side] of current.sides.entries()){
      const theta=side.heading*Math.PI/180,dx=Math.sin(theta),dy=-Math.cos(theta);
      const c=i?'#8cebc3':'#8dccff';
      line(x,y,x+dx*58,y+dy*58,c,2.5);
      dot(x+dx*58,y+dy*58,13,c);
      ctx.fillStyle='#102638';ctx.font='bold 13px system-ui';
      ctx.fillText(i?'B':'A',x+dx*58,y+dy*58);
    }
    dot(x,y,10,'#fff');dot(x,y,5,'#ec6726');
    ctx.font='bold 11px system-ui';ctx.fillStyle='#d8e7ef';
    ctx.fillText('N',w-24,17);line(w-24,29,w-24,45,'#d8e7ef',2);
    line(w-29,35,w-24,29,'#d8e7ef',2);line(w-19,35,w-24,29,'#d8e7ef',2);
    const scale=50*s;line(18,h-18,18+scale,h-18,'#d8e7ef',2);
    ctx.fillText('50 m',18+scale/2,h-29);
  }
  function show(idx,num){
    active=idx;street.value=String(idx);
    const r=roads[idx];
    slider.max=r.stops.length;
    slider.value=String(Math.max(1,Math.min(r.stops.length,num)));
    current=r.stops[Number(slider.value)-1];
    sky.resetSelection(current);
    $('prev').disabled=current.stop===1;$('next').disabled=current.stop===r.stops.length;
    $('count').textContent='Stop '+current.stop+' of '+r.stops.length;
    $('cross').textContent=current.cross.length?'Near '+current.cross.join(' / '):current.street;
    $('coords').textContent=current.location+(current.position[2]?' · Elevated road':'');
    map.setAttribute('aria-label','Street survey for '+code()+'. Use the stop slider to move.');
    route((skyMode?'sky/':'')+encodeURIComponent(r.name)+'/'+current.stop);
    const old=notes.get(current);
    $('state').value=old?.state||'';$('note').value=old?.note||'';
    $('nightNote').value=old?.nightNote||'';
    $('copied').textContent='';$('fallback').hidden=true;
    links();teamNote();draw();
  }
  function mode(isSky){
    skyMode=isSky;
    document.querySelector('main').classList.toggle('skyMode',isSky);
    $('skyCard').hidden=!isSky;
    $('viewSky').setAttribute('aria-pressed',isSky);
    $('viewStreet').setAttribute('aria-pressed',!isSky);
  }
  $('viewSky').onclick=()=>{mode(true);show(active,current.stop)};
  $('viewStreet').onclick=()=>{
    const p=sky.targetStop()||current;
    mode(false);jump(p);
  };
  function openFlag(flag){
    jump(kit.target(stops,flag).stop);
    sky.follow(flag);
  }
  function recall(){
    const parts=location.hash.slice(1).split('/');
    const skyHash=parts[0]==='sky';
    if(skyHash)parts.shift();
    mode(skyHash||!location.hash);
    const [part,n]=parts;
    let name;try{name=decodeURIComponent(part)}catch{}
    const i=roads.findIndex(r=>r.name===name),fallback=roads.findIndex(r=>r.name==='Front Street West');
    const flag=skyHash&&part==='flag'&&options.followups[Number(n)-1];
    if(flag){
      // A local flag opens without changing the public queue. Establish a
      // nearby street selection for the diagram if this hash was shared.
      openFlag(flag);
    }else if(i>=0&&Number.isInteger(Number(n)))show(i,Number(n));
    else if(skyMode&&shared?.reports.size){
      const newest=[...shared.reports.values()].sort((a,b)=>b.updated-a.updated)[0];
      jump(stops.find(p=>p.key===newest.key));
    }else{const j=Math.max(0,fallback);show(j,roads[j].stops.find(p=>Math.abs(p.position[0]+257)<5)?.stop||1)}
  }
  function update(){
    const state=$('state').value,note=$('note').value,nightNote=$('nightNote').value;
    if(state||note.trim()||nightNote.trim()) notes.set(current,{state,note,nightNote});else notes.delete(current);
    $('progress').textContent=notes.size.toLocaleString()+' private note'+(notes.size===1?'':'s');
    $('export').disabled=!notes.size;$('copied').textContent='';$('fallback').hidden=true;draw();
  }
  function report(p){
    const v=notes.get(p),a=p.sides[0],b=p.sides[1];
    return ['## '+p.street+' · stop '+p.stop+' · '+(v?.state||'Unreviewed'),p.location,
      v?.note||'', '### After dark',v?.nightNote||'Night check open',
      '[Map pin]('+p.mapPin+') · [Satellite]('+p.satellite+') · [Street A]('+a.streetView+') · [Street B]('+b.streetView+')',
      'Roof '+p.roof,'A '+a.day+'  '+a.night,'B '+b.day+'  '+b.night].join('\n');
  }
  roads.forEach((r,i)=>street.add(new Option(r.name,String(i))));
  street.onchange=()=>show(Number(street.value),1);
  slider.oninput=()=>show(active,Number(slider.value));
  $('prev').onclick=()=>show(active,current.stop-1);$('next').onclick=()=>show(active,current.stop+1);
  $('player').onchange=()=>{links();sky.updatePlayer()};
  $('upper').onchange=links;$('state').onchange=update;$('note').oninput=update;
  $('nightNote').oninput=update;
  map.onclick=e=>{
    const pick=display.find(p=>Math.hypot(e.offsetX-p.x,e.offsetY-p.y)<13);
    if(pick)show(active,pick.p.stop);
  };
  $('copy').onclick=async()=>{
    const data=report(current);
    try{await navigator.clipboard.writeText(data);$('copied').textContent='Review copied'}
    catch{$('fallback').hidden=false;$('fallback').value=data;$('fallback').select();$('copied').textContent='Select and copy below'}
  };
  $('export').onclick=()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([[...notes.keys()].map(report).join('\n\n')],{type:'text/markdown'}));
    a.download='Toronto-street-notes.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
  };
  window.addEventListener('hashchange',()=>{if(location.hash.slice(1)!==key)recall()});
  window.addEventListener('resize',draw);
  if(options.snapshot)loadReports(options.snapshot);
  recall();update();
}

async function readReports(path){
  const comments=[];
  for(let n=1;n<=50;n++){
    const response=await fetch('https://api.github.com/'+path+'/comments?per_page=100&page='+n,
      {credentials:'omit',cache:'no-store',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(15000)});
    if(!response.ok)throw Error('GitHub '+response.status);
    const page=await response.json();
    comments.push(...page);
    if(page.length<100)return comments;
  }
  throw Error('Too many pages');
}

function skyImage(){
  const box=JSON.parse(fs.readFileSync(path.join(__dirname,'sky-view.json'),'utf8'));
  assert.equal(box.image,'sky-view.jpg');
  assert.ok([box.x,box.y,box.width,box.height].every(Number.isFinite)&&box.width>0&&box.height>0);
  for(const {position:[x,y]} of all)assert.ok(x>=box.x&&x<=box.x+box.width&&y>=box.y&&y<=box.y+box.height,
    'Sky view must cover every street stop');
  box.image='data:image/jpeg;base64,'+fs.readFileSync(path.join(__dirname,box.image),'base64');
  return box;
}

// Local landmarks are suggestions for the next pass, never claims or reports.
function landmark(p,box){
  const {label,x,y,note,url}=p;
  assert.ok(typeof label==='string'&&label.trim()&&typeof note==='string'&&note.trim());
  assert.ok(Number.isFinite(x)&&x>=box.x&&x<=box.x+box.width&&Number.isFinite(y)&&y>=box.y&&y<=box.y+box.height);
  if(url){
    const ref=new URL(url);
    assert.ok(ref.protocol==='https:'&&!ref.username&&!ref.password,'Use a public HTTPS landmark reference.');
  }
  const item={label,position:[x,y],note,url,followup:true,street:p.street,stop:p.stop};
  streetSky().target(all,item);
  return item;
}

// Escape '<' in the embedded data so a street name cannot end the script.
function page({comments,asOf=Date.now(),followups=[]}={}){
  const model=modelId(),box=skyImage();
  const snapshot=comments?streetSky().snapshot(streetQueue().ledger(all,model,comments,+new Date(asOf)),asOf):null;
  const options={snapshot,box,followups:followups.map(p=>landmark(p,box))};
  const payload=JSON.stringify([roads,publicPlayer,localPlayer,model,options]).replaceAll('<','\\u003c');
  return `<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<link rel="icon" href="data:,">
<title>Toronto · Street review</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f4f5f1;color:#142e40;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1140px;margin:auto;padding:24px clamp(14px,3vw,36px)}
header,.row,.bar,footer,.nav,.controls{display:flex;align-items:center;gap:12px}
header,footer,.bar{justify-content:space-between;flex-wrap:wrap}
header{padding-bottom:20px;border-bottom:1px solid #cdd6d5}
h1,h2,p{margin:0}h1{font-size:26px;letter-spacing:-1px;line-height:1.2}h2{font-size:17px;letter-spacing:-.3px}
.eyebrow{font-size:10px;letter-spacing:1.5px;color:#59717b;text-transform:uppercase;font-weight:750}
svg{display:block;background:#102638;border-radius:10px}
.dim,footer,#copied{color:#48616b;font-size:13px}
.controls{margin:20px 0;align-items:flex-end;flex-wrap:wrap;gap:20px}
.controls>div{flex:1;min-width:210px}
.controls>.nav{flex:1.4;min-width:min(330px,100%);height:42px;gap:8px}
label,.lab{display:block;margin-bottom:5px;font-weight:600;font-size:13px}
button,select,a.btn,textarea{font:inherit;font-size:14px;font-weight:560;color:inherit;background:#fff;border:1px solid #cbd6d6;border-radius:8px;padding:10px 12px;min-height:41px}
button,a.btn,select,input{cursor:pointer}
select,textarea{width:100%;line-height:1.4}
button:hover:not(:disabled),a.btn:hover,select:hover{background:#edf5f2;border-color:#549082}
:focus-visible{outline:3px solid #3595bb;outline-offset:2px}
button:disabled{opacity:.48;cursor:default}
.nav button{font-size:19px;line-height:1;padding:8px 12px}
.nav div{flex:1;text-align:center;min-width:0;font-size:13px;font-weight:650}
input[type=range]{display:block;accent-color:#00715f;width:100%;margin:1px 0}
.grid{display:grid;grid-template-columns:1.38fr 1fr;gap:18px}
.card{background:white;border:1px solid #d6dddc;border-radius:13px;overflow:hidden;min-width:0}
.pad{padding:20px}
canvas{width:100%;display:block;height:clamp(290px,34vw,355px);cursor:crosshair}
.caption{padding:15px 18px}
#cross{font-size:16px;line-height:1.4;margin-bottom:4px}
#coords{font:12px ui-monospace,monospace}
a{color:#116455;text-underline-offset:3px}
a.btn{display:inline-flex;text-decoration:none;align-items:center;justify-content:center;color:#123f38;line-height:1.3;padding:9px 11px}
.tiles{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0}
a.primary,button.primary{background:#146450;color:white;border-color:#146450}
a.primary:hover,button.primary:hover:not(:disabled){background:#0c4b3e;color:white}
.side{display:grid;grid-template-columns:26px 1fr auto auto;gap:7px;align-items:center;padding-top:10px}
.side b{height:25px;display:grid;place-items:center;background:#badfff;border-radius:50%;font-size:13px}
.side.b b{background:#9cefce}
.side a.btn{font-size:13px;padding:8px 9px}
hr{border:0;border-top:1px solid #e0e6e4;margin:16px 0}
p.dim{margin-top:7px}
.notes{margin-top:18px}
.team{margin-top:16px;display:flex;align-items:center;flex-wrap:wrap;gap:12px;padding:14px 18px}
.team div{flex:1;min-width:min(260px,100%)}.team select{width:min(100%,240px)}
.team h2 a{font-size:12px;margin-left:9px;font-weight:550}
#finding:not(:empty){padding-top:9px;font-size:13px;overflow-wrap:anywhere}
.team button{min-width:132px}
.team details{width:100%;font-size:14px}
.team summary{font-weight:650;color:#116455;cursor:pointer}
.team textarea{margin:10px 0;padding:10px;font-size:13px}
.team details .row{flex-wrap:wrap}
@media(max-width:540px){.team select,.team button{width:100%}}
.controls2{display:grid;grid-template-columns:minmax(150px,1fr) 2.7fr;gap:15px;margin:12px 0}
textarea{font-weight:400;display:block;resize:vertical;min-height:64px}
textarea::placeholder{color:#6c7d81}
#fallback[hidden]{display:none}
footer{padding:17px 0 0;font-size:12px}
@media(max-width:850px){.grid{grid-template-columns:1fr}.controls{gap:12px}.controls>.nav{order:3;flex-basis:100%}canvas{height:275px}.pad{padding:16px}}
@media(max-width:540px){.controls2{grid-template-columns:1fr}.row.actions{flex-wrap:wrap}.side{gap:5px}.side a.btn{font-size:12px;padding:7px 5px}.controls>div{min-width:100%}.controls{margin:14px 0}header{gap:8px}main{padding-top:15px}h1{font-size:22px}a.btn{font-size:13px}}
${fs.readFileSync(path.join(__dirname,'street-sky.css'),'utf8')}
</style>
<main>
<header>
<div class="row">
<svg width="46" height="46" viewBox="0 0 46 46" aria-hidden="true" shape-rendering="crispEdges"><path fill="#89dabd" d="M6 37V23h6v14h2V19h4v18h4V17h-3v-4h3V6h2v7h3v4h-3v20h5V24h5v13h2V20h4v17Z"/><path fill="#ffbc51" d="M30 9h5v2h2v5h-2v2h-5v-2h-2v-5h2Z"/></svg>
<div><div class="eyebrow">Toronto Sprite Stack</div><h1>Street review</h1></div>
</div>
<div class="modes" role="group" aria-label="Map view">
  <button id="viewSky" aria-pressed="true">Sky view</button>
  <button id="viewStreet" aria-pressed="false">Street diagram</button>
</div>
<div class="dim" id="progress"></div>
</header>
<section class="card team">
<div><h2>Community checks <a id="tracker">GitHub issue ↗</a></h2>
<p class="dim" id="shared" role="status">Refresh to read public reports. Your notes stay here.</p></div>
<span id="asOf" class="dim"></span>
<select id="activity" aria-label="Jump to a location" disabled><option>Jump to an update…</option></select>
<button id="sync" class="primary">Refresh reports</button>
</section>
<div class="workbench">
<section class="card" id="skyCard" hidden aria-label="Sky view">
<div class="skyTop bar">
  <div id="skyFilters" role="group" aria-label="Street coverage"></div>
  <div class="zoom" role="group" aria-label="Sky view controls">
    <button id="skyOut" aria-label="Zoom out">−</button><button id="skyIn" aria-label="Zoom in">+</button>
    <button id="skyReset" title="Show the whole city">Fit city</button>
    <button id="skyCentre" title="Zoom to the selected marker">Locate</button>
  </div>
</div>
<div class="plot">
  <canvas id="sky" tabindex="0" role="group" aria-label="Toronto street stops, north up" aria-describedby="skyHelp skyReadout"></canvas>
  <span class="north" aria-hidden="true">↑ N</span>
  <span id="skyMark" hidden></span>
</div>
<div class="skyBottom">
  <div id="skyLegend" role="group" aria-label="Filter by finding"></div>
  <p id="skyHelp" class="dim">Select a stop, drag to pan or pinch to zoom. Use arrow keys to step through results and Enter to zoom in.</p>
  <p class="dim" id="skyWarning"></p>
  <span class="srOnly" id="skyReadout" role="status"></span>
</div>
</section>
<aside class="card" id="skyFollow" hidden aria-label="Local follow-up">
  <div class="bar"><div class="eyebrow">Local follow-up</div><button id="skyBack" aria-label="Return to selected stop">×</button></div>
  <h2 id="skyName"></h2>
  <p id="skyNote"></p>
  <p class="dim">This landmark is on your list. It has no effect on public claims or coverage.</p>
  <div id="skyPlayer"></div>
  <div class="side">
    <b id="skySide"></b><span>Upper floors<br><small class="dim" id="skyModel"></small></span>
    <a id="skyDay" class="btn" aria-label="Upper floors by day">Day ↗</a>
    <a id="skyNight" class="btn" aria-label="Upper floors at night">Night ↗</a>
  </div>
  <div class="row"><button id="skyNearest"></button><a id="skyLink" target="_blank" rel="noopener noreferrer">Reference ↗</a></div>
</aside>
<div id="inspector">
<div id="stopControls" class="controls">
<div><label for="street">Street or drive</label><select id="street"></select></div>
<div class="nav"><button id="prev" aria-label="Previous stop">←</button><div><label id="count" for="stop"></label><input type="range" id="stop" min="1" step="1"></div><button id="next" aria-label="Next stop">→</button></div>
<div id="playerChoice"><label for="player">Model links open in</label><select id="player"><option value="public">Public preview</option><option value="local">Local build · port 8053</option></select></div>
</div>
<div class="grid">
<section class="card">
<canvas id="map" role="img" aria-label="Street survey"></canvas>
<div class="caption" aria-live="polite"><h2 id="cross"></h2><div class="dim" id="coords"></div><div id="finding"></div><p class="dim streetHelp">Select a dot to move. A and B point across the road.</p></div>
</section>
<section class="card pad">
<h2>Roof and footprint</h2>
<p class="dim">Compare roof colour, setbacks, terraces and equipment.</p>
<div class="tiles"><a class="btn primary" id="satellite">Satellite ↗</a><a class="btn" id="roof">Model roof ↗</a></div>
<hr>
<div class="bar"><h2>Both sides</h2><label class="upper"><input type="checkbox" id="upper" role="switch"> Upper floors</label></div>
<p class="dim">Compare Street View with the model. Turn on Upper floors to check crowns and signs in the Day and Night views.</p>
<div class="side"><b>A</b><a class="btn" id="faceA"></a><a class="btn" id="day0" aria-label="Side A model by day">Day ↗</a><a class="btn" id="night0" aria-label="Side A model at night">Night ↗</a></div>
<div class="side b"><b>B</b><a class="btn" id="faceB"></a><a class="btn" id="day1" aria-label="Side B model by day">Day ↗</a><a class="btn" id="night1" aria-label="Side B model at night">Night ↗</a></div>
<p class="dim"><a id="along">Look along the street ↗</a> for a corner angle. Check the road, level and image date.</p>
<p class="dim"><strong>After dark</strong> · Find a real night view for each building. Compare lit rooms, signs, edges and unlit floors. Separate regular lighting from event colours.</p>
<p class="dim"><strong>No panorama?</strong> <a id="pin">Open the map pin ↗</a> and drag Pegman to a nearby blue line on desktop, or try the next stop.</p>
</section>
</div>
</div>
</div>
<section id="notes" class="card pad notes">
<div class="bar"><h2>Review notes</h2><span class="dim">Notes stay in this tab. Export before closing.</span></div>
<div class="controls2">
<div><label for="state">Finding</label><select id="state"><option value="">Unreviewed</option><option>Looks right</option><option>Needs changes</option><option>Check imagery</option><option>No panorama</option></select></div>
<div><label for="note">What did you see?</label><textarea id="note" rows="2" placeholder="Side, address, image date, difference, reference and confidence"></textarea></div>
</div>
<label for="nightNote">Real night evidence by building</label>
<textarea id="nightNote" rows="2" placeholder="Side, building, source, date, what lights up, what stays dark and any gaps"></textarea>
<div class="bar"><div class="row actions"><button class="primary" id="copy">Copy this review</button><button id="export" disabled>Export notes</button></div><span id="copied" role="status"></span></div>
<textarea id="fallback" aria-label="Copyable review" readonly hidden></textarea>
</section>
<section class="card team agent"><details><summary>Give your agent one stop</summary>
<p class="dim">This prompt lets your assistant post one claim and its findings publicly under your GitHub name. Copy it into your assistant to begin.</p>
<label class="useStop"><input type="checkbox" id="useStop"> Only this stop · <span id="selectedStop"></span></label>
<textarea readonly rows="4" id="agentText" aria-label="One-stop agent prompt"></textarea>
<div class="row"><button id="agentCopy">Copy prompt</button>
<a href="https://github.com/EdoiseO/toronto-sprite-stack/blob/feature/toronto-solar-clock/preview/tools/STREET-REVIEW.md">Setup and private practice ↗</a></div>
</details></section>
<footer><span>Street survey · <a href="https://open.toronto.ca/open-data-licence/">Open Government Licence – Toronto</a> · © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> (ODbL)</span><span>External views open in Google Maps.</span></footer>
</main>
<script>
for(const link of document.querySelectorAll('a')){link.target='_blank';link.rel='noopener noreferrer'}
(${reviewer.toString()})(...${payload},(${streetQueue.toString()})(),(${streetSky.toString()})(),${readReports.toString()});
</script>
</html>\n`;
}

module.exports={all,roads,publicPlayer,localPlayer,modelId,bookmarks,page};
if(require.main===module){
const [mode,value,n]=process.argv.slice(2);
if(mode==='--check')check();
else if(mode==='--list')for(const r of roads)console.log(r.stops.length+'\t'+r.name);
else if(mode==='--html'&&value&&!value.startsWith('--')){
  const args=process.argv.slice(4);
  async function writeMap(){
    let reports=false,followups;
    while(args.length){
      const option=args.shift();
      if(option==='--reports'&&!reports)reports=true;
      else if(option==='--followups'&&!followups&&args[0]&&!args[0].startsWith('--')){
        followups=JSON.parse(fs.readFileSync(args.shift(),'utf8'));
        assert.ok(Array.isArray(followups),'Supply an array of local follow-ups.');
      }else throw Error('Expected --reports or --followups FILE. Use --help for examples.');
    }
    const comments=reports?await readReports(streetQueue().path):undefined;
    fs.writeFileSync(value,page({comments,followups}),{flag:'wx'});
  }
  writeMap()
    .catch(e=>{console.error(e.message);process.exitCode=1});
}
else if(mode==='--json'&&value){
  const road=roads.find(r=>r.name===value);
  if(!road||n!==undefined&&(!/^\d+$/.test(n)||!road.stops[Number(n)-1])){
    console.error('Unknown street or stop. Use --list for exact names and stop counts.');process.exitCode=1;
  }else console.log(JSON.stringify(n===undefined?road.stops:road.stops[Number(n)-1],null,2));
}else{
  console.log('node preview/tools/street-review.cjs --list | --check | --json "Street name" [stop] | --html NEW_FILE [--reports] [--followups FILE]');
  if(mode!=='--help')process.exitCode=1;
}
}
