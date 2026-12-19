const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {gunzipSync}=require('node:zlib');
const Traffic=require('./traffic.js');

const quiet={arrival:0,during:0,exit:0,restricted:false};
const before={...quiet,arrival:1},after={...quiet,exit:1},live={...quiet,during:1};
const all={...quiet,arrival:1,during:1,exit:1};

function frame(t,volume,arena,park){
  const rows=[];
  Traffic.sample(t,volume,arena,park,(...row)=>rows.push(row));
  return rows;
}

test('a scrub, rewind or complete orbit reproduces every actor, including lamp state',()=>{
  const first=frame(9.25,.63,before,live);
  assert.ok(first.length>100);
  frame(42.5,1,after,before);
  for(const t of [-50.75,9.25,69.25,3609.25])assert.deepEqual(frame(t,.63,before,live),first);
  assert.deepEqual(frame(-1,0,quiet,quiet),[]);
  assert.deepEqual(frame(0,1,all,all),frame(60,1,all,all));
});

// Mean number present over one complete minute, before camera occlusion.
// Ignore the most transparent part of each arrival or departure.
function occupancy(volume,arena=quiet,park=quiet){
  const n={cars:0,walkers:0,front:0,rank:0,station:0,loop:0,private:0,
    pickupStop:0,square:0,south:0,north:0,domeE:0,domeW:0,domeFans:0};
  const count=240;
  for(let j=0;j<count;j++){
    Traffic.sample(j/4,volume,arena,park,(kind,x,y,z,h,id,a,stopped)=>{
      if(a<.5)return;
      if(kind==='walk'){
        n.walkers++;
        if(z===1.375)n.station++;
        if(x>445&&x<750&&y<0&&y>-162)n.square++;
        if(x< -30&&y>25)n.domeFans++;
        return;
      }
      n.cars++;
      if((x-509)**2+(y+341.5)**2<3600)n.front++;
      if(kind==='taxi'&&stopped&&x>399&&x<458&&y< -302&&y> -320)n.rank++;
      if((x-556)**2+(y+69)**2<3600){
        n.loop++;
        if(kind!=='van')n.private++;
        if(stopped)n.pickupStop++;
      }
      if(x>690&&x<748&&y> -195&&y< -80)n[Math.sin(h)>0?'south':'north']++;
      if(x< -80&&x> -300&&y>193&&y<265)n[Math.cos(h)>0?'domeE':'domeW']++;
    });
  }
  for(const key in n)n[key]/=count;
  return n;
}

test('Union has a commuter peak, taxi stops and people on its raised apron',()=>{
  const quietNight=occupancy(.135),rush=occupancy(1);
  assert.ok(rush.cars>4*quietNight.cars&&rush.walkers>4*quietNight.walkers);
  assert.ok(rush.station>30&&rush.rank>1&&rush.front>3);
  for(let j=0;j<240;j++){
    let count=0;
    Traffic.sample(j/4,1,quiet,quiet,(kind,x,y,z,h,id,a)=>{
      if(a>=.5&&kind!=='walk'&&(x-509)**2+(y+341.5)**2<3600)count++;
    });
    assert.ok(count>0,'Front lost all surface vehicles at '+j/4);
  }
});

test('a home game draws traffic to the arena and reverses the bias after play',()=>{
  const ordinary=occupancy(.4),doors=occupancy(.4,before),play=occupancy(.4,live);
  const egress=occupancy(.4,after),limited=occupancy(.4,{...before,restricted:true});
  assert.ok(doors.loop>play.loop&&play.loop>ordinary.loop&&egress.loop>play.loop);
  assert.ok(doors.square>play.square&&play.square>ordinary.square);
  assert.ok(doors.south>egress.south&&egress.north>doors.north);
  assert.ok(doors.pickupStop>0&&doors.private>1);
  assert.ok(limited.loop>0&&limited.loop<=1&&limited.private===0);
  assert.equal(limited.square,doors.square);
  assert.equal(doors.domeFans,ordinary.domeFans);
});

test('the dome gets its own arrivals and closure with the south lanes still moving',()=>{
  const ordinary=occupancy(.4),game=occupancy(.4,quiet,before);
  const limited=occupancy(.4,quiet,{...before,restricted:true});
  assert.ok(game.domeE>ordinary.domeE&&game.domeW>ordinary.domeW);
  assert.ok(game.domeFans>ordinary.domeFans);
  assert.equal(limited.domeW,0);
  assert.equal(limited.domeE,game.domeE);
  assert.equal(ordinary.loop,game.loop);
});

// Read the same 1/8 m poses, heading interpolation and hide bit as orbit.glsl.
// The exported cars face local +Y and some have asymmetric lateral bounds.
function exportedTraffic(){
  const meta=require('./data/orbit.json');
  const buf=gunzipSync(fs.readFileSync(__dirname+'/data/orbit.gz'));
  const poses=new Int16Array(buf.buffer,buf.byteOffset+28*meta.quads,meta.actors*meta.samples*4);
  const boxes=Array.from({length:meta.rail[0].first},()=>[Infinity,-Infinity,Infinity,-Infinity,Infinity,-Infinity]);
  for(let i=0;i<meta.quads*28;i+=28){
    const box=boxes[(buf.readUInt16LE(i+22)&32767)-32];
    if(!box)continue;
    for(let k=0;k<6;k+=2){
      const p=buf.readInt16LE(i+k),u=buf.readInt16LE(i+k+6),v=buf.readInt16LE(i+k+12);
      box[k]=Math.min(box[k],(p+Math.min(0,u)+Math.min(0,v))/8);
      box[k+1]=Math.max(box[k+1],(p+Math.max(0,u)+Math.max(0,v))/8);
    }
  }
  return (time,put)=>{
    const frame=time*meta.hz,row=Math.floor(frame),f=frame-row;
    for(let i=0;i<boxes.length;i++){
      const j=4*(row*meta.actors+i),k=j+4*meta.actors;
      const box=boxes[i];
      if(box[4]>7||(poses[j+3]&512))continue; // elevated Gardiner, or hidden
      const x=(poses[j]+f*(poses[k]-poses[j]))/8,y=(poses[j+1]+f*(poses[k+1]-poses[j+1]))/8;
      if(x< -440||x>810||y< -465||y>270)continue;
      const u=poses[j+2]*Math.PI/32767,v=poses[k+2]*Math.PI/32767;
      const h=Math.atan2((1-f)*Math.sin(u)+f*Math.sin(v),(1-f)*Math.cos(u)+f*Math.cos(v));
      const c=Math.cos(h),s=Math.sin(h),dx=(box[0]+box[1])/2,dy=(box[2]+box[3])/2;
      put({id:-i,x:x+c*dx-s*dy,y:y+s*dx+c*dy,c:-s,s:c,l:(box[3]-box[2])/2,w:(box[1]-box[0])/2});
    }
  };
}

// Separating axes for two oriented footprints. New vehicles get extra
// margin beyond their rendered bodies. Pedestrians use their full width.
function overlaps(p,q){
  const x=q.x-p.x,y=q.y-p.y;
  if(x*x+y*y>81)return false;
  const c=Math.abs(p.c*q.c+p.s*q.s),s=Math.abs(p.c*q.s-p.s*q.c);
  return Math.abs(x*p.c+y*p.s)<p.l+c*q.l+s*q.w&&Math.abs(x*p.s-y*p.c)<p.w+c*q.w+s*q.l&&
         Math.abs(x*q.c+y*q.s)<q.l+c*p.l+s*p.w&&Math.abs(x*q.s-y*q.c)<q.w+c*p.w+s*p.l;
}

test('the full loop clears baked traffic, other vehicles, pedestrians and the rail cut',()=>{
  const baked=exportedTraffic(),grid=new Map(),last=new Map();
  let time,vehicles,people;
  function index(p){
    const key=Math.floor(p.x/9)+400*Math.floor(p.y/9);
    if(p.id>0)for(let dy=-400;dy<=400;dy+=400)for(let dx=-1;dx<=1;dx++){
      const near=grid.get(key+dy+dx);
      if(near)for(const q of near){
        if(overlaps(p,q))assert.fail('Contact at '+time+' s between '+p.id+' and '+q.id);
      }
    }
    if(!grid.has(key))grid.set(key,[]);
    grid.get(key).push(p);
  }
  function check(kind,x,y,z,h,id,a,stopped){
    const foot=kind==='walk',van=kind==='van';
    if(foot)people++;else vehicles++;
    assert.ok(Number.isFinite(x+y+z+h)&&Number.isInteger(id)&&id>0);
    assert.ok(a>0&&a<=1&&typeof stopped==='boolean');
    assert.ok(z===0||foot&&z===1.375);
    if(!foot){
      if(x>390&&x<445)assert.ok(y<=-231||y>=-104);
      if(x>650&&x<715)assert.ok(y<=-306||y>=-202);
    }
    const prev=last.get(id);
    if(prev){
      assert.notEqual(prev.time,time,'duplicate seed');
      if(time-prev.time<=1/16&&a>.1&&prev.a>.1)
        assert.ok(Math.hypot(x-prev.x,y-prev.y)<.8,'jump at '+time+' s, seed '+id);
    }
    last.set(id,{x,y,a,time});
    index({id,x,y,c:Math.cos(h),s:Math.sin(h),l:foot?.27:van?2.75:2.4,w:foot?.21:van?1.125:1});
  }
  // At full demand the layer is a superset of every quieter sample.
  // Include the wrap into the first frame in the continuity check.
  for(let j=0;j<=960;j++){
    time=j/16;
    grid.clear();
    vehicles=people=0;
    baked(time%60,index);
    Traffic.sample(time,1,all,all,check);
    assert.ok(vehicles<=180&&people<=450);
  }
});

