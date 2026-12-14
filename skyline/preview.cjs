// Record the portfolio itself with the HTML shade, Student Market window and
// corner button. The camera animation remains the original 24 fps WebGL film.
const {chromium}=require('playwright');
const {execFileSync}=require('node:child_process');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const output=path.resolve(process.argv[2]||path.join(__dirname,'dist'));
const file=name=>path.join(output,name);
const source=path.join(__dirname,'../assets/Toronto-motion.mp4');

async function capture(){
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  try{
    const page=await browser.newPage({
      offline:true,viewport:{width:1280,height:844},reducedMotion:'reduce',
    });
    await page.goto(pathToFileURL(path.join(__dirname,'desktop.html')).href);
    await page.evaluate(()=>Promise.all(Array.from(document.images,i=>i.decode())));
    const art=page.locator('#art');
    const box=await art.boundingBox();
    assert.equal(box.width,1160);
    assert.equal(box.height,658);
    await art.screenshot({path:file('Student-Market.png')});
    // Capture the same foreground once, including its native drop shadow.
    const transparent=await page.addStyleTag({content:`
      html,body,#stage,#art,#city{background:transparent!important;border-radius:0!important}
      .plate{visibility:hidden!important}
    `});
    await art.screenshot({path:file('layer.png'),omitBackground:true});
    await transparent.evaluate(n=>n.remove());

    const detail=await browser.newPage({offline:true,viewport:{width:1280,height:844},
      deviceScaleFactor:2,reducedMotion:'reduce'});
    await detail.goto(page.url());
    const {x,y,width}=await detail.locator('#art').boundingBox();
    const corner=async()=> (await detail.screenshot({
      clip:{x:x+width-249,y,width:249,height:100}
    })).toString('base64');
    const initial=await corner();
    await detail.click('#invite');
    await detail.mouse.move(0,0);
    const revealed=await corner();
    const sheet=await browser.newPage({viewport:{width:1056,height:224},offline:true});
    await sheet.setContent('<body style="margin:0;display:flex;gap:12px;padding:24px 24px 0;background:#0b0f14">'+
      [initial,revealed].map(img=>'<img width="498" height="200" src="data:image/png;base64,'+img+'">').join(''));
    await sheet.screenshot({path:file('Skyline-button.png')});
  }finally{await browser.close()}
}
async function build(){
  fs.mkdirSync(output,{recursive:true});
  await capture();
  const video=file('Student-Market-shadows.mp4');
  execFileSync('ffmpeg',['-nostdin','-v','error','-n','-i',source,'-i',file('layer.png'),
    '-filter_complex_threads','2','-filter_complex',
    '[0:v]scale=1160:658:flags=lanczos:in_color_matrix=bt709,format=rgb24,setsar=1[city];'+
    '[city][1:v]overlay=0:0:format=rgb:eof_action=repeat,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]',
    '-map','[v]','-an','-c:v','libx264','-profile:v','high','-crf','15','-preset','fast','-threads','4',
    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',
    '-metadata','title=Student Market · Harbour Lights',video],{stdio:'inherit'});
  execFileSync('sh',[path.join(__dirname,'loops.sh'),video,file('Harbour-Lights.gif')],{stdio:'inherit'});
  console.log('Rendered portfolio previews in',output);
}
build().catch(e=>{console.error(e);process.exitCode=1});
