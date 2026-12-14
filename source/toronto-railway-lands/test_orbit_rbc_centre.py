"""RBC Centre at 155 Wellington. Day and night share one surveyed stack."""
import unittest
from types import SimpleNamespace

import numpy as np

from orbit_landmarks import WELLINGTON, rbc_centre_layers, reserve
from test_orbit_sprite_stack import build


class WellingtonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Street coordinates let these tests address the authored bays.
        # test_orbit_office_grid covers the actual world placement.
        cls.stack = build(rbc_centre_layers().emit, 0, 0)

    def at(self, u, v):
        return self.stack.solid[:, (v+37)//2, (u+75)//2]

    def test_block_edge_and_shared_deck(self):
        # Invert the block's 16 degree rotation at points on both parcels.
        u = np.array([-70, 0, 0, 0, -18, 0, 0, 34, -78, 1])
        v = np.array([-33, 11, 29, 29, 31, 53, 71, 15, -11, -39])
        x = 102 + .96126*u + .27564*v
        y = -335 - .27564*u + .96126*v
        h = np.array([52, 184, 52, 18, 18, 140, 140, 60, 44, 50])
        mesh = SimpleNamespace()
        rest = reserve(mesh, WELLINGTON, h, x, y)
        np.testing.assert_array_equal(rest[:3], 0)
        np.testing.assert_array_equal(rest[3:], h[3:])
        self.assertEqual(mesh.signature_roofs.sum(), 3)
        self.assertIs(reserve(mesh, 'Other block', h, x, y), h)

    def test_one_stack_and_two_rooflines(self):
        s = self.stack
        self.assertEqual(s.solid.shape, (92, 38, 76))
        np.testing.assert_array_equal(s.day[..., 3] > 0, s.solid)
        self.assertTrue(self.at(-69, 1)[25])         # West podium at 52 m
        self.assertFalse(self.at(-69, 1)[26:].any())
        self.assertTrue(self.at(-21, -13)[89])      # Lower service roof
        self.assertFalse(self.at(-21, -13)[90:].any())
        self.assertTrue(self.at(19, -13)[91])       # Raised Simcoe blade
        self.assertFalse(self.at(25, -13).any())
        self.assertFalse(self.at(-73, -13).any())
        for u in (-15, -5, 5):
            self.assertTrue(self.at(u, 19)[89:91].all())

    def test_entrance_canopy_and_fold(self):
        self.assertTrue(self.at(7, -31)[:3].all())
        self.assertFalse(self.at(7, -35)[:3].any())
        self.assertTrue(self.at(7, -35)[3])
        self.assertTrue(self.at(21, -5)[:4].all())
        self.assertFalse(self.at(21, -9)[:3].any())
        self.assertTrue(self.at(19, 1)[4])
        self.assertFalse(self.at(19, -27)[4])
        self.assertTrue(self.at(19, -27)[8])
        self.assertFalse(self.at(23, -27)[8])
        self.assertTrue(self.at(23, -27)[14:92].all())

    def test_mounted_signs_have_solid_walls(self):
        for u, v, start, stop in [(-19, 27, 85, 89), (9, -27, 85, 89),
                                  (23, -21, 86, 91), (-23, 21, 85, 89),
                                  (13, -31, 14, 18)]:
            self.assertTrue(self.at(u, v)[start:stop].all(), (u, v))

    def test_day_glass_has_a_shaded_return_and_distinct_floor_edges(self):
        # Compare the long Simcoe return with the Wellington face. These
        # two strips are seen together and used to merge into one flat wall.
        day = self.stack.day[..., :3].astype(float)
        east = day[26:84:2, 7:31, 49]
        north = day[26:84:2, 5, 26:45]
        self.assertGreater(north.mean() - east.mean(), 12)
        for glass, rail in [(east, day[27:84:2, 7:31, 49]),
                            (north, day[27:84:2, 5, 26:45])]:
            self.assertGreater(rail.mean() - glass.mean(), 12)
            self.assertGreaterEqual(len(np.unique(glass.reshape(-1, 3), axis=0)), 2)

    def test_short_rooms_leave_gaps_on_the_tower_and_the_podium(self):
        s = self.stack
        self.assertFalse(s.rooms[84:].any())
        # Exterior window rows alone. Averages for the whole stack can
        # conceal stripes at the entrance or a blank wall around the corner.
        for name, wall in [('north', s.rooms[26:84:2, 5, 26:45]),
                           ('south', s.rooms[26:84:2, 32, 26:45]),
                           ('east', s.rooms[26:84:2, 7:31, 49]),
                           ('podium', s.rooms[4:25:2, 2, 2:45])]:
            with self.subTest(name=name):
                self.assertGreater(wall.mean(), .06)
                self.assertLess(wall.mean(), .20)
                self.assertGreater((~wall.any(axis=1)).sum(), len(wall)//7)
                self.assertTrue((wall[:, 1:] & wall[:, :-1]).any())
                runs = np.lib.stride_tricks.sliding_window_view(wall, 4, axis=1)
                self.assertFalse(runs.all(axis=-1).any(), 'Keep a dark cell between suites')
        np.testing.assert_array_equal(s.night, build(rbc_centre_layers().emit, 0, 0).night)


if __name__ == '__main__':
    unittest.main()
