// Public, date-scoped home scoreboards. Never use the viewer's local date
// or the visitor's array index to identify a Toronto game.
const Scores=(()=>{
  const T=typeof module!=='undefined'?require('./solar.js'):Toronto;
  const leagues=['NHL','NBA','MLB'];
  const supported=row=>leagues.includes(row?.league);
  const key=row=>[row.league,row.date,row.league==='MLB'?row.id:row.code].join(':');
  const minute=60000;
  const publicHost='https://toronto-railway-lands-clock.edoisephillip2.chatgpt.site';
  function url(league,date){
    if(!leagues.includes(league)||!/^\d{4}-\d\d-\d\d$/.test(date))throw Error('Invalid scoreboard');
    // A Worker build serves its own scores. Independent static exports can
    // use the same public read-only endpoint. Local files opt in explicitly.
    const prefix=typeof document!=='undefined'&&document.querySelector('meta[name=score-api]')?.content;
    return (prefix||publicHost+'/api/scores')+'/'+league+'/'+date;
  }
  function parse(league,date,data){
    if(data?.league!==league||data.date!==date||!leagues.includes(league)||
       !Array.isArray(data.games))throw Error('Mismatched scoreboard');
    return data.games.map(game=>{
      const {start,code,name,id,report}=game;
      if(game.league!==league||game.date!==date||!Number.isFinite(start)||T.civil(start).date!==date||
         !/^[A-Z]{2,4}$/.test(code)||code==='TOR'||typeof name!=='string'||name.length>100||
         (league==='MLB'&&!Number.isInteger(id))||!Number.isFinite(report?.at)||
         !['Scheduled','Live','Final','Delayed','Suspended','Postponed','Canceled'].includes(report.label)||
         (report.score!==''&&!/^\d{1,3}–\d{1,3}$/.test(report.score))||
         (report.label==='Final'&&!report.score))throw Error('Invalid home game');
      const row={league,date,start,code,name,id};
      return {...row,report:{key:key(row),label:report.label,score:report.score,at:report.at,
        active:report.label==='Live',final:report.label==='Final',detail:report.detail||''}};
    });
  }
  async function read(league,date,signal){
    const r=await fetch(url(league,date),{credentials:'omit',referrerPolicy:'no-referrer',
      cache:'no-store',signal});
    if(!r.ok)throw Error(league+' unavailable');
    return parse(league,date,await r.json());
  }
  function current(report,now){
    if(!report)return null;
    if(report.final||report.label==='Canceled'||report.label==='Postponed')return report;
    const ttl=report.label==='Scheduled'?31*minute:report.active?2*minute:3*minute;
    if(now>=report.at-30000&&now-report.at<ttl)return report;
    if(report.score)return {...report,label:'Last score',active:false,stale:true,detail:''};
    return null;
  }
  function interval(games,now){
    if(!games.length)return 60*minute;
    return Math.min(...games.map(({report,start})=>{
      if(report.final||['Canceled','Postponed'].includes(report.label))return Infinity;
      if(report.active)return 30000;
      if(report.label==='Delayed'||report.label==='Suspended')return 2*minute;
      // Poll slowly in the morning, then accelerate near the scheduled start.
      return Math.min(30*minute,Math.max(30000,start-now-10*minute));
    }));
  }
  function tracker(changed,load=read){
    const reports=new Map(),days=new Map();
    const lookup=(row,now=Date.now())=>current(reports.get(key(row)),now);
    const entry=(league,date)=>days.get(league+':'+date);
    function cancel(){
      for(const d of days.values())if(d.request){
        d.request.abort();d.request=null;d.next=0;
      }
    }
    async function check(league,date,force=false,expected=false){
      const k=league+':'+date,now=Date.now();
      let d=days.get(k);
      if(!d){d={next:0,failures:0};days.set(k,d)}
      if(d.request||(!force&&now<d.next))return;
      const request=d.request=new AbortController();
      const timeout=setTimeout(()=>request.abort(),10000);
      let games=[];
      try{
        const loaded=await load(league,date,request.signal);
        if(d.request!==request)return;
        if(request.signal.aborted)throw Error('Timed out');
        games=loaded;
        for(const {report} of games){
          const prev=reports.get(report.key);
          // Never downgrade a confirmed final to an earlier state.
          if(!prev||report.at>=prev.at&&(!prev.final||report.final))reports.set(report.key,report);
        }
        d.at=Date.now();d.failures=0;
        const fresh=games.map(g=>({...g,report:reports.get(g.report.key)}));
        d.next=d.at+(!games.length&&expected?minute:interval(fresh,d.at));
      }catch{
        if(d.request!==request)return;
        d.failures++;
        d.next=Date.now()+Math.min(5*minute,30000*2**Math.min(d.failures-1,4));
      }finally{
        clearTimeout(timeout);
        if(d.request===request){
          d.request=null;
          changed(games);
        }
      }
    }
    return {check,lookup,entry,cancel};
  }
  return {leagues,supported,key,parse,url,read,current,tracker,interval};
})();
if(typeof module!=='undefined')module.exports=Scores;
