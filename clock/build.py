"""Build a standalone file or a static player with on-demand motion assets."""
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import argparse
import json

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'data'


def encode(name):
    return b64encode((DATA/name).read_bytes()).decode('ascii')


def web_asset(directory, name):
    source = DATA/name
    content = source.read_bytes()
    # Use a neutral extension so servers pass gzip bytes through unmodified.
    suffix = '.bin' if source.suffix == '.gz' else source.suffix
    asset = f'{source.stem}-{sha256(content).hexdigest()[:16]}{suffix}'
    (directory/asset).write_bytes(content)
    return asset


def build(destination, web=False):
    if web:
        destination.mkdir(parents=True, exist_ok=True)
    def image(name):
        if web:
            return web_asset(destination, name)
        return 'data:image/png;base64,'+encode(name)
    data = {name:image(name+'.png')
            for name in ('ambient','night','heights','surface','dome','dome-heights')}
    data['roofMap'] = data.pop('dome-heights')
    data['day'] = data.pop('ambient')
    page = (ROOT/'player.html').read_text()
    for name in ('solar','feed','weather','render','bookmarks','app'):
        page = page.replace('/*'+name.upper()+'*/',(ROOT/(name+'.js')).read_text())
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
        f.write(json.dumps([(ROOT/file).read_text() for file in ('air.frag','fall.vert','fall.frag')])+postlude)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,nargs='?')
    parser.add_argument('--web',action='store_true',help='Create a static directory instead of a single file')
    args = parser.parse_args()
    if args.web and not args.output:
        parser.error('--web requires an output directory')
    build(args.output or ROOT/'Toronto.html', args.web)
