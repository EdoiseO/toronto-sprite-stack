// Exercise the actual build in a browser. Web assets stay local, including
// the simulated reset on the first map read and all optional feed responses.
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');

async function check(input,proof){
  if(!input)throw Error('Use player-check.cjs DIRECTORY_OR_HTML [SCREENSHOT_FOLDER]');
  const root=path.resolve(input);
  const web=fs.statSync(root).isDirectory();
  const url=web?'https://railway.invalid/':pathToFileURL(root).href;
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,
    args:['--disable-background-networking','--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:970},reducedMotion:'reduce'});
    page.setDefaultTimeout(50000);
    const errors=[],external=[];
    let resets=0,updates=0;
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error'&&!m.text().includes('ERR_CONNECTION_RESET'))errors.push(m.text().slice(0,250))});
    if(proof)fs.mkdirSync(proof,{recursive:true});
    await page.addInitScript(()=>{
      window.checkTime=Date.parse('2026-12-13T16:13:18Z');
      Date.now=()=>window.checkTime;
    });
    await page.route('**/*',async route=>{
      const target=new URL(route.request().url());
      if(target.protocol==='file:')return route.continue();
      if(target.origin!=='https://railway.invalid'){
        external.push(target.hostname);return route.abort();
      }
      const asset=path.basename(target.pathname)||'index.html';
      if(asset==='union-updates.json'){
        updates++;
        const now=Date.parse('2026-12-13T16:13:18Z');
        return route.fulfill({json:{
          regional:{at:now,trips:{'20261213-LW-1014':{arrival:{delay:120}}}},
          airport:{at:now-90000,trips:{}}
        }});
      }
      if(asset==='index.html'){
        const body=fs.readFileSync(path.join(root,asset),'utf8').replace('<title>',
          '<meta name="rail-updates" content="enabled"><title>');
        return route.fulfill({body,contentType:'text/html'});
      }
      if(asset.startsWith('orbit-ground-')&&!resets){
        resets++;return route.abort('connectionreset');
      }
      return route.fulfill({path:path.join(root,asset)});
    });
    const el=id=>page.locator('#'+id);
    const view=v=>page.locator('[data-view="'+v+'"]').click();
    const text=id=>el(id).textContent();
    const click=async id=>{
      if(['dusk','cycle','replay','game'].includes(id))await el('tourButton').click();
      await el(id).click();
    };
    const choose=(id,v)=>el(id).selectOption(v);
    const wait=async id=>el(id).waitFor({state:'visible'});
    const minute=n=>el('minute').evaluate((slider,n)=>{
      slider.value=n;slider.dispatchEvent(new Event('input'));
    },n);
    const scene=async label=>{
      await page.waitForTimeout(150);
      const result=await page.evaluate(()=>{
        const world=document.querySelector('#art.classic #scene')||document.querySelector('#world');
        const gl=world.getContext('webgl2');
        return {width:innerWidth,scroll:document.body.scrollWidth,error:gl?.getError(),
          message:document.getElementById('message').textContent,view:world.id};
      });
      assert.equal(result.error,0,label+' GL state');
      assert.equal(result.message,'',label+' '+result.message);
      assert.equal(result.width,result.scroll,label+' horizontal overflow');
      if(proof)await page.screenshot({path:path.join(proof,label+'.png'),fullPage:true});
      return result;
    };
    await page.goto(url);
    await page.waitForSelector('main[aria-busy="false"]');
    assert.equal((await scene('portfolio')).view,'world');
    assert.equal(await page.locator('[data-view="portfolio"]').getAttribute('aria-pressed'),'true');
    await page.setViewportSize({width:390,height:844});await scene('portfolio-phone');
    await page.setViewportSize({width:1440,height:970});await view('harbour');
    assert.equal((await scene('harbour')).view,'world');
    assert.equal(resets,web?1:0);
    assert.equal(await el('motion').getAttribute('title'),'Play motion');
    const hasCrests=await page.evaluate(()=>typeof Crests!=='undefined');
    const card=page.locator('#eventList .matchup');
    const match=async (league,label,size)=>{
      assert.match(await card.innerText(),label);
      if(hasCrests){
        await card.locator('canvas').last().waitFor({state:'visible'});
        const dim=await card.locator('canvas').evaluateAll(items=>items.map(canvas=>canvas.width));
        assert.deepEqual(dim,[size,size]);
      }else assert.equal(await card.locator('canvas:visible').count(),0);
      const widths=await el('fixtures').evaluate(d=>[d.scrollWidth,d.clientWidth]);
      assert.equal(widths[0],widths[1],league+' dialog overflow');
    };
    await click('board');
    await match('NHL',/Anaheim Ducks/,54);await scene('hockey');
    const marks=hasCrests?'.clubArt':'.fallbackCode';
    const rows=page.locator('#eventList .eventRow:has(.clubLine)');
    assert.ok(await rows.count()>20);
    assert.equal(await rows.locator(marks).count(),2*await rows.count());
    await click('seeTeams');
    assert.equal(await page.locator('.clubChoice').count(),94);
    assert.equal(await page.locator('.clubChoice '+marks).count(),94);
    await scene('teams');
    for(const [name,n] of [['MLB',30],['NBA',30],['NHL',32],['AHL',2]]){
      await page.locator('[data-league="'+name+'"]').click();
      assert.equal(await page.locator('.clubChoice').count(),n);
    }
    await page.locator('[data-team="AHL:TOR"]').click();
    await match('AHL',/Belleville Senators/,54);
    await el('eventSearch').fill('Miami Marlins');
    await match('MLB',/Miami Marlins/,54);
    assert.equal(await page.locator('#eventList button').count(),3);
    assert.equal(await page.locator('#eventList .earlier').count(),1);
    await scene('miami');
    await el('eventSearch').fill('Baltimore');
    await match('MLB',/Orioles/,54);await scene('baltimore');
    await el('eventSearch').fill('Trans Siberian');
    assert.equal(await page.locator('#eventList button').count(),2);
    await el('eventSearch').press('Enter');
    assert.equal(await el('fixtures').isVisible(),false,'Enter must leave the event selected');
    await page.waitForFunction(()=>document.getElementById('date').value==='2026-12-29');
    await wait('board');
    assert.match(await el('board').getAttribute('aria-label'),/Orchestra.*Scotiabank Arena/);
    await scene('orchestra');
    assert.equal(await page.locator('#board strong b').first().evaluate(b=>b.scrollWidth<=b.clientWidth),true);
    await click('board');
    await el('eventSearch').fill('Marlies');await card.click();
    await page.waitForFunction(()=>document.getElementById('date').value==='2026-12-27');await wait('board');
    assert.match(await el('board').getAttribute('aria-label'),/Belleville.*Marlies/);
    await scene('marlies');await click('board');
    await el('eventDate').fill('2026-12-16');
    await match('NBA',/San Antonio Spurs/,54);await scene('basketball');
    await card.click();await wait('board');await scene('raptors');
    assert.match(await el('board').getAttribute('aria-label'),/Spurs.*Raptors/);
    await click('live');await view('harbour');
    await click('places');await el('placeSearch').fill('Queens Quay West');
    await el('placeSearch').press('Enter');await wait('verifyPlace');
    await scene('street');
    assert.match(await el('verifyPlace').getAttribute('href'),/^https:\/\/www.google.com\/maps\/search/);
    assert.ok((await page.locator('#streetOverlay path').getAttribute('d')).length>40);
    await click('bookmarks');await click('saveMark');
    const rememberedDate=await el('date').inputValue();
    const link=await el('sceneLink').getAttribute('href');
    assert.match(link,/^#city\?at=.*place=Queens\+Quay\+West/);
    await click('closeMarks');
    await view('roofs');await scene('roofs');
    await click('bookmarks');await page.locator('#markList button').first().click();
    assert.equal(await el('placeLabel').isVisible(),true);
    await click('lights');await choose('lightView','deck');
    await page.locator('#lightGrid button').first().click();await scene('deck');
    assert.equal(await el('date').inputValue(),'2026-12-12');
    for(const term of ['TD Canada Trust','BMO','Gardiner pylon','Toronto sign','Canada Life']){
      await click('places');await el('placeSearch').fill(term);
      await el('placeSearch').press('Enter');await wait('verifyPlace');
      assert.ok((await text('verifyPlace')).includes(term));
      await click('hidePlace');await scene(term.toLowerCase().replaceAll(' ','-'));
    }
    await click('help');await choose('orbitQuality','native');await page.keyboard.press('Escape');
    await scene('standard');
    await click('help');await choose('orbitQuality','smooth');await page.keyboard.press('Escape');
    await page.evaluate(h=>location.hash=h,link);
    await page.waitForFunction(()=>document.querySelector('#verifyPlace').textContent.includes('Queens Quay West'));
    assert.equal(await el('placeLabel').isVisible(),true);
    await page.waitForFunction(d=>document.getElementById('date').value===d,rememberedDate);
    await click('lights');await page.locator('#lightGrid button').last().click();await scene('fireworks');
    assert.equal(await text('time'),'00:01');
    assert.equal(await el('weatherIcon').getAttribute('href'),'#i-light');
    assert.equal(await el('board').isVisible(),false);
    await minute(10);await scene('after-midnight');await wait('board');
    await click('water');
    assert.equal(await page.locator('#months button').count(),12);
    assert.match(await text('yearLabel'),/1991–2020/);
    await click('waterLow');await scene('low-water');
    assert.equal(await el('date').inputValue(),'2012-12-15');
    assert.equal(await text('time'),'12:00');
    await click('water');assert.match(await text('monthLevel'),/74.28/);
    await click('waterHigh');await scene('high-water');await click('water');
    assert.match(await text('monthLevel'),/75.91/);
    assert.match(await text('yearLabel'),/2019/);await scene('water-levels');
    await choose('level','low');await choose('ice','drift');
    await page.locator('#months button').first().click();
    await page.waitForFunction(()=>document.getElementById('date').value==='2019-01-15');
    assert.equal(await el('level').inputValue(),'auto');assert.equal(await el('ice').inputValue(),'drift');
    await click('water');await choose('ice','frozen');await click('waterView');
    await choose('weather','snow');await scene('frozen');
    assert.equal(await el('weatherIcon').getAttribute('href'),'#i-snow');
    assert.equal(await el('replay').isDisabled(),true);
    await click('water');await click('waterReset');await click('waterView');
    await click('events');await click('sample');await wait('board');
    await scene('baseball');
    assert.match(await el('board').getAttribute('aria-label'),/Yankees.*Projected/);
    await click('board');await match('MLB',/Yankees/,54);
    await click('eventOptions');await choose('boardStyle','compact');
    await page.keyboard.press('Escape');
    assert.equal(await el('boardOptions').isVisible(),false);
    await page.keyboard.press('Escape');
    await page.waitForSelector('#board.compact');
    await click('replay');await page.waitForTimeout(1280);await click('motion');
    await page.waitForTimeout(150);
    const mid=await text('status');
    await page.waitForTimeout(400);assert.equal(await text('status'),mid);
    assert.match(mid,/Roof replay/);
    await click('motion');await page.waitForTimeout(550);assert.notEqual(await text('status'),mid);
    await click('replay');await click('motion');
    await view('classic');await page.waitForFunction(()=>document.getElementById('message').textContent==='');
    assert.equal((await scene('classic')).view,'scene');
    await click('lights');await page.locator('#lightGrid button').nth(3).click();
    assert.equal((await scene('classic-lights')).view,'scene');
    console.log('3D, maps, recall, clock, weather, MLB and Classic passed');
    await view('rail');await click('trains');await click('trainSample');
    await choose('trainLine','regional');await choose('trainDirection','in');
    assert.equal(await el('checkTrain').isVisible(),web);
    assert.equal(updates,0);
    if(web){
      await click('checkTrain');await page.waitForSelector('#trainList .meta:text("Estimated")');
      assert.equal(updates,1);
      const tick=async seconds=>page.evaluate(seconds=>{
        window.checkTime+=seconds*1000;
        document.dispatchEvent(new Event('visibilitychange'));
      },seconds);
      assert.match(await text('trainReport'),/2 of 2/);
      await tick(30);
      assert.match(await text('trainReport'),/1 of 2/);
      assert.equal(await page.locator('#trainList .meta:text("Estimated")').count(),1);
      await tick(90);
      assert.match(await text('trainReport'),/expired/);
      assert.equal(await page.locator('#trainList .meta:text("Estimated")').count(),0);
      await tick(-120);
      await click('checkTrain');await page.waitForSelector('#trainList .meta:text("Estimated")');
      assert.equal(updates,2);
    }
    const service=page.locator('#trainList button').filter({hasText:'Aldershot'})
      .filter({hasText:web?'11:17':'11:15'}).first();
    await service.click();
    await page.waitForFunction(()=>document.getElementById('watchTrain').textContent==='Stop');
    await page.waitForTimeout(1000);await click('motion');await scene('train');
    assert.ok((await text('trainNote')).includes('Replay'));
    const clock=await text('time');
    await page.waitForTimeout(300);assert.equal(await text('time'),clock);
    await click('motion');await click('watchTrain');
    if(await el('motion').getAttribute('title')==='Pause motion')await click('motion');
    await view('harbour');await click('spin');
    await page.waitForSelector('#art.immersive');
    await page.mouse.move(248,215);await page.waitForSelector('#art:not(.immersive)');
    await click('spin');
    for(const [width,height] of [[1440,970],[1280,720],[980,820],[740,900],[430,932],[390,844],[355,766],[320,690]]){
      await page.setViewportSize({width,height});
      await scene('phone-'+width);
      const clips=await page.evaluate(()=>[...document.querySelectorAll('header button,.console button')]
        .filter(b=>b.clientWidth&&b.scrollWidth>b.clientWidth+2).map(b=>b.id||b.innerText));
      assert.deepEqual(clips,[],'clipped controls at '+width);
    }
    await view('rail');await scene('phone-train');
    await click('events');await el('eventDate').fill('2026-12-16');
    await match('NBA',/San Antonio Spurs/,54);await scene('phone-basketball');
    await click('seeTeams');await scene('phone-teams');
    assert.equal(await el('clubList').evaluate(d=>d.scrollWidth===d.clientWidth),true);
    await click('seeSchedule');
    await click('sample');await scene('phone-score');
    await click('tourButton');await scene('phone-tours');
    assert.equal(await el('tourPanel').evaluate(d=>d.clientWidth===d.scrollWidth&&
      [...d.querySelectorAll('img')].every(i=>i.complete&&i.naturalWidth>0)),true);
    await page.keyboard.press('Escape');
    await click('water');await scene('phone-water');
    assert.equal(await el('lakePanel').evaluate(d=>d.clientWidth===d.scrollWidth),true);
    await page.keyboard.press('Escape');
    // Advance the live clock a few hundred milliseconds at a time. A
    // replay can move smoothly even when the scheduled roof is still
    // waiting on the slower lighting timer.
    await page.setViewportSize({width:960,height:720});
    await choose('weather','clear');
    if(await el('motion').getAttribute('title')==='Play motion')await click('motion');
    await page.evaluate(()=>{
      const draw=window.roofPose;
      window.roofPose=a=>{window.lastAperture=a;return draw(a)};
    });
    for(const camera of ['stadium','classic']){
      await view(camera);
      await page.waitForFunction(()=>document.getElementById('message').textContent==='');
      for(const opening of [true,false]){
        const time=Date.parse(opening?'2026-06-12T14:50Z':'2026-06-13T03:02Z');
        await page.evaluate(t=>window.checkTime=t,time);
        await click('live');
        await page.waitForFunction(s=>document.getElementById('status').textContent.includes(s),
          opening?'opening':'closing');
        const poses=await page.evaluate(async()=>{
          const series=[];
          for(let i=0;i<5;i++){
            window.checkTime+=300;
            const limit=performance.now()+3000;
            const previous=window.lastAperture;
            do{
              await new Promise(requestAnimationFrame);
            }while(window.lastAperture===previous&&performance.now()<limit);
            series.push(window.lastAperture);
          }
          return series;
        });
        for(let i=1;i<poses.length;i++){
          const d=poses[i]-poses[i-1];
          assert.ok(Math.abs(d-(opening?1:-1)*300/1200000)<1e-8,
            camera+' live '+(opening?'opening':'closing')+' moved in steps '+poses);
        }
      }
    }
    console.log('Subsecond live roof motion passed in both directions and both cameras');
    // A scene link must also restore on the first visit, independently
    // of the controls or saved entries in the existing document.
    await page.goto('about:blank');
    await page.goto(url+'#water?at=2026-06-12T18:00Z&sky=downpour&level=high&ice=open');
    await page.waitForSelector('main[aria-busy="false"]');
    assert.equal(await el('date').inputValue(),'2026-06-12');
    assert.equal(await text('time'),'14:00');
    assert.equal(await el('weather').inputValue(),'downpour');
    assert.equal(await el('level').inputValue(),'high');
    assert.equal(await el('ice').inputValue(),'open');
    assert.equal(await el('live').getAttribute('aria-pressed'),'false');
    await scene('linked-rain');
    assert.equal(await el('weatherIcon').getAttribute('href'),'#i-rain');
    await click('events');await click('sample');
    for(const [width,height] of [[1024,512],[915,412],[844,390],[740,360],[667,375],[568,320]]){
      await page.setViewportSize({width,height});
      await scene('landscape-'+width);
      const layout=await page.evaluate(()=>{
        const c=document.querySelector('.console'),art=document.getElementById('art');
        return [document.body.scrollHeight<=innerHeight+1,c.scrollHeight<=c.clientHeight+1,
          c.getBoundingClientRect().left>=art.getBoundingClientRect().right];
      });
      assert.deepEqual(layout,[true,true,true],'Landscape '+width);
    }
    await page.setViewportSize({width:844,height:390});
    await view('harbour');
    await click('expand');
    await page.waitForSelector('#expand[aria-pressed=true]');
    await scene('full-harbour');
    await click('expand');
    await page.waitForSelector('#expand[aria-pressed=false]');
    // Simulate a phone that cannot take a section into native full screen.
    await page.evaluate(()=>Object.defineProperty(document,'fullscreenEnabled',{value:false}));
    await click('expand');await page.waitForSelector('#art.fill');
    await click('lights');await page.keyboard.press('Escape');
    assert.equal(await el('expand').getAttribute('aria-pressed'),'true');
    await page.keyboard.press('Escape');
    await page.waitForSelector('#expand[aria-pressed=false]');
    assert.equal(await page.locator('header').evaluate(e=>e.inert),false);
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    console.log('Trains, orbit, 14 viewports, full screen and offline checks passed');
    await page.goto('about:blank');
    await page.setViewportSize({width:390,height:844});
    await page.goto(url+'#portfolio?at=2026-06-13T00:15Z&tour=weather');
    await page.waitForSelector('main[aria-busy=false] #art.portfolio');
    await page.waitForSelector('#tourButton.active');
    assert.equal(await el('skylineAngle').inputValue(),'portfolio');
    assert.equal(await text('time'),'20:15');
    assert.equal(await text('tourName'),'1 / 18');
    await page.waitForFunction(()=>document.getElementById('weather').value==='partly');
    await click('motion');
    const paused=await text('tourName');
    await page.waitForTimeout(3100);
    assert.equal(await text('tourName'),paused);
    await scene('phone-weather-cycle');
    for(const width of [320,360,390,430]){
      await page.setViewportSize({width,height:844});
      const clipped=await page.evaluate(()=>{
        const label=document.getElementById('weatherLabel'),prev=label.textContent;
        const clock=document.querySelector('.clockHero'),options=document.querySelector('.options');
        const bad=Object.values(Weather.presets).filter(p=>{
          label.textContent=p.name;
          return label.scrollWidth>label.clientWidth+1||clock.getBoundingClientRect().right>options.getBoundingClientRect().left;
        });
        label.textContent=prev;
        return bad.map(p=>p.name);
      });
      assert.deepEqual(clipped,[],'Weather names at '+width);
    }
    await choose('weather','hail');
    assert.equal(await text('tourName'),'Tours');
    assert.equal(await el('weather').inputValue(),'hail');
    await choose('weather','loop');
    assert.equal(await text('weatherLoop'),'Stop weather cycle');
    await choose('weather','loop');
    assert.equal(await text('weatherLoop'),'Cycle all 18');
    assert.equal(await text('tourName'),'Tours');
    await click('tourButton');await click('weatherCycle');
    assert.equal(await text('tourName'),'1 / 18');
    await click('tourButton');await click('weatherCycle');
    assert.equal(await text('tourName'),'Tours');
    await click('help');await choose('skylineAngle','city');
    await page.waitForSelector('#views [data-view="city"][aria-pressed=true]');
    await page.goto(url+'#teams');
    await page.waitForSelector('#fixtures[open] .clubChoice');
    assert.equal(await page.locator('.clubChoice').count(),94);
    await page.goto(url+'#events');
    await page.waitForSelector('#fixtures[open] #eventList');
    await page.goto(url+'#portfolio');
    await page.waitForSelector('#art.portfolio');
    assert.equal(await el('fixtures').evaluate(d=>d.open),false);
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    console.log('Weather playback, pause, manual override, linked cameras and all 94 teams passed');
  }finally{await browser.close()}
}
check(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});
