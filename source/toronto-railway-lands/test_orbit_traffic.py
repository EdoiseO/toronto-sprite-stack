"""Regression tests on the road poses shipped to both WebGL players."""
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import unittest

import numpy as np

from orbit_export import ACTOR, PITCH, QUAD

DATA = Path(__file__).resolve().parents[2] / 'clock' / 'data'
HIDDEN = 512
LOCAL_GAME = 1024
EXPRESS_GAME = 2048


def intersection(a, b):
    """Minimum penetration of two oriented chassis on their four face normals."""
    x, y, c, s, w, h, _ = a
    X, Y, C, S, W, H, _ = b
    dx, dy = X-x, Y-y
    along, across = abs(c*C+s*S), abs(s*C-c*S)
    return min(w+W*along+H*across-abs(dx*c+dy*s),
               h+W*across+H*along-abs(dy*c-dx*s),
               W+w*along+h*across-abs(dx*C+dy*S),
               H+w*across+h*along-abs(dy*C-dx*S))


class RoadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        meta = json.loads((DATA/'orbit.json').read_text())
        binary = gzip.decompress((DATA/'orbit.gz').read_bytes())
        cls.hz = meta['hz']
        count = meta['rail'][0]['first']
        end = meta['quads']
        faces = np.frombuffer(binary, QUAD, count=end)
        poses = np.frombuffer(binary, '<i2', offset=end*QUAD.itemsize)
        cls.rows = poses.reshape(meta['samples'], meta['actors'], 4)[:, :count].astype(int)
        # Use the actual model extents. A car's local origin need not be
        # the centre of the body. Stop before rail lights and vessels.
        faces = faces[meta['reflectionCount']:meta['railLightStart']]
        cars = faces[(faces['role'] >= ACTOR) & (faces['role'] < ACTOR+count)]
        index = cars['role']-ACTOR
        lo, hi = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
        for vertex in (cars['origin'], cars['origin']+cars['u'],
                       cars['origin']+cars['v'], cars['origin']+cars['u']+cars['v']):
            np.minimum.at(lo, index, vertex/PITCH)
            np.maximum.at(hi, index, vertex/PITCH)
        cls.sizes = np.column_stack(((hi+lo)[:, :2]/2, (hi-lo)[:, :2]/2, lo[:, 2]))

    def test_seam_and_route_density(self):
        self.assertEqual(len(self.rows)-1, 60*self.hz)
        self.assertTrue(np.isfinite(self.sizes).all())

        def visible(frame):
            # A new track may take over after the loop wraps.
            return Counter((*p, *size) for p, size in zip(frame, self.sizes) if not p[3] & HIDDEN)

        self.assertEqual(visible(self.rows[0]), visible(self.rows[-1]))
        flags = self.rows[:, :, 3]
        gate = flags & (255 | LOCAL_GAME | EXPRESS_GAME)
        self.assertTrue((gate == gate[0]).all(), 'density changes in mid-route')
        self.assertTrue(((flags[0] & EXPRESS_GAME != 0) == (self.sizes[:, 4] > 7)).all())
        self.assertTrue((flags[0] & LOCAL_GAME != 0).any())

    def test_turns_and_inactive_endpoints(self):
        # The shader blends the two headings as unit vectors.
        delta = np.diff(self.rows[:, :, :3], axis=0)
        degrees = delta[:, :, 2]*180/32767
        self.assertLess(np.max(np.abs((degrees+180) % 360-180)), 30)
        hidden = self.rows[:, :, 3] & HIDDEN != 0
        self.assertFalse(delta[hidden[:-1] | hidden[1:]].any(),
                         'interpolation pulls a vehicle out of the road')

    def test_chassis_clearance_at_32_hz(self):
        # All route grades enabled, even those culled at normal rush hour.
        # Keep separate grids for the elevated road and the streets below.
        subframes = 32 // self.hz
        self.assertEqual(subframes*self.hz, 32)
        self.assertGreater(self.sizes[:, 2:4].min(), 0)
        cell = 2 * np.hypot(*self.sizes[:, 2:4].T).max() + .01
        for frame, (a, b) in enumerate(zip(self.rows, self.rows[1:])):
            use = a[:, 3] & HIDDEN == 0
            ids = np.flatnonzero(use)
            cx, cy, w, h, z = self.sizes[use].T
            p, q = a[use, :2]/PITCH, b[use, :2]/PITCH
            yaw, target = a[use, 2]*np.pi/32767, b[use, 2]*np.pi/32767
            r, t = np.exp(1j*yaw), np.exp(1j*target)
            for step in range(subframes):
                f = step/subframes
                angle = r*(1-f) + t*f
                angle /= abs(angle)
                c, s = angle.real, angle.imag
                x, y = (p*(1-f) + q*f).T
                x, y = x+cx*c-cy*s, y+cx*s+cy*c
                grid = defaultdict(list)
                for car, level in zip(zip(x, y, c, s, w, h, ids), z > 7):
                    i, j = math.floor(car[0]/cell), math.floor(car[1]/cell)
                    for u in range(i-1, i+2):
                        for v in range(j-1, j+2):
                            for other in grid.get((u, v, level), ()):
                                if intersection(car, other) > .02:
                                    self.fail(f'cars {car[-1]} and {other[-1]} overlap at '
                                              f'{(frame+f)/self.hz:g} seconds')
                    grid[i, j, level].append(car)


if __name__ == '__main__':
    unittest.main()
