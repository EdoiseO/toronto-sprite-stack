const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {gzipSync}=require('node:zlib');
const {packetBytes,decode,reel}=require('./render.js');
const sample=gzipSync(Buffer.alloc(80*4));
const spec=()=>({url:'part.bin',size:sample.length});

test('hosted and offline packets yield the same 80 sprite frames',async t=>{
  const raw=readFileSync(join(__dirname,'data','part-00.gz'));
  const get=t.mock.method(globalThis,'fetch',async(url,options)=>{
    assert.equal(url,'part.bin');
    assert.equal(options.mode,'same-origin');
    assert.equal(options.redirect,'error');
    return new Response(raw);
  });
  const packet={...spec(),size:raw.length};
  const [hosted,offline]=await Promise.all([decode(packet),decode(raw.toString('base64'))]);
  assert.equal(hosted.length,80);
  for(let i=0;i<80;i++)assert.ok(Buffer.from(hosted[i]).equals(offline[i]));
  await packetBytes(packet);
  assert.equal(get.mock.callCount(),1);
});

test('one retry after an interruption and concurrent requests share the result',async t=>{
  let count=0;
  t.mock.method(globalThis,'fetch',async()=>++count===1?new Response(null,{status:503}):new Response(sample));
  const packet=spec();
  const [a,b]=await Promise.all([packetBytes(packet),packetBytes(packet)]);
  assert.equal(count,2);assert.equal(a,b);
});

test('sign-in pages or truncated responses cannot poison the motion cache',async t=>{
  const get=t.mock.method(globalThis,'fetch',async()=>new Response('<html>sign in</html>'));
  const packet=spec();
  await assert.rejects(packetBytes(packet),/Invalid motion/);
  get.mock.mockImplementation(async()=>new Response(sample.subarray(0,-1)));
  await assert.rejects(packetBytes(packet),/Invalid motion/);
  get.mock.mockImplementation(async()=>new Response(sample));
  assert.equal((await packetBytes(packet)).length,packet.size);
});

test('slow or superseded motion reads do not disable the new scene',async t=>{
  let release,failed=false;
  const late=new Promise(resolve=>{release=resolve});
  t.mock.method(globalThis,'fetch',async url=>{
    if(url==='old.bin'){await late;throw Error('stale request')}
    return new Response(sample);
  });
  const ready=Promise.withResolvers();
  const frameAt=reel([{...spec(),url:'old.bin'},spec(),spec()],()=>{failed=true},ready.resolve);
  assert.equal(frameAt(0),null);
  assert.equal(frameAt(80),null);
  await ready.promise;
  assert.ok(frameAt(80) instanceof Uint8Array);
  release();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(failed,false);
  assert.ok(frameAt(85) instanceof Uint8Array);
});

test('large web maps retry a transient image failure once while offline assets decode once',async t=>{
  const {sceneImage}=require('./render.js');
  const old=globalThis.Image;
  t.after(()=>{if(old)globalThis.Image=old;else delete globalThis.Image});
  let count=0;
  globalThis.Image=class{
    async decode(){
      count++;
      if(count!==2)throw Error('decode failed');
    }
    removeAttribute(){this.src=''}
  };
  assert.equal((await sceneImage('map.png')).src,'map.png');
  assert.equal(count,2);
  await assert.rejects(sceneImage('data:image/png;base64,invalid'),/decode failed/);
  assert.equal(count,3);
  await assert.rejects(sceneImage('corrupt.png'),/decode failed/);
  assert.equal(count,5);
});
