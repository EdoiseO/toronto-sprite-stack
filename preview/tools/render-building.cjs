// One offline, repeatable camera set per building. Use two trusted local
// clock/build.py --web builds. No map downloads, street claims or posts.
'use strict';
const fs=require('node:fs'),path=require('node:path');
const {createHash}=require('node:crypto');
const Camera=require('../../clock/camera.js');

const usage='node preview/tools/render-building.cjs BEFORE AFTER NEW_FOLDER "ADDRESS" CLOSE_POSE [roof=POSE] [entrance=POSE] [opposite=POSE]';
const times={day:'2026-12-13T18:00Z',dusk:'2026-12-13T21:46Z',night:'2026-12-14T00:10Z'};
const harbour=[100,53,161,13,33,1922];

function pose(value){
  const parts=value.split(','),p=parts.map(Number);
  if(parts.some(s=>!s.trim())||!Camera.valid(p))throw Error('Expected a camera pose from a scene link, in x,y,z,yaw,pitch,width order');
  return p;
}

function plan(close,extras=[]){
  const shots={close:pose(close),harbour};
  for(const pair of extras){
    const m=pair.match(/^(roof|entrance|opposite)=(.+)$/);
    if(!m||m[1] in shots)throw Error(usage);
    shots[m[1]]=pose(m[2]);
  }
  const frames=[];
  function add(name,p,width,height,dpr){
    for(const [phase,at] of Object.entries(times)){
      frames.push({file:name+'-'+phase+'.jpg',pose:p,at,width,height,dpr,
        scene:'#city?at='+at+'&pose='+p.join(',')+'&boards=off'});
    }
  }
  for(const [name,p] of Object.entries(shots)){
    if(name==='harbour')add(name,p,1600,1000,1);
    else add(name,p,1520,1100,1);
  }
  add('phone-close',shots.close,390,844,2);
  add('phone-harbour',harbour,390,844,2);
  return frames;
}

async function capture(browser,root,out,frames){
  const {scene}=require('./scene.cjs');
  const {html,data:{spec,games}}=scene(root);
  const id=createHash('sha256').update(fs.readFileSync(path.join(root,'index.html'))).digest('hex');
  fs.mkdirSync(out);
  let renderer;
  for(const dpr of [1,2]){
    const page=await browser.newPage({offline:true,deviceScaleFactor:dpr,viewport:{width:1600,height:1100}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    try{
      await page.setContent(html);
      renderer=await page.evaluate(async ({spec,games})=>{
        const c=document.getElementById('world');
        c.hidden=false;
        c.style.maxWidth=c.style.maxHeight='none';
        const draw=await orbitRenderer(c,spec),gl=c.getContext('webgl2');
        const ext=gl.getExtension('WEBGL_debug_renderer_info');
        window.captureFrame=frame=>{
          const {pose,at,width,height,dpr}=frame;
          if(!Camera.valid(pose))throw Error('Pose unsupported in this build');
          c.style.width=width+'px';c.style.height=height+'px';
          const time=Date.parse(at),m=Toronto.model(time);
          Object.assign(m,Toronto.stadium(time,Toronto.day(m.date),games[m.date]||[]),
            {weather:Weather.profile('clear'),framing:0});
          draw(m,pose,4,true,{},false);
          if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR||!draw.smooth||
             c.width!==width*dpr||c.height!==height*dpr)throw Error('Render or quality mismatch at '+frame.file);
          return c.toDataURL('image/jpeg',.97).split(',')[1];
        };
        return ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):'Unavailable';
      },{spec,games});
      for(const frame of frames.filter(f=>f.dpr===dpr)){
        await page.setViewportSize({width:frame.width,height:frame.height});
        const pixels=await page.evaluate(f=>window.captureFrame(f),frame);
        fs.writeFileSync(path.join(out,frame.file),Buffer.from(pixels,'base64'));
      }
      if(errors.length)throw Error(errors.join('\n'));
    }finally{await page.close()}
  }
  return {indexSHA256:id,renderer};
}

function report({address,frames}){
  const title=address.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const pairs=frames.map(f=>{
    const pair=['before','after'].map(side=>{
      const image=side+'/'+f.file;
      return '<a href="'+image+'">'+side+'<img loading="lazy" alt="'+side+' '+f.file+'" src="'+image+'"></a>';
    }).join('');
    return '<h2>'+f.file.slice(0,-4).replaceAll('-',' ')+'</h2><section>'+pair+'</section>';
  });
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'+
    '<title>'+title+'</title><style>body{background:#101823;color:#eef4fa;font:16px system-ui;max-width:1560px;margin:3vw auto;padding:0 3vw}'+
    'section{display:grid;grid-template-columns:1fr 1fr;gap:1vw}img{display:block;max-width:100%;margin:8px auto}a{color:#9cd8ff}'+
    'h2,a{text-transform:capitalize}h2{font-size:18px;margin-top:36px}a:focus{outline:2px solid gold}</style>'+
    '<h1>'+title+'</h1><p>13 Dec 2026 · 13:00, 16:46 and 19:10 Toronto time · Clear · Smooth · Phone sizes simulated</p>'+
    '<p>Open a frame for full resolution. Check the orbit, downpour, dusk transition and performance in the player. <a href="renders.json">Render details</a></p>'+
    pairs.join('\n')+'</html>';
}

async function main([before,after,out,address,close,...extras]){
  if(!close||!address.trim())throw Error(usage);
  const frames=plan(close,extras);
  if(fs.realpathSync(before)===fs.realpathSync(after))throw Error('Use separate before and after builds');
  for(const root of [before,after])fs.accessSync(path.join(root,'index.html'));
  const {launch}=require('./scene.cjs');
  fs.mkdirSync(out); // Never replace an earlier review.
  const record={address,weather:'clear',quality:'smooth',animationSeconds:4,boards:false,simulatedPhone:true,frames};
  const browser=await launch();
  try{
    record.browser=browser.version();
    record.before=await capture(browser,before,path.join(out,'before'),frames);
    record.after=await capture(browser,after,path.join(out,'after'),frames);
    if(record.before.indexSHA256===record.after.indexSHA256)console.warn('Both players have the same build identifier. Verify that you rebuilt the city.');
    fs.writeFileSync(path.join(out,'renders.json'),JSON.stringify(record,null,2)+'\n');
    fs.writeFileSync(path.join(out,'index.html'),report(record));
    console.log(frames.length+' matched pairs saved in '+path.resolve(out,'index.html'));
  }finally{await browser.close()}
}
if(require.main===module){
  if(process.argv[2]==='--help')console.log(usage);
  else main(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1});
}
module.exports={plan,report};
