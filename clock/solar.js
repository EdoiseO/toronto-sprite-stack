// Geometry in UTC, independent of the viewer's time zone. Meeus / NOAA solar
// equations, degrees east and north from district_sites.ORIGIN.
const Toronto = (() => {
  const rad = Math.PI / 180, lat = 43.64256515 * rad, lon = -79.38712005;
  const local = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/Toronto', year:'numeric', month:'2-digit', day:'2-digit',
    hour:'2-digit', minute:'2-digit', second:'2-digit', hourCycle:'h23', timeZoneName:'short'
  });
  function civil(ms) {
    const p = Object.fromEntries(local.formatToParts(ms).map(x => [x.type,x.value]));
    return {date: [p.year,p.month,p.day].join('-'), time:p.hour+':'+p.minute,
            hour:+p.hour + p.minute/60 + p.second/3600, zone:p.timeZoneName};
  }
  function midnight(date) {
    const noon = Date.parse(date+'T12:00Z');
    // Sample the offset before Toronto's 02:00 DST change, never the viewer's.
    const probe = noon-7*3600000;
    return probe-Math.round(civil(probe).hour*3600000);
  }
  function sun(ms) {
    const {sin,cos,tan,asin,atan2} = Math;
    const t = (ms/86400000 - 10957.5)/36525;
    const L = (280.46646 + t*(36000.76983 + t*.0003032))%360 * rad;
    const M = (357.52911 + t*(35999.05029 - t*.0001537)) * rad;
    const e = .016708634 - t*(.000042037 + t*.0000001267);
    const C = (1.914602-t*(.004817+.000014*t))*sin(M)
      + (.019993-.000101*t)*sin(2*M) + .000289*sin(3*M);
    const omega = (125.04-1934.136*t)*rad;
    const lambda = L + (C-.00569-.00478*sin(omega))*rad;
    const eps = (23+(26+(21.448-t*(46.815+t*(.00059-.001813*t)))/60)/60
                 +.00256*cos(omega))*rad;
    const dec = asin(sin(eps)*sin(lambda));
    const y = tan(eps/2)**2;
    const eq = (y*sin(2*L)-2*e*sin(M)+4*e*y*sin(M)*cos(2*L)
      -.5*y*y*sin(4*L)-1.25*e*e*sin(2*M))/rad*4;
    const h = ((ms%86400000)/240000 + eq/4 + lon - 180)*rad;
    const alt = asin(sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(h))/rad;
    const bearing = atan2(cos(h)*sin(lat)-tan(dec)*cos(lat),-sin(h));
    return {alt, east:cos(bearing), south:sin(bearing), rising:sin(h)<0};
  }
  function day(date) {
    const start = midnight(date);
    const end = midnight(civil(start+30*3600000).date);
    function horizon(rising) {
      let a = rising ? start : start+12*3600000;
      let b = rising ? start+12*3600000 : end;
      for (let i=0;i<22;i++) {
        const m = (a+b)/2;
        if ((sun(m).alt < -.833) === rising) a=m;
        else b=m;
      }
      return (a+b)/2;
    }
    return {start, end, rise:horizon(true), set:horizon(false)};
  }
  function smooth(a,b,x) {
    const t = Math.min(1,Math.max(0,(x-a)/(b-a)));
    return t*t*(3-2*t);
  }
  // A dated subset of the December 2026 schedule. The assignment to LED
  // zones and the duration of the half-hour rainbow are artistic choices.
  const colours={
    red:'#ff233f',white:'#f6fcff',green:'#21e990',blue:'#327bff',ice:'#73dfff',
    violet:'#ab57ff',rose:'#fb427e',sky:'#5bafff',black:'#070b17',lilac:'#a3a9ff'
  };
  const themes={
    rose:['Rose & ice','rose','ice','violet','sky'],
    red:['Red','red','red','red','red'],
    blue:['Blue','blue','blue','blue','blue'],
    violet:['Purple','violet','violet','violet','violet'],
    lilac:['Periwinkle','lilac','lilac','lilac','lilac'],
    vigil:['Purple & white','violet','white','violet','white'],
    ice:['Light blue & purple','ice','violet','ice','violet'],
    winter:['Blue & white','blue','white','blue','white'],
    christmas:['Red, white & green','red','white','red','green'],
    kwanzaa:['Red, black & green','red','black','green','green'],
    rainbow:['Rainbow','red','violet','ice','green']
  };
  const calendar={
    '2026-11-30':'lilac','2026-12-01':'red','2026-12-03':'violet','2026-12-04':'winter',
    '2026-12-06':'vigil','2026-12-10':'blue','2026-12-12':'ice','2026-12-13':'red',
    '2026-12-21':'winter','2026-12-25':'christmas','2026-12-26':'kwanzaa','2026-12-31':'rainbow'
  };
  function illumination(date,hour,alt=-20){
    const evening=hour<12&&alt<0 ? new Date(Date.parse(date+'T00:00Z')-86400000).toISOString().slice(0,10) : date;
    const minute=Math.floor(hour*60+1e-6)%60;
    const rainbow=minute>=30&&minute<35;
    const program=calendar[evening]||'rose';
    const theme=rainbow?'rainbow':program;
    const [name,...palette]=themes[theme];
    return {theme,program,name,evening,palette:palette.map(c=>colours[c]),
      show:theme==='rainbow'?2:minute<10?1:0,
      fireworks:date==='2027-01-01'&&hour<10/60};
  }
  function model(ms) {
    const p=civil(ms), s=sun(ms), h=p.hour;
    const date = new Date(p.date+'T12:00Z');
    const wd = date.getUTCDay();
    // Use the same quiet floor across both jumps of the local DST clock.
    const wave = (a,b,c,d) => smooth(a,b,h)*(1-smooth(c,d,h));
    const weekday = wd>0 && wd<6;
    const traffic = .135 + (weekday
      ? .43*wave(4.5,8,18,23.95) + .42*wave(6,7.8,8.6,10.4) + .435*wave(14.5,16.8,18.3,20.3)
      : .53*wave(6,12.5,16,23.95) + .075*wave(16,19,20,22.8));
    const occupied = .52 + .48*wave(5,8.5,20,23.95);
    // Evening occupancy is a visual estimate. Offices quiet earlier than
    // hotel rooms and apartments. Retain lobby lamps through the night.
    const tenancy = [
      .33 + (weekday?.67:.28)*wave(5.5,8.25,17.75,22.75),     // offices
      .47 + .47*wave(5,8,21.75,24),                          // hotels
      .37 + .37*wave(5.5,7.5,8.5,10) + .62*wave(15,18,21,24),// homes
      .49 + .45*wave(6,10,20,23.75)                          // public
    ];
    // An illustrative Bathurst Quay wash with a short fade to the
    // 23:00 cutoff described in the local lighting demonstration.
    const siloLight = wave(12,14,22.94,23);
    // Solar declination is continuous at New Year. Account for seasonal lag.
    const year = date.getUTCFullYear();
    const phase = ((ms-Date.UTC(year,0,1))/(Date.UTC(year+1,0,1)-Date.UTC(year,0,1)))*Math.PI*2;
    const winter = smooth(.32,.95,Math.cos(phase-.26));
    const autumn = smooth(.91,.995,Math.cos(phase-5.01));
    const spring = smooth(.89,.998,Math.cos(phase-2.13));
    const name = s.alt < -8 ? 'Night' : s.alt < -1 ? 'Blue hour' :
      s.alt < 4 ? (s.rising?'Dawn':'Dusk') : s.alt < 12 ? 'Golden hour' : (s.rising?'Morning':'Afternoon');
    return {...p, ...s, traffic, occupied, tenancy, siloLight, winter, autumn, spring, name,
      lights:illumination(p.date,h,s.alt)};
  }
  // The live player can evaluate just the mechanical motion on every
  // frame without rebuilding the solar, rail and event model.
  function roofAt(ms,open,close){
    const duration=20*60000;
    return Math.max(0,Math.min(1,(ms-open)/duration,(close+duration-ms)/duration));
  }
  function stadium(ms, range, starts, snow=false) {
    const minute=60000;
    const month=Number(civil(range.start).date.slice(5,7));
    const warm=month>=5 && month<=9 && !snow;
    let open=range.start+640*minute, close=range.set+35*minute;
    let crowd=0, event=0;
    for(const iso of starts){
      const game=Date.parse(iso);
      const t=(ms-game)/minute;
      // One opening per day even for a doubleheader. Model a three-hour game.
      open=Math.min(open,game-100*minute);
      close=Math.max(close,game+195*minute);
      const wave=(a,b,c,d)=>smooth(a,b,t)*(1-smooth(c,d,t));
      crowd=Math.max(crowd,wave(-120,-40,-15,25),wave(140,175,200,245));
      event=Math.max(event,wave(-95,-50,175,218));
    }
    close=Math.min(close,range.end-25*minute);
    const fade=1-smooth(range.end-20*minute,range.end,ms);
    const aperture=warm?roofAt(ms,open,close):0;
    const label=aperture===0?'Closed':aperture===1?'Open':ms<close?'Opening':'Closing';
    return {aperture, crowd:crowd*fade, event:event*fade, label, open, close, timedRoof:warm};
  }
  function atTime(range,hour){
    const minute=Math.floor(hour*60+.00001);
    const first=range.start+minute*60000;
    for(const t of [first,first-3600000,first+3600000]){
      if(t>=range.start && t<range.end && Math.round(civil(t).hour*60)===minute)return t;
    }
    // The requested local time fell in the spring-forward gap.
    return range.start+2*3600000;
  }
  return {civil,day,sun,model,smooth,stadium,roofAt,atTime,illumination};
})();
if (typeof module !== 'undefined') module.exports = Toronto;
