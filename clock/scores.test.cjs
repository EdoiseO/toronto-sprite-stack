const {test,before}=require('node:test');
const assert=require('node:assert/strict');
const Scores=require('./scores.js'),Events=require('./events.js');
const date='2026-12-13',iso='2026-12-14T00:00:00Z',start=Date.parse(iso);
let service;
before(async()=>{service=await import('./score-worker.mjs')});
const hockey=(gameState='LIVE',extra={})=>({games:[{
  gameState,venue:{default:'Scotiabank Arena'},startTimeUTC:iso,
  homeTeam:{abbrev:'TOR',score:3},awayTeam:{abbrev:'ANA',name:{default:'Ducks'},score:4},
  periodDescriptor:{periodType:'REG',number:3},...extra
}]});
function basketball(name='STATUS_IN_PROGRESS',period=4){
  return {leagues:[{abbreviation:'NBA'}],events:[{competitions:[{
    date:iso,venue:{fullName:'Scotiabank Arena'},
    status:{period,type:{name,state:'in',completed:name==='STATUS_FINAL',shortDetail:'Final/OT'}},
    competitors:[{homeAway:'home',team:{abbreviation:'TOR'},score:'117'},
      {homeAway:'away',team:{abbreviation:'GS',displayName:'Golden State Warriors'},score:'111'}]
  }]}]};
}
function baseball(id=100,desc='In Progress'){
  return {gamePk:id,gameDate:iso,venue:{id:14},status:{detailedState:desc},
    teams:{home:{team:{id:141},score:0},away:{team:{abbreviation:'NYY',name:'New York Yankees'},score:0}},
    linescore:{currentInning:5,currentInningOrdinal:'5th',inningHalf:'Top'}};
}
function parse(league,body,at=start){
  return Scores.parse(league,date,{league,date,games:service.parse(league,date,body,at)});
}

test('NHL reports an actual final even when the preview clock is behind the game',()=>{
  for(const state of ['FUT','PRE'])assert.equal(parse('NHL',hockey(state))[0].report.score,'');
  for(const state of ['LIVE','CRIT']){
    const [game]=parse('NHL',hockey(state));
    assert.equal(game.date,'2026-12-13');
    assert.deepEqual([game.report.label,game.report.detail,game.report.score],['Live','P3','4–3']);
  }
  for(const state of ['OFF','FINAL']){
    const [game]=parse('NHL',hockey(state,{gameOutcome:{lastPeriodType:'SO'}}));
    assert.equal(Events.phase(game,start+600000,game.report).score,'4–3');
    assert.equal(game.report.detail,'SO');
    assert.equal(game.report.active,false);
    assert.equal(Scores.current(game.report,start+86400000).final,true);
    assert.equal(Scores.interval([game],start),Infinity);
  }
  assert.equal(parse('NHL',hockey('PPD'))[0].report.label,'Postponed');
  assert.throws(()=>parse('NHL',hockey('OFF',{homeTeam:{abbrev:'TOR'}})),/Incomplete/);
});

test('NBA uses homeAway, normalizes crest codes and handles OT, halftime and interruptions',()=>{
  for(const [status,detail] of [['STATUS_IN_PROGRESS','Q4'],['STATUS_HALFTIME','Half'],
    ['STATUS_END_PERIOD','End Q4'],['STATUS_FINAL','OT']]){
    const input=basketball(status);
    const [game]=parse('NBA',input);
    assert.deepEqual([game.code,game.report.score,game.report.detail],['GSW','111–117',detail]);
    input.events[0].competitions[0].competitors.reverse();
    assert.deepEqual(parse('NBA',input)[0],game);
  }
  assert.equal(parse('NBA',basketball(undefined,6))[0].report.detail,'2OT');
  assert.equal(parse('NBA',basketball('STATUS_POSTPONED'))[0].report.score,'');
  assert.throws(()=>parse('NHL',basketball()),/Mismatched/);
});

test('MLB keeps both games of a doubleheader and distinguishes real 0–0 from placeholder scores',()=>{
  const games=parse('MLB',{dates:[{games:[baseball(111),baseball(222,'Scheduled')]}]});
  assert.equal(games[0].report.detail,'Top 5th');
  assert.equal(games[0].report.score,'0–0');
  assert.equal(games[1].report.score,'');
  assert.notEqual(games[0].report.key,games[1].report.key);
  assert.equal(Scores.interval(games,start),30000);
  const delayed=parse('MLB',{dates:[{games:[baseball(111,'Suspended: Rain')]}]})[0].report;
  assert.equal(delayed.label,'Suspended');
  assert.equal(delayed.active,false);
  const canceled=parse('MLB',{dates:[{games:[baseball(111,'Cancelled')]}]})[0].report;
  assert.equal(canceled.label,'Canceled');
  assert.equal(canceled.score,'');
});

test('wrong-day, neutral, away and wrong-venue fixtures do not appear over Toronto',()=>{
  for(const props of [{startTimeUTC:'2026-12-14T21:00:00Z'},{neutralSite:true},
    {venue:{default:'Elsewhere'}},{homeTeam:{abbrev:'BOS'}}]){
    assert.deepEqual(parse('NHL',hockey('LIVE',props)),[]);
  }
  const away=basketball();
  away.events[0].competitions[0].competitors[0].team.abbreviation='NY';
  assert.deepEqual(parse('NBA',away),[]);
  assert.deepEqual(parse('MLB',{dates:[{games:[{...baseball(),venue:{id:123}}]}]}),[]);
  assert.throws(()=>Scores.parse('NBA',date,{league:'NHL',date,games:[]}));
  assert.throws(()=>Scores.url('AHL',date));
  assert.throws(()=>service.url('MLB','2026-12-13&teamId=100'));
});

test('new home dates are merged once, rescheduled in place and held until 06:00 Toronto',()=>{
  const games=parse('NHL',hockey('OFF')),rows=[];
  assert.equal(Events.merge(rows,games),true);
  const first=rows[0];
  assert.equal(Events.merge(rows,games),false);
  const moved=[{...games[0],start:start+3600000}];
  assert.equal(Events.merge(rows,moved),true);
  assert.equal(first,rows[0]);
  assert.equal(first.time,'20:00');
  assert.equal(Events.latest(rows,start).length,0);
  const after=Date.parse('2026-12-14T05:15:00Z');
  const lookup=()=>games[0].report;
  assert.deepEqual(Events.venues(rows,'2026-12-14',after,false,lookup),[first]);
  assert.deepEqual(Events.venues(rows,'2026-12-14',after+6*3600000,false,lookup),[]);
  assert.deepEqual(Events.venues(rows,'2026-12-14',after,false),[]);
});

test('one poll at a time, backoff, stale live indication, recovery and final protection',async t=>{
  let now=start,body=hockey(),calls=0,updates=0;
  t.mock.method(Date,'now',()=>now);
  const feed=Scores.tracker(()=>updates++,async()=>{
    calls++;
    if(!body)throw Error('offline');
    return parse('NHL',body,now);
  });
  const game=parse('NHL',body)[0];
  const check=force=>feed.check('NHL',date,force);
  await Promise.all([check(),check(),check(true)]);
  assert.equal(calls,1);
  assert.equal(feed.lookup(game).label,'Live');
  now+=29999;await check();assert.equal(calls,1);
  now++;body=null;await check();
  assert.equal(feed.entry('NHL',date).next,now+30000);
  now+=30000;await check();
  assert.equal(feed.entry('NHL',date).next,now+60000);
  now+=60000;
  assert.equal(feed.lookup(game).label,'Last score');
  assert.equal(feed.lookup(game).active,false);
  body=hockey('OFF');await check();
  assert.equal(feed.lookup(game).label,'Final');
  body=hockey('LIVE');now+=360000;await check();
  assert.equal(calls,4);
  await check(true);
  assert.equal(feed.lookup(game).label,'Final');
  assert.equal(updates,5);
  assert.equal(feed.entry('NHL',date).next,Infinity);
});

test('abort wins over a slow response, including after resuming the tab',async()=>{
  let finish,signal,events=0;
  const feed=Scores.tracker(()=>events++,async (league,date,token)=>{
    signal=token;
    await new Promise(resolve=>{finish=resolve});
    return parse('NHL',hockey('OFF'));
  });
  const a=feed.check('NHL',date);
  const old=finish;
  feed.cancel();
  assert.equal(signal.aborted,true);
  const b=feed.check('NHL',date);
  old();await a;
  assert.equal(events,0);
  finish();await b;
  assert.equal(events,1);
});

test('Worker restricts routes, strips credentials and returns a small public response',async t=>{
  const call=async(path,method='GET')=>service.default.fetch(new Request('https://site.invalid'+path,
    {method,headers:{Cookie:'session=private',Authorization:'test'}}),{});
  let count=0;
  t.mock.method(globalThis,'fetch',async (url,options)=>{
    count++;
    assert.equal(options.credentials,undefined);
    assert.equal(options.redirect,'manual');
    assert.deepEqual(options.headers,{Accept:'application/json'});
    assert.equal(url,'https://api-web.nhle.com/v1/score/'+date);
    return Response.json(hockey('OFF',{privateData:'never return this'}));
  });
  const path='/api/scores/NHL/'+date;
  assert.equal((await call(path,'POST')).status,405);
  assert.equal((await call('/api/scores/NHL/2026-02-31')).status,400);
  assert.equal((await call(path+'?url=example.org')).status,404);
  assert.equal((await call('/api/scores/unused/'+date)).status,404);
  assert.equal(count,0);
  const r=await call(path);
  assert.equal(r.status,200);
  assert.equal(r.headers.get('access-control-allow-origin'),'*');
  const wire=await r.json();
  assert.doesNotMatch(JSON.stringify(wire),/privateData|session/);
  assert.equal(Scores.parse('NHL',date,wire)[0].report.score,'4–3');
  assert.equal(count,1);
});

test('failed or malformed providers remain unavailable, with an independent hockey fallback',async t=>{
  const call=league=>service.default.fetch(new Request('https://site.invalid/api/scores/'+league+'/'+date),{});
  t.mock.method(globalThis,'fetch',async url=>{
    if(url.includes('hockey/nhl')){
      const input=basketball('STATUS_FINAL');
      input.leagues[0].abbreviation='NHL';
      return Response.json(input);
    }
    return new Response('unavailable',{status:503});
  });
  const reply=await call('NHL');
  assert.equal((await reply.json()).source,'ESPN');
  for(const league of ['NBA','MLB']){
    const r=await call(league);
    assert.equal(r.status,502);
    assert.equal(r.headers.get('cache-control'),'no-store');
  }
});
