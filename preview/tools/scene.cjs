// Use the exact embedded shaders and packed textures from a static build.
// Skip start() so tests can hold the camera, sun and animation clock still.
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');

function scene(root,classic=false){
  const html=fs.readFileSync(path.join(root,'index.html'),'utf8');
  const cut=html.lastIndexOf('\nstart('),end=html.lastIndexOf(').catch(e=>{');
  if(cut<0||end<=cut)throw Error('Expected a clock/build.py --web directory');
  const [urls,camera,shader,,games,weatherShaders,spec,events,rail]=
    JSON.parse('['+html.substring(cut+7,end)+']');
  const file=name=>fs.readFileSync(path.join(root,name),'base64');
  const png=url=>'data:image/png;base64,'+file(url);
  if(classic){
    for(const [k,url] of Object.entries(urls))urls[k]=png(url);
  }else{
    spec.images=spec.images.map(png);
    spec.mesh=file(spec.mesh.url);
  }
  const data=classic?{urls,camera,shader,weatherShaders,games}:{spec,games,events,rail};
  return {html:html.slice(0,cut)+'</script></body></html>',data};
}

async function launch(){
  return chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,
    args:['--disable-background-networking','--enable-unsafe-swiftshader']});
}

async function open(browser,html,width,height){
  const page=await browser.newPage({offline:true,viewport:{width,height},deviceScaleFactor:1});
  page.on('pageerror',e=>console.error(e.message));
  await page.setContent(html);
  return page;
}

module.exports={scene,launch,open};
