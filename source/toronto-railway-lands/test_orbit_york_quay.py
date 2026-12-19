"""Check the two terminal clocks and the street and tram clearances in 3D."""
import math
import unittest

import numpy as np

from district_ground import read
from district_waterfront import NORTH, WEST, water_mask, piers_mask
from orbit_export import Mesh, PITCH, placement
from orbit_map import street_segments
from orbit_materials import surface_runs
import orbit_york_quay as quay


class YorkQuayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        quay.add(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)
        p, a, b = (cls.faces[k].astype(float)/PITCH for k in ('origin', 'u', 'v'))
        cls.corners = np.stack((p, p+a, p+a+b, p+b), axis=1)
        x, y, cls.z = cls.corners.transpose(2, 0, 1)
        cls.u = quay.C*x-quay.S*y
        cls.v = quay.S*x+quay.C*y

    def roof(self, u, v):
        a, b = self.u, self.v
        du, dv = a[:, 1]-a[:, 0], b[:, 1]-b[:, 0]
        eu, ev = a[:, 3]-a[:, 0], b[:, 3]-b[:, 0]
        x, y = u-a[:, 0], v-b[:, 0]
        area, r, t = du*ev-dv*eu, x*ev-y*eu, y*du-x*dv
        inside = (area > 0) & (r >= 0) & (t >= 0) & (r <= area) & (t <= area)
        return self.z[inside].max(initial=-1)

    def test_only_named_parcels_are_reserved(self):
        h = np.array([[12, 42, 46, 38]], dtype=np.int16)
        h.flags.writeable = False
        c, s = quay.C, quay.S
        for name, u, v in ((quay.TERMINAL, 389, 501), (quay.CENTRE, 215, 452),
                           (quay.GALLERY, 278, 564), (quay.CONCERT, 144, 563),
                           (quay.PAVILION, 182, 522)):
            x = c*u+s*v+np.array([[0, 250, 0, -250]])
            y = c*v-s*u+np.array([[0, 0, 250, 0]])
            result = quay.reserve(name, h, x, y)
            np.testing.assert_array_equal(result, [[0, 42, 46, 38]])
            self.assertEqual(h.dtype, result.dtype)
            self.assertIs(quay.reserve('Waterclub Condos', h, x, y), h)

    def test_warehouse_and_open_residential_court(self):
        self.assertEqual(self.roof(364, 479), 30)
        self.assertEqual(self.roof(388.25, 477), 42.5)
        self.assertGreater(self.roof(370, 541), 45)
        self.assertGreater(self.roof(405, 541), 45)
        self.assertEqual(self.roof(385, 548), 30.75)
        self.assertEqual(self.roof(391, 552), 30.75)
        self.assertGreater(self.roof(390, 536), 37)
        # The old filled centre should stay open between the four bridges.
        garden = [self.roof(388, y) for y in range(510, 594)]
        self.assertGreater(np.count_nonzero(np.asarray(garden) < 32), 68)

    def test_live_dials_face_queens_quay_and_york_slip(self):
        pick = self.faces['role'] == 16
        q = self.faces[pick]
        self.assertEqual(len(q), 2)
        self.assertEqual(len(np.unique(q['start'])), 1)
        np.testing.assert_array_equal(q['v'], [[0, 0, -62]]*2)
        np.testing.assert_allclose(self.z[pick].mean(1), 36.25)
        np.testing.assert_allclose(self.u[pick].mean(1), [388.25, 393.9], atol=.1)
        np.testing.assert_allclose(self.v[pick].mean(1), [469.85, 475.5], atol=.1)
        self.assertLess(self.u[pick][0, 1]-self.u[pick][0, 0], -7.5)
        self.assertLess(self.v[pick][1, 1]-self.v[pick][1, 0], -7.5)

    def test_centre_sign_has_a_wall_behind_it(self):
        # Coordinates in the 106 degree frame in clock/marquees.js.
        c, s = quay.C, quay.S
        panel_u = c*332-s*410+32.75
        panel_v = s*332+c*410-2
        behind = ((self.u.min(1) > panel_u-1) & (self.u.max(1) < panel_u-.25)
                  & (self.v.min(1) < panel_v-10.5) & (self.v.max(1) > panel_v+10.5)
                  & (self.z.min(1) < 7.3) & (self.z.max(1) > 13.05))
        self.assertTrue(behind.any())

    def test_arts_buildings(self):
        self.assertAlmostEqual(self.roof(278, 563.5), 38.5, delta=.25)
        self.assertEqual(self.roof(252, 569), 14.375)
        self.assertGreater(self.roof(265, 576), self.roof(252, 569))
        self.assertGreater(self.roof(207, 473), 17)
        self.assertGreater(self.roof(148, 569), 12)
        self.assertLess(self.roof(138, 568), self.roof(148, 569))
        self.assertLess(self.roof(182, 525), 8)

    def assert_path_clear(self, path, width, headroom):
        """Separating axes for a projected building face and one traffic lane."""
        corners = self.corners[self.z.min(1) < headroom, :, :2]
        count = 0
        for a, b in zip(path, path[1:]):
            length = math.dist(a, b)
            if not length:
                continue
            c, s = np.subtract(b, a)/length
            xy = (corners-np.add(a, b)/2) @ np.array([[c, -s], [s, c]])
            half = np.array([length, width])/2
            possible = ((xy.min(1) < half) & (xy.max(1) > -half)).all(1)
            for face in xy[possible]:
                normals = np.diff(face, axis=0)[:, ::-1]*[-1, 1]
                normals = normals[np.linalg.norm(normals, axis=1) > 0]
                extent = abs(normals) @ half
                projections = normals @ face.T
                separated = ((projections.min(1) >= extent) |
                             (projections.max(1) <= -extent))
                self.assertTrue(separated.any(), (a, b, width))
            count += 1
        return count

    def test_road_tram_and_water_clearances(self):
        checked = set()
        for name, width, line in street_segments():
            if name in ('Lower Simcoe Street', 'Queens Quay West'):
                self.assert_path_clear(line, width, 4.75)
                checked.add(name)
        self.assertEqual(len(checked), 2)
        # Include both waterfront tracks and overhead-wire clearance.
        counts = []
        for path in read('ground_detail')['tram']:
            if any(220 < x < 570 and 235 < y < 425 for x, y in path):
                counts.append(self.assert_path_clear(path, 4., 6.5))
        self.assertGreaterEqual(len(counts), 2)
        wet = (np.asarray(water_mask()) > 0) & (np.asarray(piers_mask()) == 0)
        x, y = np.rint(self.corners[:, :, :2]).astype(int).transpose(2, 0, 1)
        self.assertFalse(wet[y-NORTH, x-WEST].any())

    def test_window_uses_exclude_the_live_dials(self):
        runs = surface_runs(self.mesh, np.isin(self.faces['role'], [1, 16]))
        self.assertEqual([x[2] for x in runs], ['terminal', 'public'])
        self.assertEqual(runs[0][0], 2)
        self.assertEqual(runs[0][1], runs[1][0])
        self.assertEqual(runs[1][1], len(self.faces))
        self.assertGreater(self.u[2:runs[0][1]].min(), 350)
        self.assertLess(self.u[runs[1][0]:].max(), 300)

    def test_materials_and_mesh_size(self):
        q = self.faces
        self.assertLess(len(q), 9000)
        self.assertLess(self.mesh.offset, 200000)
        self.assertTrue(np.isin(q['role'], [1, 16]).all())
        self.assertTrue(np.cross(q['u'].astype(float), q['v']).any(1).all())
        end = q['start']+q['width'].astype(int)*q['height']
        self.assertLessEqual(end.max(), self.mesh.offset)
        d, n = (np.concatenate(patches).astype(np.int16) for patches in self.mesh.pixels)
        self.assertEqual(d.shape, (self.mesh.offset, 3))
        self.assertEqual(n.shape, d.shape)
        self.assertGreater(((d[:, 2]-d[:, 0] >= 24) & (d[:, 1]-d[:, 0] >= 10)).mean(), .35)
        self.assertGreater(((n[:, 0]-n[:, 2] > 40) & (n[:, 0] > 145)).sum(), 4500)
        self.assertGreater(((n[:, 2]-n[:, 0] > 22) & (n[:, 2] > 175)).sum(), 900)


if __name__ == '__main__':
    unittest.main()
