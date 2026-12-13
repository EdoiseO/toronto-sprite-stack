const {test}=require('node:test');
const assert=require('node:assert/strict');
const bookmarks=require('./bookmarks.js');
const {presets}=require('./weather.js');
const {civil}=require('./solar.js');
const scene={kind:'blizzard',time:Date.parse('2026-11-01T05:30Z')};
function memory(initial){
  let data=initial;
  return ()=>({getItem:()=>data,setItem:(_,value)=>{data=value}});
}

test('bookmarks distinguish repeated minutes, weather and reloads',()=>{
  const storage=memory(),first=bookmarks(presets,storage);
  const later={...scene,time:scene.time+3600000};
  const clear={...scene,kind:'clear'};
  assert.equal(civil(scene.time).time,civil(later.time).time);
  assert.notEqual(civil(scene.time).zone,civil(later.time).zone);
  for(const x of [scene,scene,clear,later])first.save(x);
  const next=bookmarks(presets,storage);
  assert.deepEqual(next.items,[later,clear,scene]);
  next.remove(scene);
  first.refresh();
  assert.deepEqual(first.items,[later,clear]);
});
test('invalid dates, live feeds and unrecognized presets cannot be recalled',()=>{
  const bad=[null,{}, {...scene,time:0},{...scene,kind:'now'},{...scene,kind:'constructor'}];
  const list=bookmarks(presets,memory(JSON.stringify([...bad,scene])));
  for(const x of bad)list.save(x);
  assert.deepEqual(list.items,[scene]);
  const recovered=bookmarks(presets,memory('{'));
  recovered.save(scene);
  assert.ok(recovered.has(scene));
});
test('unavailable or full storage keeps the current tab usable',()=>{
  const fail=()=>{throw Error('Denied')};
  for(const storage of [fail,()=>({getItem:()=>null,setItem:fail})]){
    const list=bookmarks(presets,storage);
    list.save(scene);
    list.refresh();
    assert.equal(list.persistent,false);
    assert.ok(list.has(scene));
    list.remove(scene);
    assert.deepEqual(list.items,[]);
  }
});

test('scene links preserve a pose and the actual minute without activating services',()=>{
  const list=bookmarks(presets,memory());
  for(const gap of [0,3600000]){
    const saved={...scene,time:scene.time+gap,view:'city',place:'Queens Quay West',
      level:'high',ice:'drift',pose:[81,-322,218,-17.24,39,784]};
    const href=list.link(saved);
    assert.match(href,/^#city\?at=/);
    assert.deepEqual(list.fromLink(href),saved);
  }
  assert.deepEqual(list.fromLink('#arena?at=2026-12-17T00:40Z'),{
    view:'arena',time:Date.parse('2026-12-17T00:40Z'),kind:'clear',level:'auto',ice:'auto'});
  const base='#water?at=2026-05-26T00:00Z';
  for(const bad of ['#water', '#water?at=2026-02-31T01:00Z','#constructor?at=2026-11-01T05:30Z',
    base+'&sky=now',base+'&pose=0,0,0,0,0,0',base+'&pose=0,0,0,0,40,Infinity',
    base+'&ice=wrong',base+'&level=flood','https://invalid.example/'+base]){
    assert.equal(list.fromLink(bad),undefined);
  }
  assert.equal(list.items.length,0);
});
