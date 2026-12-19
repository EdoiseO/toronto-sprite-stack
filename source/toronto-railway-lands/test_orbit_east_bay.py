"""Protect the three new lots and both sides of the +2000 m roof seam."""
import unittest

import numpy as np
from PIL import Image, ImageDraw

import orbit_east_bay as east
from district_ground import read
from district_waterfront import ROAD_WIDTH
from orbit_export import BOUNDS, Mesh, placement
from orbit_map import INFILL, _reserve, site_plan


def columns(site, model):
    mask = (model.cells > 0).any(axis=0)
    local = np.c_[model.x[mask], model.y[mask], np.zeros(mask.sum())]
    basis, origin = placement(site.x, site.y, 0, site.yaw, 1)
    return np.floor(local @ basis + origin).astype(int).T[:2]


class EastBayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models = {site: build() for site, build in east.BUILDINGS}
        cls.points = {s: columns(s, m) for s, m in cls.models.items()}

    def test_no_missing_levels_or_clipped_wings(self):
        for site, model in self.models.items():
            self.assertTrue((model.cells != 0).any(axis=(1, 2)).all(), site.name)
            self.assertEqual(model.cells.shape[0], site.top)
            x, y = self.points[site]
            self.assertGreater(len(x), 2300)
            self.assertTrue(((x >= BOUNDS[0]) & (x < BOUNDS[2])).all())
            self.assertTrue(((y >= BOUNDS[1]) & (y < BOUNDS[3])).all())
        x, _ = self.points[east.AQUABELLA]
        self.assertLess(x.min(), 2000)
        self.assertGreater(x.max(), 2080)
        self.assertGreater(self.points[east.BAYSIDE][0].min(), 1930)
        a = self.models[east.AQUABELLA].cells
        self.assertGreater((a[21] != 0).sum(), (a[41] != 0).sum())
        self.assertGreater((a[41] != 0).sum(), (a[49] != 0).sum())
        q = self.models[east.QUAY].cells
        self.assertGreater((q[7] != 0).sum(), (q[22] != 0).sum())
        self.assertGreater((q[22] != 0).sum(), (q[47] != 0).sum())

    def test_clear_of_water_roads_rail_and_earlier_owners(self):
        west, north, right, bottom = bbox = (1500, -421, 2112, -179)
        # The OSM detail grid ends west of Richardson. Check City road
        # and rail data too, including roads labelled Pending on the quay.
        mask = Image.fromarray(_reserve(bbox).astype(np.uint8))
        pen = ImageDraw.Draw(mask)
        water = read('waterfront')
        for _, kind, path in water['roads']:
            width = ROAD_WIDTH.get(kind, {'Pending': 8, 'Trail': 2}.get(kind))
            if width:
                pen.line([(x-west, y-north) for x, y in path], 1, width=width, joint='curve')
        for _, _, path in water['rail']:
            pen.line([(x-west, y-north) for x, y in path], 1, width=9)
        for _, _, _, polygons in read('district_extension')['roofs']:
            for poly in polygons:
                outer = poly[0]
                if any(west <= x < right and north <= y < bottom for x, y in outer):
                    pen.polygon([(x-west, y-north) for x, y in outer], 1)
        blocked = np.array(mask)
        for name in INFILL:
            h, x, y = site_plan(name)
            valid = (h > 0) & (west <= x) & (x < right) & (north <= y) & (y < bottom)
            for i in (-1, 0):
                for j in (-1, 0):
                    blocked[y[valid]+j-north, x[valid]+i-west] = 1
        for site, (x, y) in self.points.items():
            self.assertFalse(blocked[y-north, x-west].any(), site.name)
            blocked[y-north, x-west] = 1

    def test_independent_mesh_and_paired_materials(self):
        h = np.array([0, 4, 66])
        self.assertIs(east.reserve('City block 25 / 13', h, None, None), h)
        mesh = Mesh()
        east.add(mesh, placement)
        quads = np.concatenate(mesh.chunks)
        self.assertLess(len(quads), 2600)
        self.assertLess(mesh.offset, 56000)
        self.assertTrue((quads['role'] == 1).all())
        self.assertTrue(np.cross(quads['u'].astype(int), quads['v']).any(axis=1).all())
        day, night = [np.concatenate(parts).astype(int) for parts in mesh.pixels]
        self.assertEqual(day.shape, (mesh.offset, 3))
        self.assertEqual(day.shape, night.shape)
        self.assertGreater(((day[:, 2]-day[:, 0] >= 24) & (day[:, 1]-day[:, 0] >= 10)).mean(), .35)
        self.assertTrue(.02 < (night.max(axis=1) > 160).mean() < .14)


if __name__ == '__main__':
    unittest.main()
