// Screen right = (cos yaw, -sin yaw, 0). All coordinates in survey metres.
// Match the 2320 × 1316 portfolio artwork while keeping a fully rotatable scene.
const Camera=(()=>{
  const rad=Math.PI/180;
  // A tight view lets the public art on Front Street fill a phone screen.
  const minWidth=36;
  // Invert the Classic camera at the centre of the artwork (data/camera.json).
  // The original projects one vertical metre to 1.44 px.
  const portfolioPitch=Math.atan(.7614824381201203);
  const presets={
    portfolio:[-30.088924,-555.749807,180,83.401664,portfolioPitch/rad,2320/1.44],
    harbour:[175,365,213,6,31,2110],
    tower:[0,0,270,10,28,1100],
    deck:[0,0,350,-32,25,330],
    midnight:[146,505,201,8,29,2280],
    city:[115,35,165,157,43,1620],
    roofs:[497,-583,199,-26,55,925],
    stadium:[-167,114,79,24,44,645],
    rail:[210,-126,44,196,62,875],
    arena:[646,-96,78,-23,57,548],
    water:[258,765,51,-18,33,1040]
  };
  const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
  const offset=(a,b)=>((b-a)%360+540)%360-180;
  function basis([x,y,z,a,h,width],aspect,framing=0){
    const c=Math.cos(a*rad),s=Math.sin(a*rad),q=Math.sin(h*rad),v=Math.cos(h*rad);
    // Increase horizontal coverage on very wide displays, constrain the
    // footprint on every bearing so the finite map never streaks at an edge.
    const normal=Math.min(width/Math.min(1.76,aspect),width*.722);
    // Keep the tower at x=370 on the full desktop plate. Narrow screens
    // crop from x=34 at portrait width and keep the entire CN Tower in frame.
    const layout=width*Math.max(1316,740/aspect)/2320;
    const shift=(layout*aspect-width)*(.5-34/(2320-740))*framing;
    x+=c*shift;y-=s*shift;
    const w=aspect*((1-framing)*normal+framing*layout);
    const height=(1-framing)*normal+framing*layout*Math.cos(portfolioPitch);
    const dx=Math.abs(c)*w/2+Math.abs(s)*height/(2*q);
    const dy=Math.abs(s)*w/2+Math.abs(c)*height/(2*q);
    const reach=Math.max(1,dx/1810,dy/1810);
    const cx=clamp(x-s*z*v/q,-1982+dx/reach,2110-dx/reach);
    const cy=clamp(y-c*z*v/q,-1982+dy/reach,2110-dy/reach);
    return {focus:[cx+s*z*v/q,cy+c*z*v/q,z],eye:[v*s,v*c,q],across:[c,-s,0],up:[-q*s,-q*c,v],
      extent:[w/reach,height/reach]};
  }
  function project(b,p){
    const d=p.map((v,i)=>v-b.focus[i]),dot=u=>u.reduce((a,v,i)=>a+v*d[i],0);
    return {x:.5+dot(b.across)/b.extent[0],y:.5-dot(b.up)/b.extent[1]};
  }
  function valid(p){
    return Array.isArray(p)&&p.length===6&&p.every(Number.isFinite)&&Math.abs(p[0])<=1750&&
      Math.abs(p[1])<=1750&&p[2]>=0&&p[2]<=350&&p[4]>=24&&p[4]<=78&&p[5]>=minWidth&&p[5]<=2420;
  }
  function fly(a,b,t){
    const k=t*t*(3-2*t);
    return a.map((v,i)=>v+(i===3?offset(v,b[i]):b[i]-v)*k);
  }
  return {presets,basis,project,fly,valid,clamp,minWidth};
})();
if(typeof module!=='undefined')module.exports=Camera;

function navigator3D(canvas,wake,reduced){
  let view='portfolio',pose=[...Camera.presets.portfolio],home=pose.slice(),spin=false,trip=null;
  let framing=1;
  const points=new Map(), pin=Camera.clamp;
  function moving(v){
    spin=v;
    document.getElementById('spin').setAttribute('aria-pressed',String(v));
    const spinButton=document.getElementById('spin');
    spinButton.title=v?'Stop orbit':'Orbit';
    spinButton.setAttribute('aria-label',spinButton.title);
    document.getElementById('spinLabel').textContent=spinButton.title;
    wake();
  }
  function go(name,target,flyTo=false){
    const dest=target||Camera.presets[name], instant=reduced.matches||view==='classic'||(target&&!flyTo);
    view=name;
    moving(false);
    trip=null;
    if(!dest)return;
    home=dest.slice();
    const to=name==='portfolio'?1:0;
    if(instant){pose=[...dest];framing=to}
    else trip={from:pose.slice(),dest,age:0,framing,to};
  }
  function tick(ms){
    if(spin){
      pose[3]=(pose[3]+ms*.006)%360;
    }else if(trip){
      trip.age+=ms;
      const t=Math.min(1,trip.age/900);
      pose=Camera.fly(trip.from,trip.dest,t);
      framing=trip.framing+(trip.to-trip.framing)*t*t*(3-2*t);
      if(trip.age>=900)trip=null;
    }
    return pose;
  }
  function stop(){trip=null;moving(false)}
  function rotate(deg,tilt=0){
    stop();pose[3]=(pose[3]+deg)%360;pose[4]=pin(pose[4]+tilt,24,78);
  }
  function zoom(scale){
    trip=null;
    pose[5]=pin(pose[5]*scale,Camera.minWidth,2420);
    wake();
  }
  function pan(dx,dy){
    stop();
    const b=Camera.basis(pose,canvas.clientWidth/canvas.clientHeight,framing);
    const k=b.extent[0]/canvas.clientWidth;
    dy*=b.extent[1]/(canvas.clientHeight*k);
    for(const i of [0,1]){
      const delta=dx*b.across[i]-dy*b.up[i]/(b.eye[2]**2);
      pose[i]=pin(pose[i]-k*delta,-1750,1750);
    }
  }
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0 && e.button!==2)return;
    canvas.setPointerCapture(e.pointerId);
    points.set(e.pointerId,e);stop();
  });
  canvas.addEventListener('pointermove',e=>{
    const p=points.get(e.pointerId);
    if(!p)return;
    points.set(e.pointerId,e);
    const dx=e.clientX-p.clientX,dy=e.clientY-p.clientY;
    if(points.size===2){
      const other=[...points.values()].find(x=>x!==e);
      const dist=q=>Math.max(4,Math.hypot(q.clientX-other.clientX,q.clientY-other.clientY));
      zoom(dist(p)/dist(e));pan(dx/2,dy/2);
    }else if(e.shiftKey||e.buttons===2)pan(dx,dy);
    else rotate(dx*220/canvas.clientWidth,dy*80/canvas.clientHeight);
  });
  for(const name of ['pointercancel','pointerup','lostpointercapture'])
    canvas.addEventListener(name,e=>points.delete(e.pointerId));
  canvas.oncontextmenu=e=>e.preventDefault();
  canvas.addEventListener('wheel',e=>{
    if(e.ctrlKey||e.metaKey)return;
    e.preventDefault();zoom(Math.exp(pin(e.deltaY*.0016,-.3,.3)));
  },{passive:false});
  canvas.onkeydown=e=>{
    const v={ArrowRight:[15,0],ArrowLeft:[-15,0],ArrowUp:[0,6],ArrowDown:[0,-6]}[e.key];
    if(v){e.preventDefault();if(e.shiftKey)pan(...v);else rotate(...v)}
    else if(['+','=','-'].includes(e.key))zoom(e.key==='-'?1.22:.82);
    else if(e.key==='Home'){e.preventDefault();go(view,home,true)}
  };
  function follow(target){if(target){trip=null;framing=0;pose=target}}
  return {go,tick,rotate,zoom,stop,follow,spin:()=>{trip=null;moving(!spin)},
    get framing(){return framing},get view(){return view},get pose(){return pose},get active(){return spin||!!trip},
    get spinning(){return spin}};
}
