"""Render a north-up day plate from the published mesh. No player assets are edited."""
import gzip
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import grid
from map_inputs import fingerprint

DATA = grid.ROOT / 'clock/data'
# See orbit_export.QUAD and the address calculation in orbit.glsl.
QUAD = np.dtype([('origin', '<i2', 3), ('u', '<i2', 3), ('v', '<i2', 3),
                 ('w', '<u2'), ('h', '<u2'), ('role', '<u2'), ('start', '<u4')])
SHIFT = 32


def rasterize(quads, bounds):
    """Top visible texel at each pixel centre, using integer eighth-metre coordinates."""
    left, top, right, bottom = bounds
    width, height = right - left, bottom - top
    # High word = height + 1, low word = flattened atlas address. Zero means ground.
    result = np.zeros(width * height, np.int64)
    q = quads[quads['role'] < 32]  # static city, roof shut, omit moving actors
    u, v = q['u'].astype(np.int32), q['v'].astype(np.int32)
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    up = area > 0
    q, u, v, area = q[up], u[up], v[up], area[up]
    o = q['origin'].astype(np.int32)
    o[:, :2] -= [8 * left, 8 * top]
    lo = o + np.minimum(0, u) + np.minimum(0, v)
    hi = o + np.maximum(0, u) + np.maximum(0, v)
    x0, y0 = np.clip((lo[:, :2] + 3) // 8, 0, [width, height]).T
    x1, y1 = np.clip((hi[:, :2] + 4) // 8, 0, [width, height]).T
    columns = x1 - x0
    ends = np.cumsum(columns * (y1 - y0))
    if not ends.size:
        return result.reshape(height, width)

    # Chunk the projected bounding boxes so temporary arrays stay bounded.
    for first in range(0, ends[-1], 300_000):
        samples = np.arange(first, min(first + 300_000, ends[-1]))
        i = np.searchsorted(ends, samples, side='right')
        index = samples - np.where(i, ends[i-1], 0)
        x = x0[i] + index % columns[i]
        y = y0[i] + index // columns[i]
        a, b = 8*x + 4 - o[i, 0], 8*y + 4 - o[i, 1]
        s = a*v[i, 1] - b*v[i, 0]
        t = b*u[i, 0] - a*u[i, 1]
        inside = (s >= 0) & (t >= 0) & (s <= area[i]) & (t <= area[i])
        i, s, t = i[inside], s[inside], t[inside]
        z = o[i, 2] + (s*u[i, 2] + t*v[i, 2]) // area[i]
        du = np.minimum(s*q['w'][i] // area[i], q['w'][i]-1)
        dv = np.minimum(t*q['h'][i] // area[i], q['h'][i]-1)
        texel = q['start'][i] + dv*q['w'][i] + du
        address = (y[inside] * width + x[inside])
        np.maximum.at(result, address, ((z + 1) << SHIFT) | texel)
    return result.reshape(height, width)


def shade(image, z):
    """Short eastward shadows give roofs relief without obscuring adjacent streets."""
    depth = np.zeros(z.shape, 'uint8')
    for dx in (1, 2, 3, 5, 7, 10, 14, 19, 25, 33, 43, 56, 74, 98):
        dy = (dx + 1) // 2
        cast = z[:-dy, :-dx] > z[dy:, dx:] + 8 * dx * 2
        depth[dy:, dx:][cast] = max(18, 83 - dx)
    mask = Image.fromarray(depth).filter(ImageFilter.BoxBlur(.65))
    tint = Image.new('RGB', image.size, (16, 33, 57))
    image.paste(tint, (0, 0), mask)


def render():
    scene = json.loads((DATA / 'orbit.json').read_text())
    if scene['bounds'] != grid.BOUNDS:
        raise ValueError('The ground changed. Review the grid before rendering.')
    with gzip.open(DATA / 'orbit.gz') as f:
        quads = np.frombuffer(f.read(scene['quads'] * QUAD.itemsize), QUAD,
                              count=scene['quads'])
    hits = rasterize(quads, scene['bounds'])
    with Image.open(DATA / 'orbit-ground.png') as ground:
        pixels = np.array(ground.convert('RGB'))
    with Image.open(DATA / 'orbit-water.png') as water:
        wet = np.asarray(water.getchannel('R')) == 255
        # Use the exported shoreline distance, preserving piers and the water mask.
        depth = np.asarray(water.getchannel('G'))[wet].astype('int16') - 128
        shore = (30 - depth.clip(0, 30))[:, None]
        pixels[wet] = [40, 98, 126] + shore * [1, 2, 2] // 3
    with Image.open(DATA / 'orbit-day.png') as day:
        atlas = np.asarray(day.convert('RGB')).reshape(-1, 3)
        visible = hits > 0
        pixels[visible] = atlas[hits[visible] & 0xffffffff]
    image = Image.fromarray(pixels)
    z = ((hits >> SHIFT) - 1).clip(0).astype('int16')
    del hits, pixels
    shade(image, z)
    return image


def index():
    """Keep the map usable with just Python. Bake search terms, never statuses."""
    from scene_grid import SITES
    js = """
        const walk = require('./preview/tools/street-review.cjs');
        const places = require('./clock/places.js');
        const anchors = require('./clock/data/orbit.json').anchors;
        const sites = places.entries(anchors, {}).map(({name, point, pose}) =>
            [name, point[0], point[1], pose]);
        const stops = walk.all.map(({street, stop, position, key, sides}) =>
            [street, stop, position[0], position[1], key, ...sides.map(side =>
                new URLSearchParams(side.day.split('?')[1]).get('pose').split(',').map(Number))]);
        console.log(JSON.stringify({sites, stops}));
    """
    results = json.loads(subprocess.check_output(['node', '-e', js], cwd=grid.ROOT))
    names = {site[0] for site in results['sites']}
    for name, x, y, _ in SITES:
        if name not in names:
            results['sites'].append([name, x, y])
    for _, x, y, *_ in results['sites']:
        grid.tile_id(x, y)
    for _, _, x, y, *_ in results['stops']:
        grid.tile_id(x, y)
    return results


def build(directory):
    directory.mkdir(parents=True, exist_ok=True)
    source = fingerprint()
    places = index()
    chart = render()
    if source != fingerprint():
        raise ValueError('A scene input changed during rendering. Try again.')
    chart.save(directory / 'toronto.webp', quality=89, method=5)
    with (directory / 'places.json').open('w', encoding='utf-8') as f:
        f.write('{"source":' + json.dumps(source))
        for key, items in places.items():
            f.write(',\n' + json.dumps(key) + ':[\n')
            f.write(',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':'))
                               for row in items))
            f.write('\n]')
        f.write('}\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=grid.HERE)
    build(parser.parse_args().output)
