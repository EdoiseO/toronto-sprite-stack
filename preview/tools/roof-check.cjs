// Render actual pixels at fixed solar times with all other motion held still.
// Each close must retrace the open. A discretized animation can pass that test
// while still stuttering, so also count identical neighbours along the path.
const assert=require('node:assert/strict');
const {scene,launch,open}=require('./scene.cjs');

async function prepare({spec,urls,camera,shader,weatherShaders,games}){
  const canvas=document.querySelector(spec?'#world':'#scene');
  canvas.hidden=false;
  let render,x,y,n;
  if(spec){
    canvas.style.width='840px';canvas.style.height='480px';
    const draw=await orbitRenderer(canvas,spec);
    render=m=>draw(m,[-167,114,63,15,54,465],0,true,{},false);
    n=460;x=190;y=10;
  }else{
    const images={};
    for(const [k,src] of Object.entries(urls))images[k]=await sceneImage(src);
    const draw=await renderer(canvas,images,camera,shader,weatherShaders);
    render=m=>draw(m,false,null,0,true);
    n=384;x=0;y=canvas.height-600-n;
  }
  const gl=canvas.getContext('webgl2');
  const date='2026-06-12',range=Toronto.day(date),pixels=new Uint32Array(n*n);
  const bytes=new Uint8Array(pixels.buffer);
  window.roofSweep=([hour,steps,reverse])=>{
    const at=range.start+hour*3600000;
    const m={...Toronto.model(at),...Toronto.stadium(at,range,games[date]),weather:Weather.profile('clear')};
    const samples=[];
    for(let i=0;i<=steps;i++){
      m.aperture=(reverse?steps-i:i)/steps;
      render(m);
      gl.readPixels(x,y,n,n,gl.RGBA,gl.UNSIGNED_BYTE,bytes);
      if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL error at '+m.aperture);
      let hash=0x811c9dc5;
      for(let j=0;j<pixels.length;j++)hash=Math.imul(hash^pixels[j],0x01000193);
      samples.push(hash);
    }
    return samples;
  };
}

async function main(root,steps=360){
  if(!root||!Number.isInteger(+steps)||steps<60)throw Error('Use roof-check.cjs WEB_DIRECTORY [STEPS >= 60]');
  const browser=await launch();
  try{
    for(const classic of [false,true]){
      const {html,data}=scene(root,classic);
      const page=await open(browser,html,840,480);
      await page.evaluate(prepare,data);
      for(const hour of [13,23]){
        const run=reverse=>page.evaluate(args=>window.roofSweep(args),[hour,+steps,reverse]);
        const a=await run(false),b=(await run(true)).reverse();
        const repeats=a.filter((h,i)=>i&&a[i-1]===h).length;
        const mismatches=a.filter((h,i)=>h!==b[i]).length;
        console.log(classic?'Classic':'3D',hour+'h',new Set(a).size,'unique of',a.length,
          '·',repeats,'repeated steps ·',mismatches,'reverse mismatches');
        assert.equal(mismatches,0);
        // Small changes right at the acceleration ramps can round off on
        // some GPUs. The old 96-frame sheet repeated 265 of 360 transitions.
        assert.ok(repeats<=Math.ceil(steps*.01),'Too many unchanged steps');
      }
      await page.close();
    }
  }finally{await browser.close()}
}
main(...process.argv.slice(2)).catch(error=>{console.error(error);process.exitCode=1});
