"""Build a standalone file, static player, or server-backed scoreboard."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import argparse
import json
from zlib import crc32

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'data'


def encode(name):
    return b64encode((DATA/name).read_bytes()).decode('ascii')


def indices(png):
    """Expose one byte per texel to WebGL without expanding an indexed PNG.

    The export uses opaque 8-bit palettes. These PNGs have the same scanline
    layout and filters as 8-bit grayscale. Keep the compressed rows unchanged
    and send the original palette once, in a 256-column lookup texture.
    """
    if png[24:29]!=bytes((8,3,0,0,0)) or png[37:41]!=b'PLTE':
        raise ValueError('The orbit exporter must supply 8-bit palette images')
    count = int.from_bytes(png[33:37], 'big')
    header = png[12:25]+bytes((0,))+png[26:29]
    rgb = png[41:41+count].ljust(768, b'\x00')
    gray = png[:12]+header+crc32(header).to_bytes(4,'big')+png[45+count:]
    return gray, rgb


def web_asset(directory, name, content=None):
    source = DATA/name
    if content is None:
        content = source.read_bytes()
    # Use a neutral extension so servers pass gzip bytes through unmodified.
    suffix = '.bin' if source.suffix == '.gz' else source.suffix
    asset = f'{source.stem}-{sha256(content).hexdigest()[:16]}{suffix}'
    (directory/asset).write_bytes(content)
    return asset


def build(destination, web=False, crests=True, worker=False):
    if worker:
        server = destination/'server'
        server.mkdir(parents=True, exist_ok=True)
        (server/'index.js').write_bytes((ROOT/'score-worker.mjs').read_bytes())
        destination = destination/'client'
        web = True
    if web:
        destination.mkdir(parents=True, exist_ok=True)
    palette = bytearray()
    def image(name):
        content = (DATA/name).read_bytes()
        if name in ('orbit-ground.png','orbit-dark.png','orbit-night.png'):
            content, rgb = indices(content)
            palette.extend(rgb)
        if web:
            return web_asset(destination, name, content)
        return 'data:image/png;base64,'+b64encode(content).decode('ascii')
    data = {name:image(name+'.png')
            for name in ('ambient','night','heights','surface','dome','dome-heights')}
    data['roofMap'] = data.pop('dome-heights')
    data['day'] = data.pop('ambient')
    styles = '\n'.join((ROOT/name).read_text() for name in ('style.css', 'fixtures.css'))
    page = (ROOT/'player.html').read_text().replace('/*STYLE*/',styles)
    if worker:
        page = page.replace('<meta charset="utf-8">','<meta charset="utf-8">\n<meta name="score-api" content="/api/scores">')
    for tour in ('cycle','weather','dusk','game','replay'):
        page = page.replace('/*TOUR_'+tour.upper()+'*/',encode('tour-'+tour+'.jpg'))
    for name in ('solar','feed','weather','render','bookmarks','camera','marquees','landmarks','places','lake','rail','orbit','crests','scores','events','fixtures','app'):
        source = '' if name=='crests' and not crests else (ROOT/(name+'.js')).read_text()
        page = page.replace('/*'+name.upper()+'*/',source)
    readings = json.loads((DATA/'lake.json').read_text())
    page = page.replace('/*LEVELS*/', json.dumps(readings, allow_nan=False))
    prelude,postlude = page.split('/*DATA*/')
    output = destination/'index.html' if web else destination
    with output.open('w',encoding='utf-8') as f:
        f.write(prelude)
        f.write(json.dumps(data)+',')
        f.write((DATA/'camera.json').read_text()+',')
        f.write(json.dumps((ROOT/'light.frag').read_text())+',[')
        for i in range(12):
            if i:
                f.write(',')
            name = f'part-{i:02}.gz'
            if web:
                f.write(json.dumps({'url':web_asset(destination, name), 'size':(DATA/name).stat().st_size}))
            else:
                f.write('"'+encode(name)+'"')
        f.write('],'+(DATA/'games.json').read_text()+',')
        f.write(json.dumps([(ROOT/file).read_text() for file in ('air.frag','fall.vert','fall.frag')])+',')
        mesh = DATA/'orbit.gz'
        world = dict(
            meta=json.loads((DATA/'orbit.json').read_text()),
            streets=json.loads((DATA/'streets.json').read_text()),
            shader=(ROOT/'orbit.glsl').read_text()+'\n'+(ROOT/'landmarks.glsl').read_text(),
            lake=(ROOT/'lake.glsl').read_text(),
            mesh={'url':web_asset(destination,mesh.name),'size':mesh.stat().st_size}
                 if web else encode(mesh.name),
            images=[image('orbit-'+k+'.png') for k in ('ground','dark','water','day','night')],
            palette=b64encode(palette).decode('ascii')
        )
        f.write(json.dumps(world)+',')
        events = {k:json.loads((DATA/(k+'.json')).read_text()) for k in ('opponents','nearby')}
        f.write(json.dumps(events).replace('</','<\\/')+',')
        trains = json.loads((DATA/'union.json').read_text())
        f.write(json.dumps(trains,separators=(',',':')).replace('</','<\\/')+postlude)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,nargs='?')
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--worker',action='store_true',help='Build client assets and the same-origin score service')
    target.add_argument('--web',action='store_true',help='Create a static directory instead of a single file')
    parser.add_argument('--no-crests', action='store_true', help='Use team codes without league artwork')
    args = parser.parse_args()
    if (args.web or args.worker) and not args.output:
        parser.error('--web and --worker require an output directory')
    build(args.output or ROOT/'Toronto.html', args.web, not args.no_crests, args.worker)
