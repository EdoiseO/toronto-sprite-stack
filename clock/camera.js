// Screen right = (cos yaw, -sin yaw, 0). All coordinates in survey metres.
// Match the 2320 × 1316 portfolio artwork while keeping a fully rotatable scene.
const Camera=(()=>{
  const rad=Math.PI/180;
  // A tight view lets the public art on Front Street fill a phone screen.
  const minWidth=36;
  // Harbour Lights. The optical axis goes through the tower base. Shift
  // the frame instead of tilting the verticals or stretching the skyline.
  const harbourPitch=34;
  const inverseDepth=1/(7350*Math.cos(harbourPitch*rad));
  const presets={
    portfolio:[0,0,0,17.9558,harbourPitch,2070],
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
    // Match the native 2320 × 1316 plate. Preserve the stadium in the
    // narrow phone crop, whose left edge is 34 px into that plate.
    const layout=width*Math.max(1316,740/aspect)/2320;
    const height=normal+(layout-normal)*framing;
    const anchor=(.188*width-(width-layout*aspect)*34/(2320-740))/(layout*aspect);
    const lens=[(anchor*2-1)*framing,-.08*framing,inverseDepth*framing,framing];
    const b={focus:[x,y,z],eye:[v*s,v*c,q],across:[c,-s,0],up:[-q*s,-q*c,v],
      extent:[height*aspect,height],lens};
    // Clamp against the four actual ground intersections. An off-axis
    // frustum has a wider far edge, so a centred rectangle is insufficient.
    function bounds(){
      const pts=[[0,0],[0,1],[1,0],[1,1]].map(([i,j])=>ground(b,i,j));
      return [0,1].map(axis=>{
        const values=pts.map(p=>p[axis]);
        return [Math.min(...values),Math.max(...values)];
      });
    }
    let limits=bounds();
    // Re-evaluate after reducing a large frustum. Perspective makes the
    // change in ground coverage non-linear, especially in portrait.
    for(let pass=0;pass<4;pass++){
      const reach=Math.max(...limits.map(([lo,hi])=>(hi-lo)/3620));
      if(reach<=1.000001)break;
      b.extent=b.extent.map(n=>n/reach);
      limits=bounds();
    }
    limits.forEach(([lo,hi],i)=>{b.focus[i]+=clamp(0,-1982-lo,2110-hi)});
    return b;
  }
  // Inverse of project() on z=0. The scene shader uses the same basis.
  function ground(b,x,y){
    const {across:[c,ms],up:[,,v],eye:[,,q],extent:[w,h],focus:[fx,fy,z],lens:[ox,oy,k]}=b;
    const u=(x-.5-ox/2)*w,t=(.5-y-oy/2)*h;
    const along=-(t+z*v)/(q-k*t),side=u*(1-k*along);
    return [fx+c*side-ms*along,fy+ms*side+c*along,0];
  }
  function project(b,p){
    const d=p.map((v,i)=>v-b.focus[i]),dot=u=>u.reduce((a,v,i)=>a+v*d[i],0);
    const [ox,oy,k]=b.lens||[0,0,0];
    const depth=1-k*(-d[0]*b.across[1]+d[1]*b.across[0]);
    return {x:.5+ox/2+dot(b.across)/(depth*b.extent[0]),
            y:.5-oy/2-dot(b.up)/(depth*b.extent[1])};
  }
  function valid(p){
    return Array.isArray(p)&&p.length===6&&p.every(Number.isFinite)&&Math.abs(p[0])<=1750&&
      Math.abs(p[1])<=1750&&p[2]>=0&&p[2]<=350&&p[4]>=24&&p[4]<=78&&p[5]>=minWidth&&p[5]<=2420;
  }
  function fly(a,b,t){
    const k=t*t*(3-2*t);
    return a.map((v,i)=>v+(i===3?offset(v,b[i]):b[i]-v)*k);
  }
  return {presets,basis,project,ground,fly,valid,clamp,minWidth};
})();
if(typeof module!=='undefined')module.exports=Camera;

function navigator3D(canvas,wake,reduced){
  let view='harbour',pose=[...Camera.presets.harbour],home=pose.slice(),spin=false,trip=null;
  let framing=0;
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
  function pan(dx,dy,clientX,clientY){
    stop();
    const rect=canvas.getBoundingClientRect();
    const b=Camera.basis(pose,rect.width/rect.height,framing);
    // Unproject both positions so a drag on the distant skyline moves the
    // same screen distance as a drag on the nearer water.
    const x=clientX==null ? .5 : (clientX-rect.left)/rect.width;
    const y=clientY==null ? .5 : (clientY-rect.top)/rect.height;
    const start=Camera.ground(b,x-dx/rect.width,y-dy/rect.height);
    const end=Camera.ground(b,x,y);
    for(const i of [0,1])pose[i]=pin(pose[i]+start[i]-end[i],-1750,1750);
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
      zoom(dist(p)/dist(e));pan(dx/2,dy/2,(other.clientX+e.clientX)/2,(other.clientY+e.clientY)/2);
    }else if(e.shiftKey||e.buttons===2)pan(dx,dy,e.clientX,e.clientY);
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
