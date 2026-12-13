// Optical controls are art direction. Only TorontoFeed interprets weather data.
const Weather=(()=>{
  const presets={
    clear:    {name:'Clear skies'},
    partly:   {name:'Passing clouds', cloud:.43},
    overcast: {name:'Overcast', cloud:.97, mist:.1},
    wind:     {name:'Gusty wind', cloud:.51, wind:1, leaves:1},
    haze:     {name:'Summer haze', mist:.47, haze:1},
    fog:      {name:'Lake fog', cloud:.7, mist:.9},
    low:      {name:'Low cloud', cloud:.91, mist:.76, low:1},
    drizzle:  {name:'Drizzle', rain:.18, wet:.44, cloud:.83, mist:.16},
    rain:     {name:'Rain', rain:.5, wet:.83, cloud:.9, mist:.14, wind:.28},
    downpour: {name:'Downpour', rain:1, wet:1, cloud:1, mist:.35, wind:.66},
    thunder:  {name:'Thunderstorm', rain:.82, wet:1, cloud:1, mist:.31, wind:.82, storm:1},
    hail:     {name:'Hail', rain:.3, wet:.86, cloud:1, mist:.24, wind:.54, hail:1},
    freezing: {name:'Freezing rain', rain:.28, wet:.8, cloud:.93, mist:.14, ice:1},
    mix:      {name:'Rain and snow', rain:.36, snow:.34, wet:.82, cloud:.93, mist:.25, cover:.14, wind:.35},
    settled:  {name:'Snow study', cover:1},
    flurries: {name:'Light snow', snow:.22, cloud:.61, mist:.09, cover:.24, wind:.17},
    snow:     {name:'Steady snow', snow:.52, cloud:.85, mist:.18, cover:.71, wind:.32},
    blizzard: {name:'Snowstorm', snow:1, cloud:1, mist:.59, cover:1, wind:1}
  };
  function profile(kind,report=null){
    const p={kind,cloud:0,mist:0,haze:0,low:0,wind:.12,leaves:0,rain:0,snow:0,wet:0,
      ice:0,storm:0,hail:0,cover:0,...presets[kind]};
    p.closed=!!(p.rain||p.snow||p.hail||p.cover);
    if(report){
      p.report=report;
      // Meteorological wind is the direction of origin. Project east/south
      // through the hero's camera yaw so north winds blow to screen left.
      const a=report.direction*Math.PI/180;
      const side=-.114908*Math.sin(a)-.993376*Math.cos(a);
      p.wind=side*Math.min(1,(report.wind*.68+report.gust*.32)/42);
      p.cloud=report.cloud;
      p.mist=Math.max(p.mist,.65*Math.max(0,1-report.visibility/3500));
      if(report.depth!=null)p.cover=Math.max(p.snow*.12,Math.min(1,report.depth/.08));
      p.closed ||= report.depth>.005 || report.temperature<4;
    }
    // An illustrated speed scale for the road actors. Rail services,
    // ferries, the sun and tower lights keep their own clocks.
    p.roadSpeed=1-Math.max(.24*p.rain,.38*p.snow,.16*p.cover,
      .19*p.mist,.35*p.hail,.44*p.ice,.27*p.storm);
    return p;
  }
  // Two distinct dry model times prevent oscillation during a passing shower.
  function roofGate(){
    let wet=false, drySince=null;
    return (report,now,day)=>{
      if(profile(report.kind,report).closed){
        wet=true;drySince=null;
      }else if(wet){
        // A sleeping tab or a weather outage can skip several readings.
        // Start over after a gap of more than two model intervals.
        if(drySince===null || report.time<drySince || report.time-drySince>1800000){
          drySince=report.time;
        }
        if(report.time-drySince>=900000 && day.set-now>=3600000)wet=false;
      }
      return wet;
    };
  }
  // A three-second stop per preset. Keep the same order in the player and
  // the portfolio previews, with a single continuous wet spell for the roof.
  const sequence=['clear','partly','wind','haze','overcast','low','fog','drizzle',
    'rain','downpour','thunder','hail','freezing','mix','flurries','snow','blizzard','settled'];
  const dwell=3000;
  function mix(from,to,progress){
    if(progress>=1)return to;
    const u=Math.max(0,progress),t=u*u*(3-2*u),out={...to};
    // Keep the destination name and roof decision. Physical quantities,
    // including snow depth, road speed and wave forcing, change gradually.
    for(const key of Object.keys(to)){
      if(typeof to[key]==='number')out[key]=from[key]+(to[key]-from[key])*t;
    }
    return out;
  }
  function cycle(age,start=null,reduced=false){
    const index=Math.floor(age/dwell)%sequence.length;
    const next=profile(sequence[index]),elapsed=age%dwell;
    if(reduced||elapsed>=760)return next;
    const last=age<dwell&&start?start:profile(sequence[(index+sequence.length-1)%sequence.length]);
    return mix(last,next,elapsed/760);
  }
  return {presets,profile,roofGate,sequence,dwell,mix,cycle};
})();
if(typeof module!=='undefined')module.exports=Weather;

// A separate render pass sees the finished city, including moving lamps.
// It never changes the motion packet timing or writes to the source plates.
function weatherPass(gl,program,fullscreen,images,sky,vertex,fragment,camera){
  const atmosphere=program(fullscreen,sky);
  const particles=program(vertex,fragment);
  const frame=gl.createFramebuffer(), city=gl.createTexture();
  gl.activeTexture(gl.TEXTURE7);
  gl.bindTexture(gl.TEXTURE_2D,city);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.drawingBufferWidth,gl.drawingBufferHeight,0,
                gl.RGBA,gl.UNSIGNED_BYTE,null);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  gl.bindFramebuffer(gl.FRAMEBUFFER,frame);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,city,0);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Weather buffer unavailable');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  const uniforms=new Map();
  for(const p of [atmosphere,particles]){
    const u={};gl.useProgram(p);
    for(let i=0;i<gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);i++){
      const name=gl.getActiveUniform(p,i).name;
      u[name]=gl.getUniformLocation(p,name);
      if(name==='city')gl.uniform1i(u[name],7);
      else if(images.includes(name))gl.uniform1i(u[name],images.indexOf(name));
    }
    // In this orthographic projection, z + pixelY * depthSlope increases
    // towards the camera. The common origin cancels in depth differences.
    gl.uniform1f(u.depthSlope,1/(camera.zoom*(1+camera.squash**2)));
    uniforms.set(p,u);
  }
  function draw(m,time,moving,confetti){
    const p=m.weather,small=gl.canvas.clientWidth>0 && gl.canvas.clientWidth<=550;
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.useProgram(atmosphere);
    const a=uniforms.get(atmosphere);
    gl.uniform4f(a.sky,p.cloud,p.mist,p.low,p.haze);
    gl.uniform4f(a.water,p.wet,p.ice,p.rain,p.hail);
    gl.uniform4f(a.wind,time,p.wind,m.alt,moving?p.storm:0);
    gl.uniform1f(a.squall,p.snow);
    gl.drawArrays(gl.TRIANGLES,0,3);
    if(!(p.snow||p.rain||p.leaves||p.hail||confetti))return;
    const b=uniforms.get(particles);
    gl.useProgram(particles);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform4f(b.motion,time,p.wind,m.alt,small?1:0);
    for(const [type,amount,limit] of [[0,p.rain,4700],[1,p.snow,6600],[2,p.hail,1650],[3,p.leaves,205],[4,confetti?1:0,190]]){
      if(!amount)continue;
      gl.uniform1i(b.kind,type);
      gl.uniform1f(b.amount,amount);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,Math.round(limit*amount*(small?.44:1)));
    }
    gl.disable(gl.BLEND);
  }
  return {frame,draw};
}

// Opt in only. The selected city time and offline presets need no network.
function weatherStation(onChange){
  let request=null, last=null, wet=false, next=0, error=false;
  const lock=Weather.roofGate();
  function stop(){
    request?.abort();request=null;next=0;error=false;
  }
  function check(now,range){
    if(last && (now-last.time>TorontoFeed.maxAge || last.time-now>300000)){
      last=null;error=true;onChange();
    }
    if(request || now<next)return;
    const controller=new AbortController();
    request=controller;
    const timeout=setTimeout(()=>controller.abort(),9000);
    TorontoFeed.read(controller.signal).then(value=>{
      if(request!==controller)return;
      if(last && value.time<last.time)throw Error('Previous weather interval');
      last=value;
      wet=lock(value,Date.now(),range);
      error=false;
      next=Date.now()+900000;
    }).catch(()=>{
      if(request!==controller)return;
      error=true;next=Date.now()+180000;
    }).finally(()=>{
      clearTimeout(timeout);
      if(request===controller){request=null;onChange()}
    });
  }
  function current(){
    const state=Weather.profile(last?.kind??'clear',last);
    // A clear fallback image isn't evidence that a shower has passed.
    state.closed=wet;
    return state;
  }
  function describe(){
    if(!last)return error?'Unavailable · Clear preview · Retrying':'Checking Toronto…';
    const local=Toronto.civil(last.time);
    return [Weather.presets[last.kind].name,Math.round(last.temperature)+'°C',
      'Wind '+Math.round(last.wind)+' km/h',(error?'Last reading ':'Model ')+local.time+' '+local.zone].join(' · ');
  }
  return {stop,check,current,describe};
}
