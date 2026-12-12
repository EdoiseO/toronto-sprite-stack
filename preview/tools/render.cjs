// Run via build.py. Both loops share the production light and weather shaders.
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');
const clock = path.resolve(__dirname, '../../clock');
const load = name => fs.readFileSync(path.join(clock, name), 'utf8');
const base64 = name => fs.readFileSync(path.join(clock, 'data', name), 'base64');

async function setup({urls, camera, shader, games, weatherShaders, kind}) {
  const canvas = (width, height) => Object.assign(document.createElement('canvas'), {width, height});
  const c = canvas(2320, 1316);
  const images = {};
  for (const [key, src] of Object.entries(urls)) {
    const image = new Image();
    image.src = src;
    await image.decode();
    images[key] = image;
  }
  const paint = await renderer(c, images, camera, shader, weatherShaders);
  const date = '2026-06-12';
  const range = Toronto.day(date);
  const out = canvas(1160, 658);
  const ctx = out.getContext('2d');
  const web = canvas(812, 460);
  const final = web.getContext('2d');
  final.imageSmoothingQuality = 'high';
  let last = -1, frames;
  async function loadMotion(index) {
    const part = Math.floor(index / 80);
    if (part !== last) {
      frames = await decode(await getPart(part));
      last = part;
    }
    return frames[index % 80];
  }
  function draw(minute, preset, motion, seconds) {
    const time = range.start + minute * 60000;
    const model = Toronto.model(time);
    model.weather = Weather.profile(preset);
    Object.assign(model, Toronto.stadium(time, range, games[date], model.weather.closed));
    model.roofFrame = Math.round((1 - model.aperture) * 95);
    paint(model, false, motion, seconds, true);
  }
  function png() {
    if (c.getContext('webgl2').getError()) throw Error('WebGL error');
    final.drawImage(out, 0, 0, 812, 460);
    return web.toDataURL('image/png').split(',')[1];
  }

  // Pairs of animation seconds and Toronto clock minutes, crossing midnight.
  const beats = [[0,1286.25],[.9,1372],[3.35,1392],[3.9,1432],[4,1440],
    [7.8,1680],[8.55,1718],[9.4,1760],[10.45,1808],[11.6,1928],[12.4,2080],
    [14.9,2100],[15.9,2310],[16.85,2520],[17.5,2625],[18,2655],[19,2694],[20,2726.25]];
  const sky = [[0,'clear'],[3.25,'clear'],[3.95,'rain'],[4.85,'rain'],[5.45,'snow'],[6.05,'snow'],
    [6.72,'blizzard'],[7.29,'blizzard'],[8,'settled'],[8.45,'settled'],[9.3,'clear'],
    [14.9,'clear'],[15.54,'partly'],[16.23,'partly'],[17.14,'clear'],[20,'clear']];
  function at(list, t) {
    const k = list.findIndex(([s]) => s > t);
    const [a, u] = list[k - 1], [b, v] = list[k];
    return [u, v, (t - a) / (b - a)];
  }
  if (kind === 'cycle') {
    window.shot = async f => {
      const t = f / 12;
      const [a, b, r] = at(beats, t);
      const minute = (a + (b - a) * r) % 1440;
      const motion = await loadMotion((48 + f * 4) % 960);
      const [first, second, u] = at(sky, t);
      draw(minute, first, motion, t + 3.5);
      ctx.drawImage(c, 0, 0, 1160, 658);
      if (first !== second && u > 0) {
        draw(minute, second, motion, t + 3.5);
        ctx.globalAlpha = u * u * (3 - 2 * u);
        ctx.drawImage(c, 0, 0, 1160, 658);
        ctx.globalAlpha = 1;
      }
      return png();
    };
    return 240;
  }

  const sequence = [['clear',990],['partly',990],['wind',990],['haze',1110],
    ['overcast',1140],['low',1220],['fog',1240],['drizzle',1270],['rain',1295],
    ['downpour',1300],['thunder',1300],['hail',1300],['freezing',1300],['mix',1300],
    ['flurries',1300],['snow',1300],['blizzard',1300],['settled',1300]];
  // Keep the previous scene without its badge. Seed the dissolve across the loop.
  const hold = canvas(1160, 658);
  const copy = hold.getContext('2d');
  draw(1300, 'settled', await loadMotion(297), 66.31);
  copy.drawImage(c, 0, 0, 1160, 658);
  window.shot = async index => {
    const f = index * 3;
    const shot = Math.floor(f / 48);
    const [preset, minute] = sequence[shot];
    draw(minute, preset, await loadMotion((f + 396) % 960), f / 16 + 12.5);
    ctx.drawImage(c, 0, 0, 1160, 658);
    const offset = f % 48;
    if (offset === 45) copy.drawImage(out, 0, 0);
    if (offset < 9) {
      ctx.globalAlpha = (9 - offset) / 12;
      ctx.drawImage(hold, 0, 0);
      ctx.globalAlpha = 1;
    }
    const name = Weather.presets[preset].name;
    ctx.font = '500 22px -apple-system, system-ui, sans-serif';
    const width = ctx.measureText(name).width + 89;
    const x = 1135 - width, y = 580;
    ctx.fillStyle = 'rgba(7,13,21,.86)';
    ctx.beginPath();
    ctx.roundRect(x, y, width, 51, 9);
    ctx.fill();
    ctx.fillStyle = '#f6ac73';
    ctx.font = '16px Menlo,monospace';
    ctx.fillText(String(shot + 1).padStart(2, '0'), x + 16, y + 31);
    ctx.fillRect(x + 49, y + 15, 1, 21);
    ctx.fillStyle = '#ffffff';
    ctx.font = '500 22px -apple-system, system-ui, sans-serif';
    ctx.fillText(name, x + 65, y + 33);
    return png();
  };
  return sequence.length * 16;
}

async function main(kind, folder) {
  if (!['cycle', 'weather'].includes(kind) || !folder) throw Error('Use build.py');
  fs.mkdirSync(folder);
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || undefined,
    args: ['--enable-unsafe-swiftshader', '--disable-background-networking'],
  });
  try {
    const page = await browser.newPage({offline: true});
    await page.exposeFunction('getPart', i => base64('part-' + String(i).padStart(2, '0') + '.gz'));
    await page.addScriptTag({content: ['solar.js', 'weather.js', 'render.js'].map(load).join('\n')});
    const names = {day: 'ambient', night: 'night', surface: 'surface', heights: 'heights', dome: 'dome', roofMap: 'dome-heights'};
    const count = await page.evaluate(setup, {
      kind,
      urls: Object.fromEntries(Object.entries(names).map(([k, v]) => [k, 'data:image/png;base64,' + base64(v + '.png')])),
      weatherShaders: ['air.frag', 'fall.vert', 'fall.frag'].map(load),
      camera: JSON.parse(load('data/camera.json')),
      shader: load('light.frag'),
      games: JSON.parse(load('data/games.json')),
    });
    for (let i = 0; i < count; i++) {
      const png = await page.evaluate(f => window.shot(f), i);
      fs.writeFileSync(path.join(folder, String(i).padStart(3, '0') + '.png'), Buffer.from(png, 'base64'));
    }
  } finally {
    await browser.close();
  }
}

main(...process.argv.slice(2)).catch(error => { console.error(error); process.exitCode = 1; });
