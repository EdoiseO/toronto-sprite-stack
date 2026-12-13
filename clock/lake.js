// The level, wave field and ice cover are separate illustrations.
// Live weather supplies air conditions only. See lake.md for the sources.
const Lake=(()=>{
  const clamp=x=>Math.max(0,Math.min(1,x));
  const radians=Math.PI/180;
  const levels={low:-.55,normal:0,high:.65};
  const surfaces={open:0,drift:.53,frozen:1};

  // Lake-wide monthly means in IGLD 1985 metres, including the 1991–2020
  // seasonal average for dates beyond the historical series. See lake.md.
  const readings=typeof module!=='undefined'?require('./data/lake.json'):LakeReadings;
  const series=year=>readings[year]??readings.normal;
  const zero=74.84; // Mean of the twelve seasonal values, to the nearest cm.
  function season(date,hour=0){
    if(!date)return zero;
    const [year,month,day]=date.split('-').map(Number);
    // Blend from noon on the 15th of one month to noon on the next.
    // Local calendar arithmetic keeps day lengths and leap years predictable.
    const part=day-15+(hour-12)/24;
    const start=month-1-(part<0?1:0);
    const days=new Date(Date.UTC(year,start+1,0)).getUTCDate();
    const value=i=>series(year+Math.floor(i/12))[(i+12)%12];
    return value(start)+(value(start+1)-value(start))*(part/days+(part<0?1:0));
  }
  function chart(date){
    const year=Number(date.slice(0,4));
    return {year,month:Number(date.slice(5,7))-1,levels:series(year),recorded:!!readings[year]};
  }

  function state(model,options={}){
    const w=model.weather, report=w.report;
    // Wind bearings are measured clockwise from north and give the source.
    // World +Y points south. The default breeze travels towards the quays.
    const a=(report?.direction??155)*radians;
    const direction=[-Math.sin(a),Math.cos(a)];
    const speed=report?(.68*report.wind+.32*report.gust)/42:Math.abs(w.wind);
    const roughness=clamp(.055+.92*speed+.095*w.rain+.11*w.hail+.09*w.storm);
    // The Toronto waterfront faces south. Onshore wind piles up water,
    // offshore wind draws it down. A rain shower does not fill the lake.
    const local=season(model.date,model.hour)-zero-.21*direction[1]*clamp(speed)**2;
    const level=Object.hasOwn(levels,options.level)?levels[options.level]:
      Math.max(levels.low,Math.min(levels.high,local));

    // Air temperature is a weak proxy for sheltered ice. Avoid freezing
    // the whole harbour on one cold reading, or whenever hail is selected.
    const cold=report?clamp((-report.temperature-2)/12)*(model.winter??0):0;
    const edge=Math.max(.24*w.cover,.10*w.ice,.18*cold);
    const ice=Object.hasOwn(surfaces,options.ice)?surfaces[options.ice]:edge;
    return {level,ice,direction,roughness};
  }

  // Draw soft paths of light below the emitting windows, cabin lamps and
  // promenade lights in the district survey. These add to the mirrored
  // render, leaving its silhouette alpha intact. The lake shader breaks
  // the paths into moving pieces and masks out the quays and the ice.
  function reflections(gl,lamps){
    if(!lamps?.length)return ()=>{};
    const vertex=`#version 300 es
    precision highp float;
    layout(location=0) in vec3 position;
    layout(location=1) in vec3 tint;
    layout(location=2) in vec2 info;
    uniform vec3 across,up,focus;
    uniform vec2 extent;
    uniform float night;
    out vec2 streak;
    flat out vec3 ink;
    void main(){
        vec3 p=vec3(position.xy,0.)-focus;
        vec2 origin=vec2(dot(p,across),dot(p,up));
        bool cabin=info.x==1.;
        bool lamp=info.x==2.;
        float size=cabin?.42:lamp?.84:1.;
        float reach=(78.+91.*info.y)*size*length(up.xy)+position.z*up.z;
        float width=(6.+9.*info.y)*size;
        streak=vec2(2*(gl_VertexID&1)-1,gl_VertexID>>1);
        vec2 offset=streak*vec2(width,-reach);
        gl_Position=vec4((origin+offset)*2./extent,0.,1.);
        // Tungsten promenade lights, with cooler LEDs left distinct.
        vec3 warmth=tint.r>tint.b?vec3(1.,.81,.58):vec3(.84,.94,1.);
        ink=tint*warmth*(night/255.)*(lamp?.73:.51);
    }`;
    const fragment=`#version 300 es
    precision highp float;
    in vec2 streak;
    flat in vec3 ink;
    out vec4 color;
    void main(){
        float distance=streak.y;
        float side=streak.x/(.22+.78*distance);
        float beam=exp(-3.7*side*side)*(1.-distance)*(1.-distance);
        color=vec4(ink*beam,0.);
    }`;
    const program=gl.createProgram();
    for(const [type,source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]){
      const shader=gl.createShader(type);
      gl.shaderSource(shader,source);gl.compileShader(shader);
      if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program,shader);gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
    const u={};
    for(const name of ['across','up','focus','extent','night'])u[name]=gl.getUniformLocation(program,name);
    const vao=gl.createVertexArray();gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(lamps.flat()),gl.STATIC_DRAW);
    for(let i=0;i<3;i++){
      gl.enableVertexAttribArray(i);gl.vertexAttribDivisor(i,1);
      gl.vertexAttribPointer(i,i===2?2:3,gl.FLOAT,false,32,i*12);
    }
    gl.bindVertexArray(null);
    return (model,basis)=>{
      const night=clamp((3.-model.alt)/8.);
      if(!night)return;
      gl.useProgram(program);
      for(const name of ['across','up','focus'])gl.uniform3fv(u[name],basis[name]);
      gl.uniform2fv(u.extent,basis.extent);gl.uniform1f(u.night,night);
      gl.disable(gl.DEPTH_TEST);
      gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
      gl.bindVertexArray(vao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,lamps.length);
      gl.bindVertexArray(null);
      gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);
    };
  }

  function bind(gl,program,reflectionUnit=5,lamps){
    const loc=key=>gl.getUniformLocation(program,'lake'+key);
    const reflection=loc('Reflection'),wind=loc('Wind'),water=loc('Water');
    const sun=loc('Sun'),air=loc('Air'),view=loc('View');
    // The parent binds its ground program and mirror texture before draw.
    function draw(model,seconds,options={},eye){
      const s=state(model,options),p=model.weather,alt=model.alt*radians;
      gl.uniform1i(reflection,reflectionUnit);
      gl.uniform4f(wind,seconds,s.roughness,...s.direction);
      gl.uniform4f(water,s.level,s.ice,p.rain,p.hail);
      gl.uniform4f(sun,model.east*Math.cos(alt),model.south*Math.cos(alt),Math.sin(alt),model.alt);
      gl.uniform4f(air,p.cloud,p.cover,p.mist,options.pxPerMetre??1);
      gl.uniform3fv(view,eye);
      return s;
    }
    return {draw,lights:reflections(gl,lamps)};
  }
  return {state,bind,season,chart};
})();
if(typeof module!=='undefined')module.exports=Lake;
