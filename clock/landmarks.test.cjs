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
  const terrace=Landmarks.signs().find(([name])=>name.startsWith('TD Terrace'));
  const wellington=Landmarks.signs().find(([name])=>name.startsWith('RBC Centre'));
  const sites=[...Landmarks.sites,entry,terrace,wellington].map(([,point])=>point);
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
    assert.equal(pins.length,study?64:53);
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

test('TD Terrace has four painted displays on the right faces, separate from the TD Bank Tower',()=>{
  const {vertices,solid}=Landmarks.geometry();
  const angle=16*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
  const centres=[];
  // Each opaque green panel is two triangles. Read its opposite corners.
  for(let i=0;i<solid*9;i+=54){
    if(vertices[i+6]!==1||Math.round(vertices[i+4]*255)!==159||
       Math.round(vertices[i+3]*255)!==21||Math.round(vertices[i+5]*255)!==71)continue;
    const mid=a=>(vertices[i+a]+vertices[i+18+a])/2;
    const x=mid(0)-202,y=mid(1)+289;
    centres.push([c*x-s*y,s*x+c*y,mid(2)].map(x=>Math.round(x*10)/10||0));
  }
  assert.deepEqual(centres,[[-20,23.5,216.5],[-20,-23.5,216.5],[29.5,0,204],[-31.5,0,216.5]]);
  const poi=Landmarks.signs().filter(([name])=>name.startsWith('TD Terrace'));
  assert.equal(poi.length,1);
  assert.ok(Camera.valid(poi[0][2]));
});

test('RBC Centre shields follow four tower faces and the recessed podium on Simcoe',()=>{
  const angle=16*Math.PI/180,c=Math.cos(angle),s=Math.sin(angle);
  for(const study of [false,true]){
    const {vertices:v,solid}=Landmarks.geometry(study);
    const panels=[];
    for(let i=0;i<solid*9;i+=54){
      const rgb=k=>Math.round(v[i+3+k]*255);
      if(v[i+6]!==1||rgb(0)!==17||rgb(1)!==76||rgb(2)!==164||v[i+20]-v[i+2]<4)continue;
      const x=(v[i]+v[i+18])/2-102,y=(v[i+1]+v[i+19])/2+335;
      const dx=v[i+9]-v[i],dy=v[i+10]-v[i+1];
      panels.push([c*x-s*y,s*x+c*y,v[i+20],c*dx-s*dy,s*dx+c*dy].map(x=>Math.round(x*100)/100||0));
    }
    // Centres, top edges and signed horizontal axes. The last one faces east
    // like the blade, but is recessed eleven metres under the tower.
    assert.deepEqual(panels,study?[]:[
      [-18,29.4,178,6.4,0],[8,-29.4,178,-6.4,0],[25.4,-21,180.5,0,-6],
      [-25.4,21,177.5,0,6],[14.4,-32.75,34.7,0,-3.6]
    ]);
    const pins=Landmarks.signs(study).filter(([name])=>name.startsWith('RBC Centre'));
    assert.equal(pins.length,study?0:1);
  }
});

test('every office sign clears the steps and its backing reaches the exported wall',()=>{
  const data=gunzipSync(readFileSync(join(__dirname,'data/orbit.gz')));
  const q=new Int16Array(data.buffer,data.byteOffset,meta.quads*14);
  const walls=[];
  // The two sign-bearing offices west of York use axis-aligned city cells.
  for(let i=0;i<q.length;i+=14){
    if(q[i+11]!==26 || q[i]/8>250 || !(q[i+5]||q[i+8]))continue;
    const a=[0,1,2].map(k=>q[i+k]/8);
    const b=a.map((x,k)=>x+(q[i+k+3]+q[i+k+6])/8);
    const axis=a[0]===b[0]?0:1;
    assert.equal(a[axis],b[axis]);
    walls.push({axis,plane:a[axis],lo:a.map((x,k)=>Math.min(x,b[k])),hi:a.map((x,k)=>Math.max(x,b[k]))});
  }
  const {vertices:v,solid}=Landmarks.geometry();
  let count=0;
  for(let i=0;i<solid*9;i+=54){
    const rgb=[3,4,5].map(k=>Math.round(v[i+k]*255)).join();
    const h=v[i+20]-v[i+2];
    if(v[i+6]!==1 || h<4 || !['21,159,71','17,76,164'].includes(rgb))continue;
    count++;
    const dx=v[i+9]-v[i],dy=v[i+10]-v[i+1],w=Math.hypot(dx,dy);
    const normal=[-dy/w,dx/w];
    // Cast rays inward across each lit panel, including both ends and
    // the top and bottom. A negative distance means the glass hides it.
    const near=walls.filter(({lo,hi})=>lo[2]<v[i+20]&&hi[2]>v[i+2]&&
      (lo[0]<146)===(v[i]<146));
    for(let a=0;a<=32;a++)for(let b=0;b<=12;b++){
      const p=[v[i]+dx*a/32,v[i+1]+dy*a/32,v[i+2]+.01+(h-.02)*b/12];
      let depth=Infinity;
      for(const {axis,plane,lo,hi} of near){
        if(p[2]<lo[2]||p[2]>hi[2])continue;
        const d=(p[axis]-plane)/normal[axis],j=1-axis;
        const along=p[j]-d*normal[j];
        if(along>=lo[j]&&along<=hi[j])depth=Math.min(depth,d);
      }
      assert.ok(depth>.04&&depth<=2.82,`Sign ${count} at ${p} has ${depth} m clearance`);
    }
  }
  assert.equal(count,9);
});
