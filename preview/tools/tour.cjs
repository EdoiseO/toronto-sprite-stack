// Render a deterministic tour from a web build. No network, capture clock
// or time-sensitive data. Geometry, choreography and scores come from the app.
const fs=require('node:fs');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {scene,launch,open}=require('./scene.cjs');

async function prepare({spec,games,events,rail,width,height,film,classic}){
  const canvas=document.getElementById('world');
  canvas.hidden=false;
  // Supersample the full-width README loop so individual lit windows remain
  // stable as the camera sweeps past narrow, oblique façades.
  const scale=film==='orbit'?2:1;
  const clean=film==='cinematic';
  canvas.style.width=width*scale+'px';
  canvas.style.height=height*scale+'px';
  const paint=await orbitRenderer(canvas,spec);
  const gl=canvas.getContext('webgl2');
  let pair;
  if(classic){
    const original=document.getElementById('scene'),images={};
    for(const [name,url] of Object.entries(classic.urls))images[name]=await sceneImage(url);
    const draw=await renderer(original,images,classic.camera,classic.shader,classic.weatherShaders);
    const date='2026-06-12',range=Toronto.day(date);
    const hour=h=>{
      const at=range.start+h*3600000;
      return {...Toronto.model(at),...Toronto.stadium(at,range,games[date]),weather:Weather.profile('clear')};
    };
    const day=hour(13),night=hour(23);
    canvas.style.width='1408px';canvas.style.height='800px';
    pair=park=>{
      day.aperture=night.aperture=park;
      paint(day,[-160,136,63,15,54,480],0,true,{},false);
      draw(night,false,null,0,true);
      if(original.getContext('webgl2').getError())throw Error('Classic graphics error');
      ctx.fillStyle='#0b111a';ctx.fillRect(0,0,width,height);
      ctx.drawImage(canvas,320,16,768,768,24,74,768,768);
      ctx.drawImage(original,0,600,384,384,808,74,768,768);
      ctx.fillStyle='#f3f7ff';ctx.font='600 29px -apple-system,system-ui,sans-serif';
      ctx.fillText('Rogers Centre',24,48);
      ctx.fillStyle='#aabace';ctx.font='22px -apple-system,system-ui,sans-serif';
      ctx.fillText('Toronto    /    Roof replay',255,48);
      ctx.fillStyle='#344257';ctx.fillRect(1136,34,440,6);
      ctx.fillStyle='#ffb879';ctx.fillRect(1136,34,440*park,6);
      ctx.font='19px Menlo,monospace';ctx.fillText(String(Math.round(park*100)).padStart(3)+'% open',1006,44);
      ctx.font='600 20px -apple-system,system-ui,sans-serif';
      ctx.fillText('3D   /   13:00',24,878);
      ctx.fillStyle='#c0b7fc';ctx.fillText('Classic   /   23:00',808,878);
      ctx.fillStyle='#9fafbd';ctx.font='14px -apple-system,system-ui,sans-serif';
      ctx.textAlign='right';ctx.fillText('© OpenStreetMap contributors   ·   Open Government Licence – Toronto',1576,877);
      ctx.textAlign='left';
    };
  }
  const output=Object.assign(document.createElement('canvas'),{width,height});
  const ctx=output.getContext('2d',{alpha:false});
  ctx.imageSmoothingEnabled=scale>1;
  ctx.imageSmoothingQuality='high';
  const factor=width/1600;
  const billboard=document.getElementById('board');
  const atlas=eventCrests(()=>{});
  if(atlas)await Promise.all([atlas.decode(),atlas.large?.decode()]);
  const board=eventBoard(billboard,atlas);
  const summer='2026-06-12',winter='2026-12-13';
  const fixtures=Events.fixtures(events);
  const baseball=fixtures.find(r=>r.id===822803);
  const hockey=fixtures.find(r=>r.date===winter&&r.league==='NHL');
  const basketball=fixtures.find(r=>r.date==='2026-12-16'&&r.league==='NBA');
  const railway=Rail.timetable(rail);
  const train=railway(winter).today.find(t=>t.number==='1014'&&t.lane===0);
  const days=new Map();
  function range(date){
    if(!days.has(date))days.set(date,Toronto.day(date));
    return days.get(date);
  }
  const smooth=x=>Toronto.smooth(0,1,x);
  function label(title,subtitle,alpha){
    ctx.save();
    ctx.scale(factor,factor);ctx.globalAlpha=alpha;
    ctx.font='600 27px -apple-system, system-ui, sans-serif';
    const headline=ctx.measureText(title).width;
    ctx.font='17px Menlo, monospace';
    const length=Math.max(headline,ctx.measureText(subtitle).width);
    const x=34,y=32;
    ctx.fillStyle='#09121dec';
    ctx.beginPath();ctx.roundRect(x,y,length+75,88,12);ctx.fill();
    ctx.fillStyle='#ffb675';
    // A stepped tower echoes the player mark.
    for(const [i,j,w,h] of [[0,13,3,3],[2,11,3,5],[4,14,5,2],[5,8,3,8],
      [6,1,1,8],[4,6,5,2],[10,10,2,6],[12,12,1,4],[0,17,13,1]])
      ctx.fillRect(x+16+2*i,y+24+2*j,2*w,2*h);
    ctx.fillStyle='#fafafa';ctx.font='600 27px -apple-system, system-ui, sans-serif';
    ctx.fillText(title,x+54,y+39);
    ctx.fillStyle='#c6d4e1';ctx.font='17px Menlo, monospace';ctx.fillText(subtitle,x+55,y+66);
    ctx.restore();
  }
  function showBoard(match,basis,at,sec){
    const anchor=Camera.project(basis,match.park?[...spec.meta.anchors.stadium.slice(0,2),82]:spec.meta.anchors.arena);
    const x=anchor.x*1600,y=(anchor.y-(match.park?106:72)*basis.eye[2]/basis.extent[1])*900;
    const bounds=boardBounds(x,y,1600,900,false);
    if(!bounds||bounds.small)throw Error('No headroom for the board');
    const phase=Events.phase(match,at);
    board(match,phase,bounds,Math.floor(sec*8)%24);
    ctx.save();ctx.scale(factor,factor);
    ctx.translate(bounds.left,parseInt(billboard.style.top));
    ctx.drawImage(billboard.querySelector('canvas'),0,0,152,112);
    ctx.textAlign='center';
    ctx.font='bold 13px Menlo, monospace';ctx.fillStyle='#ffca88';
    ctx.fillText(billboard.querySelector('span').textContent,76,17);
    ctx.font='bold 14px Menlo, monospace';ctx.fillStyle='#fff';
    ctx.fillText(match.code,32,87);ctx.fillText('TOR',120,87);
    ctx.restore();
  }
  function scene({date=summer,minute=1140,kind='clear',weather=Weather.profile(kind),aperture,camera,time,water={},follow,game}){
    const d=range(date),at=d.start+minute*60000;
    const m=Toronto.model(at);
    Object.assign(m,Toronto.stadium(at,d,games[date]||[],weather.closed),{weather});
    if(aperture!=null)m.aperture=aperture;
    if(follow){
      m.cutaway=true;
      m.trains=Rail.active(spec.meta.rail,railway(date).near,at,train).frames;
      const pose=Rail.follow(paint.paths[0],m.trains[0]);
      if(!pose)throw Error('Train left the model');
      camera=[pose[0],pose[1],17,196,58,camera];
    }else if(railway(date).today.length){
      m.trains=Rail.active(spec.meta.rail,railway(date).near,at).frames;
    }else m.trains=Rail.showcase(spec.meta.rail,time);
    const choices=Events.venues(fixtures,date,at).map(row=>({row,state:Events.phase(row,at)}));
    m.arena=Events.arenaProgram(choices);
    const b=paint(m,camera,time,true,water,game?.league==='MLB');
    ctx.drawImage(canvas,0,0,width,height);
    if(game&&!clean)showBoard(game,b,at,time);
    return m;
  }
  // Scene lengths in seconds. Sample indices and the full movie take the
  // same code path so a coverage proof also checks every camera cut.
  const chapters=[
    [6,'Toronto','THE RAILWAY LANDS',(u,t)=>({
      minute:1170+t*7,camera:[115,350,214,-14+24*u,31,2220-260*smooth(u)],time:456+t*2
    })],
    [7,'Rogers Centre','THE ROOF OPENS',(u,t)=>({
      minute:639+22*u,camera:[-167,114,61,5+18*u,53-7*u,495+32*u],time:4+t
    })],
    [5,'Game day','YANKEES AT BLUE JAYS',(u,t)=>({
      minute:1187+28*u,camera:[-167,114,73,23+10*u,46-5*u,627-19*u],time:15+t,game:baseball
    })],
    [6,'Last light','THE ROOF CLOSES',(u,t)=>({
      minute:1371+22*u,camera:[-167,114,71,33+21*u,41+13*u,510],time:20+t
    })],
    [10,'Lakeshore West','11:15  ·  UNION STATION',(u,t)=>({
      date:winter,minute:(train.at-range(winter).start)/60000+(-95+97*u)/60,
      camera:590-64*smooth(u),follow:true,time:26+t
    })],
    ...(clean?[
      [5,'Front Street','UNION STATION',(u,t)=>({
        date:winter,minute:690,camera:[520-4*u,-299-11*u,15,192+9*u,57-2*u,262-110*smooth(u)],time:36+t
      })]
    ]:[]),
    [6,'Inner Harbour','GOLDEN HOUR',(u,t)=>({
      minute:1235,camera:[574-80*u,790+32*u,28,54+12*u,29,585-78*u],time:456+2*t
    })],
    [3,'Lake Ontario','RAIN  ·  HIGH WATER',(u,t)=>({
      minute:840,camera:[364+56*u,631,21,-16+7*u,33,555],time:48+t,
      kind:'rain',water:{level:'high'}
    })],
    [3,'Lake Ontario','HAIL',(u,t)=>({
      minute:840,camera:[420+56*u,631,21,-9+7*u,33,555],time:51+t,
      kind:'hail',water:{level:'high'}
    })],
    [4,'Lake Ontario','ICE  ·  SNOW',(u,t)=>({
      date:winter,minute:803,camera:[476+74*u,631,21,-2+9*u,33,555+160*smooth(u)],time:54+t,
      kind:'snow',water:{ice:'frozen'}
    })],
    ...(clean?[
      [5,'Old City Hall','CLOCK TOWER',(u,t)=>({
        date:winter,minute:890+32*u,camera:[432,-1081,50+8*u,-33+15*u,48-3*u,228-40*smooth(u)],time:58+t
      })]
    ]:[]),
    [5,'Above Bay Street','THE FINANCIAL DISTRICT',(u,t)=>({
      date:winter,minute:1275,camera:[552,-556,201,-32+34*u,51,983],time:62+t
    })],
    ...(clean?[
      [5,'CIBC Square','BAY STREET',(u,t)=>({
        date:winter,minute:1220,camera:[737,-260,137,12+18*u,46-5*u,584-79*smooth(u)],time:64+t
      })]
    ]:[]),
    [4,'Scotiabank Arena','DUCKS AT MAPLE LEAFS',(u,t)=>({
      date:hockey.date,minute:1185,camera:[646,-96,78,-31+11*u,57,554-61*u],time:62+t,game:hockey
    })],
    [4,'Scotiabank Arena','SPURS AT RAPTORS',(u,t)=>({
      date:basketball.date,minute:1185,camera:[646,-96,78,-20+11*u,57,493-53*u],time:66+t,game:basketball
    })],
    [5,'CN Tower','ICE BLUE  ·  VIOLET',(u,t)=>({
      date:'2026-12-12',minute:1215,camera:[0,0,340,28-35*u,28,590-185*smooth(u)],time:70+t
    })],
    [7,'Midnight','1 JAN 2027  ·  TORONTO',(u,t)=>({
      date:'2027-01-01',minute:1,camera:[146,505,201,-4+13*u,29,2280-46*u],time:71+t
    })]
  ];
  function credit(){
    ctx.save();
    ctx.scale(factor,factor);
    ctx.fillStyle='#080f19eb';ctx.beginPath();ctx.roundRect(170,287,1260,326,18);ctx.fill();
    ctx.textAlign='center';ctx.fillStyle='#ffbe84';
    ctx.font='600 30px -apple-system, system-ui, sans-serif';
    ctx.fillText('Toronto  /  Railway Lands',800,352);
    ctx.font='20px -apple-system, system-ui, sans-serif';ctx.fillStyle='#d9e3eb';
    ctx.fillText('Map © OpenStreetMap contributors   ·   Open Government Licence – Toronto   ·   VIA Rail Canada',800,405);
    ctx.fillText('Illustrated schedules and weather. Team marks belong to their respective owners.',800,440);
    ctx.fillStyle='#bac9d8';ctx.font='18px -apple-system, system-ui, sans-serif';
    ctx.fillText('Lake levels adapted from Great Lakes Coordinating Committee · CC BY 4.0 · doi.org/10.5281/zenodo.21908489',800,473);
    const words=rail.notice.split(' ');
    let y=521,line='';
    for(const word of words){
      if(ctx.measureText(line+' '+word).width>1090){
        ctx.fillText(line,800,y);
        line='';y+=27;
      }
      line+=(line?' ':'')+word;
    }
    ctx.fillText(line,800,y);
    ctx.restore();
  }
  const length=chapters.reduce((n,c)=>n+c[0],0);
  // Compress a change in seasons into the README orbit. Close all three
  // moving roof panels before the shower and open them after the thaw.
  const sky=[[0,'clear'],[1.4,'clear'],[2.6,'partly'],[3.6,'overcast'],
    [4.6,'rain'],[5.5,'rain'],[6.5,'mix'],[7.6,'snow'],[8.5,'snow'],
    [9.6,'settled'],[10.4,'settled'],[11.8,'partly'],[13.5,'clear'],[16,'clear']];
  window.tourFrame=([seconds,still])=>{
    if(film==='orbit'){
      const u=seconds/16;
      const i=sky.findIndex(([t])=>t>seconds);
      const [a,from]=sky[i-1],[b,to]=sky[i];
      const weather=Weather.mix(Weather.profile(from),Weather.profile(to),(seconds-a)/(b-a));
      const aperture=1-Toronto.smooth(1.1,3.6,seconds)+Toronto.smooth(11.8,14.3,seconds);
      scene({minute:1212+113*Math.cos(2*Math.PI*u),camera:[122,64,204,8+360*u,38,1780],
        time:u*60,weather,aperture});
    }else if(film==='roof'){
      pair(Camera.clamp(Math.min(seconds-.5,14.5-seconds)/6,0,1));
    }else{
      let t=seconds;
      for(const [duration,title,note,frame] of chapters){
        if(t>=duration){t-=duration;continue}
        scene(frame(t/duration,t));
        if(!clean)label(title,note,Math.min(1,(duration-t)*3));
        break;
      }
      if(!clean&&seconds>=length){
        scene({date:'2027-01-01',minute:1,camera:[146,505,201,9,29,2234],time:78+seconds-length});
        credit();
      }
    }
    if(gl.getError())throw Error('Error drawing '+seconds);
    if(film==='roof')still=true;
    if(!still&&film==='orbit')return output.toDataURL('image/webp',.46).split(',')[1];
    return output.toDataURL(still?'image/png':'image/jpeg',.975).split(',')[1];
  };
  return film==='orbit'?16:film==='roof'?15:clean?length:length+6;
}


async function main(root,film,output,...samples){
  if(!['story','cinematic','orbit','roof'].includes(film)||!output)
    throw Error('Use tour.cjs WEB_DIRECTORY story|cinematic|orbit|roof FILE [sample seconds …]');
  const {html,data}=scene(root);
  const loop=film==='orbit';
  if(film==='roof')data.classic=scene(root,true).data;
  const [width,height,fps]=loop?[960,540,10]:film==='cinematic'?[1920,1080,30]:[1600,900,film==='roof'?60:30];
  const browser=await launch();
  let encoder;
  try{
    const page=await open(browser,html,width,height);
    const duration=await page.evaluate(prepare,{...data,width,height,film});
    const frame=async (time,still)=>{
      const base64=await page.evaluate(arg=>window.tourFrame(arg),[time,still]);
      return Buffer.from(base64,'base64');
    };
    if(samples.length){
      fs.mkdirSync(output,{recursive:true});
      for(const t of samples){
        if(!Number.isFinite(+t)||t<0||t>=duration)throw Error('Bad time '+t);
        fs.writeFileSync(path.join(output,film+'-'+t+'.png'),await frame(+t,true));
        console.log('Frame',t);
      }
      return;
    }
    if(fs.existsSync(output))throw Error('Choose a new file name');
    if(loop){
      const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'orbit-'));
      const args=[],files=[];
      try{
        for(let i=0;i<fps*duration;i++){
          const file=path.join(dir,i+'.webp');
          const ms=Math.round((i+1)*1000/fps)-Math.round(i*1000/fps);
          fs.writeFileSync(file,await frame(i/fps,false));
          files.push(file);args.push('-frame',file,'+'+ms+'+0+0+0-b');
        }
        const child=spawn('webpmux',[...args,'-loop','0','-o',output],{stdio:'inherit'});
        if((await once(child,'close'))[0]!==0)throw Error('webpmux failed');
      }finally{
        for(const file of files)fs.unlinkSync(file);
        fs.rmdirSync(dir);
      }
      return;
    }
    // Keep the clean 90 s master below GitHub's per-file limit.
    const quality=film==='roof'?['-crf','14']:film==='cinematic'
      ?['-crf','18','-maxrate','8050k','-bufsize','14M','-vf','fade=t=out:st=89:d=1',
        '-metadata','title=Toronto · Railway Lands',
        '-metadata','comment=© OpenStreetMap contributors. Open Government Licence – Toronto. VIA Rail Canada. Lake levels adapted from the Great Lakes Coordinating Committee, CC BY 4.0, doi.org/10.5281/zenodo.21908489. '+data.rail.notice]
      :['-crf','18','-maxrate','9M','-bufsize','15M'];
    const codec=['-c:v','libx264','-preset','fast','-threads','2',...quality,'-pix_fmt','yuv420p','-movflags','+faststart'];
    encoder=spawn('ffmpeg',['-v','error','-n','-f','image2pipe','-framerate',String(fps),'-i','pipe:0',...codec,output],
      {stdio:['pipe','inherit','inherit']});
    const end=once(encoder,'close');
    let error;
    encoder.stdin.on('error',e=>{error=e});
    for(let i=0;i<fps*duration;i++){
      const img=await frame(i/fps,false);
      if(error||encoder.exitCode!==null)throw error||Error('Encoder stopped');
      if(!encoder.stdin.write(img))await once(encoder.stdin,'drain');
      if(i%(3*fps)===0)console.log(film,i/fps,'of',duration,'seconds');
    }
    encoder.stdin.end();
    if((await end)[0]!==0)throw Error('ffmpeg failed');
    encoder=null;
  }finally{
    if(encoder)encoder.kill();
    await browser.close();
  }
}
main(...process.argv.slice(2)).catch(error=>{console.error(error);process.exitCode=1});
