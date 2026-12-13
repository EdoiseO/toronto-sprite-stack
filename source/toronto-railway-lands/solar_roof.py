"""Bake the unroofed stadium under the clock's continuously moving panels.

The poster and motion plates retain the portfolio's fixed roof. Only the
clock needs the seats, outfield, scoreboard and depth behind those pixels.
Build this small registration separately from the full one-minute city bake.
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

import ballpark
from midnight_models import refine

DATA = Path(__file__).resolve().parents[2] / 'clock' / 'data'
LEFT, TOP, SIZE = 0, 600, 384
UNIT = 1.5
CENTRE = (-170.3575, 102.0361)


def bowl():
    """Build only the stationary drum and field. Both cameras use this bowl."""
    size = ballpark.SIZE
    yy, xx = np.indices((size, size), dtype=float) - (size-1)/2
    a = np.deg2rad(ballpark.ORIENTATION)
    u, d = xx*np.cos(a)-yy*np.sin(a), xx*np.sin(a)+yy*np.cos(a)
    radius, theta = np.hypot(u, d), np.arctan2(d, u)
    edge = ballpark.playing_radius(theta)
    volume = np.zeros((ballpark.HEIGHT, size, size, 4), np.uint8)
    ballpark.exterior(volume, u, d, radius, theta)
    ballpark.field(volume, u, d, radius, edge)
    ballpark.interiors(volume, u, d, radius, theta, edge)
    # Keep the revised field dimensions, but discard the legacy hanging truss.
    updated, _ = refine('stadium', volume)
    updated[27:] = volume[27:]
    return updated


def plate(folder):
    """Render only the old stadium's footprint into a small replacement plate."""
    from solar_bake import START, SIZE as FRAME, camera, Scene
    scene = Scene(folder)
    cam = camera(scene)
    _, x, y, yaw, unit, index, _, _, ident, *_ = next(
        o for o in scene.objects if o[0] == 'stadium')
    assert yaw == 0 and unit == UNIT and np.allclose((x, y), CENTRE, atol=.01)
    scene.actors = lambda t: ()
    region = np.s_[TOP:TOP+SIZE, LEFT:LEFT+SIZE]
    if scene.night:
        _, owners, _ = scene.frame(START, cam, diagnostic=True)
        mask = owners == ident
        assert mask.sum() == mask[region].sum()
        mask = mask[region]
    else:
        mask = None

    # Keep the original shaded voxels except for the old membrane and trusses.
    # Re-rendering the complete view recovers the city behind the old outline.
    volume = scene.vol[index].copy()
    clean = bowl()
    assert volume.shape == clean.shape
    volume[clean[..., 3] == 0] = 0
    scene.vol[index] = volume
    surfaces = np.zeros(FRAME[::-1], np.uint8)
    img, owners, _ = scene.frame(START, cam, diagnostic=True, surfaces=surfaces)
    z = scene.surface_heights[region]
    return np.array(img)[region], z, owners[region] == ident, mask


def build(root, out):
    day, _, _, _ = plate(root/'day')
    night, z, stadium, replace = plate(root/'night')
    colours = np.concatenate([day, night], axis=1)
    colours[~np.tile(replace, (1, 2))] = 0
    # Red channel holds the new surface in quarter metres, green marks
    # stadium material (the remaining pixels reveal the city behind it).
    heights = np.zeros((SIZE, SIZE, 3), np.uint8)
    assert z[replace].max() < 255/4
    heights[..., 0][replace] = np.rint(z[replace]*4)
    heights[..., 1][stadium & replace] = 255
    out.mkdir(parents=True, exist_ok=True)
    Image.fromarray(colours).save(out/'dome.png')
    Image.fromarray(heights).save(out/'dome-heights.png')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='Folder containing the day and night district bakes')
    parser.add_argument('--output', type=Path, default=DATA)
    args = parser.parse_args()
    build(args.root, args.output)
