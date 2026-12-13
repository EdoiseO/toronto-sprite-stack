const {test}=require('node:test');
const assert=require('node:assert/strict');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {gunzipSync}=require('node:zlib');
const R=require('./rail.js'),T=require('./solar.js');
const data=require('./data/union.json'),meta=require('./data/orbit.json');
const schedule=R.timetable(data), day='2026-12-13';
const row=schedule(day).today.find(r=>r.number==='1014'&&r.lane===0);

test('all three services have scheduled calls, including a prior service day',()=>{
  assert.deepEqual(R.coverage(data,day),['regional','airport','via']);
  assert.deepEqual(R.coverage(data,'2026-06-12'),[]);
  assert.equal(T.civil(row.at).time,'11:15');
  assert.equal(row.terminal,'Aldershot');
  assert.equal(row.id,'20261213-LW-1014');
  const late=schedule(day).today.find(r=>r.id==='20261212-4040');
  assert.equal(T.civil(late.at).time,'00:07');
  assert.equal(late.inbound,true);
  assert.ok(schedule('2026-12-12').near.some(r=>r.at===late.at));
});

test('day boundaries and GTFS calls stay in Toronto across daylight saving',()=>{
  for(const agency of R.agencies){
    const a=data[agency];
    for(const [day,pattern] of Object.entries(a.dates)){
      assert.ok(day>=a.first&&day<=a.last);
      const {start,end}=T.day(day);
      let last=-1;
      for(const [sec,lane,side,arr,num,terminal] of a.patterns[pattern]){
        assert.ok(sec>=last&&start+sec*1000<end);
        assert.ok(meta.rail[lane]&&Math.abs(side)===1&&[0,1].includes(arr));
        assert.ok(num&&terminal);
        last=sec;
      }
    }
  }
});

test('the scheduled model brakes into Union and keeps going under the shed',()=>{
  const track=meta.rail[0], calls=[row];
  const [from,to]=R.windowFor(row,track);
  const frame=ms=>R.active(meta.rail,calls,ms).frames[0];
  assert.equal(frame(row.at-141000),0);
  assert.equal(frame(row.at+17000),0);
  assert.ok(frame(from)>0&&frame(from)<frame(row.at-7000));
  assert.ok(frame(row.at-7000)<frame(row.at));
  assert.equal(frame(row.at),121);
  assert.equal(frame(to),121);
  const out={...row,inbound:false};
  assert.equal(R.active(meta.rail,[out],row.at).frames[0],-121);
  assert.equal(R.active(meta.rail,[{...row,cancelled:true}],row.at).frames[0],0);
  for(const t of [-1,0,1,31,63.9,64,334]){
    const all=R.showcase(meta.rail,t+64);
    assert.ok(all.every(x=>Number.isFinite(x)&&Math.abs(x)<241));
  }
});

test('an estimate needs the exact trip, valid age and a plausible Union stop time',()=>{
  const now=row.at-300000;
  const adjust=(item,at=now,id=row.id)=>R.adjusted([row],{regional:{at,trips:{[id]:item}}},now)[0];
  assert.equal(adjust({arrival:{delay:68}}).at,row.at+68000);
  assert.equal(adjust({arrival:{time:row.at/1000+7}}).at,row.at+7000);
  assert.equal(adjust({arrival:{delay:7201}}),row);
  assert.equal(adjust({departure:{delay:55}}),row);
  assert.equal(adjust({arrival:{delay:65}},now-121000),row);
  assert.equal(adjust({arrival:{delay:65}},now,'missing'),row);
  assert.equal(adjust({cancelled:true}).cancelled,true);
  assert.equal(row.at,row.scheduled);
});

test('all trains have continuous physical carriages on both sides of their platforms',()=>{
  const gz=gunzipSync(readFileSync(join(__dirname,'data','orbit.gz')));
  const poses=new Int16Array(gz.buffer,gz.byteOffset+meta.quads*28,meta.samples*meta.actors*4);
  const paths=R.centres(meta,poses);
  assert.equal(paths.length,4);
  for(const [lane,path] of paths.entries()){
    const [x,y]=path[120];
    assert.ok(Math.abs(x-[553,538,302,531][lane])<1.8&&y<-175);
    const a=meta.rail[lane].first,b=meta.rail[lane+1]?.first??meta.marineFirst;
    assert.equal(b-a,[7,7,3,6][lane]);
    let prev;
    for(let col=a;col<b;col++){
      const off=(120*meta.actors+col)*4;
      assert.equal(poses[off+3]&512,0);
      if(prev){
        const spacing=Math.hypot(poses[off]-prev[0],poses[off+1]-prev[1])/8;
        assert.ok(spacing>22&&spacing<26);
      }
      prev=poses.slice(off,off+2);
    }
    for(let i=1;i<path.length;i++){
      const [x0,y0]=path[i-1];
      assert.ok(Math.hypot(path[i][0]-x0,path[i][1]-y0)<=meta.rail[lane].stride+.21);
    }
    assert.ok(R.follow(path,-121).every(Number.isFinite));
    assert.equal(R.follow(path,0),null);
  }
});

test('watch follows the selected estimate even with another departure closer to the station',()=>{
  const watch={...row,estimated:true,at:row.at+125000};
  const other={...row,at:watch.at-42000};
  const at=watch.at-44000;
  const {frames,selected}=R.active(meta.rail,[row,other],at,watch);
  assert.equal(selected[watch.lane],watch);
  assert.equal(frames[0],R.active(meta.rail,[watch],at).frames[0]);
  assert.notEqual(frames[0],R.active(meta.rail,[other],at).frames[0]);
  assert.deepEqual(R.active(meta.rail,[other],at,{...watch,cancelled:true}).selected,[other]);
});
