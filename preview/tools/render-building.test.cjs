const {test}=require('node:test');
const assert=require('node:assert/strict');
const {plan,report}=require('./render-building.cjs');

const close='102,-335,105,159,29,296';

test('one building gets matched close and harbour scenes on both display sizes',()=>{
  const frames=plan(close);
  assert.equal(frames.length,12);
  assert.equal(new Set(frames.map(f=>f.file)).size,12);
  for(const f of frames){
    const phone=f.file.startsWith('phone-');
    const wide=f.file.includes('harbour');
    assert.deepEqual(f.pose,wide?[100,53,161,13,33,1922]:close.split(',').map(Number));
    assert.deepEqual([f.width,f.height,f.dpr],phone?[390,844,2]:wide?[1600,1000,1]:[1520,1100,1]);
    assert.equal(f.scene,'#city?at='+f.at+'&pose='+f.pose+'&boards=off');
  }
  const times=frames.slice(0,3).map(f=>f.at);
  assert.deepEqual(times,['2026-12-13T18:00Z','2026-12-13T21:46Z','2026-12-14T00:10Z']);
});

test('roof, entrance and opposite face can be recorded with the same lighting',()=>{
  const frames=plan(close,['roof=90,-333,148,20,75,171','entrance=101,-367,7,192,30,76','opposite=102,-335,155,324,30,206']);
  assert.equal(frames.length,21);
  assert.deepEqual(frames.find(f=>f.file==='entrance-night.jpg').pose,[101,-367,7,192,30,76]);
  const page=report({address:'A & B <test>',frames});
  assert.ok(page.includes('A &amp; B &lt;test&gt;'));
  assert.ok(!page.includes('<test>'));
  for(const f of frames)for(const side of ['before','after'])assert.ok(page.includes('src="'+side+'/'+f.file+'"'));
});

test('reject invalid cameras, overwrites and arbitrary filenames',()=>{
  for(const invalid of ['1,2,3','1,2,,4,43,205','0,0,100,0,90,146','0,0,100,NaN,43,210']){
    assert.throws(()=>plan(invalid),/camera pose/);
  }
  for(const invalid of [['roof='+close,'roof='+close],['../a='+close],['close='+close]]){
    assert.throws(()=>plan(close,invalid));
  }
});
