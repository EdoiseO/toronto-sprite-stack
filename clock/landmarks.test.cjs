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
  assert.ok(Camera.valid([0,0,3,10,50,36]));
  assert.ok(!Camera.valid([0,0,3,10,50,35]));
});

test('solid landmarks precede the additive halos and all geometry stays at its survey site',()=>{
  const {vertices,solid,halo}=Landmarks.geometry();
  assert.equal(vertices.length,(solid+halo)*9);
  assert.equal(solid%6,0);
  assert.equal(halo%6,0);
  assert.ok(vertices.every(Number.isFinite));
  const entry=Landmarks.signs().find(([name])=>name==='CN Tower · Entrance');
  const sites=[...Landmarks.sites,entry].map(([,point])=>point);
  const illuminated=new Set();
  for(let i=0;i<vertices.length;i+=9){
    const [x,y,z]=vertices.subarray(i,i+3);
    const kind=vertices[i+6];
    assert.equal(kind>=20,i>=solid*9);
    const index=sites.findIndex(([cx,cy,top])=>Math.hypot(x-cx,y-cy)<54&&z<=top);
    assert.notEqual(index,-1);
    assert.ok(z>=-1);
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

test('Old City Hall keeps Toronto time through fractional hours and the spring clock change',()=>{
  const {clockHands}=require('./orbit.js');
  const Toronto=require('./solar.js');
  function check(iso,expected){
    const {hour}=Toronto.model(Date.parse(iso));
    const axes=clockHands(hour);
    assert.ok(axes.every((x,i)=>Math.abs(x-expected[i])<1e-6),iso);
  }
  // With the origin at top left, positive x is three and positive y is six.
  check('2026-06-09T04:00:00Z',[0,-1,0,-1]);
  check('2026-12-13T08:15:00Z',[Math.cos(Math.PI/24),Math.sin(Math.PI/24),1,0]);
  check('2026-03-08T06:30:00Z',[Math.SQRT1_2,-Math.SQRT1_2,0,1]);
  check('2026-03-08T07:00:00Z',[1,0,0,-1]);
});

test('the two City Halls and the Flatiron have distinct camera targets',()=>{
  const places=Places.entries(meta.anchors,{});
  for(const label of ['Toronto City Hall','Old City Hall','Gooderham']){
    const matches=places.filter(p=>p.name.startsWith(label));
    assert.equal(matches.length,1);
    const {pose,point}=matches[0];
    for(const aspect of [.45,1,16/9,2.3]){
      const b=Camera.basis(pose,aspect);
      for(const z of [0,point[2]]){
        const p=Camera.project(b,[point[0],point[1],z]);
        assert.ok(p.x>.4&&p.x<.6&&p.y>.05&&p.y<.95,label);
      }
    }
  }
});

test('every landmark and public artwork has one usable camera on phones and desktops',()=>{
  for(const study of [false,true]){
    const pins=Places.entries(meta.anchors,{},study);
    assert.equal(pins.length,study?64:51);
    assert.equal(new Set(pins.map(p=>p.name)).size,pins.length);
    for(const {name,pose,point} of pins){
      assert.ok(Camera.valid(pose),name);
      for(const aspect of [.46,1,16/9,2.35]){
        const {x,y}=Camera.project(Camera.basis(pose,aspect),point);
        assert.ok(x>.08&&x<.92&&y>.04&&y<.92,name);
      }
    }
  }
});

test('extra marquee panels are confined to the matching district study mesh',()=>{
  for(const study of [false,true]){
    const {vertices,solid,halo}=Landmarks.geometry(study);
    assert.ok(vertices.every(Number.isFinite));
    assert.equal(vertices.length,9*(solid+halo));
    let panels=0;
    for(let i=0;i<vertices.length;i+=9){
      const kind=vertices[i+6];
      assert.equal(kind>=20&&kind<32,i>=9*solid);
      if(kind>=32)panels++;
    }
    assert.equal(panels>0,study);
  }
});
