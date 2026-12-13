"""Checks on the exported station meshes and the registered art locations."""
import unittest

import numpy as np

from district_sites import front_coords
from orbit_export import Mesh, PITCH, placement
import orbit_union as union


class UnionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        union.add_union(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)
        p, u, v = [cls.faces[key].astype(float)/PITCH for key in ('origin', 'u', 'v')]
        cls.corners = np.stack([p, p+u, p+u+v, p+v], axis=1)

    def test_registered_volume(self):
        # The orbital export runs after the day/night bakes. Other viewers
        # must still be able to read the historical model without mutation.
        raw = np.full((31, 109, 264, 4), 255, np.uint8)
        raw.flags.writeable = False
        day, night = union.prepare_station(raw, raw)
        self.assertFalse(np.shares_memory(day, night))
        self.assertTrue(np.array_equal(day, night))
        self.assertTrue(day[:6, 46:].all())
        self.assertTrue(day[:, 46:, :108].all())
        self.assertTrue(day[:, 46:, 157:].all())
        self.assertFalse(day[6:, 46:108, 108:157].any())
        self.assertTrue(day[:, 15:46, 122:133].all())
        with self.assertRaises(ValueError):
            union.prepare_station(raw[:, :, :174], raw)

    def test_frieze_and_colonnade(self):
        # Recover the individual shafts, not just their length on the skyline.
        q = self.faces
        tall = (q['origin'][:, 2] == round(6.24*PITCH)) & (q['v'][:, 2] == round(16.75*PITCH))
        across = np.array(front_coords(1, 0))
        shaft_x = (self.corners[tall, :, :2].mean(axis=1)-union.PLAZA) @ across
        centers = np.linspace(-51., 51., 22)
        for x in centers:
            self.assertEqual(np.count_nonzero(abs(shaft_x-x) < 1.25), 10)
        for name in ('UNION STATION', 'CANADIAN PACIFIC RAILWAY', 'GRAND TRUNK RAILWAY'):
            pixels = union._inscription(name)
            self.assertTrue(((q['width'] == pixels.shape[1]) & (q['height'] == 5)).any())
        self.assertLess(np.linalg.norm(np.subtract(union.MONUMENT, union.PLAZA)), .25)

    def test_moat_covers_follow_bay_and_york(self):
        # Side glazing must stay alongside the building and off Front Street.
        q = self.faces
        panes = (q['width'] == 12) & (q['height'] == 12)
        xy = self.corners[panes, :, :2]-union.PLAZA
        across, depth = xy @ front_coords(1, 0), xy @ front_coords(0, 1)
        for side in (-1, 1):
            with self.subTest(side=side):
                cover = depth[side*across.mean(axis=1) > 107]
                self.assertEqual(len(cover), 14)
                self.assertAlmostEqual(cover.min(), 15., delta=.15)
                self.assertAlmostEqual(cover.max(), 51.75, delta=.15)

    def test_atrium_is_removable_and_high(self):
        # Check the actual encoded world corners, including sloping trusses.
        along = np.array(front_coords(0, 1))
        depth = (self.corners[:, :, :2]-union.PLAZA) @ along
        above_tracks = (depth.min(axis=1) > 58) & (depth.max(axis=1) < 146)
        self.assertTrue(above_tracks.any())
        self.assertTrue(np.array_equal(above_tracks, self.faces['role'] == 8))
        self.assertGreaterEqual(self.corners[above_tracks, :, 2].min(), 10.)
        self.assertTrue(np.all(self.corners[above_tracks, :, 2].max() < 22.))

    def test_material_coverage_and_geometry(self):
        q = self.faces
        self.assertTrue(np.cross(q['u'].astype(float), q['v']).any(axis=1).all())
        end = q['start'] + q['width'].astype(int)*q['height']
        self.assertLessEqual(end.max(), self.mesh.offset)
        day, night = [np.concatenate(patches) for patches in self.mesh.pixels]
        self.assertEqual(day.shape, (self.mesh.offset, 3))
        self.assertEqual(night.shape, day.shape)
        self.assertGreater(np.count_nonzero((night[:, 0] > 220) & (night[:, 1] > 145)), 100)
        # A static scene should never need a motion-texture role.
        self.assertEqual(set(map(int, q['role'])), {1, 8})

    def test_art_at_mapped_points(self):
        # Each camera points at an actual raised object, not an empty apron.
        bounds = [(union.MONUMENT, 3., 7.), (union.LEGENDS, 6., 2.8),
                  (union.CONES, 6., 13.), (union.TEMBO, 5., 3.),
                  (union.PASTURE, 7., 1.5)]
        for point, radius, top in bounds:
            with self.subTest(point=point):
                corners = self.corners[self.faces['role'] == 1]
                nearby = np.linalg.norm(corners[:, :, :2]-point, axis=2) < radius
                z = corners[:, :, 2][nearby]
                self.assertGreater(len(z), 40)
                self.assertGreater(z.max(), top)


if __name__ == '__main__':
    unittest.main()
