// Test actual board DOM, layout, polling and previews with a controlled clock.
// No external score data or credentials needed. Pass a --web or --worker client directory.
const {launch}=require('./scene.cjs');
const assert=require('node:assert/strict');
const path=require('node:path');

async function check(root){
  if(!root)throw Error('Use score-check.cjs DIRECTORY');
  const date='2026-12-13',start=Date.parse('2026-12-14T00:00:00Z');
  const browser=await launch(),faults=[],hits=[];
  try{
    const page=await browser.newPage({viewport:{width:1440,height:870},reducedMotion:'reduce',
      timezoneId:'Asia/Tokyo'});
    page.setDefaultTimeout(18000);
    page.on('pageerror',e=>faults.push(e.message));
    await page.clock.install({time:start+600000});
    let label='Live',score='1–0',down=false;
    await page.route('**/*',async route=>{
      const req=route.request(),{hostname,pathname}=new URL(req.url());
      if(!pathname.startsWith('/api/scores/')){
        if(hostname!=='railway.invalid'){faults.push(hostname);return route.abort()}
        const file=path.join(root,path.basename(pathname)||'index.html');
        return route.fulfill({path:file});
      }
      const [league,day]=pathname.split('/').slice(-2);
      hits.push(league+'/'+day);
      const headers={'Access-Control-Allow-Origin':'*'};
      if(down&&league==='NHL')return route.fulfill({status:502,headers,json:{error:'Unavailable'}});
      const at=await page.evaluate(()=>Date.now());
      const games=[];
      function add(code,name,when,label,score,detail,id){
        games.push({league,date:day,code,name,start:Date.parse(when),id,report:{label,score,at,detail}});
      }
      if(day===date&&league==='NHL')add('ANA','Anaheim Ducks','2026-12-14T00:00:00Z',label,score,label==='Live'?'P1':'');
      if(day==='2026-12-07'&&league==='NBA')add('CHA','Charlotte Hornets','2026-12-08T00:30:00Z','Final','111–117','');
      if(day==='2026-09-27'&&league==='MLB')add('CIN','Cincinnati Reds','2026-09-27T19:07:00Z','Final','1–5','',822761);
      return route.fulfill({headers,json:{league,date:day,games}});
    });
    await page.goto('https://railway.invalid/#scores');
    const board=page.locator('#board');
    const wait=(selector,text)=>page.waitForFunction(([s,str])=>
      document.querySelector(s)?.textContent.includes(str),[selector,text]);
    const click=id=>page.locator('#'+id).click();
    const row=(text)=>page.locator('#scoreList .matchup').filter({hasText:text});
    const nhl=()=>hits.filter(k=>k==='NHL/'+date).length;
    const labelIs=part=>page.waitForFunction(str=>document.querySelector('#board:not([hidden])')?.
      getAttribute('aria-label')?.includes(str),part);
    await wait('#scoreList','111–117');
    await wait('#scoreList','1–5');
    await wait('#scoreList','1–0');
    assert.equal(nhl(),1);
    for(const [width,height] of [[1440,870],[390,844],[320,568],[844,390]]){
      await page.setViewportSize({width,height});
      const gap=await page.locator('#fixtures').evaluate(n=>
        n.getBoundingClientRect().bottom-n.querySelector('#eventFoot').getBoundingClientRect().bottom);
      assert.ok(gap<4,'No empty panel under the score cards at '+width);
      assert.deepEqual(await page.locator('#fixtures, #scoreList, #scoreList .ticketFace, #scoreList b').evaluateAll(items=>
        items.filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.className||n.tagName)),[]);
    }
    await page.setViewportSize({width:1440,height:870});
    await row('Anaheim').click();await labelIs('Live · P1 · 1–0');
    assert.equal(await page.locator('#live').getAttribute('aria-pressed'),'true');
    score='1–1';await page.clock.fastForward(31000);await labelIs('Live · P1 · 1–1');
    assert.equal(nhl(),2);
    down=true;
    await page.clock.fastForward(121000);await labelIs('Last score · 1–1');
    assert.equal(await board.evaluate(n=>n.classList.contains('live')),false);
    down=false;label='Final';score='4–3';
    await page.clock.fastForward(61000);await labelIs('NHL · Final · 4–3');
    const polls=nhl();
    await page.clock.fastForward(600000);await labelIs('Final · 4–3');
    assert.equal(nhl(),polls);
    await click('board');await wait('#eventList','4–3');
    await click('seeScores');await wait('#scoreList','4–3');
    await row('Charlotte').click();await labelIs('NBA · Final · 111–117');
    for(const [width,height] of [[1440,870],[390,844],[320,600]]){
      await page.setViewportSize({width,height});
      await page.waitForTimeout(180);
      assert.ok(await board.isVisible());
      const fits=await board.evaluate(el=>{
        const w=el.getBoundingClientRect().width;
        const score=el.querySelector('i').getBoundingClientRect();
        return score.width<w*.42&&score.height>7;
      });
      assert.ok(fits,'Score fits between crests at '+width);
    }
    await click('board');await click('eventOptions');
    await page.selectOption('#boardStyle','compact');
    await page.uncheck('#autoScores');await click('settingsDone');
    await click('seeScores');await wait('#scoreNote','Automatic updates off');
    const before=hits.length;
    await page.clock.fastForward(3600000);
    assert.equal(hits.length,before);
    await click('scores');await page.waitForFunction(()=>!document.querySelector('#scores').disabled);
    assert.ok(hits.length>before);
    await row('Blue Jays').click();await labelIs('MLB · Final · 1–5');
    await click('board');await click('sample');await labelIs('Projected');
    await click('board');await click('eventOptions');await page.check('#autoScores');
    await page.keyboard.press('Escape');await page.keyboard.press('Escape');
    await page.setViewportSize({width:1440,height:870});
    await click('live');await click('events');await click('seeScores');await row('Anaheim').click();
    await labelIs('NHL · Final · 4–3');
    await page.clock.fastForward(5*3600000);
    await page.waitForFunction(()=>document.querySelector('#date').value==='2026-12-14');
    await labelIs('NHL · Final · 4–3');
    assert.deepEqual(faults,[]);
    console.log('Live change, stale score, recovery, finals, cards, responsive layout, opt-out, demo and Toronto midnight passed');
  }finally{await browser.close()}
}
check(process.argv[2]).catch(e=>{console.error(e);process.exitCode=1});
