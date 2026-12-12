// Run with node --test clock/test.cjs. No project dependencies.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const T=require('./solar.js');
const games=require('./data/games.json');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {gunzipSync}=require('node:zlib');
function at(date,hour,snow=false,starts=games[date]||[]){
  const day=T.day(date), t=T.atTime(day,hour);
  return {...T.model(t),...T.stadium(t,day,starts,snow)};
}
test('Toronto at 17:00 and winter sunset',()=>{
  const winter=at('2026-12-12',17), summer=at('2026-06-12',17);
  assert.equal(winter.name,'Blue hour');
  assert.ok(summer.alt>40&&summer.alt<41);
  assert.ok(winter.alt<-3&&winter.alt>-4);
  // Toronto table, Dec 12 2026. https://www.sunposition.com/suntables/TorontoRS.html
  assert.ok(Math.abs(T.day('2026-12-12').set-Date.parse('2026-12-12T16:40:43-05:00'))<60000);
  assert.ok(winter.winter>.7 && summer.winter===0);
});
test('both DST dates, including the spring gap and last hour',()=>{
  for(const [date,hours] of [['2027-03-14',23],['2027-11-07',25]]){
    const range=T.day(date);
    assert.equal(range.end-range.start,hours*3600000);
    assert.equal(T.civil(range.start).time,'00:00');
    for(let m=0;m<1440;m++){
      const t=T.atTime(range,m/60);
      const p=T.civil(t);
      assert.equal(p.date,date);
      assert.equal(Math.round(60*p.hour),hours===23&&m>=120&&m<180 ? 180 : m);
    }
    const jump=range.start+7200000;
    assert.ok(Math.abs(T.sun(jump).alt-T.sun(jump-1000).alt)<.005);
    assert.equal(T.model(jump).traffic,T.model(jump-1000).traffic);
  }
});
test('light and activity remain continuous through solstices, equinox, leap day and New Year',()=>{
  for(const d of ['2026-06-21','2026-12-21','2026-03-20','2028-02-29','2026-12-31']){
    const {start,end}=T.day(d);
    let p=T.model(start);
    for(let t=start+60000;t<=end;t+=60000){
      const q=T.model(t);
      assert.ok(Number.isFinite(q.alt)&&Math.abs(p.alt-q.alt)<.26);
      assert.ok(Math.abs(p.traffic-q.traffic)<.015);
      assert.ok(Math.abs(p.winter-q.winter)<.001);
      assert.ok(q.traffic>=0 && q.traffic<=1);
      p=q;
    }
  }
  assert.ok(at('2026-06-12',8).traffic>at('2026-06-13',8).traffic);
  assert.ok(at('2026-06-12',18).traffic>at('2026-06-12',3).traffic);
});
test('roof and crowd respond separately to scheduled starts, snow and winter',()=>{
  for(const [date,starts] of Object.entries(games)){
    for(const start of starts) assert.equal(T.civil(Date.parse(start)).date,date);
  }
  assert.equal(games['2027-08-19'],undefined); // Away from Rogers Centre.
  assert.equal(at('2026-06-12',10+50/60).aperture,.5);
  assert.equal(at('2026-06-12',12).aperture,1);
  assert.equal(at('2026-06-12',12,true).aperture,0);
  assert.equal(at('2026-06-12',22).aperture,1);
  assert.equal(at('2026-06-12',22,false,[]).aperture,0);
  assert.equal(at('2026-06-12',19).crowd,1);
  assert.equal(at('2026-06-12',23.5).aperture,0);
  assert.equal(at('2026-12-12',13).aperture,0);
  assert.equal(at('2026-04-01',18,false,['2026-04-01T22:00:00Z']).aperture,0);
  assert.equal(at('2029-08-10',14).aperture,1);
});
test('a doubleheader still gives exactly one roof cycle',()=>{
  const day=T.day('2027-06-01'), starts=['2027-06-01T17:00Z','2027-06-01T23:00Z'];
  let last=0,rises=0,falls=0;
  for(let t=day.start;t<day.end;t+=60000){
    const {aperture:x}=T.stadium(t,day,starts);
    if(last===0&&x>0)rises++;
    if(last===1&&x<1)falls++;
    assert.ok(Math.abs(last-x)<.051);
    last=x;
  }
  assert.deepEqual([rises,falls,last],[1,1,0]);
});
test('all 960 sparse frames are complete, ordered and on canvas',()=>{
  for(let part=0;part<12;part++){
    const bytes=gunzipSync(readFileSync(join(__dirname,'data','part-'+String(part).padStart(2,'0')+'.gz')));
    let k=0;
    for(let frame=0;frame<80;frame++){
      const n=bytes.readUInt32LE(k);k+=4;
      assert.ok(n>0 && k+n*10<=bytes.length);
      let index=0;
      for(let j=k;j<k+n;j++){
        const gap=bytes[j]+256*bytes[j+n]+65536*bytes[j+2*n];
        if(j>k && gap===0)assert.fail('duplicate pixel');
        index+=gap;
      }
      assert.ok(index<2320*1316);
      k+=10*n;
    }
    assert.equal(k,bytes.length);
  }
});
