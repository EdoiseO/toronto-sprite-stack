// Schedule and club directory. The full sheet is decoded once. Repeated list
// entries share the same small image instead of keeping a canvas per fixture.
function fixtureBrowser(rows,jump,refresh,feed,sync){
  const $=id=>document.getElementById(id);
  const dialog=$('fixtures'),list=$('eventList'),directory=$('clubList');
  const date=$('eventDate'),venue=$('venue'),query=$('eventSearch');
  const filters=$('leagueFilters'),options=$('boardOptions'),tabs=[$('seeSchedule'),$('seeScores'),$('seeTeams')];
  const resultsList=$('scoreList');
  const zone={timeZone:'America/Toronto'};
  const stamp=extra=>new Intl.DateTimeFormat('en-US',{...zone,...extra});
  const fullDate=stamp({day:'numeric',month:'short',year:'numeric'});
  const gameDate=stamp({weekday:'short',month:'short',day:'numeric'});
  const month=stamp({month:'short'}),day=stamp({day:'numeric'});
  const badges=new Map();
  let teams=false,results=false,settings=false,league='',selected=null,findTeam='',findEvent='';
  const atlas=eventCrests(()=>{
    badges.clear();
    if(dialog.open)render(true);
    refresh();
  });

  function el(tag,cls,copy){
    const node=document.createElement(tag);
    if(cls)node.className=cls;
    if(copy!=null)node.textContent=copy;
    return node;
  }
  function icon(name){
    const ns='http://www.w3.org/2000/svg';
    const svg=document.createElementNS(ns,'svg'),use=document.createElementNS(ns,'use');
    use.setAttribute('href','#i-'+name);
    svg.setAttribute('aria-hidden','true');
    svg.append(use);
    return svg;
  }
  function crest(key,large=false){
    const code=key.split(':')[1];
    if(!badges.has(key)){
      const canvas=el('canvas');
      canvas.width=canvas.height=54;
      const ctx=canvas.getContext('2d');
      if(!paintCrest(ctx,atlas,key,0,0,54)){
        const short=el('span','fallbackCode',code);
        short.setAttribute('aria-hidden','true');
        return short;
      }
      badges.set(key,{canvas,url:canvas.toDataURL()});
    }
    const art=badges.get(key);
    if(large){
      const mark=el('canvas','clubArt');
      mark.width=mark.height=54;
      mark.getContext('2d').drawImage(art.canvas,0,0);
      mark.setAttribute('aria-hidden','true');
      return mark;
    }
    const img=el('img','clubArt');
    img.alt='';img.src=art.url;img.draggable=false;
    return img;
  }
  function link(row){
    const a=el('a','eventLink');
    a.href=row.url;a.target='_blank';a.rel='noopener noreferrer';
    a.title=row.title+' · Official event details';
    a.setAttribute('aria-label',a.title+' (opens in a new tab)');
    a.append(icon('open'));
    return a;
  }
  function preview(row){
    const btn=el('button');
    btn.setAttribute('aria-label','Preview '+row.title+' · '+row.league+' · '+
      fullDate.format(row.start)+' · '+row.time+' · '+row.venue);
    btn.onclick=()=>jump(row);
    return btn;
  }
  // Update the text in place. Rebuilding the ticket on every score would
  // take focus from the user and redraw all the logos in a long list.
  const tickets=new Map();
  let featured=null,latest=[],pending;
  function bind(row,button,time,action){
    if(!Scores.supported(row))return;
    const status=el('span','gameState');
    status.hidden=true;
    time.querySelector('b').after(status);
    tickets.set(row,{button,time,status,action,label:button.getAttribute('aria-label')});
  }
  function targets(){
    if(teams||settings)return [];
    return results?latest:featured?[featured]:[];
  }
  function updateScores(changed=false){
    if(!dialog.open||teams||settings)return;
    const now=Date.now();
    if(changed||results&&Events.latest(rows,now).some((row,i)=>row!==latest[i])){
      render(true);return;
    }
    const online=navigator.onLine,automatic=$('autoScores').checked;
    let checked=0,loading=false,missing=false;
    for(const [row,{time,status,action,button,label}] of tickets){
      const report=feed.lookup(row,now);
      const day=feed.entry(row.league,row.date);
      const waiting=!!day?.request;
      const state=report&&report.label!=='Scheduled'?[report.label,report.detail].filter(Boolean).join(' · '):'';
      const text=state||(results?waiting?'Checking…':report?'Upcoming':online?'No score':'Offline':'');
      const number=report?.score||(results&&!report?'–':row.time);
      const value=time.querySelector('b');
      if(value.textContent!==number)value.textContent=number;
      if(status.textContent!==text)status.textContent=text;
      status.hidden=!text;
      time.classList.toggle('playing',!!report?.active);
      time.classList.toggle('finished',!!report?.final);
      time.classList.toggle('longScore',number.length>5);
      const recent=report?.active||row.start<=now;
      if(action)action.lastChild.textContent=recent?'View':'Preview';
      const heading=(recent?label.replace(/^Preview /,'View '):label);
      const accessible=[heading,text,report?.score].filter(Boolean).join(' · ');
      if(button.getAttribute('aria-label')!==accessible)button.setAttribute('aria-label',accessible);
      if(results){
        loading||=waiting;
        checked=Math.max(checked,day?.at||0);
        missing||=!report||report.stale||!!day?.failures;
      }
    }
    if(!results)return;
    $('scores').disabled=loading||!online;
    const note=!online?'Offline · Saved scores only':loading?'Checking scores…':
      !automatic?'Automatic updates off':missing?'Some scores unavailable':
      checked?'Updated '+Toronto.civil(checked).time+' Toronto time':'Waiting for scores';
    if($('scoreNote').textContent!==note)$('scoreNote').textContent=note;
  }
  function scoreList(){
    latest=Events.latest(rows,Date.now());
    resultsList.replaceChildren(...latest.map(row=>feature(row,true)));
    if(!latest.length)resultsList.append(el('li','noFixtures','No home games yet.'));
  }
  function feature(row,scoreOnly=false){
    const li=el('li','featured'),btn=preview(row);
    btn.className=row.code?'matchup':'concertHead';
    const top=el('span','ticketFace');
    const start=el('span','fixtureTime');
    start.append(el('small','leagueName',row.league),el('b','',row.time),
                 el('span','',gameDate.format(row.start)));
    if(row.code){
      for(const [code,name] of [[row.code,row.name],['TOR',row.home]]){
        const side=el('span','fixtureTeam');
        side.append(crest(row.league+':'+code,true),el('span','',name));
        top.append(side);
        if(code===row.code)top.append(start);
      }
    }else{
      const music=el('span','musicMark');
      music.append(icon('music'));
      top.append(music,el('b','artist',row.name),start);
    }
    const bottom=el('span','ticketStub'),cta=el('span','previewEvent','Preview');
    cta.prepend(icon('play'));
    bottom.append(icon('pin'),row.venue,cta);
    bind(row,btn,start,cta);
    btn.append(top);
    li.append(btn);
    if(!scoreOnly){btn.append(bottom);li.append(link(row))}
    return li;
  }
  function fixture(row){
    const li=el('li','eventRow'),btn=preview(row);
    const cal=el('span','fixtureCal');
    cal.append(el('small','',month.format(row.start)),el('b','',day.format(row.start)));
    const pair=el('span','fixturePair');
    if(row.code){
      for(const [code,name] of [[row.code,row.name],['TOR',row.home]]){
        const line=el('span','clubLine');
        line.append(crest(row.league+':'+code),el('span','',name));
        pair.append(line);
      }
    }else pair.append(icon('music'),el('span','',row.name));
    if(!row.code)pair.classList.add('musicLine');
    const info=el('span','fixtureMeta');
    info.append(el('b','',row.time),el('small','',row.league),el('span','venueName',row.venue));
    bind(row,btn,info);
    btn.append(cal,pair,info);
    li.append(btn,link(row));
    return li;
  }
  function reset(){
    query.value=league=findTeam=findEvent=venue.value='';
    selected=null;
    date.value=initialDate;
    render();query.focus();
  }
  function empty(container){
    const message=el(container===list?'li':'div','noFixtures');
    const retry=el('button','',teams?'Show all teams':'Clear filters');
    retry.onclick=reset;
    message.append(icon('find'),el('strong','',teams?'No teams found':'No events found'),
      el('span','',teams?'Try a different club, city or league.':
        'Try another date, venue or search term.'),retry);
    container.append(message);
  }
  function schedule(){
    $('eventDay').textContent=date.value?fullDate.format(Date.parse(date.value+'T12:00:00Z')):'Any date';
    $('venueLabel').textContent=venue.value||'All venues';
    const {later,earlier}=Events.search(rows,date.value,venue.value,query.value);
    const focus=later.indexOf(selected);
    if(focus>0)later.unshift(...later.splice(focus,1));
    const feed=document.createDocumentFragment();
    const results=later.concat(earlier);
    featured=results[0];
    results.forEach((row,index)=>{
      const before=row===earlier[0];
      if(before)feed.append(el('li','fixtureSection earlier','Before '+$('eventDay').textContent));
      else if(index===1)feed.append(el('li','fixtureSection',later.length?'Coming up':'Earlier events'));
      feed.append(index===0?feature(row):fixture(row));
    });
    list.replaceChildren(feed);
    if(!results.length)empty(list);
  }
  function clubs(){
    const result=Events.clubs(rows,query.value,league);
    const feed=document.createDocumentFragment();
    for(const filter of filters.children){
      const group=filter.dataset.league;
      filter.setAttribute('aria-pressed',String(group===league));
      if(!group)continue;
      const clubs=result.filter(r=>r.league===group);
      if(!clubs.length)continue;
      const head=el('h3','fixtureSection',group+' · '+clubs.length);
      const grid=el('div','clubGrid');
      for(const row of clubs){
        const b=el('button','clubChoice');
        b.dataset.team=row.key;
        b.setAttribute('aria-label',row.name+' · '+row.league+' games');
        b.append(crest(row.key),el('span','',row.name));
        b.onclick=()=>{
          findEvent=row.name;venue.value='';selected=null;
          show(0);tabs[0].focus();
        };
        grid.append(b);
      }
      feed.append(head,grid);
    }
    directory.replaceChildren(feed);
    if(!result.length)empty(directory);
    $('eventContext').textContent=result.length+(result.length===1?' team':' teams');
  }
  function render(preserve=false){
    clearTimeout(pending);
    tickets.clear();
    const scroller=teams?directory:results?resultsList:list;
    const scroll=preserve?scroller.scrollTop:0;
    if(teams)clubs();else if(results)scoreList();else schedule();
    scroller.scrollTop=scroll;
    updateScores();
    if(!teams&&dialog.open)pending=setTimeout(sync,results?0:300);
  }
  function configure(show){
    settings=show;
    $('eventOptions').setAttribute('aria-pressed',String(show));
    options.hidden=!show;
    $('eventFoot').hidden=show;
    $('browseEvents').hidden=show||results;
    $('scoreCheck').hidden=show||!results;
    $('scoreSources').hidden=!results;
    $('sample').hidden=results;
    list.hidden=teams||results||show;directory.hidden=!teams||show;
    resultsList.hidden=!results||show;
    dialog.scrollTop=0;
  }
  function show(index){
    teams=index===2;results=index===1;
    configure(false);
    tabs.forEach((tab,i)=>tab.setAttribute('aria-pressed',String(i===index)));
    query.placeholder=teams?'Search all teams':'Search teams, leagues or artists';
    query.value=teams?findTeam:findEvent;
    $('eventFilters').hidden=teams;
    filters.hidden=!teams;
    if(!teams)$('eventContext').replaceChildren(icon('clock'),results?'Toronto home scores':'Toronto time');
    render();
  }
  for(const value of ['','MLB','NBA','NHL','AHL']){
    const filter=el('button','',value||'All');
    filter.dataset.league=value;
    filter.onclick=()=>{league=value;render()};
    filters.append(filter);
  }
  let initialDate='';
  function open(row,today){
    initialDate=today;
    selected=row;date.value=row?.date||today;
    findTeam=findEvent=league=venue.value='';
    show(0);
    dialog.showModal();
    dialog.scrollTop=0;
  }
  tabs.forEach((tab,i)=>tab.onclick=()=>show(i));
  $('eventOptions').onclick=()=>{configure(!settings);if(!settings)sync()};
  $('settingsDone').onclick=()=>{configure(false);sync();$('eventOptions').focus()};
  dialog.addEventListener('cancel',e=>{
    if(settings){e.preventDefault();$('settingsDone').click()}
  });
  date.onchange=venue.onchange=query.oninput=()=>{
    if(teams)findTeam=query.value;
    else{findEvent=query.value;selected=null}
    render();
  };
  query.onkeydown=e=>{
    if(e.key==='Enter'&&!e.isComposing){
      e.preventDefault();
      (teams?directory:list).querySelector('button')?.click();
    }
  };
  return {open,atlas,targets,updateScores};
}
