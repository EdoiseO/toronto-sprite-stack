// Same weather, water and lighting shaders as the web build. Output all
// three plates from a single context with a fixed sun and animation clock.
const fs=require('node:fs');
const path=require('node:path');
const {scene,launch,open}=require('./scene.cjs');

async function prepare(spec){
  const canvas=document.querySelector('#world');
  canvas.hidden=false;
  canvas.style.width='1200px';canvas.style.height='680px';
  const paint=await orbitRenderer(canvas,spec);
  const gl=canvas.getContext('webgl2');
  const order=['clear','partly','overcast','wind','haze','fog','low','drizzle','rain','downpour','thunder','hail','freezing','mix','flurries','snow','blizzard','settled'];
  const quality=order.every(k=>Weather.presets[k])&&order.length===Object.keys(Weather.presets).length;
  if(!quality)throw Error('Wrong preset list');
  const close=[236,552,12,14,42,350], near=[210,570,20,15,40,390];
  const ferry=[690,690,0,-12,40,320], sunset=[600,655,70,65,34,1180], water=Camera.presets.water;
  const shots=[
    ['Clear afternoon',water,13,'clear'],
    ['Last light on the waves',sunset,20.58,'clear'],
    ['Quayside lights',water,23,'clear'],
    ['Wind and whitecaps',water,13,'wind'],
    ['Downpour',close,13,'downpour'],
    ['Hail impacts',close,13,'hail'],
    ['Low water',near,13,'clear','open','low'],
    ['High water',near,13,'clear','open','high'],
    ['Ferry lights',ferry,23,'clear','open','normal',0],
    ['Freezing rain',near,13,'freezing','auto','normal',4.32,'2026-01-18'],
    ['Drifting ice',near,13,'clear','drift','normal',4.32,'2026-01-18'],
    ['Frozen harbour',near,13,'clear','frozen','normal',4.32,'2026-01-18']
  ];
  function sheet(w,title,caption,tag,rows){
    const pad=18,head=89,box=40,h=Math.round(w*680/1200);
    const out=document.createElement('canvas');
    out.width=pad+3*(pad+w);
    out.height=head+Math.ceil(rows.length/3)*(pad+h+box)+29;
    const ctx=out.getContext('2d',{alpha:false});
    ctx.imageSmoothingQuality='high';
    ctx.fillStyle='#0d1119';ctx.fillRect(0,0,out.width,out.height);
    ctx.fillStyle='#f2f6fa';ctx.font='600 30px -apple-system,sans-serif';
    ctx.fillText(title,pad,40);
    ctx.fillStyle='#99aab8';ctx.font='17px -apple-system,sans-serif';
    ctx.fillText(caption,pad,68);
    ctx.textAlign='right';ctx.fillStyle='#f4b773';ctx.font='600 18px -apple-system,sans-serif';
    ctx.fillText('RAILWAY LANDS    /    '+tag,out.width-pad,48);ctx.textAlign='left';
    for(const [i,[label,pose,hour,kind,ice='auto',level='auto',time=4.32,date='2026-06-12']] of rows.entries()){
      const local=Toronto.day(date),ts=local.start+hour*3600000;
      const weather=Weather.profile(kind);
      const m={...Toronto.model(ts),...Toronto.stadium(ts,local,[],weather.closed),weather};
      paint(m,pose,time,true,{ice,level},false);
      if(gl.getError())throw Error('GL failed '+label);
      const x=pad+i%3*(pad+w),y=head+Math.floor(i/3)*(pad+box+h);
      ctx.drawImage(canvas,x,y,w,h);
      ctx.fillStyle='#1b2430';ctx.fillRect(x,y+h,w,box);
      ctx.fillStyle='#a9bacb';ctx.font='500 15px ui-monospace,Menlo,monospace';
      ctx.fillText(String(i+1).padStart(2,'0'),x+11,y+h+26);
      ctx.fillStyle='#eef6fb';ctx.font='500 18px -apple-system,sans-serif';
      ctx.fillText(label,x+51,y+h+26);
    }
    ctx.fillStyle='#96a8bc';ctx.font='13px -apple-system,sans-serif';
    ctx.fillText('© OpenStreetMap contributors   ·   Contains information licensed under the Open Government Licence – Toronto.',pad,out.height-15);
    ctx.textAlign='right';ctx.fillText('Water levels adapted from Great Lakes Coordinating Committee · CC BY 4.0 · doi.org/10.5281/zenodo.21908489',out.width-pad,out.height-15);
    return out.toDataURL('image/jpeg',.925).split(',')[1];
  }
  window.plate=name=>{
    if(name==='water')return sheet(630,'Lake Ontario','Toronto Harbour   ·   Weather, water and light studies','WATER',shots);
    const night=name==='weather-night';
    return sheet(520,'Toronto Harbour','12 June 2026   ·   '+(night?'01:00':'15:00')+' EDT   ·   Automatic lake level and ice cover',
      night?'NIGHT':'DAY',order.map(k=>[Weather.presets[k].name,Camera.presets.harbour,night?1:15,k]));
  };
}

async function main(root,dir){
  if(!root||!dir)throw Error('Use atlas.cjs WEB_DIRECTORY OUTPUT_DIRECTORY');
  fs.mkdirSync(dir,{recursive:true});
  const {html,data}=scene(root),browser=await launch();
  try{
    const page=await open(browser,html,1200,680);
    await page.evaluate(prepare,data.spec);
    for(const name of ['water','weather-day','weather-night']){
      const file=path.join(dir,'Toronto-'+name+'.jpg');
      const image=await page.evaluate(k=>window.plate(k),name);
      fs.writeFileSync(file,Buffer.from(image,'base64'),{flag:'wx'});
      console.log(file);
    }
  }finally{await browser.close()}
}
main(...process.argv.slice(2)).catch(error=>{console.error(error);process.exitCode=1});
