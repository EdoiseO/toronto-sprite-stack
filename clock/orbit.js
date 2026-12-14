// The seasonal flag covers Hanlan's Point, Centre Island and sails. Ward's
// Island and Billy Bishop have year-round service when the water is open.
function harbourState(model,water,time,meta){
  const day=model.date.slice(5), p=model.weather;
  const inactive=(day<'04-15'||day>'10-15'?1024:0) |
    (p.storm||p.hail||p.snow||p.cover||p.rain>.8||water.roughness>.85?2048:0);
  const period=meta.marinePeriod||60;
  return [meta.marineFirst??meta.actors,(time%period)/period*(meta.samples-1),
    inactive,water.roughness];
}
// Old City Hall's four dials use the same Toronto hour as the readout.
// Face textures have their origin at top left, with positive v down.
function clockHands(hour){
  const h=hour*Math.PI/6,m=hour*Math.PI*2;
  return [Math.sin(h),-Math.cos(h),Math.sin(m),-Math.cos(m)];
}
if(typeof module!=='undefined')module.exports={harbourState,clockHands};

// Shared by the offline document and the on-demand web build.
async function orbitRenderer(canvas,spec,{printSize=false}={}){
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:true});
  if(!gl)throw Error('WebGL 2 unavailable');
  const meta=spec.meta;
  const firstCar=meta.rail?.map(t=>t.first)||[65535,65535,65535,65535];
  let paths;
  const chunks=spec.shader.split(/^\/\/ @(\w+)\s*$/m);
  const header=chunks.shift().replace('#version 300 es',spec.palette?
    '#version 300 es\n#define INDEXED':'#version 300 es'),source={};
  while(chunks.length)source[chunks.shift()]=chunks.shift();
  function create(vert,frag){
    const p=gl.createProgram();
    for(const [type,s] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
      const shader=gl.createShader(type);
      gl.shaderSource(shader,header+s);gl.compileShader(shader);
      if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(p,shader);gl.deleteShader(shader);
    }
    gl.linkProgram(p);
    if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    const u={},names=['ground','dark','shoreMap','material','glow',null,'actors','shadowMap','palette'];
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){
      const key=gl.getActiveUniform(p,i).name;
      u[key]=gl.getUniformLocation(p,key);
      if(names.includes(key))gl.uniform1i(u[key],names.indexOf(key));
    }
    return {p,u};
  }
  const {screen,mesh}=source;
  const lighting=source.lighting.replace('/*ARCHITECTURE*/',architectureGLSL)
    .replace('/*TOWER*/',towerGLSL);
  const city=create(mesh,lighting+source.faces),shadow=create(mesh,source.shadow);
  const signs=Landmarks.bind(gl,create(source.signs,lighting+source.signLight));
  const solidCount=meta.railLightStart??meta.quads;
  const pools=solidCount<meta.quads?create(mesh,source.pools):null;
  const land=create(screen,lighting+spec.lake+source.terrain),weather=create(source.particles,source.tint);
  const lake=Lake.bind(gl,land.p,5,meta.lights);
  const tex=gl.TEXTURE_2D;
  function texture(slot,filter=gl.NEAREST){
    const v=gl.createTexture();gl.activeTexture(gl.TEXTURE0+slot);gl.bindTexture(tex,v);
    for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(tex,axis,gl.CLAMP_TO_EDGE);
    for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(tex,k,filter);
    return v;
  }
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  // The same actor poses and instance buffer place the train and the light
  // under it. The second vertex array begins at the light-only records.
  function instances(first){
    const array=gl.createVertexArray();
    gl.bindVertexArray(array);
    for(let i=0;i<5;i++){
      gl.enableVertexAttribArray(i);gl.vertexAttribDivisor(i,1);
      const offset=first*28+6*i;
      if(i<3)gl.vertexAttribPointer(i,3,gl.SHORT,false,28,offset);
      else gl.vertexAttribIPointer(i,i===3?3:1,i===3?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT,28,offset);
    }
    return array;
  }
  let vao,poolVAO;
  async function loadMesh(){
    const packed=await packetBytes(spec.mesh);
    const stream=new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
    const bytes=await new Response(stream).arrayBuffer();
    const size=28*meta.quads;
    if(bytes.byteLength!==size+8*meta.actors*meta.samples)throw Error('Incomplete city geometry');
    Landmarks.shape(bytes,meta.quads);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,new Uint8Array(bytes,0,size),gl.STATIC_DRAW);
    vao=instances(0);
    if(pools)poolVAO=instances(solidCount);
    gl.bindVertexArray(null);texture(6);
    const poses=meta.actors?new Int16Array(bytes,size):null;
    if(meta.rail&&typeof Rail!=='undefined')paths=Rail.centres(meta,poses);
    gl.texImage2D(tex,0,gl.RGBA16I,meta.actors||1,meta.samples,0,gl.RGBA_INTEGER,gl.SHORT,poses);
  }
  if(spec.palette){
    const rgb=Uint8Array.from(atob(spec.palette),c=>c.charCodeAt(0));
    if(rgb.length!==256*3*3)throw Error('Incomplete palette');
    texture(8);
    gl.texImage2D(tex,0,gl.RGB8,256,3,0,gl.RGB,gl.UNSIGNED_BYTE,rgb);
  }
  // Bound the number of decoded maps held in memory. A temporary
  // connection reset on one large asset should not lose the 3D view.
  async function upload(url,i){
    const im=await sceneImage(url);
    texture(i,i===2?gl.LINEAR:gl.NEAREST);
    if(spec.palette&&(i===0||i===1||i===4))gl.texImage2D(tex,0,gl.R8,gl.RED,gl.UNSIGNED_BYTE,im);
    else gl.texImage2D(tex,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
    im.removeAttribute('src');
  }
  await Promise.all([loadMesh(),(async()=>{
    for(let i=0;i<spec.images.length;i+=2){
      await Promise.all(spec.images.slice(i,i+2).map((url,j)=>upload(url,i+j)));
    }
  })()]);
  const shadowSize=gl.getParameter(gl.MAX_TEXTURE_SIZE)>=4096?3072:2048;
  const shadowFBO=gl.createFramebuffer(),mirrorFBO=gl.createFramebuffer();
  function complete(){
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('3D buffer unavailable');
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFBO);
  const depth=texture(7);
  gl.texImage2D(tex,0,gl.DEPTH_COMPONENT24,shadowSize,shadowSize,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,tex,depth,0);
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);complete();
  const mirror=texture(5,gl.LINEAR),z=gl.createRenderbuffer();
  // Resolve true subpixel coverage *after* palette lookup. Filtering the
  // indexed atlases instead would mix unrelated faces and palette indices.
  const samples=gl.createFramebuffer(),rgba=texture(9,gl.LINEAR),depth2=gl.createRenderbuffer();
  const glowFBO=gl.createFramebuffer(),glowMap=texture(10,gl.LINEAR);
  const glow=create(screen,source.harbourGlow),finish=create(screen,source.harbourFinish);
  // Only the Harbour Lights camera needs the half-size window glow pass.
  // Cache the request separately. A device that can't allocate the extra
  // texture should render directly until the size or camera changes.
  let requestedGlow=false,illuminated=false;
  function colourTarget(slot,image,w,h){
    gl.activeTexture(gl.TEXTURE0+slot);
    gl.bindTexture(tex,image);
    gl.texImage2D(tex,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,image,0);
  }
  function develop(m,b){
    gl.disable(gl.DEPTH_TEST);
    gl.activeTexture(gl.TEXTURE9);gl.bindTexture(tex,rgba);
    gl.bindFramebuffer(gl.FRAMEBUFFER,glowFBO);
    gl.viewport(0,0,width>>1,height>>1);
    gl.useProgram(glow.p);
    gl.uniform1i(glow.u.negative,9);
    gl.uniform4f(glow.u.light,0,0,0,m.alt);
    gl.uniform2f(glow.u.resolution,width>>1,height>>1);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.activeTexture(gl.TEXTURE10);gl.bindTexture(tex,glowMap);
    gl.generateMipmap(tex);
    gl.viewport(0,0,canvas.width,canvas.height);
    gl.useProgram(finish.p);
    const u=finish.u;
    gl.uniform1i(u.negative,9);gl.uniform1i(u.halation,10);
    gl.uniform4fv(u.harbourLens,b.lens);
    gl.uniform4f(u.light,0,0,0,m.alt);
    gl.uniform4f(u.sky,m.weather.cloud,m.weather.mist,0,0);
    gl.uniform2f(u.resolution,canvas.width,canvas.height);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.enable(gl.DEPTH_TEST);
  }
  const limit=Math.min(gl.getParameter(gl.MAX_RENDERBUFFER_SIZE),gl.getParameter(gl.MAX_TEXTURE_SIZE));
  let width,height,smooth,stamp='',lastReflection='';
  function allocate(buffer,format,attachment,w,h){
    gl.bindRenderbuffer(gl.RENDERBUFFER,buffer);
    gl.renderbufferStorage(gl.RENDERBUFFER,format,w,h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,attachment,gl.RENDERBUFFER,buffer);
  }
  function resize(lit){
    const cw=Math.max(1,canvas.clientWidth),ch=Math.max(1,canvas.clientHeight);
    // Only the offline artwork renderer requests the native portfolio resolution.
    const side=printSize?2320:1920, pixels=printSize?2320*1316:1920*1080;
    const scale=Math.min(window.devicePixelRatio||1,2,side/cw,side/ch,
      Math.sqrt(pixels/(cw*ch)),limit/(2*Math.max(cw,ch)));
    const w=Math.max(2,Math.round(cw*scale)),h=Math.max(2,Math.round(ch*scale));
    if(smooth===paint.smooth&&requestedGlow===lit&&canvas.width===w&&canvas.height===h)return;
    requestedGlow=illuminated=lit;
    canvas.width=w;canvas.height=h;smooth=paint.smooth;
    gl.bindFramebuffer(gl.FRAMEBUFFER,samples);
    function targets(){
      width=smooth?w*2:w;height=smooth?h*2:h;
      const sw=smooth||illuminated?width:1,sh=smooth||illuminated?height:1;
      colourTarget(9,rgba,sw,sh);
      allocate(depth2,gl.DEPTH_COMPONENT24,gl.DEPTH_ATTACHMENT,sw,sh);
      return gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
    }
    if(!targets()){
      // Keep the base scene available on memory-constrained devices.
      smooth=paint.smooth=false;
      if(!targets())illuminated=false;
    }
    if(illuminated){
      gl.bindFramebuffer(gl.FRAMEBUFFER,glowFBO);
      colourTarget(10,glowMap,width>>1,height>>1);
      gl.texParameteri(tex,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)illuminated=false;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFBO);
    gl.activeTexture(gl.TEXTURE5);gl.bindTexture(tex,mirror);
    gl.texImage2D(tex,0,gl.RGBA8,w>>1,h>>1,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,mirror,0);
    gl.bindRenderbuffer(gl.RENDERBUFFER,z);
    gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w>>1,h>>1);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,z);
    complete();lastReflection='';
  }
  gl.disable(gl.DITHER);gl.enable(gl.DEPTH_TEST);
  gl.clearColor(0,0,0,0);gl.depthFunc(gl.LEQUAL);
  function paint(m,camera,time,moving,water,celebrate){
    resize(m.framing>0);
    const b=Camera.basis(camera,width/height,m.framing),p=m.weather;
    const a=m.alt*Math.PI/180,v=Math.cos(a),q=Math.sin(a),e=m.east,s=m.south;
    const solar=[s,-e*q,e*v,-e,-s*q,s*v,0,v,q];
    const waterState=Lake.state(m,water);
    const roof=roofPose(m.aperture);
    const navigation=harbourState(m,waterState,time,meta);
    function use({p:program,u}){
      gl.useProgram(program);
      towerUniforms(gl,u,m,time);
      gl.uniform4fv(u.harbourLens,b.lens);
      gl.uniform3fv(u.focus,b.focus);gl.uniform3fv(u.eye,b.eye);
      gl.uniform3fv(u.across,b.across);gl.uniform3fv(u.up,b.up);
      gl.uniform2fv(u.extent,b.extent);gl.uniform2f(u.resolution,width,height);
      gl.uniform4fv(u.bounds,meta.bounds);
      gl.uniform2f(u.park,meta.anchors.stadium[0],meta.anchors.stadium[1]);
      gl.uniform4f(u.light,e*v,s*v,q,m.alt);
      gl.uniform4f(u.season,m.winter,m.autumn,m.spring,p.cover);
      gl.uniform4f(u.sky,p.cloud,p.mist,p.low,p.haze);
      gl.uniform4f(u.air,p.wet,p.rain,p.snow,moving?p.storm:0);
      gl.uniform4f(u.weather,waterState.direction[0]*waterState.roughness,
        waterState.direction[1]*waterState.roughness,p.ice,p.hail);
      gl.uniform4f(u.activity,m.traffic,m.crowd,m.event,waterState.ice);
      gl.uniform1f(u.occupied,m.occupied);
      if(u.dialHands)gl.uniform4fv(u.dialHands,clockHands(m.hour));
      gl.uniform1i(u.arenaProgram,m.arena||0);
      gl.uniform1f(u.seconds,time);gl.uniform1f(u.waterLevel,waterState.level);
      gl.uniformMatrix3fv(u.solarBasis,false,solar);
      gl.uniform4fv(u.pose,roof);gl.uniform1f(u.sampleTime,((m.roadTime??time)%60)*meta.hz);
      gl.uniform4fv(u.navigation,navigation);
      gl.uniform4iv(u.firstCar,firstCar);
      gl.uniform1i(u.cutaway,m.cutaway?1:0);
      gl.uniform4fv(u.trains,m.trains||[0,0,0,0]);
      return u;
    }
    function draw(batch,pass,count,array=vao){
      const u=use(batch);
      gl.uniform1i(u.pass,pass);
      gl.bindVertexArray(array);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,count);
      gl.bindVertexArray(null);
    }
    function fireworks(reflected){
      if(!m.lights?.fireworks)return;
      const w=use(weather);
      gl.uniform1i(w.kind,6);
      gl.uniform3f(w.field,reflected?-1:1,0,0);
      gl.enable(gl.BLEND);gl.depthMask(false);
      gl.blendFuncSeparate(gl.SRC_ALPHA,reflected?gl.ONE:gl.ONE_MINUS_SRC_ALPHA,gl.ZERO,gl.ONE);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,3*90*4);
      gl.depthMask(true);gl.disable(gl.BLEND);
    }
    const key=[e,s,m.alt,m.aperture,m.cutaway].join(',');
    if(stamp!==key&&m.alt>-2){
      gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFBO);gl.viewport(0,0,shadowSize,shadowSize);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      draw(shadow,2,meta.shadowCount||meta.reflectionCount||meta.quads);
      signs(use,2,m,moving);
      stamp=key;
    }
    const reflect=[key,...camera,m.framing,m.lights?.theme,m.lights?.show,m.lights?.fireworks,p.kind,p.cloud,p.cover,waterState.level,waterState.ice,moving,m.event,m.arena,m.occupied,Math.floor(time*(b.extent[0]<650||m.lights?.fireworks?12:4))].join(',');
    if(lastReflection!==reflect&&waterState.ice<1){
      gl.bindFramebuffer(gl.FRAMEBUFFER,mirrorFBO);gl.viewport(0,0,canvas.width>>1,canvas.height>>1);
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      draw(city,1,meta.reflectionCount||meta.quads);
      signs(use,1,m,moving);
      fireworks(true);
      if(!m.framing)lake.lights?.(m,b,time);
      lastReflection=reflect;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,smooth||illuminated?samples:null);gl.viewport(0,0,width,height);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const u=use(land);
    lake.draw(m,time,{...water,pxPerMetre:width/b.extent[0]},b.eye);
    gl.drawArrays(gl.TRIANGLES,0,3);
    draw(city,0,solidCount);
    signs(use,0,m,moving);
    if(pools&&m.alt<8&&m.trains?.some(Boolean)){
      gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);gl.depthMask(false);
      draw(pools,3,meta.quads-solidCount,poolVAO);
      gl.depthMask(true);gl.disable(gl.BLEND);
    }
    fireworks(false);
    const w=use(weather);
    // A horizontal slice of the view volume is a rotated rectangle.
    // Tile outside its widest span, including room for the longest streak.
    const [x,y]=b.extent,groundY=y/b.eye[2];
    const cosYaw=Math.abs(b.across[0]),sinYaw=Math.abs(b.across[1]);
    const span=Math.max(cosYaw*x+sinYaw*groundY,sinYaw*x+cosYaw*groundY)+40*x/width/b.eye[2];
    const side=2**Math.ceil(Math.log2(span));
    const blend=Camera.clamp((span/side-.82)/.18,0,1);
    const density=Camera.clamp(Math.sqrt(canvas.width*canvas.height/816000),.3,1.4);
    gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);
    if(m.alt<4){
      gl.uniform1i(w.kind,5);
      for(const tip of meta.anchors.beacons||[]){
        gl.uniform3fv(w.field,tip);
        gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
      }
    }
    for(const [kind,count] of [6500*p.rain,7700*p.snow,2200*p.hail,celebrate&&moving?135:0,620*p.leaves].entries()){
      if(!count)continue;
      gl.uniform1i(w.kind,kind);
      if(kind===3){
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,count);
        continue;
      }
      // Overlap two fixed grids while zooming. Within either grid all
      // trajectories stay in world space even during a full camera turn.
      for(const [size,opacity] of [[side,1-blend],[2*side,blend]]){
        if(!opacity)continue;
        const total=Math.min(74000,Math.ceil(count*density*size*size/(x*groundY)));
        gl.uniform3f(w.field,size,opacity,total);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,total);
      }
    }
    gl.disable(gl.BLEND);gl.depthMask(true);
    if(illuminated)develop(m,b);
    else if(smooth){
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
      gl.blitFramebuffer(0,0,width,height,0,0,canvas.width,canvas.height,gl.COLOR_BUFFER_BIT,gl.LINEAR);
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
    }
    return b;
  }
  paint.smooth=true;
  paint.paths=paths;
  return paint;
}
