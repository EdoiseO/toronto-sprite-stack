// Local trips in the Railway Lands. Coordinates are metres east and south
// of the CN Tower, in the same frame as the exported road animation.
// Derived from the project survey © OpenStreetMap contributors, ODbL.
const Traffic=(()=>{
  const streets=[],walks=[];
  const clamp=x=>Math.min(1,Math.max(0,x));
  const mod=(x,m)=>x-m*Math.floor(x/m);
  function fade(x){
    const k=clamp(x);
    return k*k*(3-2*k);
  }
  // Keep the vehicle on the mapped centreline, looking a little ahead
  // and behind at bends. Precompute positions and headings every 0.5 m.
  function path(points){
    const marks=[0];
    let length=0;
    for(let i=2;i<points.length;i+=2){
      length+=Math.hypot(points[i]-points[i-2],points[i+1]-points[i-1]);
      marks.push(length);
    }
    const steps=Math.ceil(length*2),scale=steps/length;
    const data=new Float32Array((steps+1)*3);
    for(let i=0,j=1;i<=steps;i++){
      const s=i/scale;
      while(j+1<marks.length&&marks[j]<s)j++;
      const f=(s-marks[j-1])/(marks[j]-marks[j-1]);
      for(let k=0;k<2;k++){
        const a=points[j*2-2+k];
        data[3*i+k]=a+(points[j*2+k]-a)*f;
      }
    }
    for(let i=0;i<=steps;i++){
      const a=3*Math.max(0,i-3),b=3*Math.min(steps,i+3);
      let h=Math.atan2(data[b+1]-data[a+1],data[b]-data[a]);
      if(i)h+=2*Math.PI*Math.round((data[i*3-1]-h)/(2*Math.PI));
      data[i*3+2]=h;
    }
    return {data,scale,length,marks};
  }
  function place(emit,line,s,kind,id,alpha,brake=false,z=0,side=0,reverse=false){
    if(alpha<=0||s<=0||s>=line.length)return;
    const d=line.data,t=s*line.scale,n=Math.min(Math.floor(t),d.length/3-2);
    const i=n*3,u=t-n;
    let x=d[i]+(d[i+3]-d[i])*u,y=d[i+1]+(d[i+4]-d[i+1])*u;
    const h=d[i+2]+(d[i+5]-d[i+2])*u;
    if(side){x-=side*Math.sin(h);y+=side*Math.cos(h)}
    emit(kind,x,y,z,h+(reverse?Math.PI:0),id,alpha,brake);
  }
  // Distribute the first few active slots across the whole route. Extra
  // demand fills the gaps. Changing the clock never reseeds a visible car.
  function ranks(n){
    const order=[0];
    for(let i=1;i<n;i*=2)for(let j=0;j<i;j++){
      const k=Math.floor((j+.5)*n/i);
      if(!order.includes(k))order.push(k);
    }
    return Array.from({length:n},(_,i)=>order.indexOf(i));
  }
  function street(points,opts){
    const line=path(points),{length,marks}=line;
    const {n,peak=n,zone='city',hold=0,lag=1.35,phase,signal,stop,gap=7.8}=opts;
    const speed=length/(60-hold),at=signal===undefined?0:marks[signal];
    const shift=phase-at/speed-(signal!==undefined&&hold?hold:0);
    const priority=ranks(n),base=streets.length*31+11;
    for(let i=0;i<n;i++){
      const rank=priority[i],id=base+i;
      const start=shift+i*(opts.curb?60/n+.28:gap/speed+lag)+.11*Math.sin(i*8.72);
      const cab=opts.loop||opts.pickup?i%3===0:id%9===2;
      const van=opts.loop&&rank===0||id%13===1;
      const kind=opts.curb?'taxi':van?'van':cab?'taxi':'car';
      streets.push({line,id,kind,start,speed,hold,zone,rank,peak,n,
        stop:hold?(marks[stop]-i*gap)/speed:0,
        cut:opts.cut&&[marks[opts.cut[0]],marks[opts.cut[1]]],
        edge:opts.curb?3:opts.loop?6:11,curb:opts.curb,loop:opts.loop,
        approach:opts.approach,signal,restricted:opts.restricted});
    }
  }

  // Front, Union to the convention centre. The existing eastbound
  // station traffic remains in the baked scene. Stop short of its turns.
  street([633,-383,572,-366,554,-360,538,-356,464,-333,432,-323,409,-316.8,396,-313.3],
    {n:11,peak:9,phase:7,lag:2.05,stop:6,hold:8,zone:'union',pickup:true});
  street([360,-303,296.3,-285.5,286.3,-281.6,251.3,-272.5,204.2,-257.5,181,-250.7],
    {n:6,peak:5,phase:32,lag:4.5,zone:'union'});
  street([160,-244.1,-80,-173.45,-112,-164],
    {n:7,peak:6,phase:45,lag:4.9,zone:'park'});
  street([-112,-158.2,132,-230.8,160,-239],
    {n:8,peak:6,phase:10,lag:3.5,stop:1,hold:7,zone:'park'});
  street([194,-191,222,-199.5,291,-219.5,358,-240,380,-246.8],
    {n:6,peak:4,phase:15,lag:4,stop:3,hold:10,zone:'union',pickup:true});
  street([378,-249.6,294.5,-223.5,222,-202.5,194,-194.3],
    {n:5,peak:4,phase:38,lag:6.2,zone:'union',pickup:true});
  // The taxi rank advances one space at a time. The hotel side runs west.
  street([399,-303.4,430,-312,458,-319.7],
    {n:6,peak:5,phase:4,zone:'union',curb:true});
  street([534,-360,519,-355.6,504,-351.3],
    {n:3,peak:2,phase:32,zone:'union',curb:true});

  // The intermediate nodes span the hidden rail underpasses. No cars
  // are drawn between those two marks, even from a vertical camera.
  // Crossing phases are the first vehicle's time at York and Bremner.
  street([376,-290,388,-251,395,-231,434,-102,444,-67,452,-39.4,
    472,31,487,76.6,500,119.6,513,163.6],
    {n:14,peak:10,phase:34,lag:1.01,cut:[2,3],signal:5,stop:4,hold:12,zone:'inbound'});
  street([517.1,161.5,504.1,118.4,491.1,75.4,476,29.3,463,-17,456,-40.6,
    438,-103.6,401,-233,394,-253,382,-292],
    {n:14,peak:10,phase:33.4,lag:1.04,cut:[6,7],signal:5,stop:4,hold:13,zone:'outbound'});
  street([646,-366,663.3,-306,696,-198,710,-152,714.5,-142,721.5,-120,
    728,-96.4,736.5,-68,741.5,-55,756.5,-6,771,41],
    {n:14,peak:10,phase:7,lag:1.14,cut:[1,2],signal:7,stop:6,hold:13,zone:'inbound'});
  street([780,45,767.5,5,758.5,-25,749,-56,739.5,-82,728.5,-122,721.5,-144,
    719,-155,705,-202,673,-309,669,-319,664,-338,652,-369],
    {n:13,peak:10,phase:5,lag:1.35,signal:4,cut:[8,9],zone:'outbound'});

  // Opposing platoons on Bremner have the first half of each minute.
  // End the approach at the garage access before the pickup loop.
  street([258,20.9,305,6.6,349.7,-6.4,396.8,-20.4,425,-29,454.45,-38.34,492,-49.4],
    {n:8,peak:6,phase:4,lag:1.04,stop:4,signal:5,hold:10,zone:'inbound',approach:true});
  street([492,-53,453.55,-41.66,395.2,-25.6,348.3,-11.6,303.2,1.4,258,15.3],
    {n:8,peak:6,phase:4.7,lag:.75,signal:1,zone:'outbound',approach:true});
  // Gate 5/6 pickup queue, following the one-way circulation.
  street([499,-51.5,529.5,-60.35,536.5,-62.35,541,-62,544,-61,551,-55,556,-53,
    560,-53,563,-54,566,-57,567,-61,567,-64,565,-68,561,-70,557,-71,550,-70,
    542,-68,535.5,-65.65,528.5,-63.65,499,-55.1],
    {n:7,peak:2,phase:5,lag:2.3,stop:7,hold:12,zone:'arena',loop:true});
  street([725,-54,707.8,-41.6,638.8,8.4,601.7,33.45,572.74,54.44,512.7,96.9],
    {n:9,peak:7,phase:22,lag:3.9,zone:'arena'});

  // South side of the dome. Westbound access is limited on closure days.
  street([-415,207,-385,203,-374,203,-355,207,-258,228,-231,234,-219,236.2,
    -193,242.2,-172,245,-156,245,-139,244,-122,240,-104,234,-92,229,-75,220,
    -60,210,-48,198,-41,191],
    {n:13,peak:8,phase:4,lag:1.25,signal:6,stop:4,hold:11,zone:'park'});
  street([-48,184,-56,191,-70,203,-83,211,-92,216,-108,223,-125,229,-141,232,
    -154,233,-176,233,-198,230,-217,226,-244,220,-282,212,-343,200,-349,198.5],
    {n:11,peak:7,phase:5,lag:1.47,signal:11,stop:10,hold:10,zone:'park',restricted:true});

  // Smaller groups keep the walking speeds in a plausible range on this
  // one-minute loop. Each side of a pavement travels in its own direction.
  function foot(points,n,peak,zone='city',z=0,crossing=0){
    const line=path(points),{length}=line;
    const period=60/Math.max(1,Math.round(78/length));
    const base=5000+walks.length,priority=ranks(Math.ceil(n/2));
    for(let i=0;i<n;i++){
      const reverse=(i&1)===1,j=i>>1,rank=priority[j];
      const id=base+i,delay=crossing?crossing+.96*j+.35*reverse:
        period*((j+.15*Math.sin(id)) / Math.ceil(n/2)+.1367*base+.41*reverse);
      walks.push({line,id,n,peak,zone,z,reverse,period,delay,rank,crossing,
        side:(reverse?-1:1)*(.4+.07*Math.sin(id*7.37))});
    }
  }
  // Passengers on the raised granite forecourt. Leave the bronze globe
  // and the flight of steps clear, in front of these two streams.
  foot([407.9,-297,477,-316.81],14,10,'union',1.375);
  foot([478,-317.1,551,-338.06],20,12,'union',1.375);
  foot([552,-338.35,619.3,-357.7],14,10,'union',1.375);
  foot([465.2,-311.12,563.25,-339.27],20,12,'union',1.375);
  foot([389,-293,393,-293,400,-270,408,-242,413,-243],14,10,'union');
  foot([366,-288,376,-254],6,4,'union');
  foot([634,-365,638,-350,645,-328,653,-302],18,12,'union');
  foot([630,-391,619,-435],8,6,'union');
  foot([652,-399,640,-438],8,6,'union');
  foot([387,-317,458,-338,483,-345],12,8,'union');
  foot([539,-364,628,-390.4],12,8,'union');

  // Use the gaps between the existing eastbound platoons at Front.
  // Crossing times are seconds into the same road loop as the GPU.
  foot([387,-312.3,390,-298.5],8,6,'union',0,12.5);
  foot([368,-288.5,379,-291,388,-292.7],8,6,'union',0,26.5);
  foot([630.5,-389.5,632,-383,634,-376,636.5,-366],8,6,'union',0,46.3);

  // The rail exits feed Maple Leaf Square and both sides of the arena.
  foot([443.5,-103,459.5,-52],12,6,'arena');
  foot([426,-99,439,-52],8,4,'arena');
  foot([464,-53.6,496,-62,535,-73,555,-79],22,8,'arena');
  foot([576,-131,564,-122,561,-97,562,-82],18,6,'arena');
  foot([558,-126,557,-116,558.5,-105,559,-92,559,-83],14,4,'arena');
  foot([552,-82,558,-81,562,-79,571,-77],8,2,'arena');
  foot([606,-6,597,-14,591,-24,579,-49,573,-62,571,-76],20,6,'arena');
  foot([692.5,-196,706.5,-150,711,-138],12,6,'arena');
  foot([712,-138,715,-126,723,-99,729,-81],16,6,'arena');
  foot([718,-185,726,-157,747,-88],12,6,'arena');
  // Wait for gaps on Bremner east of York, and on Bay east of the arena.
  foot([462.5,-51.4,465,-43,468,-34],10,4,'arena',0,35.5);
  foot([745,-87,735,-80.6,727,-76],10,4,'arena',0,35.5);

  // Tower, aquarium, roundhouse district and Rogers Centre.
  foot([18,73,0,54,-19,37,-46,13,-47,5],16,12,'park');
  foot([20,71,25,65,31,58,34,56],8,6);
  foot([-9,25,-2,31,7,38,13,36,20,35],10,8);
  foot([-21,39,-38,56],8,4,'park');
  foot([-289,110,-284,125,-278,143,-259,210],18,6,'park');
  foot([-63,47,-59,59,-53,78,-49,82,-33,98],14,6,'park');
  foot([-254,214,-242,217,-218,221,-196,227,-174,229],16,6,'park');
  foot([-91,211,-103,216,-120,222,-142,228,-154,229,-173,229],18,6,'park');
  foot([-220,242,-219,237,-217,226,-216.5,223],10,4,'park',0,35.5);

  // Integral of a two-second speed ramp. A driver's delay relative to
  // the car ahead increases while braking and unwinds as the queue moves.
  function ramp(t){
    return t<=-1?0:t>=1?t:(t+1)*(t+1)*.25;
  }
  const quiet={arrival:0,exit:0,during:0,restricted:false};
  function sample(time,volume,arena=quiet,park=quiet,emit){
    const t=mod(time,60),v=clamp(volume);
    const inbound=Math.max(arena.arrival,.4*arena.exit,.3*arena.during);
    const outbound=Math.max(arena.exit,.45*arena.arrival,.3*arena.during);
    const stadium=Math.max(park.arrival,park.exit,.3*park.during);
    const demand={city:0,inbound,outbound,arena:Math.max(inbound,outbound),
      park:stadium,union:.68*Math.max(inbound,outbound,stadium)};
    for(const car of streets){
      if(car.restricted&&park.restricted)continue;
      const {line,rank,peak,n,speed,hold}=car;
      const ordinary=peak*v;
      const wanted=ordinary+(n-ordinary)*demand[car.zone];
      // Keep only the first slot, an accessibility van, in restricted mode.
      const count=car.loop&&arena.restricted?Math.min(1,wanted):wanted;
      const alpha=fade((count-rank-.35)*3.34);
      if(!alpha)continue;
      let s,stopped=false;
      if(car.curb){
        const beat=mod((t-car.start)*n/60, n),step=Math.floor(beat);
        const f=(beat-step)*2;
        s=line.length*mod(step+.5+fade(f),n)/n;
        stopped=f>=1;
      }else{
        const u=mod(t-car.start,60),b=u-car.stop;
        s=speed*(hold?u-ramp(b)+ramp(b-hold):u);
        stopped=hold>0&&b>-.45&&b<hold-.5;
      }
      let edge=Math.min(s,line.length-s);
      if(car.cut)edge=Math.min(edge,Math.max(car.cut[0]-s,s-car.cut[1]));
      if(car.approach&&arena.restricted)
        edge=Math.min(edge,car.signal===1?s-26:line.length-s-26);
      place(emit,line,s,car.kind,car.id,alpha*fade(edge/car.edge),stopped);
    }

    for(const p of walks){
      const {line,reverse,period,crossing}=p;
      let pulse=demand[p.zone];
      if(p.zone==='arena')pulse=reverse?outbound:inbound;
      if(p.zone==='park')pulse=Math.max(park.during*.37,
        reverse?park.exit:park.arrival,(reverse?park.arrival:park.exit)*.4);
      const count=.5*(p.peak*v+(p.n-p.peak*v)*pulse);
      const alpha=fade((count-p.rank-.35)*3.34);
      if(!alpha)continue;
      const u=mod(t-p.delay,crossing?60:period),duration=crossing?16:period;
      if(u>=duration)continue;
      const f=u/duration;
      place(emit,line,line.length*(reverse?1-f:f),'walk',p.id,
        alpha*fade(Math.min(u,duration-u)/1.7),false,p.z,p.side,reverse);
    }
  }
  return {sample};
})();
if(typeof module!=='undefined')module.exports=Traffic;

