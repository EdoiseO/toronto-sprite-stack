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
    /toronto-sprite-stack\/tree\/feature\/toronto-solar-clock$/);
  return page;
}

async function check() {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined});
  try {
    const full = await openViewer(browser, false);
    await full.click('#day');
    assert.equal(await full.locator('#day').getAttribute('aria-pressed'), 'true');
    await full.keyboard.press('Escape');
    await full.waitForSelector('#invite');
    assert.equal(await full.locator('#invite').getAttribute('aria-expanded'), 'false');
    await full.close();

    const phone = await openViewer(browser, true);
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
