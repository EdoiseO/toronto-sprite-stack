const {test}=require('node:test');
const assert=require('node:assert/strict');
const feed=require('./feed.js');
const now=Date.UTC(2026,11,12,18,15);
const sample=(code=0,extra={})=>({
  current_units:{
    time:'unixtime',interval:'seconds',temperature_2m:'°C',weather_code:'wmo code',
    precipitation:'mm',rain:'mm',showers:'mm',snowfall:'cm',cloud_cover:'%',
    wind_speed_10m:'km/h',wind_direction_10m:'°',wind_gusts_10m:'km/h',
    visibility:'m',snow_depth:'m'
  },
  current:{
    time:now/1000,interval:900,temperature_2m:-5.8,weather_code:code,
    precipitation:0,rain:0,showers:0,snowfall:0,cloud_cover:10,wind_speed_10m:15,
    wind_direction_10m:240,wind_gusts_10m:24,visibility:14000,snow_depth:.03,...extra
  }
});
const kind=(code,extra)=>feed.parse(sample(code,extra),now).kind;

test('model weather codes choose a supported visual',()=>{
  const groups={clear:[0,1],partly:[2],overcast:[3],fog:[45,48],drizzle:[51,53,55],
    rain:[61,63,80,81],freezing:[56,57,66,67],downpour:[65,82],flurries:[71,77,85],
    snow:[73],blizzard:[75,86],thunder:[95,97],hail:[96,99]};
  for(const [name,codes] of Object.entries(groups)){
    for(const code of codes)assert.equal(kind(code),name);
  }
});
test('intensity, mixed precipitation, gusts and visibility affect the illustration',()=>{
  assert.equal(kind(71,{snowfall:.125}),'snow');
  assert.equal(kind(71,{snowfall:.5}),'blizzard');
  assert.equal(kind(71,{snowfall:.5,interval:3600}),'snow');
  assert.equal(kind(85,{wind_gusts_10m:60}),'blizzard');
  assert.equal(kind(61,{rain:.15,snowfall:.12}),'mix');
  assert.equal(kind(63,{rain:1,showers:.9}),'downpour');
  assert.equal(kind(95,{rain:3}),'thunder');
  assert.equal(kind(67,{rain:3,snowfall:.1}),'freezing');
  assert.equal(kind(2,{wind_speed_10m:36}),'wind');
  assert.equal(kind(3,{visibility:800}),'fog');
  assert.equal(kind(0,{visibility:4000}),'haze');
  assert.equal(kind(0,{snow_depth:.12}),'clear');
});
test('weather observations keep Toronto-independent UTC time and metric units',()=>{
  assert.deepEqual(feed.parse(sample(),now),{kind:'clear',temperature:-5.8,time:now,
    wind:15,direction:240,gust:24,cloud:.1,visibility:14000,depth:.03});
  assert.equal(feed.parse(sample(0,{snow_depth:null}),now).depth,null);
  assert.equal(feed.parse(sample(0,{snow_depth:0}),now).depth,0);
});
test('stale, future, missing, unsupported and invalid observations fail closed',()=>{
  for(const t of [now+feed.maxAge+1,now-6*60000])assert.throws(()=>feed.parse(sample(),t));
  const bad=sample();
  bad.current_units.temperature_2m='°F';
  for(const data of [null,{},bad,sample(12),sample(null),sample(0,{interval:0}),
    sample(0,{cloud_cover:102}),sample(0,{rain:-1}),sample(0,{wind_direction_10m:361}),
    sample(0,{visibility:null}),sample(0,{snow_depth:NaN}),sample(0,{temperature_2m:'cold'})]){
    assert.throws(()=>feed.parse(data,now));
  }
});
test('read forwards cancellation to a fixed Toronto request and propagates server errors',async t=>{
  const controller=new AbortController();
  const mocked=t.mock.method(globalThis,'fetch',async (url,options)=>{
    const target=new URL(url);
    assert.equal(target.origin,'https://api.open-meteo.com');
    assert.equal(target.searchParams.get('latitude'),'43.6426');
    assert.equal(target.searchParams.get('longitude'),'-79.3871');
    assert.equal(options.signal,controller.signal);
    assert.equal(options.credentials,'omit');
    assert.equal(options.referrerPolicy,'no-referrer');
    return {ok:true,json:async()=>sample(73,{time:Math.floor(Date.now()/1000)})};
  });
  assert.equal((await feed.read(controller.signal)).kind,'snow');
  mocked.mock.mockImplementation(async()=>({ok:false,status:429}));
  await assert.rejects(feed.read(controller.signal),/429/);
});
const Weather=require('./weather.js');
test('presets have a matching model class, and precipitation closes the roof',()=>{
  for(const [name,config] of Object.entries(Weather.presets)){
    const p=Weather.profile(name);
    assert.ok(config.name);
    if(p.rain||p.snow||p.hail||p.cover)assert.equal(p.closed,true);
  }
  assert.equal(Weather.profile('clear').closed,false);
  const dry=feed.parse(sample(0,{temperature_2m:22,snow_depth:0,wind_direction_10m:0}),now);
  assert.ok(Weather.profile('clear',dry).wind<0);
  assert.ok(Weather.profile('clear',{...dry,direction:180}).wind>0);
  assert.equal(Weather.profile('clear',{...dry,depth:.08}).cover,1);
  assert.equal(Weather.profile('clear',{...dry,temperature:2}).closed,true);
});
test('dry confirmation uses independent model times and enough daylight',()=>{
  const gate=Weather.roofGate(), day={set:now+7200000};
  const dry=feed.parse(sample(0,{temperature_2m:22,snow_depth:0}),now);
  const wet={...dry,kind:'rain'};
  assert.equal(gate(dry,now,day),false);
  assert.equal(gate(wet,now,day),true);
  const clear1={...dry,time:now+900000}, clear2={...dry,time:now+1800000};
  assert.equal(gate(clear1,clear1.time,day),true);
  assert.equal(gate(clear1,clear2.time,day),true);
  assert.equal(gate(clear2,clear2.time,day),false);
  assert.equal(gate(wet,now,day),true);
  assert.equal(gate(clear1,clear1.time,day),true);
  assert.equal(gate(clear2,clear2.time,{set:clear2.time+3599999}),true);
});

test('a dry reading from before a long outage cannot reopen the dome',()=>{
  const gate=Weather.roofGate(), day={set:now+9*3600000};
  const dry=feed.parse(sample(0,{temperature_2m:22,snow_depth:0}),now);
  const check=(minutes,kind='clear')=>{
    const time=now+minutes*60000;
    return gate({...dry,time,kind},time,day);
  };
  assert.equal(check(0,'thunder'),true);
  assert.equal(check(15),true);
  assert.equal(check(120),true);
  assert.equal(check(135),false);
});

test('road motion slows smoothly with wet, snowy and icy conditions',()=>{
  const speed=name=>Weather.profile(name).roadSpeed;
  assert.equal(speed('clear'),1);
  for(const kind of Object.keys(Weather.presets)){
    assert.ok(speed(kind)>=.55&&speed(kind)<=1,kind);
  }
  for(const group of [['clear','drizzle','rain','downpour','hail','freezing'],
                       ['clear','flurries','snow','blizzard']]){
    for(let i=1;i<group.length;i++)assert.ok(speed(group[i])<speed(group[i-1]),group[i]);
  }
  const live=feed.parse(sample(0,{temperature_2m:-1,snow_depth:.08}),now);
  assert.ok(Weather.profile('clear',live).roadSpeed<1);
});

test('the weather tour covers all 18 presets, including the thaw back to clear',()=>{
  const {dwell,sequence,profile,cycle}=Weather;
  assert.equal(dwell*sequence.length,54000);
  assert.deepEqual([...sequence].sort(),Object.keys(Weather.presets).sort());
  for(const [i,kind] of sequence.entries()){
    const start=i*dwell,previous=profile(sequence.at(i-1)),target=profile(kind);
    assert.deepEqual(cycle(start,null,true),target);
    assert.deepEqual(cycle(start+1000),target);
    const a=cycle(start),mid=cycle(start+380);
    assert.equal(a.kind,kind);
    assert.equal(a.closed,target.closed);
    for(const key of Object.keys(target)){
      if(typeof target[key]!=='number')continue;
      assert.equal(a[key],previous[key],kind+' '+key);
      assert.ok(Math.abs(mid[key]-(target[key]+previous[key])/2)<1e-8);
    }
    assert.deepEqual(cycle(start+54000),a);
  }
  const rain=profile('rain');
  assert.equal(cycle(0,rain).wet,rain.wet);
  assert.equal(cycle(54000,rain).cover,1);
  assert.equal(cycle(55000,rain).cover,0);
});
