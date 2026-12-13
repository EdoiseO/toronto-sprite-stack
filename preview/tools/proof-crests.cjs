// Build a private, offline QA page from the same board code, CSS and atlas
// as the city player. Usage: node preview/tools/proof-crests.cjs proof.html
// Open proof.html#MLB:MIA to jump to a club, or proof.html#NBA for a league.
const {readFileSync,writeFileSync}=require('node:fs');
const {resolve}=require('node:path');
const clock=name=>readFileSync(resolve(__dirname,'../../clock',name),'utf8');

async function proof(names){
  const atlas=eventCrests(()=>{});
  await Promise.all([atlas.decode(),atlas.large?.decode()]);
  const template=document.getElementById('board');
  const cards=document.getElementById('cards'),matrix=document.getElementById('matrix');
  const leagues=document.getElementById('leagues');
  const widths=[960,390,960,390,390,390];
  const variants=['Desktop','Phone','Compact','Small','Badge','Minimum'];
  const compare=document.getElementById('compare'),legend=document.getElementById('legend');
  const panel=document.getElementById('proof');
  let selected;
  // The Events card has its own size. Keep it separate from the city boards.
  // Draw the 22px comparison with no smoothing to reproduce stair stepping.
  function studyMark(canvas){
    const key=canvas.dataset.club,ctx=canvas.getContext('2d');
    const detailed=!compare.checked&&Crests.large?.keys.includes(key);
    ctx.clearRect(0,0,54,54);
    if(detailed){
      paintCrest(ctx,atlas,key,0,0,54);
    }else{
      const i=Crests.keys.indexOf(key),n=Crests.size;
      ctx.imageSmoothingEnabled=false;
      ctx.drawImage(atlas,i%Crests.columns*n,Math.floor(i/Crests.columns)*n,n,n,0,0,54,54);
    }
    canvas.title=names[key]+' · '+(detailed?'54 px source':'22 px enlarged to 54 px');
  }
  function studyCanvas(key){
    const canvas=document.createElement('canvas');
    canvas.width=canvas.height=54;canvas.dataset.club=key;
    canvas.setAttribute('aria-hidden','true');
    studyMark(canvas);
    return canvas;
  }
  compare.onchange=()=>{
    for(const canvas of panel.querySelectorAll('canvas[data-club]'))studyMark(canvas);
    document.getElementById('studySize').textContent=compare.checked?'22 → 54 px':'Events · 54 px';
  };
  function render(key,index){
    const [league,code]=key.split(':');
    const el=template.cloneNode(true);
    el.removeAttribute('id');
    el.removeAttribute('aria-controls');
    el.inert=true;
    el.setAttribute('aria-hidden','true');
    const limit=index===4?105:index===5?41:undefined;
    const bounds=boardBounds(limit?Math.floor(limit/2):100,200,widths[index],560,index>1,[],limit);
    // Record both destination rectangles on this individual canvas so the
    // sheet stays aligned when the real renderer moves or resizes a mark.
    const ctx=el.querySelector('canvas').getContext('2d');
    const destinations=[],draw=ctx.drawImage.bind(ctx);
    ctx.drawImage=(...args)=>{
      const [x,y,w,h]=args.slice(-4);
      const m=ctx.getTransform();
      destinations.push([m.a*x+m.e,m.d*y+m.f,m.a*w,m.d*h]);
      draw(...args);
    };
    eventBoard(el,atlas)({title:key,venue:'Toronto',league,code},{active:true,label:'Preview'},bounds,6);
    delete ctx.drawImage;
    if(destinations.length!==2)throw Error('Expected two marks in '+key+' '+variants[index]);
    const scale=(bounds.right-bounds.left)/ctx.canvas.width;
    const rect=destinations[0].map(p=>Math.round(p*scale));
    el.style.left=el.style.top='0';
    return {el,rect};
  }
  function select(key,button){
    selected?.setAttribute('aria-pressed','false');
    selected=button;button.setAttribute('aria-pressed','true');
    const [league,code]=key.split(':');
    // Toronto is always the home team. Never pair it against itself.
    if(code==='TOR')key=league+':'+({MLB:'BAL',NBA:'MIA',NHL:'MTL',AHL:'BEL'})[league];
    document.getElementById('matchup').textContent=names[key]+' at '+names[league+':TOR'];
    cards.replaceChildren();
    if(panel.classList.contains('study')){
      const item=document.createElement('div'),pair=document.createElement('div');
      const label=document.createElement('small');
      label.id='studySize';label.textContent=compare.checked?'22 → 54 px':'Events · 54 px';
      pair.id='pair';pair.append(studyCanvas(key),'VS',studyCanvas(league+':TOR'));
      item.append(pair,label);cards.append(item);
    }
    for(const [i,name] of variants.entries()){
      const {el,rect}=render(key,i);
      const item=document.createElement('div'),label=document.createElement('small');
      label.textContent=name+' · '+rect[2]+' px';
      el.style.position='relative';
      item.append(el,label);cards.append(item);
    }
  }
  function show(league,preferred){
    for(const b of leagues.children)b.setAttribute('aria-pressed',String(b.textContent===league));
    const keys=league==='All'?Crests.keys:Crests.keys.filter(k=>k.startsWith(league+':'));
    document.getElementById('count').textContent=keys.length+' clubs';
    const study=keys.every(key=>Crests.large?.keys.includes(key));
    panel.classList.toggle('study',study);
    compare.checked=false;
    compare.parentNode.hidden=!study;
    legend.textContent=study?'Select a club to see its 54 px Events mark and six scoreboard sizes.':'Select a club to preview six scoreboard sizes at 100% zoom.';
    matrix.replaceChildren();
    matrix.style.setProperty('--three',Math.ceil(keys.length/3));
    matrix.style.setProperty('--two',Math.ceil(keys.length/2));
    const start=keys.includes(preferred)?preferred:league==='All'?'NHL:ANA':league+(league==='MLB'?':BAL':':TOR');
    let initial;
    for(const [i,key] of keys.entries()){
      const row=document.createElement('button'),code=key.split(':')[1];
      const id=document.createElement('b');
      id.textContent=code;
      if(league==='All')id.dataset.sport=key.split(':')[0];
      row.append(id);
      row.title=names[key];
      row.setAttribute('aria-label','Preview '+code+' in all sizes · '+names[key]);
      row.setAttribute('aria-pressed','false');
      row.onclick=()=>{
        select(key,row);
        if(cards.getBoundingClientRect().bottom<0)panel.scrollIntoView();
      };
      if(study)row.append(studyCanvas(key));
      for(const j of variants.keys()){
        const {el,rect:[x,y,w,h]}=render(key,j);
        const clip=document.createElement('span'),canvas=el.querySelector('canvas');
        Object.assign(clip.style,{width:w+'px',height:h+'px'});
        Object.assign(canvas.style,{position:'absolute',left:-x+'px',top:-y+'px',
          width:el.style.width,height:el.style.height,imageRendering:'pixelated'});
        clip.append(canvas);row.append(clip);
      }
      matrix.append(row);
      if(!i||key===start)initial=row;
    }
    initial.click();
  }
  for(const b of leagues.children)b.onclick=()=>show(b.textContent);
  function openSelection(){
    const selection=location.hash.slice(1).toUpperCase();
    const [league]=selection.split(':');
    show(['MLB','NBA','NHL','AHL'].includes(league)?league:'All',selection);
  }
  window.addEventListener('hashchange',openSelection);
  openSelection();
}
const names={'MLB:TOR':'Toronto Blue Jays','NBA:TOR':'Toronto Raptors','NHL:TOR':'Toronto Maple Leafs','AHL:TOR':'Toronto Marlies'};
for(const [,code,name] of Object.values(JSON.parse(clock('data/opponents.json'))))names['MLB:'+code]=name;
for(const [,league,code,name] of JSON.parse(clock('data/nearby.json')))if(code)names[league+':'+code]=name;
const destination=process.argv[2];
if(!destination||!destination.endsWith('.html'))throw Error('Choose a new output .html file');
const markup=clock('player.html').match(/<button class="scoreboard"[\s\S]*?<\/button>/)[0];
const html=`<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Toronto · Scoreboard sprites</title>
<style>
${clock('style.css')}
body{display:block;overflow:auto;padding:26px 16px 22px;background:#0b131e}
#proof{width:100%;max-width:1180px;margin:auto}
#top,#leagues,#cards,#cards>div{display:flex;align-items:center;gap:8px}
#top{justify-content:space-between;gap:14px;flex-wrap:wrap}
#proof h1{font-size:26px;gap:12px;flex-direction:row;align-items:baseline;letter-spacing:-.8px}
#count{display:inline;color:var(--ash);font:400 14px ui-monospace,monospace;letter-spacing:0}
#leagues{padding:4px;border-radius:13px;background:#192637;gap:2px}
#leagues button{min-width:54px;transition:none}
#leagues button[aria-pressed=true]{background:var(--gold);color:#162030;font-weight:650}
#cards{background:#1b2a3b;border:1px solid #35485e;gap:14px 19px;justify-content:center;margin:18px 0 12px;
  padding:14px 6px;border-radius:10px;flex-wrap:wrap;align-items:flex-end}
#cards>div{justify-content:flex-end;flex-direction:column}
#cards small{font:12px ui-monospace,monospace;color:#d2e0ef}
#proof p{font-size:13px;line-height:1.5;color:#afbfce;margin:13px 0}
#summary{display:flex;align-items:center;gap:6px 14px;flex-wrap:wrap;margin:14px 0;font-size:13px}
#legend{color:#afbfce}
#summary label{font-size:13px;min-height:32px;color:#d7e4f1;display:flex;align-items:center;gap:6px;margin-left:auto;cursor:pointer}
#compare{min-height:16px;width:16px;height:16px;margin:0;accent-color:var(--gold)}
#pair{display:flex;align-items:center;font:13px ui-monospace,monospace;color:#a5dffb;gap:7px;
  background:#101e33;padding:10px;border:1px solid #59718c;border-radius:7px}
#matchup{display:inline-block;color:#f6f9fc}
.study #matrix>button{grid-template-columns:1fr 1.7fr 1.26fr 1fr .86fr .74fr .67fr .57fr;min-height:64px}
canvas[data-club]{image-rendering:pixelated}
#matrix canvas[data-club]{box-sizing:content-box;max-width:none;padding-right:6px;border-right:1px solid #314760}
@media(max-width:380px){
 #proof h1{font-size:21px}
 #count{font-size:12px}
 body{padding:18px 9px}
 #top{gap:14px}
 #leagues{width:100%}
 #leagues button{flex:1;min-width:0;padding:0 7px}
 .study #matrix canvas[data-club]{padding-right:3px}
}
#matrix{display:grid;gap:4px 14px;grid-template-columns:repeat(3,minmax(0,1fr));
  grid-template-rows:repeat(var(--three),auto);grid-auto-flow:column}
@media(max-width:955px){
 #matrix{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(var(--two),auto)}
}
@media(max-width:645px){
 #matrix{grid-template-columns:minmax(0,1fr);grid-template-rows:auto;grid-auto-flow:row}
}
#matrix>button{width:100%;display:grid;grid-template-columns:1.1fr 1.25fr 1fr 1fr .9fr .7fr .6fr;
  color:#c7e4ff;background:#101e33;gap:1px;justify-items:center;min-height:54px;margin:0;
  font:14px ui-monospace,monospace;padding:2px 4px}
@media(max-width:380px){#matrix>button{font-size:12px}}
#matrix>button[aria-pressed=true]{border-color:var(--gold);color:var(--gold)}
#matrix>button:hover{border-color:#a8c9ee}
#matrix span{position:relative;overflow:hidden;pointer-events:none}
#matrix b{font-weight:500}
#matrix b[data-sport]::before{content:attr(data-sport);display:block;color:#8da4be;font:500 9px/1.4 system-ui;letter-spacing:.45px}
</style><body>${markup}
<div id="proof" role="main">
<div id="top"><h1>Scoreboard sprites <span id="count"></span></h1>
<div id="leagues" role="group" aria-label="League"><button>All</button><button>MLB</button><button>NBA</button><button>NHL</button><button>AHL</button></div></div>
<div id="cards"></div>
<div id="summary">
  <b id="matchup" aria-live="polite"></b><span id="legend"></span>
  <label hidden><input type="checkbox" id="compare">Compare with 22 px enlarged to 54 px</label>
</div>
<div id="matrix" role="group" aria-label="Team previews"></div>
<p>Team marks belong to their respective clubs and leagues.</p>
</div>
<script>
${clock('solar.js')}
${clock('crests.js')}
${clock('events.js')}
(${proof.toString()})(${JSON.stringify(names).replaceAll('<','\\u003c')})
</script></body></html>`;
writeFileSync(destination,html,{flag:'wx'});
