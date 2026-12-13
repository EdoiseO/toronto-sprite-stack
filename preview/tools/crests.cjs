// Optional scoreboard artwork refresh. See clock/board.md for rights.
// The original SVGs stay in memory. Chromium only receives inert image URLs.
const {execFile}=require('node:child_process');
const {promisify}=require('node:util');
const {writeFileSync}=require('node:fs');
const {resolve}=require('node:path');
const {pack}=require('./atlas-png.cjs');
const run=promisify(execFile);
const mlb={ATH:133,PIT:134,SD:135,SEA:136,SF:137,STL:138,TB:139,TEX:140,TOR:141,MIN:142,
  PHI:143,ATL:144,CWS:145,MIA:146,NYY:147,MIL:158,LAA:108,AZ:109,BAL:110,BOS:111,
  CHC:112,CIN:113,CLE:114,COL:115,DET:116,HOU:117,KC:118,LAD:119,WSH:120,NYM:121};
const nba='ATL BOS CLE NOP CHI DAL DEN GSW HOU LAC LAL MIA MIL MIN BKN NYK ORL IND PHI PHX POR SAC SAS OKC TOR UTA MEM WAS DET CHA'.split(' ');
// The official Toronto Marlies site provides both logos in its fixtures.
const ahl={
  BEL:'https://cdn.prod.website-files.com/651e3b003db8bbacc1a6f974/654064d3e977b96808618784_logo_belleville-senators.svg',
  TOR:'https://cdn.prod.website-files.com/651e049fdb03a9cdf5d05c8d/651f7bc84146dea778560a59_marlies-logo-white.svg'
};
function url(key){
  const [league,team]=key.split(':');
  // The solid orange Mets cap retains its counters on navy at sprite size.
  if(league==='MLB'&&mlb[team])return 'https://www.mlbstatic.com/team-logos/team-cap-on-'+
    (team==='NYM'?'light':'dark')+'/'+mlb[team]+'.svg';
  if(league==='NBA'&&nba.includes(team))return 'https://cdn.nba.com/logos/nba/'+(1610612737+nba.indexOf(team))+'/primary/D/logo.svg';
  if(league==='NHL'&&/^[A-Z]{3}$/.test(team))return 'https://assets.nhle.com/logos/nhl/svg/'+team+'_dark.svg';
  if(league==='AHL'&&Object.hasOwn(ahl,team))return ahl[team];
  throw Error('Missing team ID for '+key);
}
async function source(key){
  const {stdout}=await run('curl',['--fail','-sS','--retry','1','--max-time','12',url(key)],{maxBuffer:2097152});
  if(!stdout.includes('<svg'))throw Error('Missing image for '+key);
  return 'data:image/svg+xml;base64,'+Buffer.from(stdout).toString('base64');
}
const changed=['NBA:TOR','NBA:POR','NBA:CHI','NBA:HOU','NBA:NOP','NBA:PHI','NBA:ORL',
    'NHL:VAN','NHL:OTT','NHL:CHI','NHL:VGK','NHL:UTA','NHL:LAK','NHL:TOR','AHL:BEL','AHL:TOR'];

// In Chromium, use the SVG's own view box and ignore any clear export margin.
// Keep the reviewed 22 px sprites intact outside the targeted arena revisions.
async function sheets({keys,icons,base,changed}){
  const large={size:54,columns:12,keys};
  const small={size:22,columns:12,keys};
  const refine=new Set(changed);
  function surface(w,h=w){
    const canvas=document.createElement('canvas');
    canvas.width=w;canvas.height=h;
    return canvas.getContext('2d',{willReadFrequently:true});
  }
  const sheet=({columns,size,keys})=>surface(columns*size,Math.ceil(keys.length/columns)*size);
  const low=sheet(small),high=sheet(large),art=surface(540);
  async function load(src){
    const image=new Image();image.src=src;await image.decode();return image;
  }
  function put(ctx,atlas,key,tile){
    const {size,columns}=atlas,index=atlas.keys.indexOf(key);
    const x=index%columns*size,y=Math.floor(index/columns)*size;
    ctx.clearRect(x,y,size,size);
    ctx.drawImage(tile.canvas,x,y);
  }
  function bounds(img,n,key){
    const ratio=img.naturalWidth/img.naturalHeight;
    const width=n*Math.min(1,ratio),height=n/Math.max(1,ratio);
    art.clearRect(0,0,n,n);art.drawImage(img,0,0,width,height);
    const {data}=art.getImageData(0,0,n,n);
    let l=n,t=n,r=0,b=0;
    for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(data[(y*n+x)*4+3]>15){
      l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y);
    }
    if(l>=r||t>=b)throw Error('Empty crest '+key);
    return {l,t,w:r-l+1,h:b-t+1,width,height};
  }
  // Preserve the original rendering of the other teams for a full refresh.
  function original(key,img){
    const size=small.size,out=surface(size),{l,t,w,h}=bounds(img,size*6,key);
    const dark=['MLB:AZ','MLB:BAL','MLB:MIA','MLB:LAA','NBA:MEM','NBA:SAS'].includes(key);
    const muted=['NBA:MIA','NBA:IND','NHL:DAL','NHL:MIN','NHL:SJS'].includes(key);
    const rim=dark?1:muted ? .72 : 0;
    const k=(size-(rim?2:0))/Math.max(w,h);
    const draw=()=>out.drawImage(art.canvas,l,t,w,h,(size-w*k)/2,(size-h*k)/2,w*k,h*k);
    out.imageSmoothingQuality='high';
    out.filter=rim?'brightness(1.22) saturate(1.2)':'none';
    draw();
    if(rim||key==='MLB:COL'){
      const pixels=out.getImageData(0,0,size,size).data,matte=out.createImageData(size,size);
      for(let y=0;y<size;y++)for(let x=0;x<size;x++){
        let a=0;
        for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){
          if(x+i<0||x+i>=size||y+j<0||y+j>=size)continue;
          const k=((y+j)*size+x+i)*4+3;
          a=Math.max(a,pixels[k]*(i*j ? .65 : 1));
        }
        matte.data.set([210,233,245,a*(rim||.55)],(y*size+x)*4);
      }
      out.putImageData(matte,0,0);draw();
    }
    return out;
  }
  // Average alpha and premultiplied linear-light colour over 10x10 samples
  // per texel. This avoids alternating black pixels in the Portland pinwheel.
  function detailed(key,img,rect,size){
    const {l,t,w,h,width,height}=rect;
    const rim=['MLB:AZ','MLB:MIA','MLB:LAA','MLB:BAL','MLB:COL',
      'NBA:CHI','NBA:MEM','NBA:SAS','NHL:VAN','NHL:OTT','NHL:CHI','NHL:VGK','NHL:UTA',
      'NHL:DAL','NHL:MIN','NHL:SJS'].includes(key);
    const redBall=key==='NBA:TOR';
    const n=size*10,k=(n-(rim?14:0))/Math.max(w,h);
    art.clearRect(0,0,n,n);
    art.drawImage(img,n/2-(l+w/2)*k,n/2-(t+h/2)*k,width*k,height*k);
    const src=art.getImageData(0,0,n,n).data;
    const out=surface(size),pixels=out.createImageData(size,size);
    const dst=pixels.data;
    for(let y=0;y<size;y++)for(let x=0;x<size;x++){
      let r=0,g=0,b=0,a=0;
      for(let j=0;j<10;j++)for(let i=0;i<10;i++){
        const p=((10*y+j)*n+10*x+i)*4,v=src[p+3];
        r+=v*src[p]**2;g+=v*src[p+1]**2;b+=v*src[p+2]**2;a+=v;
      }
      if(!a)continue;
      const p=(y*size+x)*4;
      if(redBall){
        // Never dilate the Raptors' silhouette. Leave the original claw
        // channels clear, including where they meet the outside of the ball.
        dst.set([241,43,58,(a/100-20)*1.16],p);
      }else{
        const lift=rim||key==='NBA:HOU'||key==='NBA:MIA'||key==='NBA:NOP'?1.24:1.06;
        dst[p]=Math.sqrt(r/a)*lift;dst[p+1]=Math.sqrt(g/a)*lift;dst[p+2]=Math.sqrt(b/a)*lift;
        const fine=size===22&&['NBA:HOU','NBA:PHI','NBA:NOP','NBA:ORL'].includes(key);
        dst[p+3]=Math.pow(a/25500,fine ? .58 : .84)*255;
      }
    }
    // On the smallest pinwheel, attenuate stripe frequencies beyond the
    // grid's sampling limit without feathering the outside edge.
    if(key==='NBA:POR'&&size===22){
      const source=dst.slice();
      for(let y=1;y<size-1;y++)for(let x=1;x<size-1;x++){
        const p=(y*size+x)*4;
        for(let c=0;c<3;c++){
          let sum=4*source[p+c],weight=4;
          for(const q of [p-4,p+4,p-size*4,p+size*4]){
            if(source[q+3]>150){sum+=source[q+c];weight++}
          }
          dst[p+c]=sum/weight;
        }
      }
    }
    if(rim){
      // Lift the dark outer edge without flooding enclosed letters and seams.
      const src=dst.slice();
      for(let y=0;y<size;y++)for(let x=0;x<size;x++){
        const p=(y*size+x)*4;
        if(src[p+3]>60)continue;
        let count=0,near=0;
        for(let j=-1;j<=1;j++)for(let i=-1;i<=1;i++){
          if(x+i<0||x+i>=size||y+j<0||y+j>=size)continue;
          const q=((y+j)*size+x+i)*4;
          if(src[q+3]>90)count++;
          near=Math.max(near,src[q+3]*(i*j ? .65 : 1));
        }
        if(count<=4&&near>100)dst.set([170,203,226,near*.58],p);
      }
    }
    out.putImageData(pixels,0,0);
    return out;
  }
  for(const [key,url] of Object.entries(icons)){
    const img=await load(url);
    if(!base&&!refine.has(key))put(low,small,key,original(key,img));
    const rect=bounds(img,540,key);
    if(refine.has(key))put(low,small,key,detailed(key,img,rect,small.size));
    put(high,large,key,detailed(key,img,rect,large.size));
  }
  return {...small,png:low.canvas.toDataURL(),large:{...large,png:high.canvas.toDataURL()}};
}

function serialize(atlas,base,selected=atlas.keys){
  const small=changed.filter(key=>selected.includes(key));
  atlas.png=base&&!small.length?base.png:pack(atlas,base,small);
  atlas.large.png=pack(atlas.large,base?.large,selected);
  return '// Generated by preview/tools/crests.cjs. See board.md for sources and rights.\n'+
    'const Crests='+JSON.stringify(atlas)+';\n'+
    "if(typeof module!=='undefined')module.exports=Crests;\n";
}
async function main(){
  const rows=require('../../clock/events.js').fixtures({
    opponents:require('../../clock/data/opponents.json'),nearby:require('../../clock/data/nearby.json')
  });
  // Preserve the reviewed top-league tile offsets. The two AHL marks
  // fill empty slots at the end of both PNG sheets.
  const teamKeys=minor=>[...new Set(rows.filter(r=>r.code&&(r.league==='AHL')===minor)
    .flatMap(r=>[r.league+':'+r.code,r.league+':TOR']))].sort();
  const original=teamKeys(false),keys=[...original,...teamKeys(true)];
  const options=['--arena','--mlb','--ahl'].filter(name=>process.argv.includes(name));
  if(options.length>1)throw Error('Choose --arena, --mlb or --ahl, or omit all for a full refresh');
  const [filter]=options;
  const base=filter?require('../../clock/crests.js'):null;
  const upgrade=filter==='--ahl'&&base.keys.join()===original.join();
  if(base&&(base.size!==22||base.columns!==12||(!upgrade&&keys.join()!==base.keys.join())))
    throw Error('Team list changed, run a full refresh');
  const selected=filter?keys.filter(k=>filter==='--arena'?/^(NBA|NHL):/.test(k):
    k.startsWith(filter==='--mlb'?'MLB:':'AHL:')):keys,icons={};
  for(let i=0;i<selected.length;i+=4){
    await Promise.all(selected.slice(i,i+4).map(async key=>{icons[key]=await source(key)}));
  }
  const {chromium}=require('playwright');
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  try{
    const page=await browser.newPage({offline:true});
    const output=serialize(await page.evaluate(sheets,{keys,icons,base,changed}),base,selected);
    writeFileSync(resolve(__dirname,'../../clock/crests.js'),output);
    console.log(keys.length+' teams, '+output.length+' bytes');
  }finally{await browser.close()}
}
module.exports={source,sheets,serialize,changed};
if(require.main===module)main().catch(error=>{console.error(error);process.exitCode=1});
