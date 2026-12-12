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
