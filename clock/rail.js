// Arrival and departure times come from GTFS. The routes, speeds and platform
// dwell are a miniature reconstruction, independent of the 60 s road reel.
const Rail=(()=>{
  const T=typeof module!=='undefined'?require('./solar.js'):Toronto;
  const agencies=['regional','airport','via'];
  const names=['Regional','Airport','VIA Rail'];
  const sampleDate='2026-12-13';
  const order=(a,b)=>a.at-b.at||a.lane-b.lane;
  function rows(data,date){
    const start=T.day(date).start, result=[];
    for(const agency of agencies){
      const feed=data[agency];
      for(const [sec,lane,side,inbound,number,terminal,line,suffix,offset] of feed.patterns[feed.dates[date]]||[]){
        let id='';
        if(suffix){
          const serviceDay=new Date(Date.parse(date)+offset*86400000).toISOString().slice(0,10);
          id=serviceDay.replaceAll('-','')+'-'+suffix;
        }
        const at=start+sec*1000;
        result.push({agency,number,line,terminal,id,at,scheduled:at,lane,side,inbound:!!inbound});
      }
    }
    return result.sort(order);
  }
  function timetable(data){
    const cache=new Map();
    return date=>{
      if(!cache.has(date)){
        if(cache.size>=6)cache.delete(cache.keys().next().value);
        const {start,end}=T.day(date);
        const today=rows(data,date);
        const yesterday=rows(data,T.civil(start-1).date).filter(r=>r.at>=start-7200000);
        const tomorrow=rows(data,T.civil(end).date).filter(r=>r.at<end+7200000);
        cache.set(date,{today,near:yesterday.concat(today,tomorrow)});
      }
      return cache.get(date);
    };
  }
  function coverage(data,date){
    return agencies.filter(k=>data[k].first<=date&&data[k].last>=date);
  }
  function fresh(feed,now){
    return Number.isFinite(feed?.at)&&feed.at>now-120000&&feed.at<=now+30000;
  }
  function adjusted(rows,updates,now){
    if(!updates)return rows;
    return rows.map(r=>{
      const u=updates[r.agency];
      if(!r.id||!fresh(u,now))return r;
      const change=u.trips?.[r.id];
      if(!change)return r;
      if(change.cancelled===true)return {...r,cancelled:true};
      const stop=change[r.inbound?'arrival':'departure'];
      const at=Number.isSafeInteger(stop?.time)?stop.time*1000:
        Number.isSafeInteger(stop?.delay)?r.scheduled+stop.delay*1000:NaN;
      return Math.abs(at-r.scheduled)<=7200000?{...r,at,estimated:true}:r;
    }).sort(order);
  }
  function speed(lane){return lane===2?17:lane===3?15:14}
  // Ease over 20 s from standstill. The same function runs backwards into
  // an arrival so the model is stationary at the scheduled instant.
  const distance=(lane,t)=>speed(lane)*(t<20?t*t/40:t-10);
  function duration(row,track){
    const edge=row.side<0?track.west:track.east;
    return (edge-track.length/2-4)/speed(row.lane)+10;
  }
  function windowFor(row,track){
    const span=duration(row,track)*1000;
    return row.inbound?[row.at-span,row.at+5500]:[row.at-5500,row.at+span];
  }
  // Positive means headlights face east (west for the VIA locomotive).
  // Zero hides the train. Both endpoints leave a row for interpolation.
  function sample(lane,track,metres,direction){
    const frame=121+metres/track.stride;
    return frame>=1&&frame<241?frame*direction*(lane===3?-1:1):0;
  }
  function active(tracks,calls,now,watch){
    const frames=[0,0,0,0], selected=[];
    for(const row of calls){
      if(row.at>now+140000)break;
      if(row.cancelled||row.at<now-140000)continue;
      const {lane,side,inbound}=row,track=tracks[lane];
      const elapsed=(now-row.at)*(inbound?-1:1)/1000;
      if(elapsed < -16)continue;
      const metres=distance(lane,Math.max(0,elapsed));
      if(metres>(side<0?track.west:track.east)+track.length/2)continue;
      const prev=selected[lane];
      if(prev&&Math.abs(now-prev.at)<=Math.abs(now-row.at))continue;
      selected[lane]=row;
      frames[lane]=sample(lane,track,side*metres,inbound?-side:side);
    }
    // The selected call can carry an estimate or come from a different
    // service-day cache. Give its own timing priority over nearby traffic.
    if(watch&&!watch.cancelled){
      const {lane}=watch;
      const focus=active(tracks,[watch],now);
      if(focus.frames[lane]){
        selected[lane]=watch;
        frames[lane]=focus.frames[lane];
      }
    }
    return {frames,selected};
  }
  function showcase(tracks,seconds){
    return tracks.map((track,lane)=>{
      const side=lane===1?1:-1;
      const t=(seconds+[16,0,39,8][lane])%64-32;
      const travelled=Math.max(0,Math.abs(t)-3.5)*4.75;
      const metres=distance(lane,travelled);
      return sample(lane,track,side*metres,t<0?-side:side);
    });
  }
  // Copy only the centre car coordinates before the large upload buffer is
  // released. A following camera uses the very samples sent to the renderer.
  function centres(meta,poses){
    return meta.rail.map(({first},k)=>{
      const last=meta.rail[k+1]?.first??meta.marineFirst;
      return Array.from({length:meta.samples},(_,j)=>{
        const p=(j*meta.actors+Math.floor((first+last)/2))*4;
        const q=p-((last-first)%2?0:4);
        return [(poses[p]+poses[q])/16,(poses[p+1]+poses[q+1])/16];
      });
    });
  }
  function follow(path,frame){
    const r=Math.abs(frame)-1,j=Math.floor(r),u=r-j;
    if(!path?.[j]||!path[j+1])return null;
    const [x,y]=path[j].map((p,i)=>p+(path[j+1][i]-p)*u);
    return [x,y,22,196,64,390];
  }
  return {rows,timetable,coverage,fresh,adjusted,windowFor,active,showcase,centres,follow,
    sampleDate,agencies,names};
})();
if(typeof module!=='undefined')module.exports=Rail;

function railControls(data,tracks,ride,stop,refresh){
  const $=key=>document.getElementById(key),schedule=Rail.timetable(data);
  const dialog=$('timetable'),list=$('trainList'),when=$('trainDate');
  const filter=$('trainLine'),direction=$('trainDirection'),note=$('trainNote');
  const clock=ms=>Toronto.civil(ms).time;
  const phrase=r=>(r.inbound?'from ':'to ')+r.terminal;
  const label=r=>clock(r.at)+(r.estimated?' est. ':' ')+phrase(r);
  let current,day,loop,watch,updates,reportKey,trainRows,available,latest;
  $('revealTracks').onchange=refresh;
  let request=null,offered;
  $('transitNotice').textContent=data.notice;
  const coverage=Rail.agencies.map(k=>data[k]);
  when.min=coverage.map(f=>f.first).sort()[0];
  when.max=coverage.map(f=>f.last).sort().at(-1);
  const sample=when.min<=Rail.sampleDate&&Rail.sampleDate<=when.max?Rail.sampleDate:data.regional.first;
  // Optional same-origin service. No key or request is embedded in a file build.
  const delays=$('checkTrain'),report=$('trainReport');
  delays.hidden=!document.querySelector('meta[name="rail-updates"]');
  // A browse session can outlast a feed even with the clock on a manual
  // date. Expire each service on its own timestamp, even with motion paused.
  let expiry,checked;
  function setReports(source,now){
    clearTimeout(expiry);
    const valid=['regional','airport'].filter(k=>Rail.fresh(source?.[k],now));
    updates=valid.length?Object.fromEntries(valid.map(k=>[k,source[k]])):null;
    if(updates){
      report.textContent='Checked '+clock(checked)+' · '+valid.length+' of 2 feeds available. Estimates expire after two minutes.';
      const next=Math.min(...Object.values(updates).map(u=>u.at+120000));
      expiry=setTimeout(expire,Math.max(1,next-now));
    }else report.textContent=source?'Estimates expired. Showing scheduled times.':
      'No fresh estimate available. Showing scheduled times.';
    reportKey=null;refresh();
    if(dialog.open){
      const top=list.scrollTop;
      browse();
      list.scrollTop=top;
    }
  }
  function expire(){
    const now=Date.now();
    if(updates&&Object.values(updates).some(u=>!Rail.fresh(u,now)))setReports(updates,now);
  }
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)expire()});
  delays.onclick=async()=>{
    if(request)return;
    request=new AbortController();
    const timeout=setTimeout(()=>request?.abort(),8000);
    delays.disabled=true;report.hidden=false;report.textContent='Checking Union Station…';
    try{
      const r=await fetch('./union-updates.json',{signal:request.signal,credentials:'omit',
        cache:'no-store',mode:'same-origin',redirect:'error'});
      if(!r.ok)throw Error();
      const json=await r.json();
      checked=Date.now();
      if(!['regional','airport'].some(k=>Rail.fresh(json?.[k],checked)))throw Error();
      setReports(json,checked);
    }catch{
      setReports(null,Date.now());
    }finally{clearTimeout(timeout);request=null;delays.disabled=false}
  };
  dialog.addEventListener('close',()=>request?.abort());
  function inLoop(){return loop??!available?.length}
  function select(r){
    if(r.cancelled)return;
    loop=undefined;
    ride(r,Rail.windowFor(r,tracks[r.lane]));
    dialog.close();
  }
  function browse(){
    const d=when.value;
    if(!d||!when.validity.valid)return;
    const now=Date.now();
    const rows=Rail.adjusted(schedule(d).today,updates,now).filter(r=>
      (!filter.value||r.agency===filter.value)&&(!direction.value||r.inbound===(direction.value==='in')));
    list.replaceChildren();
    const services=Rail.coverage(data,d);
    const missing=Rail.agencies.filter(k=>!services.includes(k)).map(k=>Rail.names[Rail.agencies.indexOf(k)]);
    $('trainDates').textContent=(rows.length?rows.length+' calls':'No calls')+' · '+d+
      (missing.length?' · No schedule for '+missing.join(', '):' · All three timetables');
    if(!rows.length)list.textContent='Try another date or service.';
    let first;
    const fragment=document.createDocumentFragment();
    for(const r of rows){
      const li=document.createElement('li'),btn=document.createElement('button');
      const title=document.createElement('b'),details=document.createElement('span'),time=document.createElement('time');
      time.textContent=clock(r.at);time.dateTime=new Date(r.at).toISOString();
      title.textContent=(r.inbound?'From ':'To ')+r.terminal;
      details.className='meta';
      details.textContent=r.line+' · '+r.number+(r.cancelled?' · Cancelled':r.estimated?' · Estimated, scheduled '+clock(r.scheduled):'');
      btn.dataset.service=r.agency;btn.disabled=!!r.cancelled;
      btn.append(time,title,details);li.append(btn);fragment.append(li);
      btn.onclick=()=>select(r);
      if(!first&&d===day&&r.at>=current&&!r.cancelled)first=li;
    }
    list.append(fragment);
    list.scrollTop=first?first.offsetTop-list.offsetTop:0;
    $('trainLoop').setAttribute('aria-pressed',String(inLoop()));
    $('trainLoop').textContent=inLoop()?'Stop loop':'Train loop';
    if(first)first.classList.add('nextTrain');
  }
  $('trains').onclick=()=>{
    when.value=day>=when.min&&day<=when.max?day:sample;
    dialog.showModal();
    browse();
  };
  $('trainToday').onclick=()=>{when.value=Toronto.civil(Date.now()).date;browse()};
  $('trainToday').disabled=Toronto.civil(Date.now()).date<when.min||Toronto.civil(Date.now()).date>when.max;
  $('trainSample').onclick=()=>{when.value=sample;filter.value=direction.value='';browse()};
  when.onchange=filter.onchange=direction.onchange=browse;
  $('trainLoop').onclick=()=>{loop=!inLoop();stop();dialog.close();refresh()};
  $('watchTrain').onclick=()=>{
    if(watch)stop();
    else if(offered)select(offered);
    else $('trains').click();
  };
  function update(date,at,kind,selected){
    if(day!==date&&loop===false)loop=undefined;
    day=date;current=at;watch=selected;
    available=Rail.coverage(data,date);
    expire();
    const key=date+'/'+kind;
    if(key!==reportKey){
      reportKey=key;
      const near=schedule(day).near;
      trainRows=kind==='live'?Rail.adjusted(near,updates,Date.now()):near;
    }
  }
  function draw(m,view,now,seconds){
    if(!tracks)return;
    m.cutaway=view==='rail'&&$('revealTracks').checked;
    const demo=!watch&&inLoop();
    const run=demo?null:Rail.active(tracks,trainRows,now,watch);
    m.trains=demo?Rail.showcase(tracks,seconds):run.frames;
    $('trainStrip').hidden=view!=='rail';
    if(view!=='rail')return;
    offered=watch||run?.selected.find(Boolean)||trainRows.find(r=>r.at>=now&&!r.cancelled);
    const next=demo?'Train loop · Illustrative':offered?
      (watch?'Replay · ':offered.estimated?'Estimate · ':'Scheduled · ')+label(offered):
      available.length?'No more trains today':'No schedule · Choose a day';
    if(latest!==next){
      latest=next;
      if(offered&&!demo){
        const state=document.createElement('span');
        state.textContent=next.slice(0,next.indexOf(' · ')+3);
        note.replaceChildren(state,label(offered));
      }else note.textContent=next;
      $('watchTrain').textContent=watch?'Stop':offered&&!demo?'Watch':'Times';
      $('trains').title=next+' · Open timetable';
    }
    if(demo)offered=null;
  }
  return {update,draw};
}
