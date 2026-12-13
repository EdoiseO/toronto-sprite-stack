const {test}=require('node:test');
const assert=require('node:assert/strict');
const Toronto=require('./solar.js');
const Weather=require('./weather.js');
const Lake=require('./lake.js');

function city(kind='clear',date='2026-06-12',report=null){
  const weather=Weather.profile(kind,report);
  return {...Toronto.model(Date.parse(date+'T16:00:00Z')),weather};
}

test('wind, rain, hail and snow drive distinct water states',()=>{
  const sample=kind=>Lake.state(city(kind));
  for(const kind of Object.keys(Weather.presets)){
    const s=sample(kind);
    assert.ok(s.roughness>=0&&s.roughness<=1);
    assert.ok(s.ice>=0&&s.ice<.5);
    assert.ok(s.level>=-.55&&s.level<=.65);
  }
  const roughness=['clear','drizzle','rain','downpour','thunder'].map(k=>sample(k).roughness);
  assert.ok(roughness.every((r,i)=>!i||r>roughness[i-1]));
  assert.equal(sample('hail').ice,0);
  assert.ok(sample('snow').ice>0);
  assert.ok(sample('freezing').ice>0);
  assert.ok(sample('wind').roughness>sample('clear').roughness);
});

test('water level and ice controls are independent of each other and the sky',()=>{
  for(const kind of ['rain','hail','clear','snow','thunder']){
    const scene=city(kind);
    const original=JSON.stringify(scene);
    for(const [ice,amount] of [['frozen',1],['open',0],['drift',.53]]){
      const samples=['low','normal','high'].map(level=>Lake.state(scene,{level,ice}));
      const [low,normal,high]=samples;
      assert.equal(normal.level,0);
      assert.ok(low.level<0&&high.level>0);
      assert.ok(samples.every(s=>s.ice===amount&&s.roughness===normal.roughness));
    }
    assert.deepEqual(Lake.state(scene),Lake.state(scene,{level:'auto',ice:'auto'}));
    assert.deepEqual(Lake.state(scene),Lake.state(scene,{level:'constructor',ice:'__proto__'}));
    assert.equal(JSON.stringify(scene),original);
  }
});

test('direction follows the wind in world space even when it blows directly at the camera',()=>{
  const reading=(direction,wind=42)=>({
    wind,gust:wind,direction,cloud:.1,depth:0,temperature:-22,visibility:4000
  });
  const water=(dir,speed)=>Lake.state(city('clear','2028-02-29',reading(dir,speed)));
  const south=water(180),north=water(0),west=water(270),east=water(90);
  assert.ok(south.direction[1]<-.99&&north.direction[1]>.99);
  assert.ok(west.direction[0]>.99&&east.direction[0]<-.99);
  assert.ok(south.level>west.level&&east.level>north.level);
  assert.equal(west.roughness,south.roughness);
  assert.ok(water(0,4).roughness<north.roughness);
  assert.ok(south.ice>0&&south.ice<.5);
});

test('annual lake cycle is continuous through Toronto New Year and leap day',()=>{
  const level=date=>Lake.state(city('clear',date)).level;
  assert.ok(level('2028-06-10')>level('2028-12-10'));
  for(const [a,b] of [['2027-12-31','2028-01-01'],['2028-02-28','2028-02-29'],
                      ['2028-02-29','2028-03-01'],['2028-12-31','2029-01-01']]){
    assert.ok(Math.abs(level(a)-level(b))<.005);
  }
});

test('rain alters the impact shader without forcing high water or frozen cover',()=>{
  const report={wind:8,gust:14,direction:300,cloud:1,temperature:6,visibility:4000,depth:0};
  const scene=kind=>city(kind,'2026-10-05',report);
  const clear=Lake.state(scene('clear'));
  const uniforms={},set=(key,...values)=>{uniforms[key]=values};
  const lake=Lake.bind({
    getUniformLocation:(_,key)=>key,
    uniform1i:set,uniform4f:set,uniform3fv:set
  },{},5);
  const draw=kind=>lake.draw(scene(kind),10.5,{pxPerMetre:1.2},[0,.8,.6]);
  const rain=draw('rain');
  assert.equal(clear.level,rain.level);
  assert.deepEqual(uniforms.lakeWater,[rain.level,0,.5,0]);
  assert.deepEqual(uniforms.lakeWind,[10.5,rain.roughness,...rain.direction]);
  assert.deepEqual(uniforms.lakeReflection,[5]);
  const hail=draw('hail');
  assert.deepEqual(uniforms.lakeWater,[clear.level,0,.3,1]);
  assert.ok(hail.roughness>rain.roughness);
});

test('lake-wide observations meet seasonal means continuously across their last December',()=>{
  const year=Lake.chart('2019-06-15');
  assert.ok(year.recorded);
  assert.equal(year.year,2019);assert.equal(year.month,5);
  assert.equal(year.levels[year.month],75.91);
  assert.equal(Lake.season('2012-12-15',12),74.28);
  assert.equal(Lake.season('2019-06-15',12),75.91);
  assert.equal(Lake.season('2026-06-15',12),75.162);
  assert.equal(Lake.chart('2026-01-01').recorded,false);
  assert.equal(Lake.chart('2099-12-31').levels.length,12);
  for(const [a,b] of [['2007-01-31','2007-02-01'],['2012-02-29','2012-03-01'],
    ['2019-04-30','2019-05-01'],['2025-12-31','2026-01-01'],['2026-01-14','2026-01-15']]){
    assert.ok(Math.abs(Lake.season(a,24)-Lake.season(b,0))<1e-8,a);
  }
  for(const key of ['clear','wind','thunder']){
    assert.equal(Lake.state(city(key,'2019-06-15')).level,.65);
    assert.equal(Lake.state(city(key,'2019-06-15'),{level:'normal'}).level,0);
    assert.ok(Lake.state(city(key,'2012-12-15')).level<-.34);
  }
});
