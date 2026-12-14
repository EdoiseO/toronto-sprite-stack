// Aim at the same east/south metre coordinates used by the exporter. For
// streets, show the surveyed centreline through bridges and behind buildings.
const Places=(()=>{
  const landmarks=typeof module!=='undefined'?require('./landmarks.js'):Landmarks;
  function entries(anchors,streets,study=false){
    const {tower,stadium,station,aquarium,hotel,roundhouse,mtcc_north}=anchors;
    const locations=[
      ['CN Tower',tower,553,1140,8,30],
      ['Rogers Centre',stadium,83,620,17,47],
      ['Union Station',station,40,710,195,58],
      ['Scotiabank Arena',anchors.arena,52,513,-23,57],
      ['Ripley’s Aquarium',aquarium,26,520,5,56],
      ['Roundhouse Park',roundhouse,18,580,12,52],
      ['Royal York Hotel',hotel,124,640,14,49],
      ['Metro Toronto Convention Centre',mtcc_north,38,670,193,61],
      ['First Canadian Place',[438,-689],355,745,-28,52],
      ['Scotia Plaza',[610,-770],280,630,-5,52],
      ['Royal Bank Plaza',[593,-420],182,570,34,55],
      ['Toronto-Dominion Centre',[487,-551],226,655,-12,52],
      ['Toronto City Hall',[254,-1214],96,278,16,35],
      ['Old City Hall · Clock Tower',[432,-1081],88,238,-26,51],
      ['Gooderham Building · Flatiron',[1034,-645.5],30,94,78,55],
      ['Harbour Square · Towers',[712,291],122,436,23,42],
      ['Harbour Plaza',[651,79],240,690,7,50],
      ['Maple Leaf Square',[522,6],188,580,32,58],
      ['ICE Condominiums',[426,85],237,602,21,51],
      ['Concord Canada House',[-450,171],232,516,28,36],
      ['The Well',[-611,-40],174,730,12,53],
      ['CIBC Square · 141 Bay',[715,-327],244,468,-14,40],
      ['CIBC Square · 81 Bay',[757,-189],242,504,-35,36],
      ['CIBC Square · Park',[738,-261],23,500,108,73],
      ['SkyTower at One Yonge',[982,-85],352,672,28,27],
      ['The Prestige',[1044,-107],216,570,55,54],
      ['Sugar Wharf',[1236,-252],230,650,14,52],
      ['100 Queens Quay East',[1299,-121],118,610,-21,59],
      ['St. Lawrence Market North',[1219,-794],26,535,12,66],
      ['Jack Layton Ferry Terminal',[976,297],12,728,8,52],
      ['Billy Bishop ferry',[-800,1043],15,508,148,58],
      ['Blue Jays Way bridge',[-308,21],11,425,189,71],
      ['Spadina Avenue bridge',[-520,70],11,540,14,71],
      ['Bathurst Street bridge',[-1130,276],11,475,2,67],
      ['Puente de Luz',[-867,166],15,458,9,67],
      ['Garrison Crossing',[-1667,395],12,475,6,63],
      ['Parade skybridge',[-811,256],91,474,20,58],
      ['Airport train platform',[271,-201],16,418,192,75]
    ];
    const entries=locations.map(([name,[x,y],h,w,yaw,pitch])=>({
      name,point:[x,y,h],pose:[x,y,Math.max(h*.5,15),yaw,pitch,w]
    }));
    // Sculpture tours use a lower target than the skyline. Put the marker
    // above the artwork so it never obscures the smallest details.
    const stationWalk=[
      ['Union Station · Front Street',[516,-311,35],[520,-299,14,196,57,279]],
      ['Monument to Multiculturalism',[515.41,-321.59,13.5],[515.41,-321.59,4.8,196,57,36]],
      ['Legends Row',[592.37,-35.49,11],[592.37,-35.49,2,246,61,42]],
      ['Search Light, Star Light, Spot Light',[569.61,-88,19.2],[569.61,-88,7,196,39,46]],
      ['Tembo, Mother of Elephants',[649.04,-591.01,10],[649.04,-591.01,2,119,54,41]],
      ['The Pasture',[396.53,-537.56,14],[396.53,-537.56,2,20,49,59]]
    ];
    for(const [name,point,pose] of [...landmarks.sites,...landmarks.signs(study),...stationWalk])entries.push({name,point,pose});
    for(const [name,[[x,y,z],...segments]] of Object.entries(streets)){
      entries.push({name,point:[x,y,z],pose:[x,y,23,0,78,655],segments});
    }
    return entries;
  }
  function coords([x,y]){
    const lat=43.64256515-y/111102;
    const lng=-79.38712005+x/(111319.49*Math.cos(43.643*Math.PI/180));
    return lat.toFixed(6)+','+lng.toFixed(6);
  }
  function bearing(basis){
    return Math.atan2(-basis.across[1],-basis.up[1])*180/Math.PI;
  }
  return {entries,coords,bearing};
})();
if(typeof module!=='undefined')module.exports=Places;

function placeControls(anchors,streets,go,study=false){
  const $=k=>document.getElementById(k),dialog=$('placePanel'),filter=$('placeFilter');
  const names=Places.entries(anchors,streets,study),list=$('placeList'),input=$('placeSearch');
  const label=$('placeLabel'),mark=$('placeMarker'),lookup=$('verifyPlace');
  const trace=$('streetOverlay'),line=trace.querySelector('path');
  let active;
  const simple=s=>s.normalize('NFD').replace(/[\u0300-\u036f.’']/g,'').toLowerCase().trim();
  function select(place){
    active=place;
    if(!place){label.hidden=mark.hidden=trace.hidden=true;trace.style.display='none';return}
    lookup.textContent=place.name+' ↗';
    lookup.href='https://www.google.com/maps/search/?api=1&query='+Places.coords(place.point);
    lookup.title='Check '+place.name+' in Google Maps';
    label.hidden=false;
  }
  function browse(){
    const term=simple(input.value);
    const results=names.filter(p=>simple(p.name).includes(term)&&
      (!filter.value||!!p.segments===(filter.value==='street')));
    list.replaceChildren();
    if(!results.length)list.textContent='No matches in this part of Toronto.';
    for(const place of results){
      const b=document.createElement('button'),item=document.createElement('li');
      b.textContent=place.name;
      const type=document.createElement('span');type.className='meta';
      type.textContent=place.segments?'Street':'Place';
      b.onclick=()=>{dialog.close();go(place)};
      item.append(b,type);list.append(item);
    }
    list.scrollTop=0;
  }
  $('places').onclick=()=>{input.value='';filter.value='';browse();dialog.showModal();input.focus()};
  input.oninput=filter.onchange=browse;
  input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();list.querySelector('button')?.click()}};
  $('hidePlace').onclick=()=>select(null);
  function draw(b){
    if(!b)return;
    $('needle').style.transform='rotate('+Places.bearing(b)+'deg)';
    if(!active)return;
    const p=Camera.project(b,active.point);
    mark.hidden=!!active.segments||p.x<0||p.x>1||p.y<0||p.y>1;
    mark.style.left=p.x*100+'%';mark.style.top=p.y*100+'%';
    trace.style.display=active.segments?'block':'none';
    if(!active.segments)return;
    const point=(x,y,z)=>{
      const p=Camera.project(b,[x,y,z]);
      return Math.round(p.x*2000)+' '+Math.round(p.y*2000);
    };
    line.setAttribute('d',active.segments.map(([x,y,ex,ey,z])=>
      'M'+point(x,y,z)+'L'+point(ex,ey,z)).join(''));
  }
  return {select,draw,find:name=>names.find(p=>p.name===name),get current(){return active}};
}
