"""Check the waterfront after the renderer's eighth-metre quantization."""
import math
import unittest

import numpy as np

from district_waterfront import NORTH, WEST, piers_mask, water_mask
from orbit_export import Mesh, PITCH, placement
from orbit_harbour import ROUTES, path
from orbit_map import street_segments
import orbit_harbourfront as waterfront


class HarbourfrontTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        waterfront.add(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)
        p, a, b = (cls.faces[k].astype(float)/PITCH for k in ('origin', 'u', 'v'))
        cls.x, cls.y, cls.z = np.stack((p, p+a, p+a+b, p+b), axis=1).transpose(2, 0, 1)
        c, s = waterfront.C, waterfront.S
        cls.u = c*cls.x-s*cls.y
        cls.v = s*cls.x+c*cls.y

    def roof(self, u, v):
        """Highest upward-facing parallelogram over this local plan position."""
        a, b = self.u, self.v
        du, dv = a[:, 1]-a[:, 0], b[:, 1]-b[:, 0]
        eu, ev = a[:, 3]-a[:, 0], b[:, 3]-b[:, 0]
        x, y = u-a[:, 0], v-b[:, 0]
        area, r, t = du*ev-dv*eu, x*ev-y*eu, y*du-x*dv
        inside = (area > 0) & (r >= 0) & (t >= 0) & (r <= area) & (t <= area)
        return self.z[inside].max(initial=-1)

    def test_reserve_clears_both_halves_preserving_neighbours(self):
        c, s = waterfront.C, waterfront.S
        for name, u, v, h in ((waterfront.YORK, 424, 544, 112),
                              (waterfront.SQUARE, 545, 564, 114),
                              (waterfront.PIER, 373, 531, 8),
                              (waterfront.CONFERENCE, 727, 468, 18),
                              (waterfront.HOTEL, 710, 530, 112),
                              (waterfront.HARBOUR, 775, 565, 120),
                              (waterfront.LANDING, 705, 658, 4),
                              (waterfront.QUAY, 810, 545, 18)):
            with self.subTest(name=name):
                grid = np.array([[h, h, h, h]], np.uint16)
                grid.flags.writeable = False
                x = np.array([[c*u+s*v]*4])+[0, 0, 300, -350]
                y = np.array([[c*v-s*u]*4])+[0, 400, 0, -350]
                result = waterfront.reserve(name, grid, x, y)
                self.assertEqual(result.dtype, grid.dtype)
                np.testing.assert_array_equal(result, [[0, h, h, h]])
                self.assertIs(waterfront.reserve('Waterpark Place', grid, x, y), grid)
                if name in (waterfront.LANDING, waterfront.QUAY):
                    np.testing.assert_array_equal(
                        waterfront.reserve(name, grid+6, x, y), grid+6)

    def test_open_gardens_and_distinct_towers(self):
        for u, v in ((423, 542), (423, 615), (500, 541), (544, 618),
                     (522, 577), (638, 540), (592, 609), (615, 575)):
            with self.subTest(u=u, v=v):
                self.assertGreater(self.roof(u, v), 108)
        # The former 114 m infill occupied both gardens and the slot between
        # the two York towers. No part of the park beyond the terrace is roof.
        self.assertEqual(self.roof(422, 582), 10.5)
        self.assertEqual(self.roof(472, 602), 10.5)
        self.assertAlmostEqual(self.roof(569, 564), 21, delta=1)
        self.assertEqual(self.roof(566, 609), -1)

    def test_westin_terraces_and_round_dining_room(self):
        self.assertAlmostEqual(self.roof(713, 535), 111, delta=1)
        self.assertAlmostEqual(self.roof(739, 575), 81, delta=1)
        self.assertAlmostEqual(self.roof(775, 592), 121, delta=1)
        self.assertEqual(self.roof(740, 532), 19.25)
        angle = np.arange(24)*math.pi/12
        # Check the actual outward-facing glass edge, including all the facets.
        for t in angle:
            self.assertEqual(self.roof(776+13*math.cos(t), 592+13*math.sin(t)), 119)
            self.assertLess(self.roof(776+17*math.cos(t), 592+17*math.sin(t)), 119)

    def test_pedestrian_bridges_leave_the_roads_open(self):
        for axis, low, high, u, v in ((self.v, 495, 520, 723, 505),
                                      (self.u, 659, 691, 675, 542)):
            with self.subTest(u=u, v=v):
                crossing = (axis.min(1) < high) & (axis.max(1) > low)
                self.assertEqual(self.z[crossing].min(), 7.75)
                self.assertEqual(self.roof(u, v), 12.5)

    def test_harbour_square_access_drives(self):
        # Floor plates can project over access drives. The supporting lobby
        # faces should leave each full carriageway clear along its own axis.
        low = self.z.min(1) < 4.75
        seen = 0
        for name, width, points in street_segments():
            if name != 'Harbour Square':
                continue
            for a, b in zip(points, points[1:]):
                delta = np.subtract(b, a)
                length = np.linalg.norm(delta)
                if length == 0:
                    continue
                c, s = delta/length
                dx, dy = self.x[low]-a[0], self.y[low]-a[1]
                along, across = c*dx+s*dy, c*dy-s*dx
                hit = ((across.min(1) < width/2) & (across.max(1) > -width/2) &
                       (along.min(1) < length) & (along.max(1) > 0))
                self.assertFalse(hit.any(), (a, b, width))
                seen += 1
        self.assertGreater(seen, 10)

    def test_ferry_and_slip_frontage(self):
        # Historic waiting room, ticket canopy, terminal recess, service
        # building, and both of the single-storey buildings at Yonge Slip.
        for u, v, z in ((373.5, 532.25, 8.5), (717, 624, 4.625),
                        (751, 636, 6.), (704, 662, 4.), (809, 549, 5.), (809, 611, 5.)):
            with self.subTest(u=u, v=v):
                self.assertEqual(self.roof(u, v), z)
        # Number tiles sit on the face of the canopy. From the queue the
        # increasing local texture columns appear from right to left.
        labels = self.faces[(self.faces['width'] == 3) & (self.faces['height'] == 5)]
        self.assertEqual(len(labels), 8)
        pixels = np.concatenate(self.mesh.pixels[0])
        two = pixels[labels[1]['start']+np.arange(15)].reshape(5, 3, 3)
        np.testing.assert_array_equal(two[::-1, ::-1, 0] > 150,
                                      [[1, 1, 1], [0, 0, 1], [1, 1, 1],
                                       [1, 0, 0], [1, 1, 1]])

    def test_all_landings_and_water_are_clear(self):
        wet = (np.asarray(water_mask()) > 0) & (np.asarray(piers_mask()) == 0)
        x, y = np.rint(self.x).astype(int), np.rint(self.y).astype(int)
        self.assertFalse(wet[y-NORTH, x-WEST].any())
        for name in ('Hanlan', 'Centre', 'Ward'):
            with self.subTest(route=name):
                xy, angle = path(ROUTES[name], np.array([0.]))
                c, s = math.cos(angle[0]), math.sin(angle[0])
                dx, dy = self.x-xy[0, 0], self.y-xy[0, 1]
                across, along = dx*c+dy*s, dy*c-dx*s
                # See orbit_harbour.docks. Expand each 12 x 24 m gangway
                # by 25 cm to catch near misses after fixed-point rounding.
                hit = ((across.min(1) < 6.25) & (across.max(1) > -6.25) &
                       (along.min(1) < -20.25) & (along.max(1) > -44.75))
                self.assertFalse(hit.any())

    def test_non_degenerate_faces_and_day_night_budget(self):
        faces = self.faces
        self.assertLess(len(faces), 10000)
        self.assertLess(self.mesh.offset, 420000)
        self.assertTrue((faces['role'] == 1).all())
        self.assertTrue(np.cross(faces['u'].astype(float), faces['v']).any(1).all())
        end = faces['start']+faces['width'].astype(int)*faces['height']
        self.assertLessEqual(end.max(), self.mesh.offset)
        d, n = (np.concatenate(patches).astype(np.int16) for patches in self.mesh.pixels)
        self.assertEqual(d.shape, (self.mesh.offset, 3))
        self.assertEqual(n.shape, d.shape)
        self.assertGreater(((d[:, 2]-d[:, 0] >= 24) & (d[:, 1]-d[:, 0] >= 10)).mean(), .45)
        self.assertGreater(((n[:, 0]-n[:, 2] > 40) & (n[:, 0] > 145)).sum(), 5000)
        self.assertGreater(((n[:, 2]-n[:, 0] > 22) & (n[:, 2] > 175)).sum(), 750)


if __name__ == '__main__':
    unittest.main()
