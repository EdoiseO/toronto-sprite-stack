// Browser smoke test for the two built files. No network or real share sheet.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');
const directory = path.resolve(process.argv[2] || path.join(__dirname, 'dist'));

async function openViewer(browser, mobile) {
  const page = await browser.newPage({
    offline: true,
    reducedMotion: 'reduce',
    viewport: mobile ? {width: 390, height: 844} : {width: 1280, height: 844},
    isMobile: mobile,
    hasTouch: mobile,
  });
  await page.addInitScript(() => {
    Object.defineProperties(navigator, {
      share: {value: undefined, writable: true},
      canShare: {value: undefined, writable: true},
    });
  });
  const file = mobile ? 'Explore-the-skyline-mobile.html' : 'Explore-the-skyline.html';
  await page.goto(pathToFileURL(path.join(directory, file)).href);
  const art = await page.locator('#art').boundingBox();
  const market = await page.locator('#market').boundingBox();
  const [w, h] = mobile ? [170 / 346, 128.8492 / 208] : [568 / 1160, 418.89 / 658];
  assert.ok(Math.abs(market.width - art.width * w) < .1);
  assert.ok(Math.abs(market.height - art.height * h) < .1);
  for (const [axis, size] of [['x', 'width'], ['y', 'height']]) {
    const centre = r => r[axis] + r[size] / 2;
    assert.ok(Math.abs(centre(art) - centre(market)) < .1, 'Student Market centred on ' + axis);
  }
  const button = page.locator('#invite');
  assert.equal(await button.getAttribute('aria-expanded'), 'false');
  const press = () => mobile ? button.tap() : button.click();
  await press();
  assert.equal(await button.getAttribute('aria-expanded'), 'true');
  assert.equal(await page.locator('#viewer').isVisible(), false);
  await press();
  await page.waitForSelector('#save');
  assert.equal(await page.locator('#market').isVisible(), false);
  assert.equal(await page.locator('#film').evaluate(video => video.paused), true);
  assert.match(await page.locator('#tools a, #controls a').getAttribute('href'),
    /toronto-sprite-stack\/tree\/feature\/portfolio-tower-left$/);
  return page;
}

async function checkLoops(page, mobile) {
  const press = id => mobile ? page.tap(id) : page.click(id);
  const video = id => page.locator('#'+id);
  await press('#motion');
  await page.waitForFunction(() => document.querySelector('#film').currentTime > .1);
  await video('film').evaluate(v => { v.currentTime = 29.25; });
  await page.waitForFunction(() => !document.querySelector('#film').seeking);
  await press('#day');
  await page.waitForFunction(() => {
    const v = document.getElementById('dayFilm');
    return !v.paused && !v.seeking && v.currentTime > 29 && v.classList.contains('playing');
  });
  const clocks = await page.evaluate(() => [...document.querySelectorAll('video')].map(v =>
    [v.currentTime, v.duration, v.paused, v.loop, v.videoWidth, v.videoHeight]));
  assert.deepEqual(clocks[0].slice(1), [60, true, true, 2320, 1316]);
  assert.deepEqual(clocks[1].slice(1), [60, false, true, 2320, 1316]);
  assert.ok(Math.abs(clocks[1][0]-clocks[0][0]) < 1);
  await video('dayFilm').evaluate(v => { v.currentTime = v.duration - .15; });
  await page.waitForFunction(() => {
    const v = document.getElementById('dayFilm');
    return !v.paused && !v.seeking && v.currentTime < 2 && getComputedStyle(v).opacity === '1';
  });
  await press('#night');
  await page.waitForFunction(() => {
    const v = document.getElementById('film');
    return !v.paused && !v.seeking && v.currentTime < 3;
  });
  await press('#motion');
  assert.ok(await page.evaluate(() => [...document.querySelectorAll('video')].every(v => v.paused)));
}

// Verify motion behind the project window before the viewer is expanded.
// This also catches unintended drift in Student Market during playback.
async function checkBackdrop(browser, mobile) {
  const page = await browser.newPage({
    offline: true, reducedMotion: 'no-preference',
    viewport: mobile ? {width: 390, height: 844} : {width: 1280, height: 844},
    isMobile: mobile, hasTouch: mobile,
  });
  const file = path.join(__dirname, mobile ? 'mobile.html' : 'desktop.html');
  await page.goto(pathToFileURL(file).href);
  const market = page.locator('#market');
  const before = await market.boundingBox();
  await page.waitForFunction(() => {
    const film = document.getElementById('film');
    return !film.paused && film.currentTime > 1 && film.muted && getComputedStyle(film).opacity === '1';
  });
  assert.deepEqual(await market.boundingBox(), before);
  assert.equal(await market.getAttribute('href'), 'https://student-market-of-toronto.vercel.app/');
  await page.emulateMedia({reducedMotion: 'reduce'});
  await page.waitForFunction(() => [...document.querySelectorAll('video')].every(
    f => f.paused && !f.classList.contains('playing')));
  await page.close();
}

async function check() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined});
  try {
    await checkBackdrop(browser, false);
    await checkBackdrop(browser, true);
    const full = await openViewer(browser, false);
    await checkLoops(full, false);
    await full.click('#day');
    assert.equal(await full.locator('#day').getAttribute('aria-pressed'), 'true');
    await full.keyboard.press('Escape');
    await full.waitForSelector('#invite');
    assert.equal(await full.locator('#invite').getAttribute('aria-expanded'), 'false');
    await full.close();

    const phone = await openViewer(browser, true);
    await checkLoops(phone, true);
    await phone.tap('#save');
    const preview = phone.locator('#saveDialog[open] img');
    await preview.waitFor();
    assert.deepEqual(await preview.evaluate(async img => {
      await img.decode();
      return [img.naturalWidth, img.naturalHeight];
    }), [740, 1316]);
    await phone.tap('#done');
    await phone.setViewportSize({width: 844, height: 390});
    await phone.waitForFunction(() => document.querySelector('#art').clientWidth > 600);
    await phone.tap('#day');
    await phone.evaluate(() => {
      navigator.canShare = () => true;
      navigator.share = async ({files}) => {
        const bitmap = await createImageBitmap(files[0]);
        window.shared = [files[0].type, bitmap.width, bitmap.height];
        bitmap.close();
        throw new DOMException('Cancelled', 'AbortError');
      };
    });
    await phone.tap('#save');
    await phone.waitForFunction(() => window.shared);
    assert.deepEqual(await phone.evaluate(() => window.shared), ['image/png', 1760, 990]);
    assert.equal(await preview.isVisible(), false);
    await phone.tap('#exit');
    await phone.waitForSelector('#invite');
    assert.equal(await phone.locator('#invite').getAttribute('aria-expanded'), 'false');
    console.log('Desktop and mobile checks passed.');
  } finally {
    await browser.close();
  }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
