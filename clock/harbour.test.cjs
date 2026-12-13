const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {gunzipSync}=require('node:zlib');
const {harbourState}=require('./orbit.js');
const Weather=require('./weather.js');
const Lake=require('./lake.js');
const meta=require('./data/orbit.json');
const bytes=gunzipSync(readFileSync(join(__dirname,'data/orbit.gz')));
const stride=28;

function pose(column,row){
  const start=stride*meta.quads+8*(meta.actors*row+column);
  const i=k=>bytes.readInt16LE(start+2*k);
  return {x:i(0)/8,y:i(1)/8,angle:i(2)*Math.PI/32767,flags:i(3)};
}

test('face patches fit the atlas and the mirror pass includes boat hulls and excludes wakes',()=>{
  assert.equal(bytes.length,stride*meta.quads+8*meta.samples*meta.actors);
  assert.ok(meta.shadowCount<meta.reflectionCount&&meta.reflectionCount<meta.noTreesCount);
  assert.ok(meta.texels<=4096*4096);
  const hulls=new Set(),wakes=new Set();
  for(let i=0;i<meta.quads;i++){
    const p=i*stride;
    const w=bytes.readUInt16LE(p+18),h=bytes.readUInt16LE(p+20);
    const tag=bytes.readUInt16LE(p+22),index=bytes.readUInt32LE(p+24);
    if(!w||!h||index+w*h>meta.texels)assert.fail('Invalid atlas patch '+i);
    const col=(tag&32767)-32;
    if(col<meta.marineFirst)continue;
    assert.ok(col<meta.actors);
    if(tag&32768){
      assert.ok(i>=meta.reflectionCount);
      wakes.add(col);
    }else{
      assert.ok(i>=meta.shadowCount&&i<meta.reflectionCount);
      hulls.add(col);
    }
  }
  assert.equal(hulls.size,7);
  assert.deepEqual(wakes,hulls);
});

test('marine routes loop without a jump and double-ended ferries reverse only while docked',()=>{
  const dt=meta.marinePeriod/(meta.samples-1);
  let ferries=0,sails=0,shuttles=0;
  for(let col=meta.marineFirst;col<meta.actors;col++){
    const track=Array.from({length:meta.samples},(_,row)=>pose(col,row));
    assert.deepEqual(track[0],track.at(-1));
    let reversals=0;
    for(let i=1;i<track.length;i++){
      const a=track[i-1],b=track[i];
      const d=Math.hypot(a.x-b.x,a.y-b.y);
      assert.ok(d<8*dt);
      assert.ok(Math.cos(a.angle-b.angle)>.95);
      if((a.flags^b.flags)&256){
        ++reversals;
        assert.equal(d,0);
        assert.equal((a.flags|b.flags)&255,0);
      }
    }
    if(track[0].flags&2048){
      assert.equal(reversals,0);
      ++sails;
    }else if(reversals===6){
      // A 121 m gap, accounting for the hull and approach to each ramp.
      const x=track.map(p=>p.x),y=track.map(p=>p.y);
      const delta=a=>Math.max(...a)-Math.min(...a);
      assert.equal(Math.hypot(delta(x),delta(y))+2*16.75,121);
      ++shuttles;
    }else{
      assert.equal(reversals,2);
      ++ferries;
    }
  }
  assert.deepEqual([ferries,shuttles,sails],[3,1,3]);
});

test('island service follows Toronto season and sailboats stay in port during storms',()=>{
  function active(date,kind){
    const model={date,weather:Weather.profile(kind)};
    const water=Lake.state(model);
    const [first,sample,mask,roughness]=harbourState(model,water,meta.marinePeriod,meta);
    assert.equal(sample,0);
    assert.equal(roughness,water.roughness);
    let count=0;
    for(let col=first;col<meta.actors;col++)if(!(pose(col,0).flags&mask))count++;
    return count;
  }
  assert.equal(active('2026-04-14','clear'),2);
  assert.equal(active('2026-04-15','clear'),7);
  assert.equal(active('2026-10-15','clear'),7);
  assert.equal(active('2026-10-16','clear'),2);
  for(const kind of ['thunder','hail','downpour','blizzard','wind']){
    assert.equal(active('2026-07-04',kind),4);
  }
});

test('Union Station can reveal the tracks and each carriage has one matching light patch',()=>{
  let shed=0;
  const trains=new Set(),lights=new Set();
  for(let i=0;i<meta.quads;i++){
    const role=bytes.readUInt16LE(stride*i+22);
    if(role===8&&i<meta.shadowCount)++shed;
    const col=role-32;
    if(i>=meta.railLightStart){
      assert.ok(!lights.has(col));
      lights.add(col);
    }else if(col>=meta.rail[0].first&&col<meta.marineFirst)trains.add(col);
  }
  assert.ok(shed>0);
  assert.equal(trains.size,meta.marineFirst-meta.rail[0].first);
  assert.deepEqual(lights,trains);
});
