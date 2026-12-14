"""Build the Toronto coverage grid once. A check never rewrites contributor work."""
import argparse
from bisect import bisect_right
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FILE = HERE / 'tiles.geojson'
ORIGIN = (-79.38712005, 43.64256515)
LON_METRES = 111319.49 * math.cos(math.radians(43.643))
LAT_METRES = 111102.
POINTS = ('AQUARIUM CBC CONCERT HOTEL MTCC-NORTH MTCC-SOUTH PARK ROUNDHOUSE SIMCOE '
          'STADIUM STATION TOWER TURNTABLE ARENA CITY-HALL OLD-CITY-HALL GOODERHAM '
          'CIBC-141 CIBC-81 CONCORD-WEST CONCORD-EAST SKYTOWER').split()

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
    return [round(ORIGIN[0] + float(x) / LON_METRES, 8),
            round(ORIGIN[1] - float(y) / LAT_METRES, 8)]


def feature(key, kind, coords, **meta):
    return dict(type='Feature', id=key, properties=dict(id=key, **INITIAL, **meta),
                geometry=dict(type=kind, coordinates=coords))


def tiles(surfaces):
    for index in range(SIDE**2):
        r, c = divmod(index, SIDE)
        x, y = WEST + c * SIZE, NORTH + r * SIZE
        ring = [lonlat(x, y), lonlat(x, y + SIZE), lonlat(x + SIZE, y + SIZE),
                lonlat(x + SIZE, y), lonlat(x, y)]
        yield feature(tile_id(x, y), 'Polygon', [ring], surface=surfaces[index])


def landmark(key, name, xy, vicinity):
    # Only the home tile can be claimed. Other tiles are hints, not outlines.
    home = tile_id(*xy)
    return feature('L-' + key.upper().replace('_', '-'), 'Point', lonlat(*xy),
                   name=name, home_tile=home, other_tiles=sorted(vicinity - {home}))


def collection(rows):
    return dict(type='FeatureCollection', bbox=lonlat(WEST, SOUTH) + lonlat(EAST, NORTH),
                grid=dict(bounds=BOUNDS, tile_metres=SIZE, rows=SIDE, columns=SIDE),
                attribution=CREDIT, features=rows)


def build():
    from scene_grid import sample
    surfaces, points = sample(BOUNDS, SIZE, tile_id, (ORIGIN, LON_METRES, LAT_METRES))
    data = collection([*tiles(surfaces), *(landmark(*args) for args in points)])
    check(data)
    return data


def encode(data):
    """One feature per line keeps a claim to one readable change."""
    def compact(obj):
        return json.dumps(obj, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    head = compact({k: v for k, v in data.items() if k != 'features'})[:-1]
    return head + ',"features":[\n' + ',\n\n'.join(map(compact, data['features'])) + '\n]}\n'


def unique_keys(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError('Duplicate JSON key')
    return fields


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique_keys)


def read(path=FILE):
    return parse(path.read_bytes())


def check_point(row, tile_ids):
    key, p = row['id'], row['properties']
    pt = row['geometry'].get('coordinates') if isinstance(row['geometry'], dict) else None
    if (not isinstance(pt, list) or len(pt) != 2 or
            not all(type(n) in (float, int) and math.isfinite(n) for n in pt) or
            row['geometry'] != dict(type='Point', coordinates=pt)):
        raise ValueError(f'{key}: expected a longitude and latitude')
    x, y = pt
    # Use the published boundaries, exactly as rounded on each side of a seam.
    col = bisect_right([lonlat(a, NORTH)[0] for a in X_EDGES], x)
    index = bisect_right([-lonlat(WEST, b)[1] for b in Y_EDGES], -y)
    east, south = lonlat(EAST, SOUTH)
    if x >= east or y <= south or p['home_tile'] != f'R{index:02d}-C{col:02d}':
        raise ValueError(f'{key}: location and home tile disagree')
    others = p['other_tiles']
    if (not isinstance(p['name'], str) or not p['name'].strip() or
            p['home_tile'] not in tile_ids or not isinstance(others, list) or
            not all(isinstance(k, str) and k in tile_ids for k in others) or
            others != sorted(set(others) - {p['home_tile']})):
        raise ValueError(f'{key}: invalid landmark metadata')


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', value):
        raise ValueError('Use a UTC timestamp such as 2026-12-14T16:00:00Z')
    return datetime.fromisoformat(value)


def check_state(p):
    key = p['id']
    if p['status'] not in STATUSES or not isinstance(p['notes'], str):
        raise ValueError(f'{key}: invalid status or notes')
    if p['pr'] is not None and (type(p['pr']) is not int or p['pr'] < 1):
        raise ValueError(f'{key}: use a positive pull request number')
    if p['status'] in ('approved', 'in-review') and not p['pr']:
        raise ValueError(f'{key}: missing pull request')
    if p['status'] == 'unreviewed' and p['pr'] is not None:
        raise ValueError(f'{key}: unreviewed tiles have no pull request')
    if 'home_tile' in p:
        if p['owner'] is not None or p['claimed_at'] is not None or p['status'] == 'claimed':
            raise ValueError(f'{key}: claim the home tile')
    elif p['status'] in ('claimed', 'in-review'):
        if (not isinstance(p['owner'], str) or len(p['owner']) > 39 or
                not re.fullmatch(r'[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*', p['owner'])):
            raise ValueError(f'{key}: use a GitHub username without @')
        try:
            timestamp(p['claimed_at'])
        except ValueError as exc:
            raise ValueError(f'{key}: invalid claimed_at UTC timestamp') from exc
    elif p['owner'] is not None or p['claimed_at'] is not None:
        raise ValueError(f'{key}: clear the owner and claim date when work ends')


def check(data):
    """Check the stable contract with the standard library, independently of art."""
    rows = data.get('features') if isinstance(data, dict) else None
    if not isinstance(rows, list) or len(rows) != SIDE**2 + len(POINTS):
        raise ValueError('Unexpected feature count')
    if data != collection(rows):
        raise ValueError('Unexpected collection metadata')
    polygons = {f['id']: f['geometry'] for f in tiles([None] * SIDE**2)}
    keys = [*polygons, *('L-' + label for label in POINTS)]
    for key, row in zip(keys, rows):
        if (not isinstance(row, dict) or set(row) != {'type', 'id', 'properties', 'geometry'}
                or row['type'] != 'Feature' or row['id'] != key):
            raise ValueError(f'Expected one feature {key} in grid order')
        p = row['properties']
        fields = {'surface'} if key in polygons else {'name', 'home_tile', 'other_tiles'}
        if not isinstance(p, dict) or set(p) != {'id', *INITIAL, *fields} or p['id'] != key:
            raise ValueError(f'{key}: check identity or review fields')
        check_state(p)
        if key in polygons:
            if row['geometry'] != polygons[key] or p['surface'] not in ('land', 'mixed', 'water'):
                raise ValueError(f'{key}: check tile geometry and surface')
        else:
            check_point(row, polygons)


def checked(path=FILE):
    data = read(path)
    check(data)
    if path.read_bytes() != encode(data).encode():
        raise ValueError('Keep one blank line between features')
    return data


def initialise(path=FILE):
    content = encode(build())
    with path.open('x', encoding='utf-8', newline='\n') as out:
        out.write(content)


def save(data, before, path=FILE):
    """Validate before atomically replacing a snapshot. Reject concurrent edits."""
    check(data)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        temp.write(encode(data).encode())
    temp_path = Path(temp.name)
    try:
        temp_path.chmod(path.stat().st_mode)
        if path.read_bytes() != before:
            raise ValueError('Coverage changed while reading. Retry with the latest file.')
        temp_path.replace(path)
    finally:
        temp_path.unlink(missing_ok=True)


def compare(data):
    """Reapply all review fields by stable ID. Never transfer a live claim."""
    current = {f['id']: f for f in data['features']}
    fresh = build()
    changes, blocked = [], []
    for f in fresh['features']:
        key, p = f['id'], f['properties']
        old = current[key]
        prev = old['properties']
        p.update({field: prev[field] for field in INITIAL})
        if old == f:
            continue
        fields = [k for k in p if prev[k] != p[k]]
        if f['geometry'] != old['geometry']:
            fields.append('point')
        if prev.get('home_tile') != p.get('home_tile'):
            homes = (prev['home_tile'], p['home_tile'])
            fields.append(' → '.join(homes))
            if any(current[k]['properties']['status'] in ('claimed', 'in-review')
                   for k in (key, *homes)):
                blocked.append(key)
        changes.append(f'{key}: {", ".join(fields)}')
    return fresh, changes, blocked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--init', action='store_true', help='create once, refuse an existing file')
    mode.add_argument('--check', action='store_true', help='validate without importing the scene')
    mode.add_argument('--drift', action='store_true', help='report changes from the scene, read only')
    mode.add_argument('--refresh', action='store_true', help='update scene metadata, keep review work')
    args = parser.parse_args()
    try:
        if args.init:
            initialise()
        data = checked()
        if args.drift or args.refresh:
            fresh, changes, blocked = compare(data)
            print(f'{len(changes)} differences from the scene')
            for item in changes:
                print(item)
            if blocked:
                print('Home changes blocked by active work on', ', '.join(blocked))
            if args.drift:
                return int(bool(changes))
            if blocked:
                raise ValueError('Finish or release the affected work before refreshing.')
            if changes:
                save(fresh, encode(data).encode())
                data = fresh
    except (OSError, ValueError, ImportError) as exc:
        parser.error(str(exc))
    surfaces = Counter(f['properties'].get('surface', 'landmark') for f in data['features'])
    print(f'{SIDE * SIDE} tiles at {SIZE} m · {surfaces["land"]} land · {surfaces["mixed"]} mixed'
          f' · {surfaces["water"]} water · {surfaces["landmark"]} landmarks')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
