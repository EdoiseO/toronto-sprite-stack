const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {gunzipSync}=require('node:zlib');
const {join}=require('node:path');
const Landmarks=require('./landmarks.js');
const Camera=require('./camera.js');
const Places=require('./places.js');
const Weather=require('./weather.js');
const meta=require('./data/orbit.json');

test('five distinct sign cameras put the lit roofs and square in reach on phones and desktops',()=>{
  const places=Places.entries(meta.anchors,{});
  assert.equal(Landmarks.sites.length,5);
  for(const [name,point,pose] of Landmarks.sites){
    assert.equal(places.filter(p=>p.name===name).length,1);
    assert.ok(Camera.valid(pose),name);
    for(const ratio of [.46,1,16/9,2.35]){
      const b=Camera.basis(pose,ratio);
      const marker=Camera.project(b,point);
      assert.ok(marker.x>.4&&marker.x<.6&&marker.y>.08&&marker.y<.4,name);
    }
  }
  assert.ok(Camera.valid([0,0,3,10,50,92]));
  assert.ok(!Camera.valid([0,0,3,10,50,91]));
});

test('solid landmarks precede the additive halos and all geometry stays at its survey site',()=>{
  const {vertices,solid,halo}=Landmarks.geometry();
  assert.equal(vertices.length,(solid+halo)*9);
  assert.equal(solid%6,0);
  assert.equal(halo%6,0);
  assert.ok(vertices.every(Number.isFinite));
  const sites=Landmarks.sites.map(([,point])=>point);
  const illuminated=new Set();
  for(let i=0;i<vertices.length;i+=9){
    const [x,y,z]=vertices.subarray(i,i+3);
    const kind=vertices[i+6];
    assert.equal(kind>=20,i>=solid*9);
    const index=sites.findIndex(([cx,cy])=>Math.hypot(x-cx,y-cy)<54);
    assert.notEqual(index,-1);
    assert.ok(z<=sites[index][2]&&z>=-1);
    if(kind>=20)illuminated.add(index);
  }
  assert.equal(illuminated.size,sites.length);
});

test('the decoded mesh leaves the pond clear and preserves moving actors and unrelated towers',()=>{
  const packed=gunzipSync(readFileSync(join(__dirname,'data/orbit.gz')));
  const bytes=Uint8Array.from(packed);
  Landmarks.shape(bytes.buffer,meta.quads);
  const q=new Int16Array(bytes.buffer,0,meta.quads*14);
  const before=new Int16Array(packed.buffer,packed.byteOffset,meta.quads*14);
  const peaks=[0,0];
  for(let i=0;i<q.length;i+=14){
    const role=q[i+11],x=q[i]/8,y=q[i+1]/8;
    if(role===2||role===6){
      const u=.96126*(x-286)-.27564*(y+1090),v=.27564*(x-286)+.96126*(y+1090);
      assert.ok(!(u> -25&&u<27&&v>.5&&v<35.5),'object on the reflecting pool');
    }
    if(role===1&&q[i+2]!==before[i+2]){
      const td=Math.abs(x-676)<=29&&Math.abs(y+438)<=29;
      const canada=Math.abs(x+39)<=23&&Math.abs(y+1021)<=26;
      assert.ok(td||canada);
      const j=td?0:1;
      peaks[j]=Math.max(peaks[j],(q[i+2]+Math.max(0,q[i+5],q[i+8]))/8);
    }
    if(role!==1&&role!==2&&role!==6){
      for(let k=0;k<14;k++)if(q[i+k]!==before[i+k])assert.fail('changed an unrelated face');
    }
  }
  assert.ok(peaks[0]>=233&&peaks[0]<244);
  assert.ok(peaks[1]>=71&&peaks[1]<78);
  assert.ok(packed.subarray(meta.quads*28).equals(bytes.subarray(meta.quads*28)));
});

test('the weather light distinguishes solid green, solid red, flashing red and flashing white',()=>{
  for(const [code,kinds] of [
    [0,['clear','partly','settled']],
    [1,['overcast','fog','low']],
    [2,['drizzle','rain','thunder','downpour','hail','freezing']],
    [3,['mix','flurries','snow','blizzard']]
  ])for(const kind of kinds)assert.equal(Landmarks.weatherCode(Weather.profile(kind)),code,kind);
});

test('the temperature column requires consecutive observations, including across render passes',()=>{
  const trend=Landmarks.thermometer();
  const read=(minutes,temperature)=>trend({time:minutes*60000,temperature});
  assert.equal(read(0,10),0);
  assert.equal(read(15,10.25),0);
  assert.equal(read(30,11),1);
  assert.equal(read(30,11),1);
  assert.equal(read(45,9),-1);
  assert.equal(read(120,10),0);
  assert.equal(read(90,9),0);
  assert.equal(trend(null),0);
  assert.equal(read(105,12),0);
});
