"""Checks for the architectural models and their surveyed reservations."""
import unittest

import numpy as np

from orbit_export import Mesh, placement
from orbit_landmarks import (CANADA, NORTH_BAY, SKY, SOUTH_BAY, build_landmarks,
                             cap_quads, on_podium, reserve)
from orbit_map import site_plan, street_segments


class LandmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        build_landmarks(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)

    def test_sites_keep_their_streets_and_podiums(self):
        for name in (CANADA, SKY, NORTH_BAY, SOUTH_BAY):
            with self.subTest(name=name):
                h, x, y = site_plan(name)
                lower = reserve(self.mesh, name, h, x, y)
                np.testing.assert_array_equal(lower > 0, h > 0)
                np.testing.assert_array_equal(lower[h < 100], h[h < 100])
                self.assertLess(lower.max(), 100)
        # Only the flatiron shares a volume with several unrelated buildings.
        h = np.array([[30, 30, 24, 30]])
        x, y = np.array([[980, 1043, 1044, 1050]]), np.array([[-646, -646, -646, -682]])
        np.testing.assert_array_equal(reserve(self.mesh, 'City block 21 / 10', h, x, y),
                                      [[30, 0, 24, 30]])
        self.assertTrue(on_podium(254, -1214))
        self.assertFalse(on_podium(286, -1090))  # The sign uses its own pool.

    def test_civic_dials_face_out_and_share_one_texture(self):
        q = self.faces[self.faces['role'] == 16]
        self.assertEqual(len(q), 4)
        self.assertEqual(len(np.unique(q['start'])), 1)
        np.testing.assert_array_equal(q['v'], [[0, 0, -64]]*4)
        normal = np.cross(q['u'].astype(float), q['v'])
        centre = (q['origin'] + (q['u'] + q['v'])/2)/8
        np.testing.assert_allclose(centre[:, 2], 63)
        self.assertTrue(np.all(np.sum(normal*(centre-centre.mean(0)), axis=1) > 0))

    def test_twelve_sided_cap_has_no_open_edge(self):
        # Only perimeter edges occur once. Every interior edge must occur
        # exactly twice in opposite directions and each tile faces upward.
        angle = np.radians(np.arange(15, 360, 30))
        ring = np.rint(np.column_stack((17*np.cos(angle), 21*np.sin(angle)))*8)
        edges = set()
        for p, a, b in cap_quads(ring):
            self.assertGreater(np.linalg.det([a-p, b-p]), 0)
            tile = [tuple(v) for v in (p, a, a+b-p, b, p)]
            for u, v in zip(tile, tile[1:]):
                if (v, u) in edges:
                    edges.remove((v, u))
                else:
                    self.assertNotIn((u, v), edges)
                    edges.add((u, v))
        self.assertEqual(edges, {(tuple(p), tuple(ring[(i+1) % 12])) for i, p in enumerate(ring)})

    def test_mesh_is_small_and_both_materials_cover_every_face(self):
        self.assertLess(len(self.faces), 15000)
        self.assertLess(self.mesh.offset, 400000)
        day, night = [np.concatenate(patches) for patches in self.mesh.pixels]
        self.assertEqual(day.shape, (self.mesh.offset, 3))
        self.assertEqual(night.shape, day.shape)
        self.assertLess(night.mean(), day.mean())
        self.assertGreater((night.max(axis=1) > 160).sum(), 1500)
        n = np.cross(self.faces['u'].astype(float), self.faces['v'])
        self.assertTrue(np.all(n.any(axis=1)))
        self.assertTrue(np.all(self.faces['start'] + self.faces['width'].astype(int) *
                               self.faces['height'] <= self.mesh.offset))

    def test_waterfront_carriageways_follow_the_car_routes(self):
        roads = list(street_segments())
        for name, point in [('Queens Quay West', (-43, 430)), ('Queens Quay West', (786, 170)),
                            ('Bremner Boulevard', (-402, 194)), ('Bremner Boulevard', (-415, 207))]:
            self.assertTrue(any(n == name and list(point) in path and width >= 8
                                for n, width, path in roads), point)


if __name__ == '__main__':
    unittest.main()
