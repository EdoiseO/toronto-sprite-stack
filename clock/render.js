// All pixels use the original top-left art coordinates. The light field is
// cached between sun updates. Only sparse changing pixels draw over it.
const screenVertex = `#version 300 es
void main(){
  vec2 p = vec2((gl_VertexID<<1)&2, gl_VertexID&2);
  gl_Position=vec4(p*2.-1.,0.,1.);
}`;
const copyFragment = `#version 300 es
precision highp float;
uniform sampler2D field;
out vec4 color;
void main(){color=texelFetch(field,ivec2(gl_FragCoord.xy),0);}`;
const spriteVertex = `#version 300 es
precision highp float;
precision highp int;
layout(location=0) in uvec4 address;
layout(location=1) in uvec3 deltaDay;
layout(location=2) in uvec3 deltaNight;
uniform sampler2D day, night, field;
uniform float altitude, traffic, crowd;
out vec3 ink;
vec3 change(vec3 base,uvec3 delta){
  return (mod(round(base*255.)+vec3(delta),256.)/255.)-base;
}
void main(){
  ivec2 size=textureSize(field,0);
  int index=int(address.x+address.y*256u+address.z*65536u);
  ivec2 pos=ivec2(index%size.x,index/size.x);
  ivec2 target=ivec2(pos.x,size.y-1-pos.y);
  vec3 plate=texelFetch(field,target,0).rgb;
  vec3 D=texelFetch(day,pos,0).rgb;
  vec3 N=texelFetch(night,pos,0).rgb;
  float k=smoothstep(-9.,10.,altitude);
  float grade=float(address.w)/255.;
  float nearPark=1.-smoothstep(230.,590.,distance(vec2(pos),vec2(189.,850.)));
  float volume=mix(traffic,1.,nearPark*crowd);
  float alpha=smoothstep(grade-.075,grade+.075,volume);
  ink=plate+alpha*mix(change(N,deltaNight),change(D,deltaDay),k);
  gl_Position=vec4(2.*(vec2(target)+.5)/vec2(size)-1.,0.,1.);
  gl_PointSize=1.;
}`;
const spriteFragment = `#version 300 es
precision highp float;
in vec3 ink;
out vec4 color;
void main(){color=vec4(ink,1.);}`;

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
      gl.shaderSource(sh,code.replace('/*SURFACE_HEIGHT*/',surfaceGLSL));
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
  gl.useProgram(light);
  for(const [key,value] of Object.entries(camera)){
    const location=uniforms.get(light)[key];
    if(Array.isArray(value))gl.uniform2fv(location,value);
    else gl.uniform1f(location,value);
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
    const effect=weather && (weather.kind!=='clear' || weather.cloud>0 || weather.cover>0);
    const cover=weather?.cover??(snow?1:0);
    const next=[m.alt,m.east,m.south,m.winter,m.spring,m.autumn,m.occupied,m.roofFrame,m.event,cover,weather?.cloud].join(',');
    if(stamp!==next){
      const u=uniforms.get(light);
      gl.bindFramebuffer(gl.FRAMEBUFFER,target);
      gl.useProgram(light);
      gl.uniform3f(u.sun,m.east,m.south,m.alt);
      gl.uniform4f(u.season,m.winter,m.autumn,m.spring,cover);
      gl.uniform1f(u.cloudiness,weather?.cloud||0);
      gl.uniform1f(u.occupied,m.occupied);
      gl.uniform1i(u.roofFrame,m.roofFrame);
      gl.uniform1f(u.eventGlow,m.event);
      gl.drawArrays(gl.TRIANGLES,0,3);
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);
      stamp=next;
    }
    if(effect)gl.bindFramebuffer(gl.FRAMEBUFFER,atmosphere.frame);
    gl.useProgram(copy);
    gl.drawArrays(gl.TRIANGLES,0,3);
    if(frame){
      const u=uniforms.get(sprites);
      gl.useProgram(sprites);
      gl.uniform1f(u.altitude,m.alt);
      gl.uniform1f(u.traffic,m.traffic);
      gl.uniform1f(u.crowd,m.crowd);
      gl.bindVertexArray(vao);
      gl.bufferData(gl.ARRAY_BUFFER,frame,gl.STREAM_DRAW);
      gl.drawArrays(gl.POINTS,0,frame.length/10);
      gl.bindVertexArray(null);
    }
    if(effect)atmosphere.draw(m,seconds,moving);
  };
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
if(typeof module!=='undefined')module.exports={packetBytes,decode,reel};
