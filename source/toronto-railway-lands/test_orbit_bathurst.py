"""Placement, survey replacement, materials and shoreline checks for Bathurst Quay."""
import unittest

import numpy as np
from PIL import Image, ImageDraw

import orbit_bathurst as quay
from district_ground import read
from district_waterfront import ROAD_WIDTH
from orbit_export import Mesh, placement
from orbit_map import _reserve, INFILL, site_plan
from orbit_materials import surface_runs


class BathurstTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = Mesh()
        quay.add(cls.mesh, placement)
        cls.faces = np.concatenate(cls.mesh.chunks)
        p = cls.faces['origin'].astype(float)/8
        u, v = (cls.faces[k].astype(float)/8 for k in ('u', 'v'))
        cls.corners = np.stack([p, p+u, p+u+v, p+v], axis=1)

    def test_reserve_only_site_and_aliases(self):
        samples = (
            ('City tower 460649', -716, 851),
            ('City tower 951574', -746, 790),
            ('City block 9 / 21', -777, 913),
            ('City block 8 / 20', -803, 743),
            ('Survey block 460650', -748, 897),
            ('Survey block 460651', -761, 904),
            ('Survey block 460656', -803, 743),
        )
        original = np.array([12, 8, 0, 45], dtype=np.uint16)
        for name, x, y in samples:
            cut = quay.reserve(name, original, np.array([x, -849, x, 0]),
                               np.array([y, 955, y, 0]))
            self.assertEqual(cut.dtype, original.dtype)
            np.testing.assert_array_equal(cut, [0, 8, 0, 45], err_msg=name)
        np.testing.assert_array_equal(original, [12, 8, 0, 45])
        self.assertIs(quay.reserve('City block 8 / 21', original, None, None), original)

    def test_wash_covers_only_exposed_round_bins(self):
        city = self.faces['role'] == 1
        self.assertTrue(city.all())
        first, other = surface_runs(self.mesh, city)
        self.assertEqual(first[2], 'malt')
        self.assertEqual(other, [first[1], len(self.faces), 'public'])
        wall = self.corners[first[0]:first[1]]
        np.testing.assert_allclose(wall[:, :, 2].min(axis=1), 1)
        np.testing.assert_allclose(wall[:, :, 2].max(axis=1), 30.5)
        # Each faceted arc ends exactly where the next one starts, even after
        # rounding to the binary format's 1/8 m precision.
        np.testing.assert_array_equal(wall[:, 1], np.roll(wall[:, 0], -1, axis=0))
        u, v = quay.local(*wall[:, 0, :2].T)
        x, y = np.meshgrid([-8.25, 0, 8.25], [-15.5, -7.75, 0, 7.75, 15.5])
        radius = np.hypot(u[:, None]-(x.ravel()+3), v[:, None]-(y.ravel()+30.5))
        self.assertTrue(np.allclose(radius.min(axis=1), 4.25, atol=.1))
        exterior = (x != 0) | (abs(y) == 15.5)
        self.assertTrue(np.allclose(radius[:, exterior.ravel()].min(axis=0), 4.25, atol=.1))
        self.assertGreater(radius[:, ~exterior.ravel()].min(), 8)
        # Leave the shortcut between the two headhouses open from end to end.
        u, v = quay.local(self.corners[:, :, 0], self.corners[:, :, 1])
        cut = (u.max(axis=1) > -23) & (u.min(axis=1) < 23)
        self.assertFalse(((v[cut].min(axis=1) < -1) & (v[cut].max(axis=1) > -8)).any())

    def test_paired_materials_and_lettering(self):
        self.assertTrue(np.cross(self.faces['u'].astype(int), self.faces['v']).any(axis=1).all())
        self.assertLess(len(self.faces), 2650)
        self.assertLess(self.mesh.offset, 61000)
        day, night = [np.concatenate(parts) for parts in self.mesh.pixels]
        self.assertEqual(day.shape, (self.mesh.offset, 3))
        self.assertEqual(day.shape, night.shape)
        self.assertGreater((night.max(axis=1) >= 160).sum(), 400)
        lettering, dark = quay._lettering()
        panels = self.faces[(self.faces['width'] == lettering.shape[1]) &
                            (self.faces['height'] == lettering.shape[0])]
        self.assertEqual(len(panels), 2)
        self.assertGreater((lettering[:, :, 0] < 80).sum(), 250)
        self.assertLess(dark.max(), 100)
        for panel in panels:
            start = panel['start']
            np.testing.assert_array_equal(day[start:start+lettering.size//3],
                                          lettering.reshape(-1, 3))

    def test_clear_of_roads_water_paths_and_other_buildings(self):
        x0, y0, x1, y1 = bounds = (-970, 640, -610, 1030)
        mask = Image.fromarray(_reserve(bounds).astype(np.uint8))
        pen = ImageDraw.Draw(mask)

        def pixels(ring):
            return [(x-x0, y-y0) for x, y in ring]

        waterfront = read('waterfront')
        for _, kind, path in waterfront['roads']:
            width = ROAD_WIDTH.get(kind, {'Trail': 2, 'Pending': 8}.get(kind))
            if width:
                pen.line(pixels(path), 1, width=width, joint='curve')
        for _, _, path in waterfront['rail']:
            pen.line(pixels(path), 1, width=9)
        detail = read('ground_detail')
        for width, path in detail['paths']:
            pen.line(pixels(path), 1, width=width, joint='curve')
        for fixture in ('bench', 'tree', 'lamp'):
            pen.point(pixels(detail[fixture]), 1)
        for _, owner, _, roofs in read('district_extension')['roofs']:
            if owner in (460649, 951574, 460650, 460651, 460656):
                continue
            for shape in roofs:
                if any(x0 <= x < x1 and y0 <= y < y1 for x, y in shape[0]):
                    pen.polygon(pixels(shape[0]), 1)
        blocked = np.array(mask)
        for name in INFILL:
            h, x, y = site_plan(name)
            valid = (h > 0) & (x > x0) & (x < x1) & (y > y0) & (y < y1)
            for i in (-1, 0):
                for j in (-1, 0):
                    blocked[y[valid]+j-y0, x[valid]+i-x0] = 1
        occupied = Image.new('L', mask.size)
        draw = ImageDraw.Draw(occupied)
        for panel in self.corners:
            draw.polygon(pixels(panel[:, :2]), 1)
        self.assertGreater(np.asarray(occupied).sum(), 5700)
        self.assertFalse((blocked & np.asarray(occupied)).any())


if __name__ == '__main__':
    unittest.main()
