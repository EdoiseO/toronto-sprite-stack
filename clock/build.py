"""Pack a portable, offline canvas player. Requires only the Python standard library."""
from base64 import b64encode
from pathlib import Path
import argparse
import json

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'data'


def encode(name):
    return b64encode((DATA/name).read_bytes()).decode('ascii')


def build(destination):
    data = {name:'data:image/png;base64,'+encode(name+'.png')
            for name in ('ambient','night','heights','surface','dome','dome-heights')}
    data['roofMap'] = data.pop('dome-heights')
    data['day'] = data.pop('ambient')
    page = (ROOT/'player.html').read_text()
    for name in ('solar','feed','weather','render','app'):
        page = page.replace('/*'+name.upper()+'*/',(ROOT/(name+'.js')).read_text())
    prelude,postlude = page.split('/*DATA*/')
    with destination.open('w',encoding='utf-8') as f:
        f.write(prelude)
        f.write(json.dumps(data)+',')
        f.write((DATA/'camera.json').read_text()+',')
        f.write(json.dumps((ROOT/'light.frag').read_text())+',[')
        for i in range(12):
            if i:
                f.write(',')
            f.write('"'+encode(f'part-{i:02}.gz')+'"')
        f.write('],'+(DATA/'games.json').read_text()+',')
        f.write(json.dumps([(ROOT/file).read_text() for file in ('air.frag','fall.vert','fall.frag')])+postlude)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,nargs='?',default=ROOT/'Toronto.html')
    build(parser.parse_args().output)
