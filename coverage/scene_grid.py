"""Optional art-dependent sampling for grid.py --init, --drift and --refresh."""
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'clock/data'
SOURCE = ROOT / 'source/toronto-railway-lands'
sys.path.insert(0, str(SOURCE))
from district_ground import LAT_METRES, LON_METRES, ORIGIN, local
from district_blocks import SITES
from neighbours import TURNTABLE
import orbit_landmarks as models
from orbit_map import site_plan


def sample(bounds, size, tile_id, projection):
    scene = json.loads((DATA / 'orbit.json').read_text())
    if scene['bounds'] != bounds or projection != (ORIGIN, LON_METRES, LAT_METRES):
        raise ValueError('Ground or projection changed. Review the grid before moving any ID.')
    width = bounds[2] - bounds[0]
    side = width // size
    # A red byte of 64 is a pier, 255 is water. See orbit_export.ground_maps.
    with Image.open(DATA / 'orbit-water.png') as image:
        if image.size != (width, width):
            raise ValueError('The ground mask must have one pixel per scene metre')
        red = np.asarray(image.getchannel('R'))
    if not np.isin(red, [0, 64, 255]).all():
        raise ValueError('Unknown surface in the ground mask')
    water = (red == 255).reshape(side, size, side, size).sum(axis=(1, 3))
    surfaces = ['land' if n == 0 else 'water' if n == size**2 else 'mixed' for n in water.flat]
    return surfaces, list(landmarks(scene['anchors'], tile_id))


class Probe:
    """Discard texture and face data generated before the first voxel placement."""
    def atlas(self, *args):
        return 0

    def append(self, *args):
        pass

    def voxel(self, *args, **kwargs):
        pass


@lru_cache(None)
def centre(model, *args):
    # Capture the same placement call as the exporter, including special outlines.
    class Located(Exception):
        pass

    def placement(x, y, *_):
        raise Located(x, y)

    try:
        model(Probe(), placement, *args)
    except Located as position:
        return position.args
    except (AttributeError, TypeError, IndexError) as exc:
        raise ValueError(f'Check the first placement in {model.__name__}: {exc}') from exc
    raise ValueError(f'No model placement for {model.__name__}')


def ring_tiles(rings, tile_id):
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


def landmarks(anchors, tile_id):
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
        yield key, record['name'], xy, ring_tiles([ring], tile_id)

    # City roof parts. Filter by object for the arena to exclude the adjacent
    # office block with the same building ID. Other placements: orbit_landmarks.py.
    roofs = json.loads((SOURCE / 'survey/district_extension.json').read_text())['roofs']
    for key, name, xy, building, objects in (
        ('arena', 'Scotiabank Arena', anchors['arena'][:2], 461255, {53391, 53446}),
        ('city-hall', 'Toronto City Hall', centre(models.city_hall), 458176, None),
        ('old-city-hall', 'Old City Hall', centre(models.old_city_hall), 461026, None),
        ('gooderham', 'Gooderham Building', centre(models.flatiron), 461440, None),
    ):
        vicinity = set()
        for obj, bid, _, parts in roofs:
            if bid == building and (objects is None or obj in objects):
                for part in parts:
                    vicinity.update(ring_tiles(part, tile_id))
        if not vicinity:
            raise ValueError(f'Missing City footprint for {name}')
        yield key, name, xy, vicinity

    # The two pairs are separate towers. Use upper plates, not shared podiums.
    for key, name, xy in (
        ('cibc-141', models.NORTH_BAY, centre(models.cibc_square, True)),
        ('cibc-81', models.SOUTH_BAY, centre(models.cibc_square, False)),
        ('concord-west', models.CANADA, centre(models.canada_house, True)),
        ('concord-east', models.CANADA, centre(models.canada_house, False)),
        ('skytower', models.SKY, centre(models.sky_tower)),
    ):
        height, east, south = site_plan(name)
        use = height > 100
        if name == models.SKY:
            use = height > 22  # include the wider first terrace
        if name == models.CANADA:
            # Assign each tower plate to the nearer of the two model centres.
            other = centre(models.canada_house, key == 'concord-east')
            use &= np.hypot(east - xy[0], south - xy[1]) < np.hypot(east - other[0], south - other[1])
            name += ' · ' + key.split('-')[1].title()
        if not use.any():
            raise ValueError(f'Missing roof for {key}')
        yield key, name, xy, {tile_id(x, y) for x, y in zip(east[use], south[use])}
