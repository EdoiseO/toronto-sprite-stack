// One opt-in review at a time. Only --share can post, and only to the
// project's dedicated GitHub issue. No source or images are uploaded.
'use strict';
const fs=require('node:fs'),path=require('node:path');
const {execFileSync}=require('node:child_process');
const {randomBytes,randomInt}=require('node:crypto');
const {all,modelId,publicPlayer,localPlayer}=require('./street-review.cjs');
const q=require('./street-queue.cjs')();
const help=[
  'node preview/tools/street-agent.cjs status',
  'node preview/tools/street-agent.cjs start NEW_DIR ["Street name" STOP] [--share] [--capture] [--recheck]',
  'node preview/tools/street-agent.cjs capture DIR',
  'node preview/tools/street-agent.cjs finish DIR [--share]',
  'node preview/tools/street-agent.cjs release DIR --share',
  'Without --share, start stays offline and finish only prints a preview.',
  'Read preview/tools/STREET-REVIEW.md before publishing a review.'
].join('\n');

function github(endpoint,method='GET',body,pages=false){
  const args=['api','--hostname','github.com','--method',method,endpoint];
  if(pages)args.push('--paginate','--slurp');
  if(body!==undefined)args.push('--input','-');
  let output;
  try{
    output=execFileSync('gh',args,{encoding:'utf8',timeout:90000,maxBuffer:64*1024**2,
      stdio:['pipe','pipe','pipe'],input:body===undefined?'':JSON.stringify({body})});
  }catch(e){
    if(e.code==='ENOENT')throw Error('Install GitHub CLI and sign in with gh auth login.');
    throw Error('GitHub '+method+' failed. Check gh auth status and the issue before retrying. '+q.url);
  }
  const data=JSON.parse(output);
  return pages?data.flat():data;
}

function sync(api,model,write=false){
  const issue=api(q.path);
  if(issue.number!==q.issue||issue.pull_request||!issue.body?.includes(q.marker)||issue.html_url!==q.url)
    throw Error('Unexpected tracker. Check the owner, issue number and queue marker.');
  if(write&&(issue.state!=='open'||issue.locked))throw Error('Street reviews are paused.');
  const user=write?api('user').id:undefined;
  if(write&&!Number.isSafeInteger(user))throw Error('Sign in to GitHub before claiming a stop.');
  const comments=api(q.path+'/comments?per_page=100','GET',undefined,true);
  return {...q.ledger(all,model,comments),user,comments};
}

function pick(pool,board,recheck){
  if(!pool.length)throw Error('Unknown stop. Use street-review.cjs --list.');
  if(!board)return pool[randomInt(pool.length)];
  const active=[...board.claims.values()].find(item=>item.user===board.user);
  if(active)throw Error('Finish or release your current claim first. '+active.link);
  const free=pool.filter(p=>!board.claims.has(p.key));
  const choices=free.filter(p=>recheck?board.reports.has(p.key):!board.reports.has(p.key));
  if(!choices.length)throw Error(recheck?'No completed stops available to recheck.':'No free stops in this selection. Try a different street or --recheck.');
  return choices[randomInt(choices.length)];
}

function template(){
  const ref={reference:'',source:'',date:''};
  const side=()=>({day:'',night:'',...ref,afterDark:[{building:'',condition:'',...ref}]});
  return {result:'',confidence:'',roof:{model:'',...ref},A:side(),B:side(),next:'',image:''};
}

function links(p){
  const views={roof:p.roof,Aday:p.sides[0].day,Anight:p.sides[0].night,Bday:p.sides[1].day,Bnight:p.sides[1].night};
  const base=root=>Object.fromEntries(Object.entries(views).map(([k,v])=>[k,root+v]));
  return {local:base(localPlayer),preview:base(publicPlayer),satellite:p.satellite,mapPin:p.mapPin,
    along:p.along,A:p.sides[0].streetView,B:p.sides[1].streetView};
}

function body(p,ticket,state,review){
  const {key,model,token}=ticket;
  const line=q.encode({key,model,token,state,review});
  const output=[line,'### '+p.street+' · '+p.stop+' · '+q.labels[state],
    '[Map]('+p.mapPin+') · '+p.location+' · Model '+model];
  if(state==='claimed')output.push('Reserved for one hour. Findings will replace this note.');
  if(review){
    const plain=s=>s.replace(/([\\\x60*_[\]()~|#!])/g,'\\$1');
    output.push('','**'+review.confidence+' confidence** · '+plain(review.next));
    if(q.nightDue(review))output.push('','**Night check open.** Some ordinary lighting still needs a real reference.');
    if(review.image)output.push('','![Model views]('+review.image+')');
    for(const name of ['roof','A','B']){
      const row=review[name],side=p.sides[name==='A'?0:1];
      const title=name==='roof'?'Roof':'Side '+name+' · '+side.heading+'°';
      output.push('','**'+title+'**');
      if(name==='roof')output.push('- [Overhead]('+publicPlayer+p.roof+') · '+plain(row.model));
      else for(const key of ['day','night'])output.push('- ['+(key==='day'?'Day':'Night')+']('+publicPlayer+side[key]+') · '+plain(row[key]));
      const source=row.source?'[Reference · '+row.date+'](<'+row.source+'>)':'Reference unavailable';
      output.push('- '+source+' · '+plain(row.reference));
      for(const check of row.afterDark||[]){
        const link=check.source?'[Night source · '+check.date+'](<'+check.source+'>)':'Night source missing';
        output.push('- '+plain(check.building)+' · '+link+' · '+check.condition+' · '+plain(check.reference));
      }
    }
    output.push('','Links open the public player, which can lag the reviewed model. This is a community observation.');
  }
  return output.join('\n');
}

function checkClaim(board,ticket){
  const item=board.claims.get(ticket.key);
  if(!ticket.token||item?.token!==ticket.token||item?.user!==board.user||
    item?.model!==ticket.model)throw Error('This account has no active winning claim for that stop. Check '+q.url);
  return item;
}

function start(dir,pool,{share,recheck,model,api}){
  if(fs.existsSync(dir))throw Error('Use a new folder. Existing work is never overwritten.');
  const board=share?sync(api,model,true):null;
  const p=pick(pool,board,recheck);
  const ticket={key:p.key,model,token:share?randomBytes(16).toString('hex'):null};
  const json=(file,data)=>fs.writeFileSync(path.join(dir,file),JSON.stringify(data,null,2)+'\n',{flag:'wx'});
  fs.mkdirSync(dir);
  json('task.json',{...ticket,street:p.street,stop:p.stop,position:p.position,location:p.location,near:p.cross,
    bearings:p.sides.map(s=>s.heading),views:links(p),tracker:share?q.url:null});
  json('review.json',template());
  if(share){
    const created=api(q.path+'/comments','POST',body(p,ticket,'claimed'));
    const fresh=sync(api,model,true);
    const won=fresh.claims.get(p.key);
    if(won?.id!==created.id){
      // Release only our own new comment when two agents chose the same
      // location. Do not leave a losing claim to become active later.
      const mine=q.decode(created);
      if(mine&&mine.token===ticket.token&&mine.user===board.user&&mine.state==='claimed')
        api('repos/'+q.repo+'/issues/comments/'+mine.id,'PATCH',body(p,ticket,'released'));
      throw Error('Claim conflict. Check the issue and try another stop in a new folder. '+q.url);
    }
    checkClaim(fresh,ticket);
    return {p,claim:won};
  }
  return {p};
}

function readTask(dir){
  const ticket=JSON.parse(fs.readFileSync(path.join(dir,'task.json'),'utf8'));
  const p=all.find(p=>p.key===ticket.key);
  if(!p)throw Error('The location has changed. Check the current street list.');
  return {p,ticket};
}

function finish(dir,{release,share,model,api}){
  const {p,ticket}=readTask(dir);
  if(!release&&ticket.model!==model)throw Error('The local city changed. Release the claim and review the new model.');
  const review=release?undefined:q.validate(JSON.parse(fs.readFileSync(path.join(dir,'review.json'),'utf8')));
  const state=release?'released':review.result;
  const markdown=body(p,ticket,state,review);
  if(!share)return markdown.slice(markdown.indexOf('\n')+1);
  if(!ticket.token)throw Error('This is a private practice task. Start a new shared claim first.');
  const board=sync(api,ticket.model,true);
  const item=checkClaim(board,ticket);
  const endpoint='repos/'+q.repo+'/issues/comments/'+item.id;
  const live=api(endpoint);
  const decoded=q.decode(live);
  if(live.issue_url!=='https://api.github.com/'+q.path||decoded?.id!==item.id||
    decoded?.user!==board.user||decoded?.state!=='claimed'||decoded?.token!==ticket.token||
    decoded?.key!==p.key||decoded?.model!==ticket.model||decoded.expires<=Date.now())
    throw Error('Claim changed or expired. Check the issue.');
  const published=api(endpoint,'PATCH',markdown);
  if(published.id!==item.id||published.body!==markdown||published.user?.id!==board.user)
    throw Error('Unexpected response. Inspect the issue before retrying.');
  return q.labels[state]+' · '+item.link;
}

async function main(argv,api=github){
  if(!argv.length||argv[0]==='--help'){console.log(help);return}
  const [action,...args]=argv;
  const flags=args.filter(s=>s.startsWith('--'));
  const words=args.filter(s=>!s.startsWith('--'));
  const [dir,street,num]=words;
  const share=flags.includes('--share'),recheck=flags.includes('--recheck');
  const capture=flags.includes('--capture'),release=action==='release';
  const model=modelId();
  if(action==='status'&&!args.length){
    const board=sync(api,model);
    const nightDue=[...board.reports.values()].filter(r=>r.nightDue).length;
    console.log(JSON.stringify({model,tracker:q.url,...board.counts,nightDue,earlierModels:board.previous.size},null,2));return;
  }
  if(!dir||!['start','capture','finish','release'].includes(action)||
     flags.some(x=>!['--share','--capture','--recheck'].includes(x))||
     (action!=='start'&&(words.length!==1||recheck||capture))||
     (action==='start'&&words.length>3)||(action==='capture'&&share)||(release&&!share)||(recheck&&!share))
    throw Error(help);
  if(action==='start'){
    const pool=all.filter(p=>(street===undefined||p.street===street)&&(num===undefined||String(p.stop)===num));
    const {p,claim}=start(dir,pool,{share,recheck,model,api});
    console.log(p.street+' · stop '+p.stop+' · '+p.location);
    console.log(claim?'Claimed until '+new Date(claim.expires).toISOString()+' · '+claim.link:'Local practice only');
    console.log('Read '+path.join(dir,'task.json')+' and complete review.json.');
    if(!capture)return;
  }
  if(capture||action==='capture'){
    const {p,ticket}=readTask(dir);
    if(model!==ticket.model)throw Error('This task belongs to a different city build.');
    const file=await require('./street-capture.cjs')(p,dir,model);
    console.log(file);return;
  }
  console.log(finish(dir,{release,share,model,api}));
}
module.exports={main,start,finish,pick,template,body,links,checkClaim,sync};
if(require.main===module)main(process.argv.slice(2)).catch(e=>{console.error(e.message);process.exitCode=1});
