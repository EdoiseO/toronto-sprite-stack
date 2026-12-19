"""Pack the four Front Street sites with the real survey and WebGL writer."""
import unittest

import numpy as np

from orbit_export import Mesh, PITCH, placement
import orbit_front_east as east


STREET = placement(0, 0, 0, -16, 1)[0]


def vertices(quads):
    p, u, v = [quads[field].astype(float)/PITCH for field in ('origin', 'u', 'v')]
    return np.stack([p, p+u, p+u+v, p+v], axis=1) @ STREET.T


class FrontEastTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        east.add(cls.mesh, placement)
        cls.points = {fn: vertices(q).reshape(-1, 3)
                      for fn, q in zip(east.BUILDERS, cls.mesh.chunks)}

    def test_reserve_keeps_the_financial_towers_and_neighbouring_wings(self):
        def check(name, cells, kept):
            u, v, heights = np.array(cells, np.int16).T
            x, y = (np.column_stack((u, v)) @ STREET[:2, :2]).T
            heights.flags.writeable = False
            result = east.reserve(name, heights, x, y)
            self.assertEqual(result.dtype, heights.dtype)
            np.testing.assert_array_equal(result, kept)
            self.assertIs(east.reserve('Survey block 461282', heights, x, y), heights)

        for name in east.BROOKFIELD:
            with self.subTest(name=name):
                check(name, [(758, -285, 26), (823, -275, 26), (872, -273, 24),
                             (899, -251, 22), (758, -285, 208), (827, -273, 258),
                             (887, -305, 18), (759, -263, 24), (834, -269, 22)],
                      [0, 0, 0, 0, 208, 258, 18, 24, 22])
        for name in (east.DOMINION, 'Survey block 461281'):
            check(name, [(741, -150, 32), (840, -166, 32), (800, -155, 58),
                         (699, -150, 32)], [0, 0, 58, 32])
        check(east.PLAZA, [(660, -300, 118), (680, -260, 26), (694, -227, 182),
                           (719, -280, 24)], [0, 0, 0, 24])

    def test_curving_front_street_bay_and_yonge_clearance(self):
        # Metres in the rotated street grid, following the road centreline.
        axis = np.array([(723.1, -188.2), (798.5, -186.9), (816.3, -188.1),
                         (831.3, -191.2), (867.5, -203.7), (891.1, -216.2),
                         (917.9, -236.0)])
        for site, points in self.points.items():
            with self.subTest(site=site.__name__):
                u, v, z = points.T
                front = np.interp(u, *axis.T)
                distance = v-front if site == east.dominion else front-v
                self.assertGreater(distance.min(), 9.5)
                self.assertGreater(np.abs(u-722).min(), 8.5)
                self.assertLess(u.max(), 914)
                self.assertGreaterEqual(z.min(), 0)

    def test_the_stepped_pavilion_and_former_bank(self):
        # The low wings flank the six columns and axial pavilion. No
        # residual 32 m block can break through the limestone cornice.
        u, v, z = self.points[east.dominion].T
        for side in (u < 797, u > 877):
            self.assertAlmostEqual(z[side].max(), 25, delta=.4)
        self.assertTrue(((z == 25) & (u > 805) & (u < 839)).any())
        self.assertLess(z.max(), 32)
        u, v, z = self.points[east.hall_of_fame].T
        self.assertAlmostEqual(z.max(), 22, delta=.25)
        # Both pitched porticos, on Yonge and on Front.
        self.assertGreater(z[u > 910].max(), 21)
        self.assertGreater(z[(u > 892) & (v > -242)].max(), 21)

    def test_galleria_arcade_and_nine_vaults(self):
        u, v, z = self.points[east.galleria].T
        ridge = z > 26.5
        self.assertAlmostEqual(np.ptp(u[ridge]), 130, delta=.8)
        self.assertAlmostEqual(v[ridge].mean(), -288, delta=.35)
        self.assertAlmostEqual(z.max(), 27, delta=.25)
        for x in np.linspace(867.33, 888.67, 3):
            for y in np.linspace(-289.67, -268.33, 3):
                cap = (abs(u-x) < 1) & (abs(v-y) < 1)
                self.assertGreater(z[cap].max(), 25.5)

    def test_folded_towers_glints_and_occupied_offices(self):
        north, link, south = east.plaza_rings()
        self.assertEqual([len(ring) for ring in (north, link, south)], [101, 122, 113])
        self.assertLess(north[:, 1].mean(), south[:, 1].mean())
        for ring in (north, link, south):
            x, y = ring.T
            self.assertGreater(np.sum(x*np.roll(y, -1)-y*np.roll(x, -1)), 0)
        u, v, z = self.points[east.royal_bank_plaza].T
        self.assertAlmostEqual(z[v < -279].max(), 118, delta=.5)
        self.assertAlmostEqual(z.max(), 184, delta=.75)
        centre = (abs(u-665) < 5) & (abs(v+265) < 5)
        self.assertAlmostEqual(z[centre].max(), 28, delta=.5)
        i = east.BUILDERS.index(east.royal_bank_plaza)
        for atlas, inks in zip(self.mesh.pixels,
                               [(0xeedba3, 0xcdb983), (0xe3a666, 0x84a4bc)]):
            pixels = atlas[i].astype(np.uint32) @ np.array([65536, 256, 1])
            for ink in inks:
                self.assertGreater(np.count_nonzero(pixels == ink), 500)

    def test_roof_strips_share_quantized_edges(self):
        # Adjacent ribbons must not diverge at their implicit fourth
        # corner. Check a whole diagonal after export quantization.
        m = Mesh()
        d = east.Detail(m, placement)
        east._cap(d, [(635, -315), (676, -301), (645, -281)], 112, east.ROOF)
        d.flush()
        q = m.chunks[0]
        self.assertTrue(np.all(q['u'][:, 1:] == 0))
        self.assertTrue(np.all(q['v'][:, ::2] == 0))
        left = q['origin'][:, 0]
        np.testing.assert_array_equal((left+q['u'][:, 0])[:-1], left[1:])

    def test_paired_mesh_and_texture_budget(self):
        q = np.concatenate(self.mesh.chunks)
        self.assertEqual(len(self.mesh.chunks), len(east.BUILDERS))
        self.assertLess(len(q), 15000)
        self.assertLess(self.mesh.offset, 320000)
        self.assertTrue(np.all(q['role'] == 1))
        self.assertTrue(np.all(np.cross(q['u'].astype(float), q['v']).any(axis=1)))
        self.assertTrue(np.all(q['start']+q['width'].astype(int)*q['height'] <= self.mesh.offset))
        for day, night in zip(*self.mesh.pixels):
            self.assertEqual(day.shape, night.shape)
            self.assertLess(night.mean(), day.mean())
            self.assertGreater((night[:, 1] > 150).sum(), 500)


if __name__ == '__main__':
    unittest.main()
