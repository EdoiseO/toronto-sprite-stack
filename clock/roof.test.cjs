// The fixed shader and the orbit meshes share these four transforms.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {roofPose}=require('./render.js');

test('the upper arch starts first, the lower arch follows, then the cap turns west',()=>{
  const [c,s,rear,front]=roofPose(.18);
  assert.ok(c===1 && s===0 && rear===0 && front<0);
  const [x,y,r,f]=roofPose(.36);
  assert.ok(x===1 && y===0 && r<0 && f<r);
  const mid=roofPose(.46);
  assert.ok(mid[1]>0 && mid[2]>-30 && mid[3]>-61);
  // The cap starts at (u,d)=(0,+1). Turning through the west side means
  // its midpoint is (-sin(angle),cos(angle))=(-1,0) in ballpark axes.
  const turn=roofPose(.71);
  assert.ok(Math.abs(turn[0])<1e-12 && turn[1]===1);
  assert.deepEqual(turn.slice(2),[-30,-61]);
  assert.deepEqual(roofPose(-.01),roofPose(0));
  assert.deepEqual(roofPose(1.01),roofPose(1));
  assert.ok(Math.abs(roofPose(1)[0]+1)<1e-12);
});

test('the sliding arches nest without overshoot or a stalled interval',()=>{
  let last=roofPose(0), gap=31;
  for(let i=1;i<=1200;i++){
    const pose=roofPose(i/1200);
    const [x,y,rear,front]=pose;
    assert.ok(pose.every(Number.isFinite));
    assert.ok(Math.abs(Math.hypot(x,y)-1)<1e-12);
    assert.ok(y>=0 && x<=last[0] && rear<=last[2] && front<=last[3]);
    // +15.5 / -15.5 are the two vault centres in the sealed position.
    const next=31+front-rear;
    assert.ok(next>=-1e-9 && next<=gap+1e-9);
    assert.ok(pose.some((v,k)=>v!==last[k]));
    gap=next;last=pose;
  }
  assert.equal(gap,0);
});

test('all three drives ramp smoothly at stops and can reverse from a fractional position',()=>{
  const eps=1e-6;
  for(const [axis,start,end] of [[3,0,.51],[2,.23,.51],[1,.42,1]]){
    for(const t of [start,end]){
      const speed=Math.abs((roofPose(t+eps)[axis]-roofPose(t-eps)[axis])/(2*eps));
      assert.ok(speed<.001);
    }
  }
  const opening=Array.from({length:361},(_,i)=>roofPose(i/360));
  const closing=Array.from({length:361},(_,i)=>roofPose((360-i)/360));
  assert.deepEqual(opening,closing.reverse());
});

test('the fast live roof position follows the Toronto schedule between light readings',()=>{
  const T=require('./solar.js'),games=require('./data/games.json');
  const sample=(date,closed=false)=>{
    const day=T.day(date),at=t=>T.stadium(t,day,games[date]||[],closed);
    const plan=at(day.start);
    if(!plan.timedRoof){
      assert.equal(at(plan.open+600000).aperture,0);
      return false;
    }
    for(const t of [plan.open,plan.close]){
      for(const delta of [-1,0,1,250,500,10000,599999,600000,600750,1199999,1200000,1200001]){
        const ms=t+delta;
        assert.equal(T.roofAt(ms,plan.open,plan.close),at(ms).aperture);
      }
    }
    return true;
  };
  assert.ok(sample('2026-06-12'));
  assert.ok(sample('2026-06-14'));
  assert.equal(sample('2026-06-12',true),false);
  assert.equal(sample('2026-12-13'),false);
});
