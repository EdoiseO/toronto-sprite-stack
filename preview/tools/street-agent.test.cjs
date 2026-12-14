'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {all,modelId,page}=require('./street-review.cjs');
const q=require('./street-queue.cjs')();
const {start,finish,pick,body,sync,links,main,template}=require('./street-agent.cjs');
const p=all.find(p=>p.street==='Front Street West'&&p.stop===15);
const model=modelId(),now=Date.now(),ticket={model,key:p.key,token:'0'.repeat(32)};
const source='https://example.org/study',date='2025-08';
const review={
  result:'fix',confidence:'medium',next:'Inspect the setback behind the entrance.',
  roof:{model:'Flat roof with raised vents.',reference:'A terrace breaks up the roof.',source,date},
  A:{day:'Two brick wings face the street.',night:'The corner windows are warm.',
    reference:'The corner appears recessed.',source,date,
    afterDark:[{building:'Corner office',condition:'ordinary',reference:'From the west only the first two floors light up.',source,date}]},
  B:{day:'A low arcade faces the tracks.',night:'The dome is purple behind it.',
    reference:'An arcade is visible above the wall.',source,date,
    afterDark:[{building:'Arcade',condition:'ordinary',reference:'The covered walkway is softly lit from below.',source,date}]}
};

function row(id,user,markdown,ms=now){
  const date=new Date(ms).toISOString();
  return {id,user:{id:user},body:markdown,created_at:date,updated_at:date,issue_url:'https://api.github.com/'+q.path};
}
function folder(t){
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'street-review-test-'));
  t.after(()=>fs.rmSync(tmp,{recursive:true,force:true}));
  return path.join(tmp,'one');
}
function github(){
  const store=[],issue={body:q.marker,number:q.issue,html_url:q.url,state:'open'};
  let account=123;
  function api(endpoint,method='GET',markdown,pages){
    if(endpoint===q.path)return {...issue};
    if(endpoint==='user')return {id:account};
    if(pages){
      assert.equal(endpoint,q.path+'/comments?per_page=100');
      assert.equal(method,'GET');
      return structuredClone(store);
    }
    if(method==='POST'){
      assert.equal(endpoint,q.path+'/comments');
      const entry=row(store.length+1,account,markdown,Date.now());
      store.push(entry);
      return {...entry};
    }
    const item=store.find(c=>'repos/'+q.repo+'/issues/comments/'+c.id===endpoint);
    assert.ok(item);
    if(method==='PATCH'){
      assert.equal(item.user.id,account);
      Object.assign(item,{body:markdown,updated_at:new Date().toISOString()});
    }else assert.equal(method,'GET');
    return {...item};
  }
  return {api,store,issue,login:id=>account=id};
}

test('every position has a distinct key and five reproducible city views',()=>{
  assert.ok(all.length>1000);
  assert.equal(new Set(all.map(p=>p.key)).size,all.length);
  for(const point of all){
    const v=links(point);
    assert.equal(new Set(Object.values(v.local)).size,5);
    for(const name of Object.keys(v.local))
      assert.equal(new URL(v.local[name]).hash,new URL(v.preview[name]).hash);
  }
  assert.match(page(),/Refresh reports/);
  assert.match(page(),/GitHub issue/);
});

test('first visible claim wins, other stops stay available and idle claims expire',()=>{
  const c=body(p,ticket,'claimed');
  const comments=[row(25,5,c),row(21,8,c),row(14,4,c,now-q.lease)];
  const board=q.ledger(all,model,comments,now);
  assert.equal(board.claims.get(p.key).user,8);
  assert.equal(board.counts.claimed,1);
  assert.notEqual(pick(all,board,false).key,p.key);
  assert.throws(()=>pick([p],board,false),/No free/);
  assert.equal(q.ledger(all,model,comments,now+q.lease).counts.open,all.length);
  assert.throws(()=>pick(all,{...board,user:8},false),/current claim/);
});

test('rejects fabricated status strings, corrupt payloads and incomplete reports',()=>{
  const bad=['Unrelated comment','<!-- toronto-stop:v1 % -->',q.encode({...ticket,state:'fix'}),
    q.encode({...ticket,state:'verified'}),q.encode({...ticket,state:'fix',review:{...review,result:'match'}})];
  const entries=bad.map((s,i)=>row(i+1,i+3,s));
  assert.equal(q.ledger(all,model,entries).counts.open,all.length);
  assert.throws(()=>q.validate({...review,A:{...review.A,night:''}}),/A.night/);
  assert.throws(()=>q.validate({...review,roof:{...review.roof,source:'javascript:alert(1)'}}),/HTTPS/);
  assert.throws(()=>q.validate({...review,A:{...review.A,source:'https://example.org/?token=abc'}}),/HTTPS/);
  assert.throws(()=>q.validate({...review,next:'home /Users/example/test'}),/private/);
  assert.throws(()=>q.validate({...review,image:'https://example.com/tracker.png'}),/attachments/);
  const missing={...review,roof:{...review.roof,reference:'Roof not visible.',source:'',date:''}};
  assert.throws(()=>q.validate(missing),/HTTPS/);
  assert.equal(q.validate({...missing,result:'unclear'}).result,'unclear');
});

test('new reports distinguish model captures, daytime references and real light on each building',()=>{
  const blank=template();
  assert.notEqual(blank.A.afterDark[0],blank.B.afterDark[0]);
  assert.equal(q.nightDue(q.validate(review)),false);
  const testA=afterDark=>q.validate({...review,A:{...review.A,afterDark}});
  for(const a of [[],undefined,[null]])assert.throws(()=>testA(a),/afterDark/);
  const [check]=review.A.afterDark;
  assert.throws(()=>testA([{...check,reference:review.A.night}]),/own real-world/);
  assert.throws(()=>testA([{...check,reference:review.A.reference}]),/own real-world/);
  assert.throws(()=>testA([{...check,source:'https:\/\/example.org/?key=private'}]),/HTTPS/);
  assert.throws(()=>testA([{...check,date:''}]),/YYYY/);
  assert.throws(()=>testA([{...check,building:''}]),/building/);
  assert.throws(()=>testA([{...check,source:''}]),/HTTPS/);
  const markdown=body(p,ticket,'fix',q.validate(review));
  assert.match(markdown,/Corner office · \[Night source · 2025-08\]/);
  assert.doesNotMatch(markdown,/Night check open/);
  assert.equal(q.decode(row(1,10,markdown)).nightDue,false);
  assert.throws(()=>q.encode({text:'x'.repeat(36000)}),/Shorten/);
});

test('night gaps are reportable but cannot certify ordinary lighting for the stop',()=>{
  for(const condition of ['event','partial','missing']){
    const check={building:'Second tower',condition,reference:'Regular crown lighting is unverified from the south.',
      ...(condition==='missing'?{}:{source,date})};
    const report={...review,B:{...review.B,afterDark:[...review.B.afterDark,check]}};
    const markdown=body(p,ticket,'fix',q.validate(report));
    assert.match(markdown,/Night check open/);
    assert.equal(q.decode(row(1,10,markdown)).nightDue,true);
    assert.throws(()=>q.validate({...report,result:'match'}),/ordinary night/);
  }
});

test('historic reports remain readable but their night checks stay open',()=>{
  const old=structuredClone(review);
  delete old.A.afterDark;
  assert.equal(q.decode(row(1,10,q.encode({...ticket,state:'fix',review:old}))),undefined);
  delete old.B.afterDark;
  assert.throws(()=>q.validate(old),/afterDark/);
  const item=q.decode(row(1,10,q.encode({...ticket,state:'fix',review:old})));
  assert.equal(item.nightDue,true);
  assert.equal(item.review.A.night,old.A.night);
});

test('a previous city build keeps its report link without covering the new model',()=>{
  const history=[row(12,7,body(p,ticket,'fix',review))];
  const board=q.ledger(all,'abcdef1234567890',history);
  assert.ok(board.previous.has(p.key));
  assert.equal(board.counts.open,all.length);
  assert.equal(board.counts.fix,0);
});

test('local practice stays offline and never overwrites existing work',async t=>{
  const dir=folder(t),api=()=>{throw Error('network called')};
  start(dir,[p],{share:false,model,api});
  assert.throws(()=>start(dir,[p],{share:false,model,api}),/new folder/);
  fs.writeFileSync(path.join(dir,'review.json'),JSON.stringify(review));
  assert.match(finish(dir,{share:false,model,api}),/Front Street West/);
  assert.throws(()=>finish(dir,{share:true,model,api}),/private practice/);
  await assert.rejects(main(['start',dir,'--unsafe'],api),/node preview/);
});

test('two reviewers use one comment each. A completed report can be rechecked',t=>{
  const hub=github(),opts={api:hub.api,model,share:true};
  const dir=folder(t),other=folder(t);
  start(dir,[p],opts);
  assert.equal(sync(hub.api,model).counts.claimed,1);
  fs.writeFileSync(path.join(dir,'review.json'),JSON.stringify(review));
  hub.login(456);
  assert.throws(()=>finish(dir,opts),/active winning claim/);
  assert.throws(()=>start(other,[p],opts),/No free/);
  const second=start(other,all,opts);
  assert.notEqual(second.p.key,p.key);
  assert.equal(sync(hub.api,model).counts.claimed,2);
  hub.login(123);
  assert.throws(()=>finish(dir,{...opts,model:'changed'}),/city changed/);
  assert.match(finish(dir,{...opts,share:false}),/Reference · 2025-08/);
  assert.equal(sync(hub.api,model).counts.fix,0);
  assert.match(finish(dir,opts),/Needs changes/);
  assert.equal(sync(hub.api,model).counts.fix,1);
  assert.throws(()=>finish(dir,opts),/active winning claim/);
  hub.login(456);
  assert.match(finish(other,{...opts,release:true}),/Released/);
  assert.equal(hub.store.length,2);
  assert.throws(()=>start(folder(t),[p],opts),/No free/);
  const next=folder(t);
  start(next,[p],{...opts,recheck:true});
  fs.writeFileSync(path.join(next,'review.json'),JSON.stringify({...review,result:'match'}));
  assert.match(finish(next,opts),/Looks right/);
  const board=sync(hub.api,model);
  assert.equal(board.counts.match,1);
  assert.equal(board.counts.fix,0);
  assert.equal(board.counts.claimed,0);
});

test('a racing loser releases its own comment and leaves the winner untouched',t=>{
  const hub=github();
  function api(...args){
    if(args[1]==='POST')hub.store.push(row(1,99,body(p,ticket,'claimed')));
    return hub.api(...args);
  }
  assert.throws(()=>start(folder(t),[p],{api,model,share:true}),/conflict/);
  assert.equal(q.decode(hub.store[0]).state,'claimed');
  assert.equal(q.decode(hub.store[1]).state,'released');
  assert.equal(sync(api,model).claims.get(p.key).user,99);
});

test('closed, locked, replaced and re-targeted issues block writes',t=>{
  const {api,issue,store}=github(),opts={api,model,share:true};
  const dir=folder(t);
  for(const change of [{state:'closed'},{locked:true},{body:'unrelated'},{pull_request:{}}]){
    const old={...issue};
    Object.assign(issue,change);
    assert.throws(()=>start(dir,[p],opts),/paused|Unexpected/);
    for(const key of Object.keys(change))issue[key]=old[key];
  }
  assert.equal(store.length,0);
  start(dir,[p],opts);
  store[0].issue_url='https://api.github.com/repos/example/unrelated/issues/1';
  assert.throws(()=>finish(dir,{...opts,release:true}),/Claim changed/);
  assert.equal(q.decode(store[0]).state,'claimed');
});
