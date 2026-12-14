const {test}=require('node:test');
const assert=require('node:assert/strict');
const Camera=require('./camera.js'),Events=require('./events.js');
const sceneBookmarks=require('./bookmarks.js');
const data={opponents:require('./data/opponents.json'),nearby:require('./data/nearby.json')};
const rows=Events.fixtures(data);
const june=rows.find(r=>r.id===822803);

test('every view can turn a full circle without leaving the survey',()=>{
  for(const preset of Object.values(Camera.presets)){
    assert.ok(Camera.valid(preset));
    for(const aspect of [.48,.84,1,1.76,2.4,3]){
      for(let angle=-180;angle<=180;angle+=15){
        const p=preset.slice();p[3]=angle;
        const b=Camera.basis(p,aspect);
        for(const axis of [b.eye,b.up,b.across])assert.ok(Math.abs(Math.hypot(...axis)-1)<1e-8);
        assert.deepEqual(Camera.project(b,b.focus),{x:.5,y:.5});
        const {focus:f,up:u,across:r,eye:e,extent:[w,h]}=b;
        for(const i of [-.5,.5])for(const j of [-.5,.5]){
          const z=f[2]+j*h*u[2];
          const point=[0,1].map(k=>f[k]+i*w*r[k]+j*h*u[k]-z*e[k]/e[2]);
          assert.ok(point.every(a=>a>=-1984&&a<=2112));
        }
      }
    }
  }
});

test('camera flight takes the short path through north and bookmarks keep orientation',()=>{
  const a=Camera.presets.harbour.slice(),b=a.slice();a[3]=355;b[3]=5;
  assert.equal(Camera.fly(a,b,.5)[3],360);
  let value='[]';
  const marks=sceneBookmarks({clear:{}},()=>({getItem:()=>value,setItem:(k,v)=>{value=v}}));
  const item={kind:'clear',time:Date.parse('2026-12-13T16:00Z'),pose:a,view:'rail',level:'high',ice:'drift'};
  marks.save(item);marks.refresh();
  assert.equal(marks.items.length,1);assert.ok(marks.has(item));
  marks.save({...item,pose:[0,0,0,0,0,0]});
  marks.save({...item,view:'broken'});
  marks.save({...item,ice:'garbage'});
  assert.equal(marks.items.length,1);
  assert.equal(marks.has({...item,pose:b}),false);
});

test('game day, venue selection and a concert across from a game',()=>{
  assert.equal(june.time,'19:37');
  assert.equal(june.venue,'Rogers Centre');
  assert.equal(june.code,'NYY');
  const concert=rows.find(r=>r.date==='2027-02-12'&&r.league==='Concert');
  const overlap=Events.venues(rows,concert.date,concert.start+60000,true);
  assert.equal(overlap[0],concert);
  assert.equal(overlap[1].league,'NBA');
  assert.equal(Events.venues(rows,concert.date,concert.start+60000,false)[0].venue,'Scotiabank Arena');
  assert.equal(Events.phase(june,june.start-1).active,false);
  assert.deepEqual(Events.phase(june,june.start),{active:true,label:'Projected'});
  assert.equal(Events.phase(june,june.end).active,false);
});

test('only a fresh MLB response can say Live, and a final or postponement stops confetti',()=>{
  const game={gamePk:june.id,status:{detailedState:'In Progress'},
    teams:{home:{team:{id:141},score:6},away:{score:2}}};
  const input={dates:[{games:[game]}]};
  const report=Events.parse(input,june.id,june.start);
  assert.equal(Events.phase(june,june.start+1000,report).label,'Live');
  assert.equal(report.score,'2–6');
  assert.equal(Events.phase(june,june.start+121000,report).label,'Projected');
  for(const state of ['Final','Postponed','Delayed']){
    game.status.detailedState=state;
    assert.equal(Events.parse(input,june.id,june.start).active,false);
  }
  assert.throws(()=>Events.parse(input,0,june.start));
  assert.throws(()=>Events.parse({},june.id,june.start));
});

test('status lookup is explicit and sends no credentials',async t=>{
  const control=new AbortController();
  t.mock.method(globalThis,'fetch',async(url,params)=>{
    assert.match(url,/^https:\/\/statsapi\.mlb\.com\/.*date=2026-06-12$/);
    assert.equal(params.signal,control.signal);
    assert.equal(params.credentials,'omit');
    return new Response(null,{status:503});
  });
  await assert.rejects(Events.read(june,control.signal),/MLB unavailable/);
});

const Places=require('./places.js');
const Toronto=require('./solar.js');
const {anchors}=require('./data/orbit.json'),streets=require('./data/streets.json');

test('place and street jumps are bookmarkable and use the same survey as the renderer',()=>{
  const all=Places.entries(anchors,streets);
  assert.equal(new Set(all.map(p=>p.name)).size,all.length);
  assert.ok(all.filter(p=>p.segments).length>=123);
  assert.ok(all.filter(p=>!p.segments).length>=34);
  assert.equal(Places.coords(all.find(p=>p.name==='CN Tower').point),'43.642565,-79.387120');
  assert.deepEqual(all.find(p=>p.name==='Rogers Centre').pose.slice(0,2),anchors.stadium.slice(0,2));
  for(const name of ['Blue Jays Way','Spadina Avenue','Bathurst Street','Front Street West','Queens Quay East'])
    assert.ok(all.some(p=>p.name===name&&p.segments.length>=3));
  for(const {name,point,pose,segments} of all){
    assert.ok(Camera.valid(pose),name);
    assert.ok(point.every(Number.isFinite),name);
    for(const s of segments||[])assert.ok(s.length===5&&s.every(Number.isFinite),name);
    for(const aspect of [.85,1.76,2]){
      const b=Camera.basis(pose,aspect),p=Camera.project(b,point);
      assert.ok(p.x>0&&p.x<1&&p.y>0&&p.y<1,name+' '+JSON.stringify(p));
      assert.ok(Number.isFinite(Places.bearing(b)));
    }
  }
  assert.equal(Places.bearing(Camera.basis([0,0,0,0,30,900],1)),0);
});

test('lighting themes use the Toronto evening and do not repeat the 2026 calendar every year',()=>{
  const show=iso=>Toronto.model(Date.parse(iso)).lights;
  const christmas=show('2026-12-26T02:15Z');
  assert.equal(christmas.theme,'christmas');
  assert.deepEqual(christmas.palette,['#ff233f','#f6fcff','#ff233f','#21e990']);
  assert.equal(show('2026-12-26T06:15Z').theme,'christmas');
  assert.equal(show('2026-12-27T03:15Z').theme,'kwanzaa');
  assert.equal(show('2027-12-26T03:15Z').theme,'rose');
  assert.equal(show('2026-12-14T02:30Z').theme,'rainbow');
  assert.equal(show('2026-12-14T02:35Z').theme,'red');
  assert.equal(show('2026-12-14T03:00Z').show,1);
  assert.equal(show('2026-12-14T03:10Z').show,0);
  for(const day of ['2026-12-12','2026-12-13','2026-12-21','2026-12-25','2026-12-31'])
    assert.ok(Toronto.illumination(day,21.25).palette.every(hex=>/^#[a-f0-9]{6}$/.test(hex)));
});

test('the ten-minute harbour celebration is tied to local midnight, independently of playback speed',()=>{
  const ms=Date.parse('2027-01-01T05:00Z');
  for(const delta of [-1000,0,599999,600000]){
    const show=Toronto.model(ms+delta).lights;
    assert.equal(show.fireworks,delta>=0&&delta<600000);
    assert.equal(show.theme,'rainbow');
  }
  assert.equal(Toronto.model(Date.parse('2028-01-01T05:00Z')).lights.fireworks,false);
});


test('arena mosaics follow projected hockey and basketball windows only',()=>{
  const program=(date,hour)=>{
    const t=Toronto.atTime(Toronto.day(date),hour);
    return Events.arenaProgram(Events.venues(rows,date,t).map(row=>({row,state:Events.phase(row,t)})));
  };
  assert.equal(program('2026-12-13',18.99),0);
  assert.equal(program('2026-12-13',19),1);
  assert.equal(program('2026-12-13',22),0);
  assert.equal(program('2026-12-16',19.5),2);
  assert.equal(program('2026-12-16',22),0);
  assert.equal(program('2026-06-12',20),0);
});

test('arena concerts, both showtimes and Marlies stay at the arena',()=>{
  const shows=rows.filter(r=>r.date==='2026-12-29'&&r.league==='Concert');
  assert.deepEqual(shows.map(r=>r.time),['15:00','19:30']);
  for(const r of shows){
    assert.equal(r.park,false);assert.equal(r.venue,'Scotiabank Arena');
    assert.match(r.url,/events\/detail\/trans-siberian/);
    assert.equal(Events.venues(rows,r.date,r.start)[0],r);
  }
  const minor=rows.find(r=>r.league==='AHL');
  assert.equal(minor.title,'Belleville Senators at Toronto Marlies');
  assert.equal(Events.arenaProgram([{row:minor,state:{active:true}}]),0);
  const both=rows.filter(r=>r.date==='2027-02-19'&&r.league==='Concert');
  assert.deepEqual(both.map(r=>r.park).sort(),[false,true]);
  assert.equal(Events.venues(rows,both[0].date,both[0].start,true)[0].name,'Backstreet Boys');
});

test('event search can find earlier opponents and current concerts without knowing a date',()=>{
  const search=(term,venue='')=>Events.search(rows,'2026-12-13',venue,term);
  assert.equal(search('').earlier.length,0);
  assert.equal(search('Miami Marlins').earlier.length,3);
  assert.equal(search('Miami Marlins').later.length,0);
  assert.ok(search('MLB BAL').later.every(r=>r.code==='BAL'));
  assert.ok(search('MLB BAL').later.length>0);
  assert.equal(search('Raptors','Rogers Centre').later.length,0);
  assert.ok(search('Montreal NHL').earlier.length>0);
  assert.equal(search('Trans Siberian','Scotiabank Arena').later.length,2);
  assert.equal(search('concert','Rogers Centre').later.length,12);
  assert.equal(search('concert','Scotiabank Arena').later.length,6);
});

test('Harbour Lights keeps the red tower and dome clear of the centred window',()=>{
  const pose=Camera.presets.portfolio;
  assert.deepEqual(pose,[0,0,0,17.9558,34,2070]);
  for(const [width,left] of [[2320,0],[740,34]]){
    const b=Camera.basis(pose,width/1316,1);
    const foot=Camera.project(b,[0,0,0]),top=Camera.project(b,[0,0,553.33]);
    assert.ok(Math.abs(foot.x*width-(.188*2320-left))<.02);
    assert.ok(Math.abs(foot.y-.54)<1e-8);
    assert.ok(Math.abs(foot.x-top.x)<1e-8);
    assert.ok(top.y>.1 && top.y<.18);
    const dome=Camera.project(b,require('./data/orbit.json').anchors.stadium);
    assert.ok(dome.x>0 && dome.x<foot.x);
    if(width===2320)assert.ok(foot.x*1160<296);
  }
});

test('Harbour Lights projects the same ground positions during zoom, rotation and camera flights',()=>{
  for(const aspect of [.32,.46,.84,1.76,2.4,3,5]){
    for(const framing of [0,.25,.65,1])for(const pitch of [24,34,78]){
      for(let turn=-180;turn<180;turn+=30){
        const b=Camera.basis([1750,-1750,350,turn,pitch,2420],aspect,framing);
        for(const x of [0,.5,1])for(const y of [0,.5,1]){
          const point=Camera.ground(b,x,y),mark=Camera.project(b,point);
          assert.ok(point.every(v=>v>=-1984&&v<=2112));
          assert.ok(Math.abs(mark.x-x)+Math.abs(mark.y-y)<1e-9);
        }
      }
    }
  }
});

test('the team browser reaches both clubs for every game and ignores concerts',()=>{
  const clubs=Events.clubs(rows);
  assert.equal(clubs.length,94);
  assert.equal(new Set(clubs.map(c=>c.key)).size,clubs.length);
  for(const club of clubs){
    const {later,earlier}=Events.search(rows,'2026-12-13','',club.name);
    assert.ok([...later,...earlier].some(r=>r.league===club.league&&
      (r.code===club.code||(club.code==='TOR'&&r.home===club.name))),club.name);
  }
  assert.equal(Events.clubs(rows,'toronto').length,4);
  assert.equal(Events.clubs(rows,'montreal','NHL')[0].name,'Montréal Canadiens');
  assert.deepEqual(Events.clubs(rows,'trans siberian'),[]);
});
