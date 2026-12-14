// Render only our own 3D city, completely offline. Reference imagery stays
// with its provider. The agent reads these views and compares real sources.
'use strict';
const {execFileSync}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {bookmarks,modelId}=require('./street-review.cjs');

async function sheet({spec,games,views,p,model}){
  const w=864,h=486,gap=22,width=2*w+3*gap,height=3*h+362;
  const world=document.getElementById('world');
  world.hidden=false;world.style.width=w+'px';world.style.height=h+'px';
  const paint=await orbitRenderer(world,spec),gl=world.getContext('webgl2');
  const canvas=Object.assign(document.createElement('canvas'),{width,height});
  const ctx=canvas.getContext('2d',{alpha:false});
  const ink='#132d40',slate='#476476',green='#12684f';
  ctx.fillStyle='#f5f6f2';ctx.fillRect(0,0,width,height);
  function text(str,x,y,size,colour=ink,weight=550,max=w){
    ctx.fillStyle=colour;ctx.font=weight+' '+size+'px system-ui,sans-serif';
    ctx.fillText(str,x,y,max);
  }
  text('TORONTO    /    STREET REVIEW',gap,35,18,green,760);
  text(p.street+'   ·   Stop '+p.stop,gap,88,40,ink,720,width-650);
  text('MODEL    '+model,width-410,41,19,slate,600);
  text(p.location,width-410,82,24,ink,600);
  const x2=gap*2+w,y0=154,y1=y0+h+76,y2=y1+h+76;
  const date='2026-12-13',day=Toronto.day(date);
  function tile(title,x,y,view){
    const m=Toronto.model(view.time);
    Object.assign(m,Toronto.stadium(view.time,day,games[date]||[]),{weather:Weather.profile('clear')});
    paint(m,view.pose,0,true,{},false);
    if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)throw Error('WebGL failed while drawing '+title);
    text(title,x,y-15,24,ink,680);
    ctx.drawImage(world,x,y,w,h);
  }
  tile('Roof and footprint    /    North up',gap,y0,views[0]);
  for(const [i,s] of p.sides.entries()){
    const label='Side '+(i?'B':'A')+'    /    '+s.heading+'°    /    ';
    tile(label+'Daylight',gap,i?y2:y1,views[1+i*2]);
    tile(label+'After dark',x2,i?y2:y1,views[2+i*2]);
  }
  text('Street position    /    North up',x2,y0-15,24,ink,680);
  ctx.save();ctx.translate(x2,y0);
  ctx.fillStyle=ink;ctx.fillRect(0,0,w,h);
  ctx.beginPath();ctx.rect(0,0,w,h);ctx.clip();ctx.lineCap='round';
  const [cx,cy]=p.position,k=w/450;
  const pt=(x,y)=>[w/2+(x-cx)*k,h/2+(y-cy)*k];
  function line(a,b,c,weight){
    ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle=c;ctx.lineWidth=weight;ctx.stroke();
  }
  for(const [name,[,...segments]] of Object.entries(spec.streets)){
    if(name!==p.street)for(const [x,y,u,v] of segments)line(pt(x,y),pt(u,v),'#416078',6);
  }
  for(const [x,y,u,v] of spec.streets[p.street].slice(1))line(pt(x,y),pt(u,v),'#ffbf65',9);
  for(const [i,s] of p.sides.entries()){
    const a=s.heading*Math.PI/180,x=w/2+Math.sin(a)*114,y=h/2-Math.cos(a)*114;
    const c=i?'#89f3c7':'#9ad3ff';
    line([w/2,h/2],[x,y],c,5);
    ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,24,0,Math.PI*2);ctx.fill();
    text(i?'B':'A',x-9,y+9,25,ink,750);
  }
  ctx.fillStyle='white';ctx.beginPath();ctx.arc(w/2,h/2,12,0,Math.PI*2);ctx.fill();
  ctx.fillStyle='#0c2336ed';ctx.fillRect(0,h-55,w,55);
  text(p.cross.length?'Near '+p.cross.join('  /  '):p.street,19,h-20,20,'#e5f3f9',600,w-190);
  line([w-125,h-19],[w-125+50*k,h-19],'#fff',3);text('50 m',w-101,h-28,16,'#fff');
  ctx.restore();
  text('13 Dec 2026   ·   Toronto   ·   1:00 pm and 7:10 pm   ·   Clear',gap,height-20,18,slate,520);
  text('© OpenStreetMap contributors    /    Open Government Licence – Toronto',x2,height-20,18,slate,520);
  return canvas.toDataURL('image/jpeg',.95).split(',')[1];
}

module.exports=async function capture(p,dir,model){
  const file=path.join(dir,'model.jpg');
  if(fs.existsSync(file))throw Error('model.jpg already exists. Keep the previous evidence.');
  let tools;
  try{tools=require('./scene.cjs')}catch(e){
    if(e.code!=='MODULE_NOT_FOUND')throw e;
    throw Error('Install Playwright or inspect the five task.json views in your browser. Your task is saved.');
  }
  const views=[p.roof,...p.sides.flatMap(s=>[s.day,s.night])].map(bookmarks.fromLink);
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'toronto-street-'));
  try{
    execFileSync('python3',['-B',path.join(__dirname,'../../clock/build.py'),'--web','--no-crests',temp]);
    const {html,data}=tools.scene(temp);
    const browser=await tools.launch();
    try{
      const page=await tools.open(browser,html,864,486);
      const image=await page.evaluate(sheet,{...data,views,p,model});
      if(modelId()!==model)throw Error('The city changed during capture. Retry with a fresh task.');
      fs.writeFileSync(file,Buffer.from(image,'base64'),{flag:'wx'});
      return file;
    }finally{await browser.close()}
  }finally{fs.rmSync(temp,{recursive:true,force:true})}
};
