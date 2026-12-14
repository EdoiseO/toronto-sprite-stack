// Rasterise the concept's CSS and moving art to a fixed 30 fps film strip.
const fs=require('node:fs'), cp=require('node:child_process');
const {chromium}=require('playwright');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {tmpdir}=require('node:os');
const output=path.resolve(process.argv[2] || path.join(__dirname,'dist','Explore-the-skyline.mp4'));
if (fs.existsSync(output)) throw Error('Choose a new output path');
// Let Chrome stream the films from disk. Sending an entire standalone HTML
// bundle through DevTools exceeds the message limit at full resolution.
const base=pathToFileURL(path.join(__dirname,'desktop.html')).href;
const doc=fs.readFileSync(path.join(__dirname,'desktop.html'),'utf8')
  .split('<script src="motion.js">')[0].replace('<head>','<head><base href="'+base+'">')+
`<style>
#pointer{position:fixed;z-index:30;width:20px;height:25px;filter:drop-shadow(0px 1px 2px #000b);pointer-events:none;transform-origin:2px 2px}
#tap{position:fixed;z-index:29;width:44px;height:44px;pointer-events:none;border:1.7px solid #ddecff;background:#9fceff38;border-radius:100%}
</style>
<svg id="pointer" viewBox="0 0 20 25"><path d="M2 2L17 15H10.6L14.2 22L10.6 23.5L7 16.2 2 20Z" stroke="#172236" stroke-width="1.25" fill="white"/></svg><div id="tap"></div>
<script>
const film=document.getElementById('film'),stage=document.getElementById('stage'),key=document.getElementById('invite');
const cursor=document.getElementById('pointer'),pulse=document.getElementById('tap');
const track=new Map();
const storeMotion=(ms)=>{
  document.body.getBoundingClientRect();
  for(const a of document.getAnimations()){
    if(!track.has(a)){a.pause();track.set(a,ms);}
  }
  for(const [a,t0] of track)if(a.playState!=='idle')a.currentTime=ms-t0;
};
const ease=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
window.startFilm=async()=>{
  await Promise.all(Array.from(document.images).map(i=>i.decode()));
  film.className='plate playing';film.style.transition='none';
  if(film.readyState<2)await new Promise(r=>film.addEventListener('loadeddata',r,{once:true}));
  storeMotion(0);
};
window.drawFrame=async f=>{
 const t=f/30,s=t*1000;
 if(f===84){key.classList.add('revealed')}
 if(f===135){stage.classList.add('viewing');document.getElementById('viewer').inert=false;}
 storeMotion(s);
 const u=ease((t-1.65)/1.01);
 const x=691+216*u-32*ease((t-3.80)/.6),y=219-166*u-36*Math.sin(u*Math.PI)+24*ease((t-2.89)/.33)*(1-ease((t-3.88)/.52));
 const dist=Math.min(Math.abs(t-2.8),Math.abs(t-4.5));
 const dur=t>=4.5?t-4.5:t-2.8;
 const opacity=ease((t-1.5)/.26)*(1-ease((t-4.55)/.43));
 Object.assign(cursor.style,{left:(x-2)+'px',top:(y-2)+'px',opacity,transform:'scale('+(1-.22*(1-ease(dist/.17)))+')'});
 Object.assign(pulse.style,{left:(x-22)+'px',top:(y-22)+'px',opacity:dur>=0?1-ease(dur/.43):0,transform:'scale('+(0.2+1.2*ease(dur/.43))+')'});
 const target=(Math.floor(f*24/30)+1)/24;
 if(Math.abs(film.currentTime-target)>.001){
  await new Promise(r=>{film.onseeked=()=>{film.onseeked=null;r()};film.currentTime=target});
 }
 return f%15===0||f===89?[f,document.getElementById('art').offsetWidth,key.offsetWidth,getComputedStyle(key.querySelector('.type span')).opacity,film.currentTime]:null;
};
</script></body></html>`;
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH || undefined,args:['--disable-background-networking']});
 const temp=fs.mkdtempSync(path.join(tmpdir(),'skyline-film-'));
 const file=path.join(temp,'scene.html');
 try{
  fs.writeFileSync(file,doc);
  const page=await b.newPage({offline:true,viewport:{width:960,height:562},deviceScaleFactor:1.5});
  await page.goto(pathToFileURL(file).href);
  await page.evaluate(()=>window.startFilm());
  const enc=cp.spawn('ffmpeg',['-nostdin','-n','-loglevel','error','-f','image2pipe','-vcodec','mjpeg','-framerate','30','-i','-','-vf','scale=1440:844:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-crf','13','-preset','fast','-threads','2','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',output],{stdio:['pipe','inherit','inherit']});
  for(let f=0;f<222;f++){
   const sample=await page.evaluate(f=>window.drawFrame(f),f);
   if(sample)console.log(sample);
   const frame=await page.screenshot({type:'jpeg',quality:98,animations:'allow'});
   if(!enc.stdin.write(frame))await new Promise(r=>enc.stdin.once('drain',r));
  }
  enc.stdin.end();
  await new Promise((res,rej)=>enc.on('exit',status=>status===0?res():rej(Error('ffmpeg failure'))));
 }finally{
  await b.close();
  fs.rmSync(file,{force:true});
  fs.rmdirSync(temp);
 }
})().catch(err=>{console.log(err.message.slice(0,400));process.exitCode=1})
