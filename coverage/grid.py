"""Build the Toronto coverage grid once. A check never rewrites contributor work."""
import argparse
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'clock/data'
SOURCE = ROOT / 'source/toronto-railway-lands'
FILE = HERE / 'tiles.geojson'
sys.path.insert(0, str(SOURCE))
from district_ground import LAT_METRES, LON_METRES, ORIGIN, local
from district_blocks import SITES
from neighbours import TURNTABLE
from orbit_map import site_plan

# Fixed scene metres. Fail on changed bounds rather than move a contributor's ID.
WEST = NORTH = -1984
SIZE = 128
SIDE = 32
EAST = SOUTH = WEST + SIDE * SIZE
BOUNDS = [WEST, NORTH, EAST, SOUTH]
X_EDGES = range(WEST, EAST, SIZE)
Y_EDGES = range(NORTH, SOUTH, SIZE)
STATUSES = ('unreviewed', 'ok', 'needs-work', 'claimed', 'in-review', 'approved')
INITIAL = dict(status='unreviewed', owner=None, claimed_at=None, pr=None, notes='')
CREDIT = ('Contains information licensed under the Open Government Licence – Toronto. '
          '© OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright')


def tile_id(x, y):
    """North and west inclusive. Use scene points before any geographic rounding."""
    if not (WEST <= x < EAST and NORTH <= y < SOUTH):
        raise ValueError(f'Off the ground: {x}, {y}')
    col = bisect_right(X_EDGES, x)
    row = bisect_right(Y_EDGES, y)
    return f'R{row:02d}-C{col:02d}'


def lonlat(x, y):
    return [round(ORIGIN[0] + x / LON_METRES, 8),
            round(ORIGIN[1] - y / LAT_METRES, 8)]


def feature(key, kind, coords, **meta):
    return dict(type='Feature', id=key, properties=dict(id=key, **INITIAL, **meta),
                geometry=dict(type=kind, coordinates=coords))


def tiles():
    # A red byte of 64 is a pier, 255 is water. See orbit_export.ground_maps.
    with Image.open(DATA / 'orbit-water.png') as image:
        if image.size != (EAST - WEST, SOUTH - NORTH):
            raise ValueError('The ground mask must have one pixel per scene metre')
        red = np.asarray(image.getchannel('R'))
    if not np.isin(red, [0, 64, 255]).all():
        raise ValueError('Unknown surface in the ground mask')
    water = (red == 255).reshape(SIDE, SIZE, SIDE, SIZE).sum(axis=(1, 3))
    for r, c in np.ndindex(SIDE, SIDE):
        x, y = WEST + c * SIZE, NORTH + r * SIZE
        ring = [lonlat(x, y), lonlat(x, y + SIZE), lonlat(x + SIZE, y + SIZE),
                lonlat(x + SIZE, y), lonlat(x, y)]
        n = water[r, c]
        surface = 'land' if n == 0 else 'water' if n == SIZE**2 else 'mixed'
        yield feature(tile_id(x, y), 'Polygon', [ring], surface=surface)


def ring_tiles(rings):
    """Find secondary tiles for orientation using the survey at 1 m resolution."""
    points = [p for ring in rings for p in ring]
    left, top = np.floor(np.min(points, axis=0)).astype(int)
    right, bottom = np.ceil(np.max(points, axis=0)).astype(int)
    mask = Image.new('1', (right - left + 1, bottom - top + 1))
    draw = ImageDraw.Draw(mask)
    for i, ring in enumerate(rings):
        draw.polygon([(x - left, y - top) for x, y in ring], fill=int(i == 0))
    ys, xs = np.nonzero(mask)
    return {tile_id(x + left, y + top) for x, y in zip(xs, ys)}


def landmark(key, name, xy, vicinity):
    # Only the home tile can be claimed. Other tiles are hints, not outlines.
    home = tile_id(*xy)
    return feature('L-' + key.upper().replace('_', '-'), 'Point', lonlat(*xy),
                   name=name, home_tile=home, other_tiles=sorted(vicinity - {home}))


def landmarks(anchors):
    survey = json.loads((SOURCE / 'survey/landmarks.json').read_text(encoding='utf-8'))
    for key, record in sorted(survey.items()):
        ring = np.array([local(p) for p in record['lonlat']])
        midpoint = (ring.min(axis=0) + ring.max(axis=0)) / 2
        if key == 'turntable':
            xy = local(TURNTABLE)
        elif key == 'simcoe':
            xy = next((x, y) for name, x, y, _ in SITES if name == 'Simcoe Place')
        elif key == 'park':
            xy = midpoint
        else:
            xy = anchors[key][:2]
        if key == 'stadium':
            ring += xy - midpoint  # the entire ballpark moved to clear the tracks
        yield landmark(key, record['name'], xy, ring_tiles([ring]))

    # City roof parts. Filter by object for the arena to exclude the adjacent
    # office block with the same building ID. Other placements: orbit_landmarks.py.
    roofs = json.loads((SOURCE / 'survey/district_extension.json').read_text())['roofs']
    for key, name, xy, building, objects in (
        ('arena', 'Scotiabank Arena', anchors['arena'][:2], 461255, {53391, 53446}),
        ('city-hall', 'Toronto City Hall', (254, -1214), 458176, None),
        ('old-city-hall', 'Old City Hall', (432, -1119), 461026, None),
        ('gooderham', 'Gooderham Building', (1034, -645.5), 461440, None),
    ):
        vicinity = set()
        for obj, bid, _, parts in roofs:
            if bid == building and (objects is None or obj in objects):
                for part in parts:
                    vicinity.update(ring_tiles(part))
        if not vicinity:
            raise ValueError(f'Missing City footprint for {name}')
        yield landmark(key, name, xy, vicinity)

    # The two pairs are separate towers. Use upper plates, not shared podiums.
    for key, name, xy, heights in (
        ('cibc-141', 'CIBC Square · 141 Bay', (732, -331), (224, 244)),
        ('cibc-81', 'CIBC Square · 81 Bay', (762, -171), (220, 242)),
        ('concord-west', 'Concord Canada House', (-451, 171), (216, 232)),
        ('concord-east', 'Concord Canada House', (-409, 133), (188, 204)),
        ('skytower', 'SkyTower at Pinnacle One Yonge', (982, -85), (66, 190, 284, 352)),
    ):
        height, east, south = site_plan(name)
        use = np.isin(height, heights)
        if not use.any():
            raise ValueError(f'Missing roof for {key}')
        if key.startswith('concord'):
            name += ' · ' + key.split('-')[1].title()
        yield landmark(key, name, xy, {tile_id(x, y) for x, y in zip(east[use], south[use])})


def build():
    scene = json.loads((DATA / 'orbit.json').read_text())
    if scene['bounds'] != BOUNDS:
        raise ValueError('Ground changed. Review the boundary before moving any tile.')
    return dict(type='FeatureCollection', bbox=lonlat(WEST, SOUTH) + lonlat(EAST, NORTH),
                grid=dict(bounds=BOUNDS, tile_metres=SIZE, rows=SIDE, columns=SIDE),
                attribution=CREDIT, features=[*tiles(), *landmarks(scene['anchors'])])


def encode(data):
    """One feature per line keeps a claim to one readable change."""
    def compact(obj):
        return json.dumps(obj, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    head = compact({k: v for k, v in data.items() if k != 'features'})[:-1]
    return head + ',"features":[\n' + ',\n'.join(map(compact, data['features'])) + '\n]}\n'


def unique_keys(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('Duplicate JSON key')
    return fields


def read(path=FILE):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)


def check(data):
    """Validate immutable geography separately from mutable review fields."""
    expected = build()
    rows = data.get('features') if isinstance(data, dict) else None
    if not isinstance(rows, list) or len(rows) != len(expected['features']):
        raise ValueError('Unexpected feature count')
    seen = set()
    for row, base in zip(rows, expected['features']):
        key = base['id']
        if key in seen or not isinstance(row, dict) or row.get('id') != key:
            raise ValueError(f'Expected one feature {key} in grid order')
        seen.add(key)
        p = row.get('properties')
        if not isinstance(p, dict) or not INITIAL.keys() <= p.keys():
            raise ValueError(f'{key}: missing review fields')
        if p['status'] not in STATUSES or not isinstance(p['notes'], str):
            raise ValueError(f'{key}: invalid status or notes')
        if any(p[k] is not None and not isinstance(p[k], str) for k in ('owner', 'claimed_at')):
            raise ValueError(f'{key}: invalid owner or claim date')
        if p['pr'] is not None and (type(p['pr']) is not int or p['pr'] < 1):
            raise ValueError(f'{key}: use a positive pull request number')
        if 'home_tile' in p and (p['owner'] or p['claimed_at'] or p['status'] == 'claimed'):
            raise ValueError(f'{key}: claim the home tile')
        base['properties'].update({k: p[k] for k in INITIAL})
        if row != base:
            raise ValueError(f'{key}: check identity, geography or unexpected fields')
    if expected != data:
        raise ValueError('Unexpected collection metadata')


def initialise(path=FILE):
    content = encode(build())
    with path.open('x', encoding='utf-8', newline='\n') as out:
        out.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--init', action='store_true', help='create once, refuse an existing file')
    mode.add_argument('--check', action='store_true', help='validate the checked-in file')
    args = parser.parse_args()
    try:
        if args.init:
            initialise()
        data = read()
        check(data)
        if FILE.read_bytes() != encode(data).encode():
            raise ValueError('Keep the canonical layout, one feature per line')
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    surfaces = Counter(f['properties'].get('surface', 'landmark') for f in data['features'])
    print(f'{SIDE * SIDE} tiles at {SIZE} m · {surfaces["land"]} land · {surfaces["mixed"]} mixed'
          f' · {surfaces["water"]} water · {surfaces["landmark"]} landmarks')


if __name__ == '__main__':
    main()
