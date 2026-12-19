"""North district checks use the real mesh writer and saved map, no full bake."""
import unittest

import numpy as np

from district_trains import UP_IN, track
from orbit_export import Mesh, PITCH, placement
import orbit_north as north


ROTATE = placement(0, 0, 0, -16, 1)[0]


def corners(q):
    p, u, v = [q[field].astype(float)/PITCH for field in ('origin', 'u', 'v')]
    return np.stack([p, p+u, p+u+v, p+v], axis=1)


class NorthTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        m = Mesh()
        north.add(m, placement)
        cls.mesh = m
        cls.faces = np.concatenate(m.chunks)
        cls.world = {fn: corners(q) for fn, q in zip(north.BUILDERS, m.chunks)}
        cls.local = {fn: a @ ROTATE.T for fn, a in cls.world.items()}

    def test_reserve_preserves_other_parcels_and_inputs(self):
        # Two components of one survey tile and a third cell in the street.
        for name, u, v in [('Ritz-Carlton', 85, -270), ('TD Terrace', 270, -241),
                           ('300 Front', -132, -227), ('Simcoe Place / RBC Centre', 160, -221),
                           ('Simcoe Place / RBC Centre', 188, -307)]:
            with self.subTest(name=name, v=v):
                x, y = (np.array([[u, v], [800, 450], [231, -188]]) @ ROTATE[:2, :2]).T
                h = np.array([154, 86, 0], dtype=np.int16)
                h.flags.writeable = False
                result = north.reserve(name, h, x, y)
                np.testing.assert_array_equal(result, [0, 86, 0])
                self.assertEqual(h.dtype, result.dtype)
                self.assertIs(h, north.reserve('Survey block 461056', h, x, y))

    def test_original_volumes_keep_their_anchors(self):
        source = np.full((8, 4, 3, 4), 255, np.uint8)
        source.flags.writeable = False
        for name, unit in [('cbc', 1/1.24), ('mtcc_north', 1.55),
                           *[(s, .65) for s in north.SPANS]]:
            with self.subTest(name=name):
                d, n = north.prepare(name, source, source, 0, 0, 0, unit)
                self.assertEqual(d.shape[1:], source.shape[1:])
                self.assertFalse(d.any() or n.any())
        for name in ('hotel', 'mtcc_south', 'station', 'SkyWalk span 6'):
            d, n = north.prepare(name, source, source, 0, 0, 0, 1)
            self.assertIs(d, source)
            self.assertIs(n, source)
        self.assertTrue(source.all())

    def test_streets_and_rail_clearance(self):
        route = track(UP_IN).pts
        for builder, pts in self.world.items():
            if builder == north.skywalk:
                continue
            with self.subTest(site=builder.__name__):
                x, y, z = pts.reshape(-1, 3).T
                self.assertTrue(np.all(z >= 0))
                # Same clearance as orbit_map.clear_tracks on the original.
                edge = np.interp(x, route[:, 0], route[:, 1])
                self.assertGreaterEqual(np.min(edge-y), 3.5)
                u, v, _ = self.local[builder].reshape(-1, 3).T
                self.assertFalse(np.any((v > -195) & (v < -178)))  # Front
                self.assertFalse(np.any((u > 223) & (u < 239)))   # Simcoe
                self.assertFalse(np.any((u > -84) & (u < -71)))   # John

    def test_skywalk_follows_entire_public_route(self):
        path = north.skywalk_path()
        self.assertEqual(len(path), len(north.SPANS)+1)
        np.testing.assert_allclose(path[[0, -1]], [[126, -21.2], [255.6, -102.5]], atol=.2)
        pts = self.local[north.skywalk].reshape(-1, 3)
        self.assertGreaterEqual(pts[:, 2].min(), 8.4)
        for u, v in path:
            nearby = pts[np.hypot(pts[:, 0]-u, pts[:, 1]-v) < 4]
            self.assertGreater(len(nearby), 0)
            self.assertLess(nearby[:, 2].min(), 10)
            self.assertGreater(nearby[:, 2].max(), 15)
        # The long span along Station Street caps the existing 15 m gallery.
        gallery = pts[pts[:, 0] > 300]
        self.assertGreater(len(gallery), 0)
        self.assertGreaterEqual(gallery[:, 2].min(), 14.7)

    def test_distinct_roofs_and_actual_tower_setbacks(self):
        expected = [(north.cbc, 69, 75), (north.front_300, 157, 162),
                    (north.front_277, 65, 68), (north.intercontinental, 83, 88),
                    (north.mtcc_north, 26, 31), (north.ritz_carlton, 209, 212),
                    (north.rbc_centre, 183, 187), (north.simcoe_place, 147, 154),
                    (north.td_terrace, 239, 242)]
        for builder, low, high in expected:
            z = self.local[builder][:, :, 2].max()
            with self.subTest(site=builder.__name__):
                self.assertTrue(low <= z <= high)
        for builder, limit in [(north.ritz_carlton, -293), (north.td_terrace, -244)]:
            p = self.local[builder].reshape(-1, 3)
            self.assertGreater(p[p[:, 2] > 45, 1].min(), limit)
        rbc = self.local[north.rbc_centre].reshape(-1, 3)
        self.assertGreater(rbc[rbc[:, 2] > 55, 0].min(), 165)
        self.assertLess(rbc[:, 0].min(), 120)

    def test_tapered_td_terrace_and_two_inlets(self):
        p = self.local[north.td_terrace].reshape(-1, 3)
        u, v, z = p.T
        widths = [np.ptp(u[np.abs(z-k) < 3]) for k in (55, 96, 218, 238)]
        self.assertGreater(widths[1], widths[0])
        self.assertGreater(widths[0], widths[2])
        self.assertGreater(widths[2], widths[3]+10)
        for h in (92, 191):
            soft = u[(abs(z-h) < 1) & (u > 292) & (abs(v+222) < 14)]
            self.assertGreater(np.ptp(soft), 4)

    def test_front_street_balconies_pool_and_screen_mount(self):
        # Pale horizontal guards stay on the east half of 300 Front's
        # street elevation. The short pool return joins the long one.
        q = self.local[north.front_300]
        x, y, z = q.transpose(2, 0, 1)
        guards = (np.max(abs(y+197.32), axis=1) < .2) & (np.ptp(z, axis=1) > .9)
        self.assertEqual(guards.sum(), 46)
        self.assertGreater(x[guards].min(), -134)
        water = (np.max(abs(z-51.7), axis=1) < .1)
        self.assertEqual(water.sum(), 2)
        self.assertAlmostEqual(y[water][0].min(), y[water][1].max(), delta=.2)
        # Keep the mounted panel slightly ahead of the backing strip.
        q = self.local[north.mtcc_north]
        front = q[(np.max(abs(q[:, :, 1]+177.1), axis=1) < .15)
                  & (abs(q[:, :, 0].mean(axis=1)-65) < 1)]
        self.assertEqual(len(front), 1)
        np.testing.assert_allclose(front[0].mean(axis=0), [65, -177.1, 8.4], atol=.1)
        self.assertGreater(front[0][:, 1].min(), -177.4)
        self.assertGreater(np.ptp(front[0][:, 0]), 13.6)
        self.assertGreater(np.ptp(front[0][:, 2]), 5.1)

    def test_atlas_materials_and_mesh_budget(self):
        m, q = self.mesh, self.faces
        self.assertEqual(len(m.chunks), len(north.BUILDERS))
        self.assertLess(len(q), 15000)
        self.assertLess(m.offset, 900000)
        self.assertTrue(np.all(q['role'] == 1))
        self.assertTrue(np.all(np.cross(q['u'].astype(float), q['v']).any(axis=1)))
        self.assertTrue(np.all((q['width'] > 0) & (q['height'] > 0)))
        self.assertTrue(np.all(q['start']+q['width'].astype(int)*q['height'] <= m.offset))
        for site, day, night in zip(north.BUILDERS, *m.pixels):
            with self.subTest(site=site.__name__):
                self.assertEqual(day.shape, night.shape)
                self.assertLess(night.mean(), day.mean())
                self.assertGreater((night[:, 1] > 150).sum(), 500)
                r, g, b = day.astype(int).T
                self.assertGreater(((b-r >= 24) & (g-r >= 10)).sum(), 500)


if __name__ == '__main__':
    unittest.main()
