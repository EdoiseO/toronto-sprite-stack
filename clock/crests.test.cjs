const {test}=require('node:test');
const assert=require('node:assert/strict');
const {decode}=require('../preview/tools/atlas-png.cjs');
const {boardBounds,towerBounds,fixtures}=require('./events.js');
const atlas=require('./crests.js');
const Camera=require('./camera.js');
const classic=require('./data/camera.json');
const rows=fixtures({opponents:require('./data/opponents.json'),nearby:require('./data/nearby.json')});

function pixels(sheet=atlas){
  const {raw,stride}=decode(sheet);
  return (x,y)=>raw.subarray(y*stride+4*x+1,y*stride+4*x+5);
}

test('two transparent sheets cover every MLB, NBA, NHL and AHL matchup',()=>{
  const expected=new Set(rows.filter(r=>r.code).flatMap(r=>[r.league+':'+r.code,r.league+':TOR']));
  assert.deepEqual([...atlas.keys].sort(),[...expected].sort());
  assert.deepEqual(atlas.keys.slice(-2),['AHL:BEL','AHL:TOR']);
  assert.deepEqual(atlas.keys.slice(0,-2),atlas.keys.slice(0,-2).sort());
  assert.equal(atlas.size,22);
  assert.equal(atlas.large.size,54);
  assert.deepEqual(atlas.large.keys,atlas.keys);
  for(const sheet of [atlas,atlas.large]){
    const {columns,size,keys}=sheet,read=pixels(sheet);
    for(const [i,key] of keys.entries()){
      let clear=0,visible=0;
      for(let y=0;y<size;y++)for(let x=0;x<size;x++){
        const [r,g,b,a]=read((i%columns)*size+x,Math.floor(i/columns)*size+y);
        if(!a)clear++;
        // Either light detail or a saturated channel set off against #101e33.
        if(a>128&&(.21*r+.72*g+.07*b>112||Math.max(r-16,g-30,b-51)>148))visible++;
      }
      assert.ok(clear>.06*size*size,key+' transparent margin');
      assert.ok(visible>.12*size*size,key+' silhouette on the navy field');
    }
  }
});

test('Baltimore keeps its white eyes and Miami keeps the cyan fin and red sweep',()=>{
  const {columns,keys,size}=atlas.large,read=pixels(atlas.large);
  function coverage(key,x0,y0,x1,y1,colour){
    const i=keys.indexOf(key),l=i%columns*size,t=Math.floor(i/columns)*size;
    let total=0;
    for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
      const [r,g,b,a]=read(l+x,t+y);
      if(a>120&&colour(r,g,b))total++;
    }
    return total;
  }
  const white=(r,g,b)=>Math.min(r,g,b)>190;
  const orange=(r,g,b)=>r>210&&g>50&&g<160&&b<75;
  const cyan=(r,g,b)=>b>145&&b-r>80&&g>110;
  const red=(r,g,b)=>r>180&&g<90&&b<115;
  assert.ok(coverage('MLB:BAL',20,18,33,31,white)>20);
  assert.ok(coverage('MLB:BAL',34,6,50,31,orange)>70);
  assert.ok(coverage('MLB:MIA',15,2,28,15,cyan)>12);
  assert.ok(coverage('MLB:MIA',27,15,49,46,cyan)>45);
  assert.ok(coverage('MLB:MIA',1,42,12,53,red)>=2);
});

test('the Raptors ball retains three separate claw channels and a round edge',()=>{
  for(const sheet of [atlas,atlas.large]){
    const {columns,size,keys}=sheet,read=pixels(sheet),index=keys.indexOf('NBA:TOR');
    const x0=(index%columns)*size,y0=Math.floor(index/columns)*size;
    for(let x=0;x<size;x++){
      let runs=0,red=false;
      for(let y=0;y<size;y++){
        const [r,g,b,a]=read(x0+x,y0+y);
        if(a>120){
          assert.ok(r>190&&g<100&&b<115,'no pale fill in the claw cuts');
          assert.ok(Math.hypot(x+.5-size/2,y+.5-size/2)<=size/2+.5);
          if(!red)runs++;
        }
        red=a>120;
      }
      if(x>=size/2&&x<=size*.6)assert.equal(runs,4,'three clear cuts at x='+x);
    }
  }
});

test('the tail follows the far roof edge and both board sizes stay above it',()=>{
  for(const [width,height] of [[296,308],[366,381],[760,432],[1136,645],[1560,885]]){
    for(const view of ['stadium','arena']){
      const basis=Camera.basis(Camera.presets[view],width/height);
      const park=view==='stadium',row=rows.find(r=>r.park===park);
      const pos=Camera.project(basis,row.anchor);
      const x=pos.x*width,y=(pos.y-(park?106:72)*basis.eye[2]/basis.extent[1])*height;
      for(const compact of [false,true]){
        const b=boardBounds(x,y,width,height,compact);
        assert.ok(b&&b.top>=8&&b.bottom<y);
        assert.ok(b.left>=0&&b.right<=width);
        assert.ok(Math.abs(b.left+b.scale*b.pin-x)<=1);
        if(compact)assert.ok(b.small);
        assert.equal(boardBounds(x,y,width,height,compact,[b]),undefined);
      }
    }
  }
});

test('the Classic badge leaves the tower visible and cropped venues stay hidden',()=>{
  const [east,south,z]=rows.find(r=>r.park).anchor;
  const [c,s]=classic.rotation;
  for(const width of [296,320,366,620,835,1136,1560]){
    const k=width/2320;
    const x=(classic.origin[0]+classic.zoom*(c*east-s*south))*k;
    const y=(classic.origin[1]+classic.zoom*(classic.squash*(s*east+c*south-106)-z))*k;
    const tower=classic.origin[0]*k;
    const b=boardBounds(x,y,width,1316*k,false,[],tower-42*k);
    assert.ok(b.right<tower&&b.bottom<y);
    assert.ok(Math.abs(b.left+b.scale*b.pin-x)<=1);
  }
  assert.equal(boardBounds(120,35,900,600,false),undefined);
  assert.equal(boardBounds(1200,235,900,600,false),undefined);
  assert.equal(boardBounds(300,105,900,600,false).small,true);
});

test('in Harbour the tail stays over the stadium while both team marks clear the CN Tower',()=>{
  const anchors=require('./data/orbit.json').anchors;
  const widths=[[296,249],[344,255],[366,381],[439,305],[592,320],[844,390],[835,473],[1280,720],[1560,885]];
  for(const [w,h] of widths){
    const b=Camera.basis(Camera.presets.harbour,w/h);
    const p=Camera.project(b,[...anchors.stadium.slice(0,2),82]);
    const x=p.x*w,y=h*(p.y-106*b.eye[2]/b.extent[1]);
    const tower=towerBounds(b,w,h);
    for(const compact of [false,true]){
      const board=boardBounds(x,y,w,h,compact,[tower]);
      assert.ok(board,w+' × '+h);
      assert.ok(board.right+6<=tower.left);
      assert.ok(Math.abs(board.left+board.pin*board.scale-x)<=1);
    }
  }
  const blocked=[{left:240,right:290,top:40,bottom:380}];
  const right=boardBounds(325,230,940,520,false,blocked);
  assert.ok(right.left>=296&&right.pin<38);
  assert.equal(boardBounds(265,230,940,520,false,blocked),undefined);
});

test('Belleville keeps both bands and Toronto keeps its gold crown on a white leaf',()=>{
  for(const sheet of [atlas,atlas.large]){
    const {size:n,columns,keys}=sheet,read=pixels(sheet);
    for(const key of ['AHL:BEL','AHL:TOR']){
      const i=keys.indexOf(key),l=i%columns*n,t=Math.floor(i/columns)*n;
      let red=0,black=0,white=0,gold=0,x0=n,y0=n,x1=0,y1=0;
      for(let y=0;y<n;y++)for(let x=0;x<n;x++){
        const [r,g,b,a]=read(l+x,t+y);
        if(a<128)continue;
        x0=Math.min(x0,x);x1=Math.max(x1,x);
        y0=Math.min(y0,y);y1=Math.max(y1,y);
        if(y<n/2&&r>160&&g<100&&b<100)red++;
        if(y>=n/2&&Math.max(r,g,b)<70)black++;
        if(y<n/2&&Math.min(r,g,b)>170)white++;
        if(y>=n/2&&Math.abs(x+.5-n/2)<n*.23&&r>160&&g>100&&b<128)gold++;
      }
      assert.ok(Math.abs(x0+x1+1-n)<=1&&Math.abs(y0+y1+1-n)<=1,key+' centred');
      if(key==='AHL:BEL')assert.ok(red>n*n*.07&&black>n*n*.06,'red and black bands');
      else assert.ok(white>n*n*.08&&gold>n*n*.01,'white leaf with a gold crown');
    }
  }
});
