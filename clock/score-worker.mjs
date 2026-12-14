// The browser never needs a league API key, a credential or a CORS proxy.
// Only this allowlist of Toronto home fixtures can cross the site boundary.
const leagues=['NHL','NBA','MLB'];
const localDate=new Intl.DateTimeFormat('en-CA',{
  timeZone:'America/Toronto',year:'numeric',month:'2-digit',day:'2-digit'
});
const endpoints={NHL:'hockey/nhl',NBA:'basketball/nba'};
const aliases={
  NHL:{LA:'LAK',NJ:'NJD',SJ:'SJS',TB:'TBL',UTAH:'UTA'},
  NBA:{GS:'GSW',NY:'NYK',SA:'SAS',UTAH:'UTA',NO:'NOP',WSH:'WAS'}
};
export function url(league,date,backup=false){
  if(!leagues.includes(league)||!/^\d{4}-\d\d-\d\d$/.test(date))throw Error('Invalid scoreboard');
  if(!backup&&league==='NHL')return 'https://api-web.nhle.com/v1/score/'+date;
  if(league==='MLB')return 'https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141&hydrate=team,linescore&date='+date;
  return 'https://site.api.espn.com/apis/site/v2/sports/'+endpoints[league]+'/scoreboard?dates='+date.replaceAll('-','');
}
function result(state,away,home,at,detail=''){
  const active=state==='Live',final=state==='Final';
  // Pre-game feeds can include two placeholder zeroes. In a game 0 is real.
  const valid=n=>/^\d{1,3}$/.test(String(n))&&Number.isInteger(+n);
  const score=(active||final||state==='Delayed'||state==='Suspended')&&valid(away)&&valid(home)?
    Number(away)+'–'+Number(home):'';
  if(final&&!score)throw Error('Incomplete final score');
  return {active,final,at,label:state,score,detail};
}
function interruption(text){
  if(/postpon/i.test(text))return 'Postponed';
  if(/cancel/i.test(text))return 'Canceled';
  if(/suspend/i.test(text))return 'Suspended';
  if(/delay/i.test(text))return 'Delayed';
}
function baseball(game,now){
  const status=game.status,desc=status?.detailedState;
  if(!desc)throw Error('Missing MLB status');
  const state=interruption(desc)||(
    /^(Final|Game Over|Completed Early)/i.test(desc)||status.abstractGameState==='Final'?'Final':
    status.abstractGameState==='Live'||desc==='In Progress'||desc==='Manager Challenge'||desc==='Umpire Review'?'Live':'Scheduled');
  const line=game.linescore;
  const detail=state==='Live'&&line?.currentInning?
    [line.inningHalf,line.currentInningOrdinal||line.currentInning].filter(Boolean).join(' '):'';
  return result(state,game.teams.away?.score,game.teams.home.score,now,detail);
}
function arena(league,event,competition,away,home,now){
  const status=competition.status||event.status,type=status?.type;
  if(!type)throw Error('Missing arena status');
  const state=interruption([type.name,type.description,type.detail].join(' '))||(
    type.completed===true||type.name==='STATUS_FINAL'?'Final':
    type.state==='in'?'Live':'Scheduled');
  const period=status.period,regulation=league==='NHL'?3:4;
  let detail='';
  if(state==='Live'&&Number.isInteger(period)&&period>0){
    detail=period<=regulation?(league==='NHL'?'P':'Q')+period:
      league==='NHL'&&period===5?'SO':period===regulation+1?'OT':(period-regulation)+'OT';
    if(type.name==='STATUS_HALFTIME')detail='Half';
    if(type.name==='STATUS_END_PERIOD')detail='End '+detail;
  }
  if(state==='Final')detail=type.shortDetail?.match(/\/(\d*OT|SO)$/i)?.[1]||'';
  return result(state,away.score,home.score,now,detail);
}
// A day can contain two baseball games against the same visitor. Each
// gamePk has its own report. Only the actual Toronto home venue qualifies.
export function parse(league,date,data,now){
  const games=[];
  function add(row,report){
    if(!Number.isFinite(row.start)||localDate.format(row.start)!==date||
        !/^[A-Z]{2,4}$/.test(row.code)||row.code==='TOR')return;
    if(typeof row.name!=='string'||!row.name.trim()||row.name.length>100)return;
    games.push({...row,league,date,report});
  }
  if(league==='MLB'){
    if(!Array.isArray(data?.dates))throw Error('Missing MLB schedule');
    for(const day of data.dates)for(const game of day.games||[]){
      const away=game.teams?.away?.team;
      if(game.teams?.home?.team?.id!==141||!Number.isInteger(game.gamePk)||
         (game.venue?.id&&game.venue.id!==14)||!away)continue;
      add({id:game.gamePk,start:Date.parse(game.gameDate),name:away.name,code:away.abbreviation},
        baseball(game,now));
    }
  }else if(league==='NHL'&&Array.isArray(data?.games)){
    for(const game of data.games){
      const {homeTeam:home,awayTeam:away,periodDescriptor:period}=game;
      if(!away||home?.abbrev!=='TOR'||game.neutralSite||
         (game.venue?.default&&game.venue.default!=='Scotiabank Arena'))continue;
      const state={FUT:'Scheduled',PRE:'Scheduled',LIVE:'Live',CRIT:'Live',OFF:'Final',
        FINAL:'Final',OVER:'Final',PPD:'Postponed',SUSP:'Suspended',CNCL:'Canceled',
        DELAYED:'Delayed'}[game.gameState];
      if(!state)throw Error('Unknown NHL status');
      const end=game.gameOutcome?.lastPeriodType||period?.periodType;
      const detail=state==='Live'&&period?.number?
        (end==='SO'?'SO':period.number>=4?(period.number===4?'OT':(period.number-3)+'OT'):
          (game.clock?.inIntermission?'End P':'P')+period.number):
        state==='Final'&&['OT','SO'].includes(end)?end:'';
      const code=aliases.NHL[away.abbrev]||away.abbrev;
      const name=[away.placeName?.default,away.name?.default].filter(Boolean).join(' ')||code;
      add({start:Date.parse(game.startTimeUTC),name,code},result(state,away.score,home.score,now,detail));
    }
  }else{
    if(!endpoints[league]||!Array.isArray(data?.events))throw Error('Missing arena scoreboard');
    if(data.leagues?.length&&!data.leagues.some(x=>x.abbreviation===league))
      throw Error('Mismatched league');
    for(const event of data.events){
      const match=event.competitions?.[0],sides=match?.competitors;
      if(!Array.isArray(sides)||match.neutralSite||
          (match.venue?.fullName&&match.venue.fullName!=='Scotiabank Arena'))continue;
      const home=sides.find(s=>s.homeAway==='home'),away=sides.find(s=>s.homeAway==='away');
      if(home?.team?.abbreviation!=='TOR'||!away?.team)continue;
      const abbrev=away.team.abbreviation;
      add({start:Date.parse(match.date||event.date),name:away.team.displayName,
        code:aliases[league][abbrev]||abbrev},arena(league,event,match,away,home,now));
    }
  }
  return games;
}

async function load(league,date,backup=false){
  // A portable fetch works in both workerd and Node. Do not follow any
  // redirect away from the fixed score providers, or pass viewer headers.
  const controller=new AbortController();
  const timer=setTimeout(()=>controller.abort(),league==='NHL'?4000:7500);
  let response,data;
  try{
    response=await fetch(url(league,date,backup),{
      headers:{Accept:'application/json'},redirect:'manual',signal:controller.signal
    });
    if(!response.ok)throw Error('Provider HTTP '+response.status);
    data=await response.json();
  }finally{clearTimeout(timer)}
  const age=Number(response.headers.get('age'));
  const time=Date.now()-(Number.isFinite(age)&&age>0?age*1000:0);
  return parse(league,date,data,time);
}

const headers={'Access-Control-Allow-Origin':'*','X-Content-Type-Options':'nosniff'};
function error(status,message){
  return Response.json({error:message},{status,headers:{...headers,'Cache-Control':'no-store'}});
}
export default {
  async fetch(request,env,ctx){
    const {pathname,search}=new URL(request.url);
    if(!pathname.startsWith('/api/')){
      return env.ASSETS?env.ASSETS.fetch(request):new Response('Not found',{status:404});
    }
    if(request.method!=='GET')return error(405,'Use GET');
    const match=/^\/api\/scores\/(NHL|NBA|MLB)\/(\d{4}-\d{2}-\d{2})$/.exec(pathname);
    if(!match||search)return error(404,'Unknown scoreboard');
    const [,league,date]=match,start=Date.parse(date+'T00:00:00Z');
    if(!Number.isFinite(start)||new Date(start).toISOString().slice(0,10)!==date||
       date<'2025-01-01'||start>Date.now()+366*86400000)return error(400,'Invalid date');

    // Share a short-lived answer across tabs, including visitors who open at
    // the same time. Never cache provider errors or relay upstream headers.
    const cache=globalThis.caches?.default;
    const cached=await cache?.match(request.url).catch(()=>null);
    if(cached)return cached;
    let games,source=league==='NBA'?'ESPN':league;
    try{
      games=await load(league,date);
    }catch(e){
      console.warn('Score provider',league,e.name,e.message?.slice(0,90));
      if(league!=='NHL')return error(502,'Score feed unavailable');
      source='ESPN';
      try{games=await load(league,date,true)}
      catch(e){
        console.warn('Hockey backup',e.name,e.message?.slice(0,90));
        return error(502,'Score feed unavailable');
      }
    }
    const ttl=games.length&&games.every(g=>g.report.final)?300:games.length?15:45;
    const response=Response.json({league,date,source,games},{
      headers:{...headers,'Cache-Control':'public, max-age='+ttl}
    });
    if(cache&&ctx?.waitUntil)ctx.waitUntil(cache.put(request.url,response.clone()).catch(()=>{}));
    return response;
  }
};
