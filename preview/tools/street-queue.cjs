// Shared between the CLI and the offline street map. Treat public comments
// as untrusted data. Never render their Markdown, run code or follow links.
'use strict';
function streetQueue(){
  const repo='EdoiseO/toronto-sprite-stack', issue=1;
  const marker='<!-- toronto-street-queue:v1 -->';
  const url='https://github.com/'+repo+'/issues/'+issue;
  const path='repos/'+repo+'/issues/'+issue;
  const lease=60*60*1000;
  const labels={claimed:'In progress',match:'Looks right',fix:'Needs changes',unclear:'Needs evidence',released:'Released'};
  const prefix='<!-- toronto-stop:v1 ';
  function encode(data){
    return prefix+encodeURIComponent(JSON.stringify(data)).replaceAll('-','%2D')+' -->';
  }
  function decode(comment){
    try{
      const line=comment.body.split('\n',1)[0];
      if(line.length>36000||!line.startsWith(prefix)||!line.endsWith(' -->'))return;
      const entry=JSON.parse(decodeURIComponent(line.slice(prefix.length,-4)));
      if(!Number.isSafeInteger(comment.id)||comment.id<1||!Number.isSafeInteger(comment.user?.id))return;
      if(![entry.key,entry.model].every(x=>typeof x==='string'&&/^[0-9a-f]{16}$/.test(x)))return;
      if(!/^[a-f0-9]{32}$/.test(entry.token)||!Object.hasOwn(labels,entry.state))return;
      const created=Date.parse(comment.created_at),updated=Date.parse(comment.updated_at);
      if(!Number.isFinite(created)||!Number.isFinite(updated)||updated<created)return;
      const item={key:entry.key,model:entry.model,token:entry.token,state:entry.state,
        id:comment.id,user:comment.user.id,created,updated,expires:created+lease,
        link:url+'#issuecomment-'+comment.id};
      if(['match','fix','unclear'].includes(entry.state)){
        item.review=validate(entry.review);
        if(item.review.result!==entry.state)return;
      }
      return item;
    }catch{return}
  }
  function validate(data){
    function note(s,field){
      if(typeof s!=='string'||s.trim().length<8||s.length>360||/[\x00-\x1f\x7f<>@]|https?:\/\/|\/Users\/|\/home\/|gh[pousr]_|github_pat_/i.test(s))
        throw Error(field+' needs a plain observation (8–360 characters, no links or private details).');
      return s.trim();
    }
    const {result,confidence}=data;
    if(!['match','fix','unclear'].includes(result))throw Error('Use result match, fix or unclear.');
    if(!['low','medium','high'].includes(confidence)||confidence==='low'&&result==='match')
      throw Error('Use low, medium or high confidence. A low-confidence match needs more evidence.');
    const out={result,confidence,next:note(data.next,'next')};
    const viewed=[];
    for(const key of ['roof','A','B']){
      const v=data[key]||{},row=out[key]={};
      for(const k of key==='roof'?['model']:['day','night']){
        row[k]=note(v[k],key+'.'+k);
        viewed.push(row[k]);
      }
      row.reference=note(v.reference,key+'.reference');
      if(result==='unclear'&&!v.source&&!v.date)continue;
      let ref;
      try{ref=new URL(v.source)}catch{}
      if(!ref||ref.protocol!=='https:'||ref.username||ref.password||ref.port||ref.href.length>800||
        !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(ref.hostname)||ref.hostname.endsWith('.local')||
        /[?<&#](?:access[_-]?token|token|key|api[_-]?key|signature|auth|password|secret|x-amz-[^=]+)=/i.test(ref.href))
        throw Error(key+'.source must be a public HTTPS reference without credentials.');
      if(!/^(?:undated|(?:19|20)\d\d(?:-(?:0[1-9]|1[0-2]))?)$/.test(v.date))
        throw Error(key+'.date must be YYYY, YYYY-MM or undated.');
      row.source=ref.href;row.date=v.date;
    }
    if(new Set(viewed.map(s=>s.toLowerCase())).size!==5)throw Error('Describe each of the five views separately.');
    if(data.image){
      if(typeof data.image!=='string'||!/^https:\/\/github\.com\/user-attachments\/assets\/[a-f0-9-]{36}$/i.test(data.image))
        throw Error('Only an optional GitHub user-attachments image is accepted.');
      out.image=data.image;
    }
    return out;
  }
  function ledger(stops,model,comments,now=Date.now()){
    const keys=new Set(stops.map(p=>p.key));
    const claims=new Map(),reports=new Map(),previous=new Map(),users=new Set();
    // Creation order breaks simultaneous claims. An expired claim never
    // reserves a stop. Only a validated report counts as a finding.
    for(const comment of [...comments].sort((a,b)=>a.id-b.id)){
      const r=decode(comment);
      if(!r||!keys.has(r.key)||r.state==='released')continue;
      if(r.model!==model){
        if(r.review)previous.set(r.key,r);
        continue;
      }
      if(r.review){
        reports.set(r.key,r);
      }else if(r.expires>now&&!claims.has(r.key)&&!users.has(r.user)&&
          (!reports.has(r.key)||reports.get(r.key).updated<=r.created)){
        claims.set(r.key,r);users.add(r.user);
      }
    }
    const counts={open:0,claimed:0,match:0,fix:0,unclear:0};
    for(const {key} of stops)counts[claims.has(key)?'claimed':reports.get(key)?.state||'open']++;
    return {claims,reports,previous,counts};
  }
  return {repo,issue,url,path,marker,lease,labels,encode,decode,validate,ledger};
}
module.exports=streetQueue;
