// Render portfolio plates and loops using the exact geometry shipped in the clock.
// Usage: node skyline/render.cjs WEB_DIRECTORY OUTPUT_DIRECTORY [desktop|mobile] [day|night] [--stills]
const {scene,launch,open}=require('../preview/tools/scene.cjs');
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const stills=process.argv.includes('--stills');
const [input,output,device,mode]=process.argv.slice(2).filter(s=>s!=='--stills');
const width=2320,height=1316,fps=24,duration=60;
const notice='Map data © OpenStreetMap contributors. Open Government Licence – Toronto. VIA Rail Canada. Data used in this product or service is provided with the permission of Metrolinx. Metrolinx makes no representations or warranties of any kind, express or implied, with respect to the Data and assumes no responsibility for the accuracy or currency of the data used in this product or service.';
async function render(){
  if(!output||device&&!['mobile','desktop'].includes(device)||mode&&!['day','night'].includes(mode))
    throw Error('Expected WEB_DIRECTORY OUTPUT_DIRECTORY [desktop|mobile] [day|night] [--stills]');
  const {html,data}=scene(input);
  const browser=await launch();
  let encoder;
  try{
    const page=await open(browser,html,width,height);
    await page.evaluate(async({spec,games,events,width,height})=>{
      const c=document.getElementById('world');
      c.hidden=false;
      c.style.maxWidth=c.style.maxHeight='none';
      c.style.width=width+'px';c.style.height=height+'px';
      const paint=await orbitRenderer(c,spec,{printSize:true});
      const fixtures=Events.fixtures(events);
      // Fixed Toronto light studies. Keep the winter tower red and the roof
      // violet throughout the night loop, including both sides of the seam.
      const models=[['2026-06-12',828],['2026-12-13',1150]].map(([date,minute])=>{
        const day=Toronto.day(date),at=day.start+minute*60000;
        const matches=Events.venues(fixtures,date,at).map(row=>({row,state:Events.phase(row,at)}));
        return {...Toronto.model(at),...Toronto.stadium(at,day,games[date]||[]),
          weather:Weather.profile('clear'),framing:1,arena:Events.arenaProgram(matches)};
      });
      const bridge=document.createElement('canvas');
      bridge.width=width;bridge.height=height;
      const ctx=bridge.getContext('2d');
      function draw(night,mobile,sec){
        const m=models[Number(night)];
        // Both lights share the same traffic, lake and camera. The rail
        // showcase runs its 64-second period in one 60-second loop.
        const clock=16.325+sec;
        m.trains=mobile?[0,0,0,0]:Rail.showcase(spec.meta.rail,16.325+sec*64/60);
        paint(m,Camera.presets.portfolio,clock,true,{},false);
        const gl=c.getContext('webgl2');
        if(gl.isContextLost()||gl.getError()||c.width!==width||c.height!==height)
          throw Error('Full-size WebGL 2 render failed');
      }
      window.frame=([night,mobile,sec,still])=>{
        draw(night,mobile,sec);
        let source=c;
        // Traffic and trains repeat on the minute. Ease the lake's longer
        // wave and ferry cycles into their pre-roll without moving the camera.
        if(sec>58){
          ctx.globalAlpha=1;ctx.drawImage(c,0,0);
          draw(night,mobile,sec-60);
          const u=(sec-58)/2;
          ctx.globalAlpha=u*u*(3-2*u);ctx.drawImage(c,0,0);
          source=bridge;
        }
        return source.toDataURL(still?'image/png':'image/jpeg',.985).split(',')[1];
      };
    },{...data,width,height});
    for(const screen of device?[device]:['desktop','mobile']){
      const dest=path.join(output,screen);
      fs.mkdirSync(dest,{recursive:true});
      for(const light of mode?[mode]:['night','day']){
        const frame=async(time,still=false)=>Buffer.from(await page.evaluate(
          opts=>window.frame(opts),[light==='night',screen==='mobile',time,still]),'base64');
        fs.writeFileSync(path.join(dest,light+'.png'),await frame(0,true));
        if(stills)continue;
        const film=path.join(dest,light==='day'?'day-motion.mp4':'motion.mp4');
        encoder=spawn('ffmpeg',['-v','error','-n','-f','image2pipe','-framerate',String(fps),'-i','pipe:0',
          '-vf','scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
          '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
          '-an','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-preset','fast','-crf','17',
          '-g','72','-maxrate','6200k','-bufsize','12M',
          '-metadata','comment='+notice,'-movflags','+faststart',film],
          {stdio:['pipe','inherit','inherit']});
        const end=once(encoder,'close');
        let error;encoder.stdin.on('error',e=>{error=e});
        for(let i=0;i<duration*fps;i++){
          const img=await frame(i/fps);
          if(error||encoder.exitCode!==null)throw error||Error('Encoder stopped');
          if(!encoder.stdin.write(img))await once(encoder.stdin,'drain');
          if(i%(10*fps)===0)console.log(screen,light,i/fps,'seconds');
        }
        encoder.stdin.end();
        if((await end)[0]!==0)throw Error('ffmpeg failed');
        encoder=null;
      }
    }
  }finally{
    if(encoder)encoder.kill();
    await browser.close();
  }
}
render().catch(e=>{console.error(String(e).slice(0,480));process.exitCode=1});
