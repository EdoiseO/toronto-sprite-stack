// Store the actual minute so repeated Toronto times on a fall-back day
// stay distinct. Never save a weather report or start a feed on recall.
function sceneBookmarks(presets,storage=()=>window.localStorage){
  const key='railway-lands.bookmarks.v1';
  const first=Date.parse('2007-01-01T05:00Z'),end=Date.parse('2100-01-01T05:00Z');
  const valid=item=>Number.isSafeInteger(item?.time) && item.time>=first &&
    item.time<end && item.time%60000===0 && typeof item.kind==='string' &&
    Object.hasOwn(presets,item.kind);
  const same=(a,b)=>a.time===b.time && a.kind===b.kind;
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
    if(save)items.unshift({time:item.time,kind:item.kind});
    if(persistent){
      try{storage().setItem(key,JSON.stringify(items))}
      catch{persistent=false}
    }
  }
  read();
  return {
    get items(){return items},get persistent(){return persistent},
    refresh:read, has:item=>items.some(x=>same(x,item)),
    save:item=>change(item,true), remove:item=>change(item,false)
  };
}
if(typeof module!=='undefined')module.exports=sceneBookmarks;
