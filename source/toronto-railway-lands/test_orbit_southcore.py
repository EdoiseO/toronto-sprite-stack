"""Southcore checks use the quantized mesh consumed by the 3D renderer."""
import unittest

import numpy as np

from orbit_export import Mesh, PITCH, placement
import orbit_southcore as sc


class SouthcoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        sc.add(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)
        p, a, b = (cls.faces[k].astype(float)/PITCH for k in ('origin', 'u', 'v'))
        x, y, cls.z = np.stack((p, p+a, p+a+b, p+b), axis=1).transpose(2, 0, 1)
        cls.u, cls.v = sc.C*x-sc.S*y, sc.S*x+sc.C*y

    def test_reservation_spares_shared_arena_and_unrelated_cells(self):
        h = np.array([[134, 122, 10, 12, 48, 18, 18, 134]], np.int16)
        h.flags.writeable = False
        u = np.array([[508, 552, 548, 550, 558, 473, 605, 660]])
        v = np.array([[36, 51, 24, 17, 45, 13, 25, 75]])
        x, y = sc.C*u+sc.S*v, sc.C*v-sc.S*u
        result = sc.reserve(sc.TELUS, h, x, y)
        self.assertEqual(result.dtype, h.dtype)
        np.testing.assert_array_equal(result, [[0, 0, 10, 12, 48, 0, 18, 134]])
        np.testing.assert_array_equal(sc.reserve('Union Station', h, x, y), h)
        for name, (left, right, back, front) in sc.PARCELS.items():
            with self.subTest(parcel=name):
                u, v = (left+right)/2, (back+front)/2
                x, y = sc.C*u+sc.S*v, sc.C*v-sc.S*u
                self.assertEqual(sc.reserve(name, np.array([134]), x, y).item(), 0)
                self.assertEqual(sc.reserve(name, np.array([42]), x+700, y).item(), 42)

    def test_heights_and_clearances(self):
        u, v, z = self.u, self.v, self.z
        for x, y, height in ((267, 19, 157), (324, 36, 136), (396, 45, 118),
                             (508, 45, 134), (392, 123, 157), (365, 211, 202),
                             (410, 181, 234), (407, 284, 224), (311, 136, 106),
                             (263, 137, 54), (311, 215, 106), (265, 226, 50)):
            with self.subTest(centre=(x, y)):
                near = (abs(u.mean(axis=1)-x) < 26) & (abs(v.mean(axis=1)-y) < 18)
                self.assertEqual(z[near].max(), height)
        # Entire faces, including any extended balconies and entrance fins.
        low = z.min(axis=1) < 16
        self.assertGreater(v[low].min(), -11)  # railway reserve
        for road, axis, start, end in (('Bremner', v, 75, 98), ('York', u, 439, 460),
                                       ('Gardiner', v+.32*u, 364, 383)):
            with self.subTest(road=road):
                self.assertFalse(((axis[low].max(1) > start) & (axis[low].min(1) < end)).any())

    def test_south_signs_have_a_wall_behind_them(self):
        # Measure the south glass in the same frame used by clock/marquees.js.
        for x, y, u, v, z, w, h in ((394, -65, 16.8, 19.2, 107., 13., 8.7),
                                   (500, -98, 10., 22.2, 124., 23., 6.22)):
            with self.subTest(site=(x, y)):
                across = self.u-(sc.C*x-sc.S*y+u)
                gap = sc.S*x+sc.C*y+v-self.v
                backing = ((gap.min(1) > .22) & (gap.max(1) < .9) &
                           (across.min(1) <= -w/2) & (across.max(1) >= w/2))
                for edge in np.linspace(z, z+h, 14):
                    self.assertTrue((backing & (self.z.min(1) <= edge) &
                                     (self.z.max(1) >= edge)).any())

    def test_york_upper_floors_move_northeast(self):
        # The shifted plate begins at the top of the 21st storey.
        u, v, z = self.u, self.v, self.z
        def wall(z0, z1):
            side = ((z.min(1) == z0) & (z.max(1) == z1) &
                    (np.ptp(u, axis=1) > 65) & (np.ptp(v, axis=1) < .25))
            self.assertEqual(side.sum(), 2)
            return np.array((u[side].mean(), v[side].mean()))
        np.testing.assert_allclose(wall(102, 149)-wall(12, 102), [2.5, -2.], atol=.15)

    def test_ice_roof_apertures_are_open_geometry(self):
        holes = [(-7, -11), (4.5, -10), (-4., .5), (8., 1.), (-7, 11), (4., 10.)]
        for x, y, height, side in [(365.25, 211.25, 202, -1), (410., 181.5, 234, 1)]:
            roof = self.z.min(1) == height
            u, v = (self.u[roof]-x)*side, self.v[roof]-y
            self.assertGreater(roof.sum(), 10)
            def covered(a, b):
                return ((u.min(1) <= a) & (u.max(1) >= a) &
                        (v.min(1) <= b) & (v.max(1) >= b)).any()
            self.assertTrue(covered(0, 6))
            for hole in holes:
                self.assertFalse(covered(*hole), (height, hole))

    def test_day_night_materials_and_budget(self):
        f = self.faces
        self.assertLess(len(f), 19000)
        self.assertLess(self.mesh.offset, 740000)
        normal = np.cross(f['u'].astype(float), f['v'])
        self.assertTrue(normal.any(axis=1).all())
        self.assertTrue((f['role'] == 1).all())
        end = f['start']+f['width'].astype(int)*f['height']
        self.assertLessEqual(end.max(), self.mesh.offset)
        d, n = (np.concatenate(patches).astype(np.int16) for patches in self.mesh.pixels)
        self.assertEqual(d.shape, (self.mesh.offset, 3))
        self.assertEqual(n.shape, d.shape)
        # The reflective materials are separated from warm stone or bright trim.
        self.assertGreater(((d[:, 2]-d[:, 0] >= 24) & (d[:, 1]-d[:, 0] >= 10)).mean(), .6)
        self.assertGreater(((n[:, 0]-n[:, 2] > 40) & (n[:, 0] > 145)).sum(), 5000)
        self.assertGreater(((n[:, 2]-n[:, 0] > 22) & (n[:, 2] > 175)).sum(), 1000)


if __name__ == '__main__':
    unittest.main()
