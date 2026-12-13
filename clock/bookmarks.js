// Store the actual minute so repeated Toronto times on a fall-back day
// stay distinct. Never save a weather report or start a feed on recall.
function sceneBookmarks(presets,storage=()=>window.localStorage){
  const camera=typeof module!=='undefined'?require('./camera.js'):Camera;
  const key='railway-lands.bookmarks.v1';
  const first=Date.parse('2007-01-01T05:00Z'),end=Date.parse('2100-01-01T05:00Z');
  const valid=item=>Number.isSafeInteger(item?.time) && item.time>=first &&
    item.time<end && item.time%60000===0 && typeof item.kind==='string' &&
    Object.hasOwn(presets,item.kind) && (!item.view||item.view==='classic'||typeof item.view==='string'&&Object.hasOwn(camera.presets,item.view))
    && (!item.place||typeof item.place==='string'&&item.place.length<120)
    && (!item.pose||camera.valid(item.pose))
    && (!item.level||['auto','normal','high','low'].includes(item.level))
    && (!item.ice||['auto','open','drift','frozen'].includes(item.ice));
  const same=(a,b)=>a.time===b.time && a.kind===b.kind && (a.view||'classic')===(b.view||'classic')
    && (a.level||'auto')===(b.level||'auto') && (a.ice||'auto')===(b.ice||'auto')
    && a.place===b.place && JSON.stringify(a.pose)===JSON.stringify(b.pose);
  // Put the scene in the URL fragment. It never goes to the server or
  // includes a weather report, player address, key or browser storage.
  function link(item){
    if(!valid(item))return;
    const args=new URLSearchParams({at:new Date(item.time).toISOString().slice(0,16)+'Z'});
    if(item.kind!=='clear')args.set('sky',item.kind);
    if(item.level&&item.level!=='auto')args.set('level',item.level);
    if(item.ice&&item.ice!=='auto')args.set('ice',item.ice);
    if(item.pose)args.set('pose',item.pose.join(','));
    if(item.place)args.set('place',item.place);
    return '#'+(item.view||'classic')+'?'+args;
  }
  function fromLink(fragment){
    if(!fragment.startsWith('#')||fragment.length>1024)return;
    const [view,query]=fragment.slice(1).split('?');
    if(!view||!query)return;
    const args=new URLSearchParams(query),at=args.get('at');
    if(!/^\d{4}-\d\d-\d\dT\d\d:\d\dZ$/.test(at))return;
    const item={view,time:Date.parse(at),kind:args.get('sky')||'clear',
      level:args.get('level')||'auto',ice:args.get('ice')||'auto'};
    if(args.has('place'))item.place=args.get('place');
    if(args.has('pose'))item.pose=args.get('pose').split(',').map(Number);
    if(valid(item)&&new Date(item.time).toISOString().slice(0,16)+'Z'===at)return item;
  }
  let items=[],persistent=true;
  function read(){
    if(!persistent)return;
    try{
      const data=JSON.parse(storage().getItem(key)||'[]');
      items=Array.isArray(data)?data.filter(valid):[];
    }catch(e){
      if(e instanceof SyntaxError)items=[];
      else persistent=false;
    }
  }
  function change(item,save){
    if(!valid(item))return;
    read();
    items=items.filter(x=>!same(x,item));
    if(save)items.unshift({...item});
    if(persistent){
      try{storage().setItem(key,JSON.stringify(items))}
      catch{persistent=false}
    }
  }
  read();
  return {
    get items(){return items},get persistent(){return persistent},
    refresh:read,link,fromLink,has:item=>items.some(x=>same(x,item)),
    save:item=>change(item,true), remove:item=>change(item,false)
  };
}
if(typeof module!=='undefined')module.exports=sceneBookmarks;
