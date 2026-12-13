// Render both README loops from the current 3D player, keeping the timing
// of the original game day and the registration of the portfolio artwork.
const fs=require('node:fs');
const path=require('node:path');
const {scene,launch,open}=require('./scene.cjs');

async function setup({spec,games,kind}){
  const c=document.getElementById('world');
  c.hidden=false;
  c.style.width='1920px';c.style.height='1088px';
  const paint=await orbitRenderer(c,spec);
  const canvas=(width,height)=>Object.assign(document.createElement('canvas'),{width,height});
  const out=canvas(kind==='film'?1920:896,kind==='film'?1088:508);
  const ctx=out.getContext('2d');
  ctx.imageSmoothingQuality='high';
  const date='2026-06-12',range=Toronto.day(date);
  function draw(minute,p,seconds,roof){
    const time=range.start+minute*60000;
    const model={...Toronto.model(time),...Toronto.stadium(time,range,games[date],p.closed),
      weather:p,framing:1,trains:Rail.showcase(spec.meta.rail,seconds*64/60)};
    if(roof!=null)model.aperture=roof;
    paint(model,Camera.presets.portfolio,seconds,true,{},false);
    const gl=c.getContext('webgl2');
    if(gl.isContextLost()||gl.getError())throw Error('WebGL render failed');
    ctx.drawImage(c,0,0,out.width,out.height);
  }
  // Pairs of animation seconds and Toronto clock minutes, crossing midnight.
  const beats = [[0,1286.25],[.9,1372],[3.35,1392],[3.9,1432],[4,1440],
    [7.8,1680],[8.55,1718],[9.4,1760],[10.45,1808],[11.6,1928],[12.4,2080],
    [14.9,2100],[15.9,2310],[16.85,2520],[17.5,2625],[18,2655],[19,2694],[20,2726.25]];
  const sky = [[0,'clear'],[3.25,'clear'],[3.95,'rain'],[4.85,'rain'],[5.45,'snow'],[6.05,'snow'],
    [6.72,'blizzard'],[7.29,'blizzard'],[8,'settled'],[8.45,'settled'],[9.3,'clear'],
    [14.9,'clear'],[15.54,'partly'],[16.23,'partly'],[17.14,'clear'],[20,'clear']];
  function at(list, t) {
    const k = list.findIndex(([s]) => s > t);
    const [a, u] = list[k - 1], [b, v] = list[k];
    return [u, v, (t - a) / (b - a)];
  }
  function cycle(t){
    const [a,b,r]=at(beats,t),[first,second,u]=at(sky,t);
    const p=Weather.mix(Weather.profile(first),Weather.profile(second),u);
    draw((a+(b-a)*r)%1440,p,1.5+3*t);
  }
  // Show every condition in order, transitioning from afternoon to night.
  // Return to afternoon during the final thaw, ready for the next loop.
  function gallery(t){
    const step=Math.floor(t/3),p=Weather.cycle(t*1000);
    const minute=990+310*(Toronto.smooth(7,25,t)-Toronto.smooth(50.5,54,t));
    const roof=Toronto.smooth(0,2.8,t)-Toronto.smooth(18.2,21,t);
    draw(minute,p,1.5+t*60/54,roof);
    ctx.save();
    ctx.scale(out.width/960,out.height/544);
    const name=Weather.presets[p.kind].name;
    ctx.font='500 17px -apple-system, system-ui, sans-serif';
    const width=Math.ceil(ctx.measureText(name).width)+75;
    ctx.translate(940-width,481);
    ctx.fillStyle='rgba(7,13,21,.88)';
    ctx.beginPath();ctx.roundRect(0,0,width,43,10);ctx.fill();
    ctx.fillStyle='#ffc080';
    ctx.font='bold 14px Menlo,monospace';
    ctx.fillText(String(step+1).padStart(2,'0'),13,27);
    ctx.fillRect(43,12,1,19);
    ctx.fillStyle='#fff';ctx.font='500 17px -apple-system, system-ui, sans-serif';
    ctx.fillText(name,56,28);
    ctx.restore();
  }
  window.shot=i=>{
    if(kind==='cycle')cycle(i/12);
    else gallery(kind==='film'?i/24:i*1.5/8);
    return out.toDataURL(kind==='film'?'image/jpeg':'image/png',.978).split(',')[1];
  };
  return kind==='cycle'?240:kind==='film'?54*24:36*8;
}

async function main(kind,folder,root){
  if(!['cycle','weather','film'].includes(kind)||!folder||!root)throw Error('Use build.py');
  if(kind!=='film')fs.mkdirSync(folder);
  const {html,data}=scene(root);
  const browser=await launch();
  try{
    const page=await open(browser,html,1920,1088);
    const count=await page.evaluate(setup,{...data,kind});
    for(let i=0;i<count;i++){
      const bytes=Buffer.from(await page.evaluate(f=>window.shot(f),i),'base64');
      if(kind==='film'){
        if(!process.stdout.write(bytes))await require('node:events').once(process.stdout,'drain');
      }else fs.writeFileSync(path.join(folder,String(i).padStart(3,'0')+'.png'),bytes);
      if(i%48===0)console.error(kind,i,'of',count);
    }
  }finally{await browser.close()}
}
main(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});
