// All pixels use the original top-left art coordinates. The light field is
// cached between sun updates. Only sparse changing pixels draw over it.
const screenVertex = `#version 300 es
void main(){
  vec2 p = vec2((gl_VertexID<<1)&2, gl_VertexID&2);
  gl_Position=vec4(p*2.-1.,0.,1.);
}`;
// Both cameras use the same addressable LED program. Only this small
// overlay changes at frame rate in Classic, leaving the solar field cached.
const towerGLSL = `
uniform vec3 shaftLamp,deckLamp,skyLamp,mastLamp;
uniform vec2 lightClock; // seconds of animation, 0 steady / 1 chase / 2 rainbow

vec3 fixture(vec3 lamp,float z){
    float t=lightClock.x;
    if(lightClock.y>1.5){
        vec3 hue=clamp(abs(mod(6.*(t/15.-z/555.)+vec3(0.,4.,2.),6.)-3.)-1.,0.,1.);
        lamp=.095+.905*hue;
    }else if(lightClock.y>.5){
        float pass=abs(fract(t/8.-z/860.)-.5);
        float wave=1.-smoothstep(.025,.165,pass);
        lamp=mix(lamp,vec3(1.,.95,.92),wave*.46);
    }
    return lamp;
}`;

const classicTowerGLSL = `
uniform sampler2D surface,night;
uniform float altitude,zoom,squash;
uniform vec2 origin,rotation;
${towerGLSL}
vec3 towerLight(vec3 n,vec3 p){
    float z=p.z;
    if(z<4.)return n;
    float az=dot(p.xy,p.xy)>.01?atan(p.y,p.x):0.;
    float t=lightClock.x;
    float ridge=.5+.5*cos(3.*az-.3);
    // The tall recessed blue glass, running lights, cabs and lift rails
    // keep their original materials. Tint only the concrete and trim.
    if(z<318.||(z>=370.&&z<437.)){
        if(n.r<max(n.g+.025,n.b*.80))return n;
        float falloff=.62+.38*smoothstep(0.,120.,z);
        float grazing=.45+.55*ridge;
        float shade=clamp(.12+1.15*n.r,.31,.86);
        if(z>369.)shade=max(shade,.68);
        vec3 beam=fixture(z<318.?shaftLamp:skyLamp,z);
        return vec3(.034,.043,.072)+beam*falloff*(shade+.31*grazing)*(.64+.36*grazing);
    }
    if(z<370.){
        vec3 band=fixture(deckLamp,z);
        if(z<342.){
            // The rolled lip of the radome picks up the skirt uplights.
            float panel=.5+.5*cos(30.*az);
            float cone=.34+.40*smoothstep(318.,335.,z);
            if(abs(z-320.6)<.68||abs(z-339.5)<.68)cone=1.;
            return .32*n+band*cone*(.46+.25*panel+.58*n.g);
        }
        if(z<354.6)return n;
        if(z<359.5){
            float sweep=.5+.5*cos(az*3.-t*1.55);
            float glare=smoothstep(.70,1.,sweep);
            if(z>358.&&n.r<n.b*.85)return n*.67;
            return band*(.65+.37*n.r+.12*glare)+vec3(.035+.12*glare);
        }
        float dish=.16+.23*(1.-smoothstep(359.6,365.,z));
        if(n.r>n.g+.04)return vec3(.06,.07,.11)+band*(.16+.54*n.r);
        return n*.61+dish*band;
    }
    if(z<451.){
        if(n.r<.18&&abs(z-446.)>1.6)return n;
        if(n.g>.46&&n.b<.43)return n;
        return .18*n+(.55+.52*n.r)*fixture(skyLamp,z);
    }
    // Obstruction beacons keep their own red circuit in every scheme.
    if(z>550.||((abs(z-477.)<1.8||abs(z-513.)<1.8)&&n.r>.43&&n.g<.28))
        return (.81+.19*cos(t*3.13))*vec3(1.,.12,.08);
    float trim=smoothstep(.006,.115,n.r-n.g);
    float tier=1.-smoothstep(.6,1.75,abs(mod(z-453.,15.)-7.5));
    return .30*n+fixture(mastLamp,z)*(.27+.50*trim+.18*tier);
}
vec3 classicTower(vec3 ink,ivec2 pos){
    if(altitude>=0.)return ink;
    vec3 meta=texelFetch(surface,pos,0).rgb;
    int m=int(round(meta.r*255.));
    if(m!=186&&m!=189)return ink;
    float z=dot(round(meta.gb*255.),vec2(4.,1./64.));
    vec2 v=(vec2(pos)+.5-origin)/zoom;
    v.y=(v.y+z)/squash;
    vec2 local=mat2(rotation.x,-rotation.y,rotation.y,rotation.x)*v;
    // Ignore old, pre-recorded hue changes on the concrete. Moving cars
    // in the dark lift channels and the glazed restaurants still animate.
    vec3 ref=texelFetch(night,pos,0).rgb;
    if(z<318.&&ref.r<max(ref.g+.025,ref.b*.8))return ink;
    if(z>=342.&&z<354.6)return ink;
    return mix(ink,towerLight(ref,vec3(local,z)),1.-smoothstep(-9.,0.,altitude));
}`;

const lampCache=new Map();
function towerUniforms(gl,u,m,seconds){
  if(!u.lightClock)return;
  const plan=m.lights||Toronto.illumination(m.date||'2000-01-01',m.hour||0,m.alt);
  const zones=['shaftLamp','deckLamp','skyLamp','mastLamp'];
  for(let i=0;i<4;i++){
    const hex=plan.palette[i];
    if(!lampCache.has(hex))lampCache.set(hex,hex.slice(1).match(/../g).map(x=>parseInt(x,16)/255));
    gl.uniform3fv(u[zones[i]],lampCache.get(hex));
  }
  gl.uniform2f(u.lightClock,seconds%120,plan.show);
}

const copyFragment = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
uniform sampler2D field;
${classicTowerGLSL}
out vec4 color;
void main(){
  ivec2 at=ivec2(gl_FragCoord.xy);
  color=texelFetch(field,at,0);
  color.rgb=classicTower(color.rgb,ivec2(at.x,textureSize(field,0).y-1-at.y));
}`;
const spriteVertex = `#version 300 es
precision highp float;
precision highp int;
layout(location=0) in uvec4 address;
layout(location=1) in uvec3 deltaDay;
layout(location=2) in uvec3 deltaNight;
precision highp sampler2D;
uniform sampler2D day, field;
uniform float traffic, crowd;
${classicTowerGLSL}
out vec3 ink;
vec3 change(vec3 base,uvec3 delta){
  return (mod(round(base*255.)+vec3(delta),256.)/255.)-base;
}
void main(){
  ivec2 size=textureSize(field,0);
  int index=int(address.x+address.y*256u+address.z*65536u);
  ivec2 pos=ivec2(index%size.x,index/size.x);
  ivec2 target=ivec2(pos.x,size.y-1-pos.y);
  vec4 surfaceLight=texelFetch(field,target,0);
  vec3 plate=surfaceLight.rgb;
  vec3 D=texelFetch(day,pos,0).rgb;
  vec3 N=texelFetch(night,pos,0).rgb;
  float k=smoothstep(-9.,10.,altitude);
  float grade=float(address.w)/255.;
  float nearPark=1.-smoothstep(230.,590.,distance(vec2(pos),vec2(189.,850.)));
  float volume=mix(traffic,1.,nearPark*crowd);
  float alpha=smoothstep(grade-.075,grade+.075,volume);
  // A deployed rail or roof overhang can occlude a pre-recorded sprite.
  if(surfaceLight.a>.35)alpha=0.;
  ink=classicTower(plate+alpha*mix(change(N,deltaNight),change(D,deltaDay),k),pos);
  gl_Position=vec4(2.*(vec2(target)+.5)/vec2(size)-1.,0.,1.);
  gl_PointSize=1.;
}`;
const spriteFragment = `#version 300 es
precision highp float;
in vec3 ink;
out vec4 color;
void main(){color=vec4(ink,1.);}`;

// Aperture measures how far along the illustrated schedule we are. The taller
// barrel rolls above its neighbour, then both park over the fixed north
// cap. The south leaf swings through the west side beneath them. Reversing
// this single path keeps all three drives continuous on a weather change.
// Distances are signed ballpark voxels (1.5 m) along the home-plate axis.
function roofPose(aperture) {
  function travel(begin,end) {
    const x=Math.max(0,Math.min(1,(aperture-begin)/(end-begin)));
    // Both tracks have the same braking interval. Starting the shorter
    // one later still leaves the leading arch ahead until they park.
    const ramp=.04/(end-begin);
    if(x<ramp)return x*x/(2*ramp*(1-ramp));
    if(x>1-ramp)return 1-(1-x)**2/(2*ramp*(1-ramp));
    return (x-ramp/2)/(1-ramp);
  }
  const angle=Math.PI*travel(.42,1);
  return [Math.cos(angle),Math.sin(angle),-30*travel(.23,.51),-61*travel(0,.51)];
}

// Shared across the mesh and the original camera. Metres from the CN Tower,
// so the lights stay on the building when the camera or its reflection turns.
const architectureGLSL = `
uniform vec4 tenancy;
vec3 windowLight(vec3 n,vec3 p,float occupancy){
    // Retain the baked unlit glass, red beacons, signs and spill. Floors on
    // Bay and York tend cooler than the condos on either side of the tracks.
    float lamp=smoothstep(.31,.62,n.g);
    if(lamp==0.||p.z<8.||n.r>1.8*n.g)return n;
    vec2 block=floor(mat2(.961,.276,-.276,.961)*p.xy/58.);
    float unit=fract(dot(block,vec2(.7549,.5698))+.3819*floor(p.z/6.));
    bool office=p.x>130.&&p.x<836.&&p.y<21.;
    bool gold=distance(p.xy,vec2(593.,-420.))<45.||distance(p.xy,vec2(545.,-463.))<32.;
    vec3 tint=unit<(office?.51:.22)?vec3(.51,.82,1.):vec3(.96,.82,.64);
    if(unit>.87)tint=vec3(.86,.78,1.);
    if(gold)tint=vec3(1.,.72,.37);
    float off=smoothstep(occupancy-.095,occupancy+.095,fract(unit*7.31));
    vec3 pane=mix(n,max(n.r,n.g)*tint,gold?.42:.79);
    return mix(n,pane*(1.-off*(office?.69:.48)),lamp);
}

// Only the optional district study tags individual wall types.
vec3 windowLight(vec3 n,vec3 p,float occupancy,uint material){
    if(material==0u)return windowLight(n,p,occupancy);
    // Illuminate only existing panes. Beacons, low lobbies, dark glass
    // and coloured sign faces keep their own light.
    float lamp=smoothstep(.31,.62,n.g);
    if(lamp==0.||p.z<8.||n.r>1.8*n.g||n.b>1.87*n.g)return n;
    uint k=material;
    if(k==22u)k=p.z>90.?19u:18u;  // Ritz residences over the hotel
    if(k==23u)k=p.z>30.?19u:17u;  // Queens Quay Terminal
    bool office=k==17u||k==21u,hotel=k==18u,home=k==19u;
    if(k==20u&&p.z<14.)return n;
    float level=office?tenancy.x:hotel?tenancy.y:home?tenancy.z:k==20u?tenancy.w:occupancy;
    vec2 street=mat2(.961,.276,-.276,.961)*p.xy;
    vec2 block=floor(street/(office?49.:hotel?17.:28.));
    float floorIndex=floor(p.z/(office?4.1:3.25));
    float unit=fract(dot(block,vec2(.7549,.5698))+.3819*floorIndex);
    float cool=office?.66:hotel?.12:home?.24:.29;
    vec3 tint=unit<cool?vec3(.59,.83,1.):hotel?vec3(1.,.78,.54):vec3(1.,.85,.67);
    if(unit>.89)tint=office?vec3(.89,.93,1.):vec3(.91,.83,1.);
    if(k==21u)tint=vec3(1.,.72,.37);
    float off=smoothstep(level-.10,level+.10,fract(unit*7.31));
    vec3 pane=mix(n,max(n.r,n.g)*tint,k==21u?.38:k==20u?.36:.67);
    return mix(n,pane*(1.-off*(office?.66:hotel?.39:.45)),lamp);
}

// Lit mechanical penthouses have a narrow bright reveal under the parapet
// and a softer falloff down the glass. Keep rooftop plant and masts visible.
float parapet(float below,float up){
    float trim=1.-smoothstep(.85,2.1,abs(below-3.));
    float spill=1.-smoothstep(0.,13.,abs(below-2.));
    return (.66*trim+.34*spill)*(1.-.72*max(0.,up));
}
vec3 crownLight(vec3 p,float up){
    if(p.z<97.)return vec3(0.);
    vec2 q=p.xy;
    if(q.x< -200.&&q.y>75.){
        // Classic still uses the original survey. The paired towers in
        // the 3D scene carry their own violet and blue trim.
#ifndef SPRITE_CITY
        if(distance(q,vec2(-451.,168.))<28.)return vec3(.42,.22,.59)*parapet(232.-p.z,up);
        if(distance(q,vec2(-409.,133.))<28.)return vec3(.18,.36,.65)*parapet(204.-p.z,up);
#endif
        if(distance(q,vec2(-401.,321.))<27.)return vec3(.57,.29,.085)*parapet(152.-p.z,up);
#ifdef DISTRICT_STUDY
        if(distance(q,vec2(-485.,349.))<27.)return vec3(.57,.29,.085)*parapet(150.-p.z,up);
        if(distance(q,vec2(-586.,173.))<24.)return vec3(.53,.24,.075)*parapet(142.-p.z,up);
        if(distance(q,vec2(-651.,213.))<24.)return vec3(.54,.24,.075)*parapet(120.-p.z,up);
        if(distance(q,vec2(-807.,243.))<23.)return vec3(.45,.215,.065)*parapet(128.-p.z,up);
#else
        if(distance(q,vec2(-477.,342.))<27.)return vec3(.57,.29,.085)*parapet(150.-p.z,up);
#endif
        if(distance(q,vec2(-262.,310.))<28.)return vec3(.17,.32,.61)*parapet(112.-p.z,up);
    }else if(q.y>20.){
        // The two perforated ICE canopies pick up light on top as well.
        if(distance(q,vec2(444.,64.))<25.||distance(q,vec2(409.,104.))<25.){
            float top=q.y<85.?233.:201.;
            return vec3(.21,.43,.59)*parapet(top-p.z,.47*up);
        }
        if(distance(q,vec2(652.,79.))<24.)return vec3(.36,.18,.52)*parapet(240.-p.z,up);
        if(distance(q,vec2(601.,76.))<24.)return vec3(.36,.18,.52)*parapet(232.-p.z,up);
#ifndef SPRITE_CITY
    }else if(q.x>685.&&q.x<807.&&q.y> -375.&&q.y< -119.){
        // CIBC Square, 81 and 141 Bay. The grazing lights meet in 12-storey
        // diamonds. Measure along each elevation, including the short ends.
        bool north=q.y< -261.;
        vec2 site=north?vec2(732.,-331.):vec2(762.,-171.);
        vec2 span=north?vec2(43.,19.):vec2(22.,38.);
        vec2 side=abs(mat2(.961,.276,-.276,.961)*(q-site))/span;
        float edge=max(side.x,side.y);
        if(edge>1.18)return vec3(0.);
        float tile=side.x>side.y?side.y*(north?1.:2.):side.x*(north?2.:1.);
        float stripe=abs(abs(fract(tile)-.5)-abs(fract((p.z-30.)/48.)-.5));
        float fin=.62*exp2(-1750.*stripe*stripe)+.38*exp2(-320.*stripe*stripe);
        // Fade over the stepped corners and the recessed service core.
        fin*=smoothstep(.54,.83,edge)*(1.-smoothstep(.65,1.,min(side.x,side.y)));
        fin*=smoothstep(102.,134.,p.z)*(1.-max(up,0.));
        return vec3(.35,.53,.70)*(.53*fin+.67*parapet((north?244.:242.)-p.z,up));
#endif
    }else if(distance(q,vec2(203.,-288.))<39.){
#ifdef DISTRICT_STUDY
        // TD Terrace's folded crown and curved ribs at 160 Front West.
        vec2 local=abs(mat2(.961,.276,-.276,.961)*(q-vec2(204.,-289.)));
        float edge=max(local.x/31.5,local.y/22.);
        float rim=smoothstep(.63,.89,edge);
        float band=1.-smoothstep(.16,.61,abs(mod(p.z+.8,4.1)-2.05));
        float cut=smoothstep(209.,227.,p.z);
        float brow=parapet(240.-p.z,up)+.37*parapet(234.-p.z,up);
        float green=(.86*brow+.17*cut)*(.39+.61*rim);
        return vec3(.035,.84,.44)*green+vec3(.12,.215,.25)*band*rim*(1.-max(up,0.));
    }else if(distance(q,vec2(8.,-288.))<30.){
        return vec3(.39,.23,.49)*parapet(210.-p.z,up);
#else
        return vec3(.095,.37,.31)*parapet(240.-p.z,up);
    }else if(distance(q,vec2(0.,-316.))<39.){
        return vec3(.39,.23,.49)*parapet(210.-p.z,up);
#endif
    }else if(distance(q,vec2(611.,-771.))<46.){
        return vec3(.57,.105,.064)*parapet(280.-p.z,up);
    }
    return vec3(0.);
}

// Perimeter fixtures graze the roof. The fixed light pools are revealed
// or hidden by the actual moving leaves, including the parked stack.
vec3 domeLight(vec2 q,float z,float game){
    float r=length(q);
    float edge=smoothstep(39.,108.,r);
    float bay=r>1. ? .5+.5*cos(32.*atan(q.y,q.x)) : 0.;
    float beam=(.36+.64*edge)*(.86+.32*edge*bay);
    vec3 wash=mix(vec3(.205,.073,.435),vec3(.043,.22,.55),game);
    // The exposed roof tracks extend past the fixtures.
    beam*=1.-.88*smoothstep(106.,119.,r);
    return smoothstep(40.,49.,z)*beam*wash;
}
vec3 bowlLight(vec2 q,float z,float game){
    float r=length(q);
    float bay=r>1. ? .5+.5*cos(32.*atan(q.y,q.x)) : 0.;
    float wall=smoothstep(94.,103.,r);
    float arc=1.-smoothstep(1.4,13.,abs(z-36.));
    float gate=1.-smoothstep(0.,15.,abs(z-7.));
    vec3 rim=mix(vec3(.22,.085,.49),vec3(.048,.24,.64),game);
    vec3 concourse=vec3(.26,.128,.048)*gate*(.4+.6*bay);
    return (concourse+rim*arc*(.27+.78*bay*bay))*wall+
           game*mix(vec3(.078,.105,.081),vec3(.09,.076,.043),wall);
}`;

// Match solar_bake.pack_tower_height. Other materials keep their zone byte.
const surfaceGLSL = `float surfaceHeight(vec3 meta){
    int m=int(round(meta.r*255.));
    if(m==186||m==189)
        return dot(round(meta.gb*255.),vec2(4.,1./64.));
    return meta.g*510.;
}`;
async function renderer(canvas, images, camera, source,weatherShaders) {
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false});
  if(!gl) throw Error('WebGL 2 is unavailable');
  function program(vert,frag) {
    const p=gl.createProgram();
    for(const [type,code] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
      const sh=gl.createShader(type);
      gl.shaderSource(sh,code.replace('/*SURFACE_HEIGHT*/',surfaceGLSL)
        .replace('/*ARCHITECTURE*/',architectureGLSL));
      gl.compileShader(sh);
      if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(sh));
      gl.attachShader(p,sh);
    }
    gl.linkProgram(p);
    if(!gl.getProgramParameter(p,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
    return p;
  }
  const light=program(screenVertex,source), copy=program(screenVertex,copyFragment);
  const sprites=program(spriteVertex,spriteFragment);
  gl.disable(gl.DITHER);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
  const uniforms=new Map();
  for(const p of [light,copy,sprites]){
    const u={};
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){
      const key=gl.getActiveUniform(p,i).name;
      u[key]=gl.getUniformLocation(p,key);
    }
    uniforms.set(p,u);
  }
  const names=['day','night','surface','heights','dome','roofMap','field'];
  const textures=names.map((name,i)=>{
    const texture=gl.createTexture();
    gl.activeTexture(gl.TEXTURE0+i);
    gl.bindTexture(gl.TEXTURE_2D,texture);
    for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])
      gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
    for(const filter of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
      gl.texParameteri(gl.TEXTURE_2D,filter,name==='heights'?gl.LINEAR:gl.NEAREST);
    if(name==='field') gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,canvas.width,canvas.height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,images[name]);
    for(const [p,u] of uniforms){
      gl.useProgram(p);
      if(u[name])gl.uniform1i(u[name],i);
    }
    return texture;
  });
  const target=gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER,target);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,textures[6],0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) throw Error('Light buffer unavailable');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  for(const [p,u] of uniforms){
    gl.useProgram(p);
    for(const [key,value] of Object.entries(camera)){
      if(!u[key])continue;
      if(Array.isArray(value))gl.uniform2fv(u[key],value);
      else gl.uniform1f(u[key],value);
    }
  }
  const vao=gl.createVertexArray(), buffer=gl.createBuffer();
  gl.bindVertexArray(vao);
  gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
  for(const [i,offset] of [0,4,7].entries()){
    gl.enableVertexAttribArray(i);
    gl.vertexAttribIPointer(i,i===0?4:3,gl.UNSIGNED_BYTE,10,offset);
  }
  gl.bindVertexArray(null);
  const atmosphere=weatherPass(gl,program,screenVertex,names,...weatherShaders,camera);
  let stamp;
  return function paint(model, snow, frame, seconds=0, moving=true){
    const m=model;
    const weather=m.weather;
    const confetti=!!m.celebrate&&moving&&m.aperture>0;
    const effect=weather && (confetti || weather.kind!=='clear' || weather.cloud>0 || weather.cover>0);
    const cover=weather?.cover??(snow?1:0);
    const next=[m.alt,m.east,m.south,m.winter,m.spring,m.autumn,m.occupied,m.aperture,m.event,cover,weather?.cloud].join(',');
    if(stamp!==next){
      const u=uniforms.get(light);
      gl.bindFramebuffer(gl.FRAMEBUFFER,target);
      gl.useProgram(light);
      gl.uniform3f(u.sun,m.east,m.south,m.alt);
      gl.uniform4f(u.season,m.winter,m.autumn,m.spring,cover);
      gl.uniform1f(u.cloudiness,weather?.cloud||0);
      gl.uniform1f(u.occupied,m.occupied);
      gl.uniform4fv(u.tenancy,m.tenancy);
      gl.uniform4fv(u.roofMotion,roofPose(m.aperture));
      gl.uniform1f(u.eventGlow,m.event);
      gl.drawArrays(gl.TRIANGLES,0,3);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      stamp=next;
    }
    if(effect)gl.bindFramebuffer(gl.FRAMEBUFFER,atmosphere.frame);
    gl.useProgram(copy);
    const overlay=uniforms.get(copy);
    gl.uniform1f(overlay.altitude,m.alt);
    towerUniforms(gl,overlay,m,seconds);
    gl.drawArrays(gl.TRIANGLES,0,3);
    if(frame){
      const u=uniforms.get(sprites);
      gl.useProgram(sprites);
      towerUniforms(gl,u,m,seconds);
      gl.uniform1f(u.altitude,m.alt);
      gl.uniform1f(u.traffic,m.traffic);
      gl.uniform1f(u.crowd,m.crowd);
      gl.bindVertexArray(vao);
      gl.bufferData(gl.ARRAY_BUFFER,frame,gl.STREAM_DRAW);
      gl.drawArrays(gl.POINTS,0,frame.length/10);
      gl.bindVertexArray(null);
    }
    if(effect)atmosphere.draw(m,seconds,moving,confetti);
  };
}

// Retry transient web failures once using a fresh image. The offline
// build embeds its pictures, so decoding a second copy cannot fix it.
async function sceneImage(url){
  for(let i=0;i<2;i++){
    const image=new Image();
    image.decoding='async';image.src=url;
    try{await image.decode();return image}
    catch(error){
      if(i||url.startsWith('data:'))throw error;
      image.removeAttribute('src');
    }
  }
}
// The hosted player keeps each compressed packet for the lifetime of this tab.
// Sharing a pending read also handles a quick jump into and out of Game day.
async function packetBytes(encoded){
  if(typeof encoded==='string'){
    if(Uint8Array.fromBase64)return Uint8Array.fromBase64(encoded);
    const binary=atob(encoded);
    const bytes=new Uint8Array(binary.length);
    for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    return bytes;
  }
  if(!encoded.pending){
    encoded.pending=fetchPacket(encoded).catch(error=>{
      delete encoded.pending;
      throw error;
    });
  }
  return encoded.pending;
}
async function fetchPacket({url,size}){
  for(let attempt=0;attempt<2;attempt++){
    const controller=new AbortController();
    const timeout=setTimeout(()=>controller.abort(),30000);
    try{
      const response=await fetch(url,{signal:controller.signal,mode:'same-origin',
        credentials:'same-origin',redirect:'error'});
      if(!response.ok)throw Error('Motion request failed ('+response.status+')');
      const bytes=new Uint8Array(await response.arrayBuffer());
      if(bytes.length!==size||bytes[0]!==31||bytes[1]!==139)throw Error('Invalid motion data');
      return bytes;
    }catch(error){
      if(attempt)throw error;
    }finally{clearTimeout(timeout)}
  }
}
// Each five-second packet contains 80 frames, split into ten byte planes.
// Decode only the current and upcoming packets, even after a long suspension.
async function decode(encoded) {
  const bytes=await packetBytes(encoded);
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const data=new Uint8Array(await new Response(stream).arrayBuffer());
  const view=new DataView(data.buffer);
  const frames=[];
  let at=0;
  for(let i=0;i<80;i++){
    const n=view.getUint32(at,true);at+=4;
    if(n>2320*1316||at+10*n>data.length) throw Error('Invalid motion packet');
    const buf=new Uint8Array(10*n);
    let index=0;
    for(let k=0;k<n;k++){
      const p=10*k, b=at+k;
      index+=data[b]+256*data[b+n]+65536*data[b+2*n];
      buf[p]=index;buf[p+1]=index>>8;buf[p+2]=index>>16;buf[p+3]=data[b+3*n];
      for(let offset=4;offset<=7;offset+=3){
        const g=data[b+(offset+1)*n];
        buf[p+offset]=data[b+offset*n]+g;
        buf[p+offset+1]=g;
        buf[p+offset+2]=data[b+(offset+2)*n]+g;
      }
    }
    at+=10*n;
    frames.push(buf);
    if(i%16===15 && i<79)await new Promise(resolve=>setTimeout(resolve,0));
  }
  if(at!==data.length)throw Error('Unexpected motion packet length');
  return frames;
}
function reel(packets, failed, ready){
  const parts=new Map();
  let disabled=false;
  function load(key){
    if(parts.has(key))return;
    const entry={};
    parts.set(key,entry);
    decode(packets[key]).then(result=>{
      if(parts.get(key)===entry){entry.frames=result;ready()}
    }).catch(e=>{
      if(!disabled&&parts.get(key)===entry){disabled=true;failed(e)}
    });
  }
  return index=>{
    if(disabled)return null;
    const part=Math.floor(index/80)%packets.length;
    const next=(part+1)%packets.length;
    for(const k of parts.keys())if(k!==part && k!==next)parts.delete(k);
    load(part);
    const frames=parts.get(part).frames;
    if(frames)load(next);
    return frames?.[index%80]??null;
  };
}
if(typeof module!=='undefined')module.exports={packetBytes,decode,reel,roofPose,sceneImage};
