"""Check the default TD Terrace sprite stack before export."""
import unittest

import numpy as np

from orbit_landmarks import td_terrace_layers
from test_orbit_sprite_stack import build


class TerraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Street coordinates let these tests address the authored bays.
        # test_orbit_office_grid covers the actual world placement.
        cls.stack = build(td_terrace_layers().emit, 0, 0)

    def limits(self, z, v=1):
        cells = self.stack.solid[z//2, (v+69)//2]
        x = np.flatnonzero(cells)*2-41
        return x[0], x[-1]

    def test_one_footprint_in_both_atlases(self):
        s = self.stack
        self.assertEqual(s.solid.shape, (120, 70, 42))
        np.testing.assert_array_equal(s.day[..., 3] > 0, s.solid)
        self.assertTrue(s.rooms[12:100].any())
        self.assertFalse(s.rooms[103:].any(), 'Crown strips are fixtures, never lit rooms')
        # One uninterrupted upper set of dark floors above the office bays.
        self.assertTrue((s.solid[103:, :, :].any(axis=(1, 2))).all())

    def test_evening_groups_keep_dark_floors_and_share_the_daytime_glass(self):
        s = self.stack
        front = s.rooms[4:102:2, 45]
        self.assertGreater(front.sum(), 290)
        self.assertLess(front.sum(), 405)
        self.assertGreater((~front.any(axis=1)).sum(), 8)
        self.assertTrue((front[:, 1:] & front[:, :-1]).any())
        # Some occupied night bays are the original daytime glass.
        base = np.all(s.day[..., :3] == (0x58, 0x79, 0x8e), axis=-1)
        self.assertTrue((s.rooms & base).any())

    def test_busy_windows_keep_a_break_below_the_terrace(self):
        s = self.stack
        upper = s.rooms[84:102:2]
        # Check the busiest group separately. A global minimum count of
        # dark rows still passed when all nine upper levels were lit.
        self.assertTrue(upper.any())
        dark = ~upper.any(axis=(1, 2))
        self.assertTrue((dark[1:] & dark[:-1]).any())
        for face in (24, 45):
            wall = s.rooms[4:102:2, face]
            runs = np.lib.stride_tricks.sliding_window_view(wall, 4, axis=1)
            self.assertFalse(runs.all(axis=-1).any())

    def test_front_return_and_bowed_split(self):
        self.assertEqual(self.limits(18, 21)[1], 39)  # original brick
        self.assertLess(self.limits(24, 21)[1], self.limits(24, 19)[1])
        self.assertLess(self.limits(24, 21)[1], self.limits(52, 21)[1])
        self.assertEqual(self.limits(88, 21), self.limits(88, 19))
        waist = self.limits(114)[1]
        self.assertGreater(waist, self.limits(24)[1])
        self.assertGreater(waist, self.limits(184)[1])

    def test_high_west_shoulder_and_seats_for_four_panels(self):
        self.assertLess(self.limits(238)[1], -10)
        self.assertGreater(self.limits(210)[1], self.limits(218)[1])
        self.assertGreater(self.limits(218)[1], self.limits(228)[1])
        for v in (-21, 21):
            for z in range(210, 222, 2):
                left, right = self.limits(z, v)
                self.assertLessEqual(left, -25)
                self.assertGreaterEqual(right, -15)
        self.assertEqual(self.limits(214)[0], -29)
        self.assertEqual(self.limits(200)[1], 27)

    def test_recesses_leave_solid_end_walls(self):
        for z in (92, 190):
            self.assertLess(self.limits(z)[1], self.limits(z, 17)[1])
            self.assertLess(self.limits(z)[1], self.limits(z+8)[1])
        self.assertGreater(self.limits(92)[0], self.limits(92, 17)[0])
        self.assertEqual(self.limits(190)[0], self.limits(190, 17)[0])


if __name__ == '__main__':
    unittest.main()
