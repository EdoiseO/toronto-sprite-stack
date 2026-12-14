// Rebuild the street review's north-up roof layer from this checkout.
// Run node preview/tools/render-sky.cjs NEW_DIRECTORY, inspect both files,
// then copy sky-view.jpg and sky-view.json together into preview/tools/.
'use strict';
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const {roads,modelId}=require('./street-review.cjs');

// Survey metres relative to the CN Tower. One output pixel per metre.
// Keep the same extent for all model versions so saved stops stay put.
const bounds={x:-1840,y:-1380,width:3600,height:2560};

async function render({spec,bounds}){
  const {x,y,width,height}=bounds;
  const world=document.getElementById('world');
  // Four print-sized tiles with overlap for the harbour reflection pass.
  const w=width/2,h=height/2,pad=16,cw=w+pad*2,ch=h+pad*2;
  world.hidden=false;
  world.style.width=cw+'px';world.style.height=ch+'px';
  world.style.maxWidth=world.style.maxHeight='none';
  const paint=await orbitRenderer(world,spec,{printSize:true});
  const gl=world.getContext('webgl2');
  const out=Object.assign(document.createElement('canvas'),{width,height});
  const ctx=out.getContext('2d',{alpha:false});
  // A high summer sun keeps the narrow streets between towers visible.
  const time=Date.parse('2026-06-12T17:00:00Z');
  const m={...Toronto.model(time),...Toronto.stadium(time,Toronto.day('2026-06-12'),[]),
    weather:Weather.profile('clear'),framing:0};
  for(let j=0;j<height;j+=h)for(let i=0;i<width;i+=w){
    // Direct renderer pose. The interactive player's normal tilt limit stays intact.
    const pose=[x+i+w/2,y+j+h/2,0,0,90,cw];
    const basis=paint(m,pose,4,true,{},false);
    if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR||world.width!==cw||world.height!==ch||!paint.smooth)
      throw Error('The sky render needs WebGL 2 at full print resolution.');
    // A tilted or recentered camera can still look plausible. Check the actual
    // projection at the corners and at tower height before using this tile.
    for(const [u,v,z] of [[0,0,0],[w,0,0],[0,h,0],[w,h,0],[w/2,h/2,553]]){
      const q=Camera.project(basis,[x+i+u,y+j+v,z]);
      if(!(Math.hypot(q.x*cw-pad-u,q.y*ch-pad-v)<.01))
        throw Error('Sky render and street coordinates are out of alignment.');
    }
    ctx.drawImage(world,pad,pad,w,h,i,j,w,h);
  }
  return out.toDataURL('image/jpeg',.93).split(',')[1];
}

async function main(dir){
  if(!dir)throw Error('Use node preview/tools/render-sky.cjs NEW_DIRECTORY');
  if(fs.existsSync(dir))throw Error('Use a new directory to preserve the previous sky view.');
  const model=modelId();
  for(const {name,lines} of roads)for(const [x,y,u,v] of lines){
    for(const [a,b] of [[x,y],[u,v]]){
      if(a<bounds.x||a>=bounds.x+bounds.width||b<bounds.y||b>=bounds.y+bounds.height)
        throw Error('Expand the sky view to cover '+name);
    }
  }
  const {scene,launch,open}=require('./scene.cjs');
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'toronto-sky-'));
  try{
    execFileSync('python3',['-B',path.join(__dirname,'../../clock/build.py'),'--web','--no-crests',temp]);
    const {html,data}=scene(temp),browser=await launch();
    try{
      const page=await open(browser,html,1920,1400);
      const jpeg=await page.evaluate(render,{spec:data.spec,bounds});
      if(modelId()!==model)throw Error('The city changed during the render. Please retry.');
      const meta={image:'sky-view.jpg',...bounds,model};
      fs.mkdirSync(dir);
      fs.writeFileSync(path.join(dir,meta.image),Buffer.from(jpeg,'base64'),{flag:'wx'});
      fs.writeFileSync(path.join(dir,'sky-view.json'),JSON.stringify(meta,null,2)+'\n',{flag:'wx'});
      console.log(dir,meta);
    }finally{await browser.close()}
  }finally{fs.rmSync(temp,{recursive:true,force:true})}
}
main(process.argv[2]).catch(e=>{console.error(e.message);process.exitCode=1});
