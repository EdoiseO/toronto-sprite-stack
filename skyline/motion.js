// Only one decoder runs at a time. The two 60-second films use the same
// camera, traffic paths and starting phase so a lighting change can seek
// to the matching instant. Each has a full-resolution still underneath.
function skylineMotion(night,day,update){
  let current=night;
  const films=[night,day],failed=new Set();
  for(const video of films){
    video.muted=true;
    video.addEventListener('playing',()=>{
      if(video===current&&!video.paused)video.classList.add('playing');
    });
    video.addEventListener('error',()=>{
      failed.add(video);
      video.classList.remove('playing');
      if(video===current)update();
    });
  }
  function sync(light,paused){
    const next=light?day:night;
    if(current!==next){
      const position=current.currentTime;
      current.pause();
      current=next;
      if(!failed.has(next)&&position>0&&Math.abs(next.currentTime-position)>.06){
        next.currentTime=position;
      }
    }
    if(paused||document.hidden||failed.has(next)){next.pause();return}
    next.play().catch(error=>{
      if(error.name==='AbortError'||document.hidden||next!==current)return;
      // In a browser that disallows autoplay, keep a user-initiated Play action.
      update(true);
    });
  }
  return {sync,available:light=>!failed.has(light?day:night),
    still:()=>films.forEach(f=>f.classList.remove('playing'))};
}
