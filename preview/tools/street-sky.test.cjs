'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {all,page,modelId}=require('./street-review.cjs');
const box=require('./sky-view.json'),kit=require('./street-sky.cjs')();
const q=require('./street-queue.cjs')();
const model=modelId(),now=Date.UTC(2026,11,14,13);
const stop=all.find(p=>p.street==='Front Street West'&&p.stop===22);
const followup={label:'Tower',x:760,y:-171,note:'Look for the sign.',url:'https://example.org/tower'};

test('the whole north-up city fits, pans and pinpoints the same streets on narrow screens',()=>{
  for(const [w,h] of [[850,605],[300,214],[1000,400],[360,670]]){
    const fit=kit.viewport(box,w,h,[1e6,-1e6],1);
    assert.equal(fit.x,box.x+box.width/2);
    assert.equal(fit.y,box.y+box.height/2);
    for(const {position:[x,y]} of all){
      const [u,v]=fit.screen(x,y);
      assert.ok(u>=0&&u<=w&&v>=0&&v<=h);
      const [a,b]=fit.world(u,v);
      assert.ok(Math.hypot(a-x,b-y)<1e-8);
      const close=kit.viewport(box,w,h,[x,y],16);
      const [i,j]=close.screen(x,y);
      assert.ok(i>=0&&i<=w&&j>=0&&j<=h);
    }
  }
  const native=kit.viewport(box,box.width,box.height,[0,0],1);
  assert.deepEqual(native.screen(...stop.position),[stop.position[0]-box.x,stop.position[1]-box.y]);
  assert.equal(kit.closest(all,...stop.position),stop);
});

test('curated roof flags point to the intended street side and stay selectable on a phone',()=>{
  const flags=require('./landmark-followups.json');
  const roofs=flags.map(p=>({...p,position:[p.x,p.y]}));
  const targets=roofs.map(p=>kit.target(all,p));
  assert.deepEqual(targets.slice(0,8).map(t=>'AB'[t.side]),[...'BAABAAAB']);
  // The dome and the arena have separate south signs. Preserve the earlier flag links.
  assert.deepEqual(targets.slice(8,10).map(({stop,side},i)=>
    [flags[i+8].label.split(' · ')[0],stop.street,stop.stop,'AB'[side]]),[
    ['Scotiabank Arena','Gardiner Expressway',39,'A'],
    ['Rogers Centre','Bremner Boulevard',8,'A']
  ]);
  assert.equal(new Set(targets.map(t=>t.stop.key)).size,flags.length);
  for(const [w,h] of [[270,192],[346,246],[850,605]]){
    const fit=kit.viewport(box,w,h,[0,0],1);
    const fixed=[stop,targets[0].stop].map(p=>({position:fit.screen(...p.position)}));
    for(const roof of roofs){
      const anchor=fit.screen(...roof.position);
      const position=kit.flagPoint(fixed,anchor,w,h);
      assert.equal(kit.closest(fixed,...position,24),undefined,roof.label);
      assert.ok(Math.hypot(position[0]-anchor[0],position[1]-anchor[1])<=71);
      fixed.push({position});
    }
  }
});

test('offline CLI builds an optional follow-up layer and refuses to overwrite a map',t=>{
  const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'street-review-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const output=path.join(dir,'local.html');
  const cli=(...args)=>require('node:child_process').spawnSync(process.execPath,[
    path.join(__dirname,'street-review.cjs'),'--html',output,...args],{encoding:'utf8'});
  const flags=path.join(__dirname,'landmark-followups.json');
  assert.equal(cli('--followups').status,1);
  assert.equal(cli('--unknown').status,1);
  assert.equal(fs.existsSync(output),false);
  const result=cli('--followups',flags);
  assert.equal(result.status,0,result.stderr);
  const page=fs.readFileSync(output,'utf8');
  assert.ok(page.includes('CIBC Square · 81 Bay'));
  assert.match(cli().stderr,/EEXIST/);
  assert.equal(fs.readFileSync(output,'utf8'),page);
});

test('earlier reports and local follow-ups do not consume current stops or inflate completed checks',()=>{
  const [a,b,c,d,e]=all;
  const entry=(p,state)=>[p.key,{key:p.key,state,expires:now+q.lease,review:{next:'Check the entrance.'}}];
  const board={claims:new Map([[b.key,{key:b.key,expires:now+q.lease,state:'claimed'}]]),
    reports:new Map([entry(a,'fix'),entry(c,'match'),entry(d,'unclear')]),previous:new Map([entry(e,'fix')])};
  const notes=new Map([[e,{note:'Local'}]]),list=[followup];
  const snapshot=kit.snapshot(board,now),before=kit.restore(snapshot,now);
  const groups=kit.groups(all,before,notes,list);
  assert.equal(groups.reviewed.length,3);
  assert.equal(groups.open.length,all.length-4);
  assert.deepEqual(groups.fix,[a]);assert.deepEqual(groups.previous,[e]);
  assert.deepEqual(groups.notes,[e]);assert.deepEqual(groups.followups,list);
  assert.equal(kit.status(e,before,notes,'previous'),'previous');
  assert.equal(kit.status(e,before,notes,'notes'),'notes');
  assert.ok(groups.open.includes(e));
  const expired=kit.groups(all,kit.restore(snapshot,now+q.lease),notes,list);
  assert.deepEqual(expired.claimed,[]);
  assert.equal(expired.open.length,all.length-3);
  assert.equal(kit.status(e,undefined,new Map(),'all'),'unknown');
  assert.deepEqual(kit.groups(all,undefined,notes,list).open,[]);
});

test('night checks are a filter on current reports and keep their original findings',()=>{
  const [a,b,c,d]=all;
  const entry=(p,nightDue)=>[p.key,{key:p.key,state:'fix',review:{next:'Inspect lower window lighting.'},nightDue}];
  const board={claims:new Map(),reports:new Map([entry(a,true),entry(b,false),entry(c,undefined)]),
    previous:new Map([entry(d,true)])};
  const shared=kit.restore(kit.snapshot(board,now),now);
  const groups=kit.groups(all,shared,new Map(),[]);
  assert.deepEqual(groups.nightDue,[a,c]);
  assert.deepEqual(groups.fix,[a,b,c]);
  assert.equal(groups.open.length,all.length-3);
  assert.equal(kit.status(a,shared,new Map(),'nightDue'),'nightDue');
  assert.equal(kit.status(a,shared,new Map(),'all'),'fix');
});

test('a recheck stays discoverable under both its last finding and its active claim',()=>{
  const {key}=stop;
  const shared={claims:new Map([[key,{state:'claimed'}]]),reports:new Map([[key,{state:'fix'}]]),previous:new Map()};
  const groups=kit.groups(all,shared,new Map(),[]);
  assert.deepEqual(groups.reviewed,[stop]);
  assert.deepEqual(groups.claimed,[stop]);
  assert.equal(groups.open.length,all.length-1);
  assert.equal(kit.status(stop,shared,new Map(),'all'),'claimed');
  assert.equal(kit.status(stop,shared,new Map(),'reviewed'),'fix');
});

test('optional snapshots keep credentials and raw text out of the offline map',()=>{
  const token='c'.repeat(32),date=new Date(now).toISOString();
  const comments=[{id:42,user:{id:7},body:q.encode({key:stop.key,model,token,state:'claimed'})+'\nUNTRUSTED_RAW_COMMENT',
    created_at:date,updated_at:date}];
  const html=page({comments,asOf:date,followups:[{...followup,label:'</script><b>untrusted</b>'}]});
  assert.ok(html.includes('data:image/jpeg;base64,'));
  assert.ok(html.includes(q.url+'#issuecomment-42'));
  assert.ok(!html.includes('UNTRUSTED_RAW_COMMENT'));
  assert.ok(!html.includes(token));
  assert.ok(!html.includes('<b>untrusted</b>'));
  assert.throws(()=>page({followups:[{...followup,url:'javascript:alert(1)'}]}),/HTTPS/);
});
test('upper floors preserve both headings and times while revealing all three crowns',()=>{
  const camera=require('../../clock/camera.js');
  const targets=[
    {position:[202,-289,240],street:'Front Street West',stop:22,face:0},
    {position:[102,-335,185],street:'Wellington Street West',stop:17,face:1},
    {position:[757,-189,242],street:'Bay Street',stop:16,face:0}
  ];
  const {bookmarks}=require('./street-review.cjs');
  for(const p of targets){
    const {stop,side}=kit.target(all,p);
    assert.equal(side,p.face);
    for(const key of ['day','night']){
      const link=stop.sides[side][key];
      const low=bookmarks.fromLink(link),high=bookmarks.fromLink(kit.upper(link));
      assert.equal(high.time,low.time);
      assert.equal(high.pose[3],low.pose[3]);
      assert.deepEqual(high.pose.slice(0,2),low.pose.slice(0,2));
      for(const aspect of [780/1688,1440/900]){
        const {x,y}=camera.project(camera.basis(high.pose,aspect),p.position);
        assert.ok(x>.08&&x<.92&&y>.08&&y<.92,p.street+' crown is out of frame');
      }
      assert.equal(stop.sides[side].upper,undefined);
    }
  }
  assert.equal(kit.target(all,{position:[757,-189]}).stop.street,'Bay Street');
  assert.throws(()=>kit.target(all,{position:[102,-335],street:'Missing',stop:17}),/follow-up/);
});
