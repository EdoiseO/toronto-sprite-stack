"""Verify the built office stacks as seen from the moving camera."""
import gzip
import json
import unittest

import numpy as np

from orbit_export import Mesh, OUT, PITCH, QUAD, placement
from orbit_landmarks import (OFFICE, rbc_centre, rbc_centre_layers,
                             td_terrace, td_terrace_layers)
from test_orbit_sprite_stack import build


OFFICES = ((rbc_centre, rbc_centre_layers, (102, -335), 184),
           (td_terrace, td_terrace_layers, (202, -289), 240))


class SurveyOfficeTests(unittest.TestCase):
    def test_stairs_follow_the_street_without_turning_the_finished_box(self):
        for draw, layers, site, height in OFFICES:
            with self.subTest(site=site):
                s = build(draw)
                self.assertEqual(s.role, OFFICE)
                self.assertEqual(s.site, (*site, 0, 0, 2))
                np.testing.assert_array_equal(s.day[..., 3] > 0, s.solid)
                levels, rows, cols = s.solid.shape
                self.assertEqual(levels*2, height)
                self.assertEqual((site[0]-cols) % 2, 0)
                self.assertEqual((site[1]-rows) % 2, 0)
                # A long wall crosses several survey columns. Check both
                # the shaft and the high western end, before the Simcoe fold
                # on RBC and the sloping eastern shoulder on TD.
                for z in (116, height-24):
                    centre = s.solid[z//2, :, cols//2-10:cols//2+3]
                    self.assertTrue(centre.any(axis=0).all())
                    north = np.argmax(centre, axis=0)
                    self.assertGreaterEqual(north[0]-north[-1], 3)
                    self.assertTrue(np.isin(np.diff(north), [-1, 0]).all())
                # Keep the authored footprint at each setback and retain
                # the occupied floors even when a corner pane moves.
                plan = layers()
                area = np.count_nonzero(plan.cells, axis=(1, 2))
                np.testing.assert_allclose(s.solid.sum(axis=(1, 2)), area, rtol=.025)
                np.testing.assert_array_equal(s.rooms.any(axis=(1, 2)),
                    np.isin(plan.cells, plan.rooms).any(axis=(1, 2)))

    def test_lit_rooms_stay_on_flat_runs_with_open_gaps(self):
        for draw, _, site, _ in OFFICES:
            with self.subTest(site=site):
                s = build(draw)
                sides = []
                for axis in (1, 2):
                    before, after = (np.roll(s.solid, d, axis) for d in (-1, 1))
                    sides.append(s.rooms & ~(before & after))
                self.assertFalse((sides[0] & sides[1]).any(), 'lamp wraps around a step')
                for wall, along in zip(sides, (2, 1)):
                    pairs = wall & (np.roll(wall, 1, along) | np.roll(wall, -1, along))
                    self.assertGreater(pairs.sum(), wall.sum()/2)
                    runs = np.lib.stride_tricks.sliding_window_view(wall, 4, axis=along)
                    self.assertFalse(runs.all(axis=-1).any(), 'unbroken strip of windows')

    def test_packaged_geometry_contains_the_same_steps(self):
        meta = json.loads((OUT/'orbit.json').read_text())
        with gzip.open(OUT/'orbit.gz', 'rb') as stream:
            faces = np.frombuffer(stream.read(meta['shadowCount']*QUAD.itemsize), QUAD)
        offices = faces[faces['role'] == OFFICE]
        for draw, _, site, _ in OFFICES:
            with self.subTest(site=site):
                mesh = Mesh()
                draw(mesh, placement)
                expected = np.concatenate(mesh.chunks)
                for edge in ('origin', 'u', 'v'):
                    self.assertFalse((expected[edge] % (2*PITCH)).any())
                matches = np.flatnonzero((offices['origin'] == expected[0]['origin']).all(axis=1))
                self.assertTrue(len(matches))
                for start in matches:
                    actual = offices[start:start+len(expected)].copy()
                    actual['start'] -= actual['start'][0]
                    if np.array_equal(actual, expected):
                        break
                else:
                    self.fail('Rebuild the office geometry before sharing the player')


if __name__ == '__main__':
    unittest.main()
