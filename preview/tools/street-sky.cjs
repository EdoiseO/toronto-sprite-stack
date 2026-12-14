// Used both by the build and by the standalone review map. Keep the snapshot
// limited to the validated findings the UI displays. Never embed raw comments.
'use strict';
function streetSky(){
  const labels={all:'All stops',reviewed:'Reviewed',open:'Open',fix:'Needs changes',match:'Looks right',
    unclear:'Needs evidence',nightDue:'Night check open',claimed:'In progress',previous:'Earlier model',notes:'My notes',followups:'Follow-ups'};
  const colours={claimed:'#c8acff',match:'#7ff1c6',fix:'#ff8c76',unclear:'#8dccff',
    previous:'#cad2db',nightDue:'#afc8ff',notes:'#fff',followups:'#ffca66'};
  const glyph={claimed:'⋯',match:'✓',fix:'!',unclear:'?',nightDue:'☾',previous:'↶',notes:'✎',followups:'⚑'};
  const layers=['claims','reports','previous'];
  const clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
  function snapshot(ledger,asOf=Date.now()){
    const data={asOf:new Date(asOf).toISOString()};
    for(const layer of layers)data[layer]=[...ledger[layer].values()].map(r=>({
      key:r.key,link:r.link,state:r.state,updated:r.updated,
      ...(r.review?{next:r.review.next,nightDue:r.nightDue!==false}:{expires:r.expires})
    }));
    return data;
  }
  function restore(data,now=Date.now()){
    const shared={asOf:data.asOf};
    for(const layer of layers)shared[layer]=new Map(data[layer]
      .filter(r=>layer!=='claims'||r.expires>now).map(r=>[r.key,r]));
    return shared;
  }
  // A recheck can have an active claim and an earlier completed result. Keep
  // both discoverable. Old model reports and local notes never add coverage.
  function groups(stops,shared,notes,followups){
    const rows=Object.fromEntries(Object.keys(labels).map(k=>[k,[]]));
    rows.all=stops;rows.followups=followups;
    for(const p of stops){
      if(notes.has(p))rows.notes.push(p);
      if(!shared)continue;
      const report=shared.reports.get(p.key),active=shared.claims.has(p.key);
      if(report){
        rows.reviewed.push(p);
        rows[report.state].push(p);
        if(report.nightDue!==false)rows.nightDue.push(p);
      }else if(!active)rows.open.push(p);
      if(active)rows.claimed.push(p);
      if(shared.previous.has(p.key))rows.previous.push(p);
    }
    return rows;
  }
  function status(p,shared,notes,filter){
    if(p.followup)return 'followups';
    if(filter==='notes'||filter==='previous'||filter==='nightDue')return filter;
    const report=shared?.reports.get(p.key);
    if(report&&['reviewed',report.state].includes(filter))return report.state;
    if(shared?.claims.has(p.key))return 'claimed';
    if(report)return report.state;
    if(notes.has(p))return 'notes';
    if(shared?.previous.has(p.key))return 'previous';
    return shared?'open':'unknown';
  }
  // Keep the ticket's exact time, heading and target. Only the model camera
  // rises. This additional inspection link stays outside the five-view ticket.
  function upper(link){
    const [view,params]=link.split('?'),query=new URLSearchParams(params);
    const [x,y,z,yaw]=query.get('pose').split(',').map(Number);
    query.set('pose',[x,y,z+105,yaw,30,420].join(','));
    return view+'?'+query;
  }
  function target(stops,p){
    const [x,y]=p.position;
    const stop=p.street===undefined&&p.stop===undefined?closest(stops,x,y):
      stops.find(s=>s.street===p.street&&s.stop===p.stop);
    if(!stop)throw Error('Check the follow-up street name and stop number.');
    const h=stop.sides[0].heading*Math.PI/180;
    const side=(x-stop.position[0])*Math.sin(h)-(y-stop.position[1])*Math.cos(h)>=0?0:1;
    return {stop,side};
  }
  // Match the north-up render in world metres. Resizing a map, dragging past
  // an edge or zooming out must not hide any corner at the fitted scale.
  function viewport(box,w,h,centre,zoom){
    const s=Math.min(w/box.width,h/box.height)*zoom;
    function axis(origin,length,value,half){
      return half*2>=length?origin+length/2:clamp(value,origin+half,origin+length-half);
    }
    const x=axis(box.x,box.width,centre[0],w/(2*s)),y=axis(box.y,box.height,centre[1],h/(2*s));
    return {s,x,y,screen:(a,b)=>[w/2+(a-x)*s,h/2+(b-y)*s],world:(a,b)=>[x+(a-w/2)/s,y+(b-h/2)/s]};
  }
  function closest(items,x,y,limit=Infinity){
    let best;
    for(const item of items){
      const dist=Math.hypot(x-item.position[0],y-item.position[1]);
      if(dist<=limit){limit=dist;best=item}
    }
    return best;
  }
  // Keep the tip on the roof and offset only the flag. A move away from
  // one neighbour can still leave a second neighbour underneath it.
  function flagPoint(fixed,anchor,w,h){
    const [a,b]=anchor;
    if(!closest(fixed,a,b,25))return anchor;
    for(const r of [28,42,56,70]){
      for(let i=0;i<16;i++){
        const x=a+r*Math.cos(i*Math.PI/8),y=b+r*Math.sin(i*Math.PI/8);
        if(x<10||x>w-10||y<10||y>h-10||closest(fixed,x,y,25))continue;
        return [x,y];
      }
    }
    return anchor;
  }
  function mount({box,model,stops,notes,select,followups,onFollow,base}){
    const $=id=>document.getElementById(id);
    const canvas=$('sky'),ctx=canvas.getContext('2d'),image=new Image();
    const mark=$('skyMark'),filters=$('skyFilters'),legend=$('skyLegend');
    const pointers=new Map(),buttons=new Map();
    const fit=()=>[box.x+box.width/2,box.y+box.height/2];
    let centre=fit(),zoom=1,filter='all',selected,current,shared,sets,projection,points=[];
    let moveStart,hover,dragging=false,pending=false,loaded=false;
    const name=p=>p.followup?p.label:p.street+' · '+p.stop;
    const state=p=>status(p,shared,notes,filter);
    const summary=p=>name(p)+' · '+(p.followup?'Follow-up':labels[state(p)]||'Stop');
    function announce(){
      $('skyReadout').textContent=labels[filter]+' · '+sets[filter].length.toLocaleString()+'. '+summary(selected)+'.';
    }
    function updateLabel(){
      const item=points.find(i=>i.p===(hover||selected));
      mark.hidden=!item;
      if(!item)return;
      mark.textContent=summary(item.p);
      mark.style.setProperty('--accent',colours[state(item.p)]||'#fff');
      const [x,y]=item.position;
      const w=mark.offsetWidth,h=mark.offsetHeight;
      // Offset the label to avoid obscuring other reported points.
      const nearby=points.filter(o=>o!==item&&colours[state(o.p)]);
      let best;
      for(const dx of [0,-.2,.2,-.4,.4])for(const top of [y+17,y-h-17]){
        if(top<4||top+h+4>canvas.clientHeight)continue;
        const left=clamp(x+w*(dx-.5),6,canvas.clientWidth-w-6);
        const overlaps=nearby.filter(o=>Math.abs(o.position[0]-left-w/2)<w/2+13&&
          Math.abs(o.position[1]-top-h/2)<h/2+13).length;
        const score=overlaps+Math.abs(dx);
        if(!best||score<best.score)best={left,top,score};
      }
      mark.style.left=(best?.left??6)+'px';
      mark.style.top=(best?.top??6)+'px';
    }
    function paint(){
      pending=false;
      const w=canvas.clientWidth,h=canvas.clientHeight;
      if(!w||!h)return;
      const dpr=Math.min(devicePixelRatio||1,2);
      if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
        canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
      }
      ctx.setTransform(dpr,0,0,dpr,0,0);
      projection=viewport(box,w,h,centre,zoom);
      const {s,x,y,screen}=projection;
      centre=[x,y];
      ctx.fillStyle='#102638';ctx.fillRect(0,0,w,h);
      if(loaded){
        ctx.imageSmoothingEnabled=s*dpr<=2;
        ctx.imageSmoothingQuality='medium';
        ctx.drawImage(image,...screen(box.x,box.y),box.width*s,box.height*s);
        ctx.fillStyle='rgba(7,23,38,.29)';ctx.fillRect(0,0,w,h);
      }
      const stopsHere=filter==='all'?stops.concat(followups):sets[filter];
      const faint=[],bright=[];
      for(const p of stopsHere){
        const [a,b]=screen(...p.position);
        if(a<0||b<0||a>w||b>h)continue;
        const point={p,position:[a,b]},key=state(p);
        if(colours[key]||p===selected)bright.push(point);else faint.push(point);
      }
      // Offset a nearby local flag on narrow screens and keep its stem on
      // the actual landmark. Public review markers never change location.
      const fixed=bright.filter(o=>!o.p.followup);
      for(const item of bright.filter(o=>o.p.followup)){
        const anchor=item.position,offset=flagPoint(fixed,anchor,w,h);
        fixed.push(item);
        if(offset===anchor)continue;
        item.position=offset;
        ctx.beginPath();ctx.moveTo(...anchor);ctx.lineTo(...offset);
        ctx.strokeStyle='#0a2335';ctx.lineWidth=4;ctx.stroke();
        ctx.strokeStyle='#ffca66';ctx.lineWidth=2;ctx.stroke();
      }
      points=faint.concat(bright);
      const ink='#0a2335';
      function dot(a,b,r,fill,stroke,width=1.5){
        ctx.beginPath();ctx.arc(a,b,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();
        if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}
      }
      const size=clamp(1+s*2,1.35,4);
      for(const {position:[a,b]} of faint)dot(a,b,size,'#f0f7f9bb','#132b3ddb',1);
      ctx.textAlign='center';ctx.textBaseline='middle';
      for(const {p,position:[a,b]} of bright.sort((a,b)=>Number(a.p===selected)-Number(b.p===selected))){
        const k=state(p),colour=colours[k]||'#fff';
        if(p===selected)dot(a,b,13,'#ffffff44','#fff',2.5);
        if(colours[k]){
          dot(a,b,9,colour,ink,1.8);
          ctx.fillStyle=ink;ctx.font='bold 13px system-ui';ctx.fillText(glyph[k],a,b);
        }else dot(a,b,6,'#ffbb55',ink,2);
      }
      const metres=[500,200,100,50,25,10].find(d=>d*s<w*.22)||10;
      ctx.fillStyle='#0b2137d9';ctx.fillRect(9,h-31,metres*s+16,23);
      ctx.fillStyle='#fff';ctx.font='bold 10px system-ui';
      ctx.fillText(metres+' m',17+metres*s/2,h-22);ctx.fillRect(17,h-15,metres*s,1.5);
      $('skyIn').disabled=zoom>=16;$('skyOut').disabled=$('skyReset').disabled=zoom<=1;
      updateLabel();
    }
    function schedule(){
      if(!pending){pending=true;requestAnimationFrame(paint)}
    }
    function home(){centre=fit();zoom=1;hover=null;schedule()}
    function focus(p){centre=p.position;zoom=Math.max(zoom,7);hover=null;schedule()}
    function zoomTo(level,x=canvas.clientWidth/2,y=canvas.clientHeight/2){
      if(!projection)return;
      const old=zoom;
      zoom=clamp(level,1,16);
      const [a,b]=projection.world(x,y);
      centre=[a+(projection.x-a)*old/zoom,b+(projection.y-b)*old/zoom];
      hover=null;schedule();
    }
    function follow(p){
      if(!['all','followups'].includes(filter)){filter='all';refresh(current,shared)}
      selected=p;
      $('skyFollow').hidden=false;
      $('skyName').textContent=p.label;
      $('skyNote').textContent=p.note;
      $('skyLink').hidden=!p.url;
      if(p.url)$('skyLink').href=p.url;
      const {stop:next,side}=target(stops,p);
      const face=next.sides[side];
      $('skyPlayer').append($('playerChoice'));
      $('skySide').textContent=side?'B':'A';
      $('skyModel').textContent=$('player').value==='local'?'Local build':'Public preview';
      $('skyDay').href=base()+upper(face.day);$('skyNight').href=base()+upper(face.night);
      $('skyNearest').textContent='Open '+name(next);
      $('skyNearest').onclick=()=>{$('upper').checked=true;select(next);focus(next)};
      $('skyBack').onclick=()=>select(current);
      $('inspector').hidden=$('notes').hidden=true;
      onFollow(p);
      announce();schedule();
    }
    function choose(p){
      if(hover)hover=null;
      if(p.followup)follow(p);else select(p);
    }
    function showFilter(key){
      filter=filter===key?'all':key;
      home();
      if(filter!=='all'&&!sets[filter].includes(selected))choose(sets[filter][0]);
      refresh(current,shared);
    }
    for(const [key,label] of Object.entries(labels)){
      const button=document.createElement('button');
      if(colours[key]){
        const icon=document.createElement('span');
        icon.className='stamp';icon.textContent=glyph[key];icon.style.background=colours[key];
        icon.setAttribute('aria-hidden','true');button.append(icon);
      }
      const count=document.createElement('b');
      button.append(label,' ',count);
      button.onclick=()=>showFilter(key);
      buttons.set(key,{button,count});
      (colours[key]?legend:filters).append(button);
    }
    function refresh(p,board){
      shared=board;
      sets=groups(stops,shared,notes,followups);
      if(!sets[filter].length)filter='all';
      if(!current||p!==current){
        current=selected=p;
        $('skyFollow').hidden=true;
        if(!sets[filter].includes(p))filter='all';
        if(projection&&zoom>1)centre=p.position;
        hover=null;
      }
      if(!selected.followup&&!sets[filter].includes(selected))filter='all';
      for(const [key,{button,count}] of buttons){
        const known=shared||['all','followups','notes'].includes(key);
        count.textContent=known?sets[key].length.toLocaleString():'–';
        button.disabled=!sets[key].length;
        button.hidden=['followups','previous','notes','nightDue'].includes(key)&&!sets[key].length;
        button.setAttribute('aria-pressed',key===filter);
      }
      announce();
      schedule();
    }
    function resetSelection(p){
      if(!selected?.followup)return;
      $('stopControls').append($('playerChoice'));
      selected=p;
      if(filter==='followups')filter='all';
      $('skyFollow').hidden=true;
      $('inspector').hidden=$('notes').hidden=false;
    }
    $('skyReset').onclick=home;$('skyCentre').onclick=()=>focus(selected);
    $('skyIn').onclick=()=>zoomTo(zoom*1.6);$('skyOut').onclick=()=>zoomTo(zoom/1.6);
    canvas.onkeydown=e=>{
      const key=e.key;
      if(key==='Home')home();
      else if(key==='+'||key==='=')zoomTo(zoom*1.6);
      else if(key==='-')zoomTo(zoom/1.6);
      else if(key==='Enter')focus(selected);
      else if(key==='ArrowRight'||key==='ArrowLeft'||key==='ArrowDown'||key==='ArrowUp'){
        const list=sets[filter],step=(key==='ArrowLeft'||key==='ArrowUp')?-1:1;
        const next=list[(list.indexOf(selected)+step+list.length)%list.length];
        choose(next);if(zoom>1)focus(next);
      }else return;
      e.preventDefault();
    };
    const pointer=e=>{const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]};
    function hit(x,y){
      // At city scale several stops can sit beneath one visible report icon.
      const icons=points.filter(o=>colours[state(o.p)]);
      return (closest(icons,x,y,12)||closest(points,x,y,14))?.p;
    }
    canvas.onwheel=e=>{
      if(e.ctrlKey||e.metaKey)return;
      e.preventDefault();
      zoomTo(zoom*Math.exp(-clamp(e.deltaY*(e.deltaMode?20:1),-240,240)*.0025),...pointer(e));
    };
    function anchor(){
      const [[x,y],[u,v]=[x,y]]=[...pointers.values()];
      return {x:(x+u)/2,y:(y+v)/2,gap:Math.hypot(u-x,v-y)};
    }
    canvas.onpointerdown=e=>{
      if(e.button!==0||!projection)return;
      canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,pointer(e));
      moveStart=anchor();dragging=pointers.size>1;hover=null;
    };
    canvas.onpointermove=e=>{
      const [x,y]=pointer(e);
      if(!pointers.has(e.pointerId)){
        if(e.pointerType!=='mouse')return;
        const p=hit(x,y);
        if(hover!==p){hover=p;canvas.style.cursor=p?'pointer':'grab';updateLabel()}
        return;
      }
      pointers.set(e.pointerId,[x,y]);
      const a=anchor(),dx=a.x-moveStart.x,dy=a.y-moveStart.y;
      if(!dragging&&Math.hypot(dx,dy)<4)return;
      dragging=true;
      const ratio=moveStart.gap>0?a.gap/moveStart.gap:1;
      const view=viewport(box,canvas.clientWidth,canvas.clientHeight,centre,zoom);
      const [wx,wy]=view.world(moveStart.x,moveStart.y);
      const scale=clamp(zoom*ratio,1,16);
      const s=view.s*scale/zoom;
      centre=[wx+(canvas.clientWidth/2-a.x)/s,wy+(canvas.clientHeight/2-a.y)/s];
      moveStart=a;zoom=scale;schedule();
    };
    canvas.onpointerleave=()=>{hover=null;updateLabel()};
    canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>{
      if(!pointers.delete(e.pointerId))return;
      if(pointers.size){moveStart=anchor();return}
      if(!dragging&&e.type==='pointerup'){
        const p=hit(...pointer(e));if(p)choose(p);else updateLabel();
      }else updateLabel();
      dragging=false;
    };
    const warning=$('skyWarning');
    if(box.model!==model)warning.textContent='The background shows an earlier city build. Reports use the current model.';
    image.onload=()=>{loaded=true;schedule()};
    image.onerror=()=>{warning.textContent='City image unavailable. Markers still show the street coordinates.'};
    image.src=box.image;
    new ResizeObserver(schedule).observe(canvas);
    return {refresh,resetSelection,follow,
      targetStop:()=>selected?.followup?target(stops,selected).stop:null,
      updatePlayer:()=>{if(selected?.followup)follow(selected)}
    };
  }
  return {snapshot,restore,groups,status,upper,target,viewport,closest,flagPoint,mount};
}
module.exports=streetSky;
