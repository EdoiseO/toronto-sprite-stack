"""Check actual packed façades, occupied parcels, crowns and road clearances."""
import unittest

import numpy as np

from district_ground import read
from orbit_export import Mesh, PITCH, placement
from orbit_materials import surface_runs
import orbit_wellington as west


ROTATION = placement(0, 0, 0, -16, 1)[0]


def corners(q):
    p, u, v = [q[key].astype(float)/PITCH for key in ('origin', 'u', 'v')]
    return np.stack([p, p+u, p+u+v, p+v], axis=1)


class WellingtonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        west.add(cls.mesh, placement)
        cls.world = {site: corners(q) for site, q in zip(west.BUILDERS, cls.mesh.chunks)}
        cls.local = {site: xyz @ ROTATION.T for site, xyz in cls.world.items()}

    def test_named_reserve_keeps_other_parcels_and_heights(self):
        for name, (left, back, right, front, tiers) in west.PARCELS.items():
            with self.subTest(site=name):
                h = np.array([*tiers, 96, tiers[0], 0], dtype=np.int16)
                h.flags.writeable = False
                coords = np.tile([(left+right)/2, (back+front)/2], (len(h), 1))
                coords[-2] = [right+8, back]
                x, y = (coords @ ROTATION[:2, :2]).T
                result = west.reserve(name, h, x, y)
                self.assertEqual(result.dtype, h.dtype)
                self.assertFalse(result[:len(tiers)].any())
                np.testing.assert_array_equal(result[-3:], h[-3:])
                for neighbour in ('Survey block 460747', 'Survey block 461056', 'TD Terrace'):
                    self.assertIs(west.reserve(neighbour, h, x, y), h)

    def test_awnings_and_balconies_clear_streets(self):
        streets = {'King Street West', 'Wellington Street West', 'John Street',
                   'Windsor Street', 'Front Street West', 'York Street'}
        roads = [row for row in read('ground_detail')['streets'] if row[1] in streets]
        self.assertTrue(roads)
        for site, xyz in self.world.items():
            points = np.unique(xyz[:, :, :2].reshape(-1, 2), axis=0)
            for _, name, width, _, path in roads:
                for a, b in zip(path, path[1:]):
                    edge = np.subtract(b, a)
                    if not edge.any():
                        continue
                    delta = points-a
                    t = np.clip((delta @ edge)/(edge @ edge), 0, 1)
                    setback = np.linalg.norm(delta-t[:, None]*edge, axis=1).min()
                    self.assertGreater(setback, width/2+.8, (site.__name__, name))

    def test_metro_hall_crown_rises_towards_the_centre(self):
        pts = self.local[west.metro_hall].reshape(-1, 3)
        u, v, z = pts.T
        annex = (u < -56) & (v < -395) & (v > -430)
        self.assertAlmostEqual(z[annex].max(), 78.3, delta=.5)
        self.assertAlmostEqual(z.max(), 128, delta=.3)
        tip = pts[z > 127]
        self.assertTrue((np.abs(tip[:, 0]+32.4) < 4).all())
        self.assertTrue((np.abs(tip[:, 1]+412.58) < 3).all())
        self.assertLess(z[u > 0].max(), 24)
        self.assertGreater(z[u > 0].max(), 22)
        for height in (74, 106.55, 113.22, 120.63):
            self.assertGreater((np.abs(z-height) < .26).sum(), 5)

    def test_mirrored_offices_have_distinct_windows(self):
        masks = []
        for site, side, centre, expected in [(west.king_tower, -1, -459.97, 72),
                                              (west.wellington_tower, 1, -366.67, 74)]:
            u, v, z = self.local[site].reshape(-1, 3).T
            self.assertAlmostEqual(z.max(), expected, delta=.4)
            self.assertGreater(np.ptp(u[z > 12]), 62)
            self.assertLess(np.ptp(u[z > expected-1]), 29)
            self.assertGreater(np.max((v-centre)*side), 19.5)
            # Projecting street corners turn in several steps.
            corner = (u > 68) & ((v-centre)*side > 11) & (z > 5)
            self.assertGreater(len(np.unique(u[corner].round(0))), 4)
            index = list(west.BUILDERS).index(site)
            masks.append(self.mesh.pixels[1][index][:3000, 1] > 142)
        self.assertGreater(np.count_nonzero(masks[0] != masks[1]), 200)

    def test_chamfers_signs_and_companion_roof_heights(self):
        citi = self.local[west.citigroup]
        a = citi[:, 1]-citi[:, 0]
        diagonals = (np.abs(a[:, 0]) > 18) & (np.abs(a[:, 1]) > 18)
        self.assertGreaterEqual(diagonals.sum(), 2)
        signs = citi[(np.abs(np.ptp(citi[:, :, 2], axis=1)-4.14) < .15)
                     & (np.abs(np.abs(a[:, 0])-6.17) < .15)]
        self.assertEqual(len(signs), 2)
        self.assertGreater(np.ptp(signs[:, :, 1]), 31)
        for site, height in [(west.citigroup, 83.7), (west.residence_inn, 66.65),
                             (west.wellington_flats, 46.2)]:
            self.assertAlmostEqual(self.local[site][:, :, 2].max(), height, delta=.4)
        self.assertLess(self.local[west.wellington_flats][:, :, 0].max(),
                        self.local[west.residence_inn][:, :, 0].min())

    def test_use_runs_and_day_night_budget(self):
        q = np.concatenate(self.mesh.chunks)
        self.assertLess(len(q), 11000)
        self.assertLess(self.mesh.offset, 375000)
        self.assertTrue(np.all(q['role'] == 1))
        self.assertTrue(np.all(np.cross(q['u'].astype(float), q['v']).any(axis=1)))
        self.assertTrue(np.all(q['start']+q['width'].astype(int)*q['height'] <= self.mesh.offset))
        runs = surface_runs(self.mesh, q['role'] == 1)
        self.assertEqual([r[2] for r in runs], ['office', 'public', 'hotel', 'home'])
        self.assertEqual(sum(stop-start for start, stop, _ in runs), len(q))
        for day, night in zip(*self.mesh.pixels):
            self.assertEqual(day.shape, night.shape)
            self.assertLess(night.mean(), day.mean())
            self.assertGreater((night[:, 1] > 150).sum(), 1400)
            self.assertGreater((night[:, 2] > 130).sum(), 500)
            r, g, b = day.astype(int).T
            self.assertGreater(((b-r >= 24) & (g-r >= 10)).sum(), 9000)


if __name__ == '__main__':
    unittest.main()
