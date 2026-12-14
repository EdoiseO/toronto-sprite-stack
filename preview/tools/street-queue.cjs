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
    const line=prefix+encodeURIComponent(JSON.stringify(data)).replaceAll('-','%2D')+' -->';
    if(line.length>36000)throw Error('Shorten the report or its source URLs so the map can read it.');
    return line;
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
        // Keep historic reports visible without certifying their night work.
        item.review=validate(entry.review,{historic:true});
        item.nightDue=nightDue(item.review);
        if(item.review.result!==entry.state)return;
      }
      return item;
    }catch{return}
  }
  function nightDue(review){
    return ['A','B'].some(key=>!review[key]?.afterDark?.length||
      review[key].afterDark.some(item=>item.condition!=='ordinary'));
  }
  function validate(data,{historic=false}={}){
    function note(s,field,min=8){
      if(typeof s!=='string'||s.trim().length<min||s.length>360||/[\x00-\x1f\x7f<>@]|https?:\/\/|\/Users\/|\/home\/|gh[pousr]_|github_pat_/i.test(s))
        throw Error(field+' needs plain text ('+min+'–360 characters, no links or private details).');
      return s.trim();
    }
    function evidence(v,key,optional=false){
      const reference=note(v.reference,key+'.reference');
      if(optional&&!v.source&&!v.date)return {reference};
      let ref;
      try{ref=new URL(v.source)}catch{}
      if(!ref||ref.protocol!=='https:'||ref.username||ref.password||ref.port||ref.href.length>800||
        !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(ref.hostname)||ref.hostname.endsWith('.local')||
        /[?<&#](?:access[_-]?token|token|key|api[_-]?key|signature|auth|password|secret|x-amz-[^=]+)=/i.test(ref.href))
        throw Error(key+'.source must be a public HTTPS reference without credentials.');
      if(!/^(?:undated|(?:19|20)\d\d(?:-(?:0[1-9]|1[0-2]))?)$/.test(v.date))
        throw Error(key+'.date must be YYYY, YYYY-MM or undated.');
      return {reference,source:ref.href,date:v.date};
    }
    const {result,confidence}=data;
    if(!['match','fix','unclear'].includes(result))throw Error('Use result match, fix or unclear.');
    if(!['low','medium','high'].includes(confidence)||confidence==='low'&&result==='match')
      throw Error('Use low, medium or high confidence. A low-confidence match needs more evidence.');
    const out={result,confidence,next:note(data.next,'next')};
    const legacy=historic&&data.A?.afterDark===undefined&&data.B?.afterDark===undefined;
    const viewed=[];
    for(const key of ['roof','A','B']){
      const v=data[key]||{},row=out[key]={};
      for(const k of key==='roof'?['model']:['day','night']){
        row[k]=note(v[k],key+'.'+k);
        viewed.push(row[k]);
      }
      Object.assign(row,evidence(v,key,result==='unclear'));
      if(key==='roof'||legacy)continue;
      if(!Array.isArray(v.afterDark)||!v.afterDark.length)
        throw Error(key+'.afterDark needs a real night check or an explicit gap for each building.');
      row.afterDark=v.afterDark.map((check,i)=>{
        const field=key+'.afterDark['+i+']',condition=check?.condition;
        if(!['ordinary','event','partial','missing'].includes(condition))
          throw Error(field+'.condition must be ordinary, event, partial or missing.');
        const building=note(check.building,field+'.building',2);
        const proof=evidence(check,field,condition==='missing');
        if([row.reference,row.day,row.night].some(s=>s.toLowerCase()===proof.reference.toLowerCase()))
          throw Error(field+' needs its own real-world night observation.');
        return {building,condition,...proof};
      });
    }
    if(new Set(viewed.map(s=>s.toLowerCase())).size!==5)throw Error('Describe each of the five views separately.');
    if(!legacy&&result==='match'&&nightDue(out))
      throw Error('A match needs ordinary night evidence for every building on both sides. Use fix or unclear for gaps.');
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
  return {repo,issue,url,path,marker,lease,labels,encode,decode,validate,nightDue,ledger};
}
module.exports=streetQueue;
