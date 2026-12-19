"""Focused checks for the new residences, the original survey and its gaps."""
import unittest

import numpy as np

import orbit_cityplace as city
from orbit_export import Mesh, placement
from orbit_map import _reserve, site_plan


class SurveyMesh(Mesh):
    """Capture each actual occupied column before the exporter merges faces."""

    def __init__(self):
        super().__init__()
        self.columns = []
        self.towers = {}

    def voxel(self, day, night, transform, role, **kwargs):
        basis, origin = transform
        h, d, w, _ = day.shape
        j, i = np.nonzero((night[..., 3] > 0).any(axis=0))
        self.columns.append(np.c_[i+.5-w/2, j+.5-d/2, np.zeros_like(i)] @ basis + origin)
        if tuple(origin) in {(s.x, s.y, s.base) for s in city.SITES + city.WEST_SITES}:
            nonempty = (night[..., 3] > 0).any(axis=(1, 2))
            cells = set(map(tuple, np.floor(self.columns[-1][:, :2]).astype(int)))
            top = int(round(origin[2]+h*basis[2, 2]))
            self.towers[tuple(origin[:2])] = (top, nonempty.all(), cells)
        super().voxel(day, night, transform, role, **kwargs)


class CityPlaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mesh = SurveyMesh()
        city.add(cls.mesh, placement)
        cls.quads = np.concatenate(cls.mesh.chunks)

    def test_shared_podium_is_lowered_in_both_passes(self):
        h = np.array([[82, 92, 0, 8, 30, 92]], np.int16)
        x = np.array([[88, 56, 94, 111, 135, -89]])
        y = np.full_like(x, 367)
        for name in ('Survey block 461096', 'City tower 461096'):
            lower = city.reserve(name, h, x, y)
            np.testing.assert_array_equal(lower, [[12, 12, 0, 8, 12, 92]])
            self.assertEqual(lower.dtype, h.dtype)
        np.testing.assert_array_equal(h, [[82, 92, 0, 8, 30, 92]])
        np.testing.assert_array_equal(city.reserve('Survey block 461097', h, x, y), h)

    def test_optima_owners_loft_and_canada_house(self):
        h = np.array([[114, 100, 0, 68]], np.int16)
        x = np.array([[-348, -320, -332, -362]])
        y = np.full_like(x, 117)
        for name in ('Optima', 'Survey block 460732', 'City tower 460733'):
            np.testing.assert_array_equal(city.reserve(name, h, x, y), [[12, 12, 0, 12]])
        loft = city.reserve('Harbour View Estates 1', np.array([[28, 32, 122, 124]]),
                            np.array([[-425, -428, -381, -385]]), np.full_like(x, 238))
        np.testing.assert_array_equal(loft, [[28, 32, 14, 14]])
        h, x, y = site_plan('Concord Canada House')
        np.testing.assert_array_equal(city.reserve('Concord Canada House', h, x, y), h)

    def test_front_west_existing_groups(self):
        # The 68 m lid on 460742 must not survive under the glass entrance,
        # even when the survey pass calls it a City tower.
        for p in ('City tower', 'Survey block'):
            for i, x, y, base in ((460742, -286, -133, 2), (460737, -370, -108, 14),
                                  (460770, -414, -95, 14), (460690, -527, 180, 14),
                                  (460763, -347, -380, 24), (460750, -247, -338, 28),
                                  (460765, -359, -304, 22)):
                heights = np.array([0, 2, 162, 162], dtype=np.int16)
                lowered = city.reserve(f'{p} {i}', heights, np.array([x, x, x, 400]), y)
                np.testing.assert_array_equal(lowered, [0, 2, base, 162])
        self.assertEqual([s.top for s in city.WEST_SITES if s.family == 'office'], [39, 67, 53])

    def test_towers_leave_open_sky_between_roof_plates(self):
        self.assertEqual(len(self.mesh.towers), 31)
        # Check actual occupied columns, including the projection of balconies.
        # Only Fly and Element have two wings of the same building.
        occupied = {}
        for site in city.SITES + city.WEST_SITES:
            height, continuous, cells = self.mesh.towers[site.x, site.y]
            self.assertEqual((height, continuous), (site.top, True), site.address)
            building = site.address.removesuffix(' return')
            for other, points in occupied.items():
                if building == other:
                    self.assertLess(len(points & cells), site.width, site.address)
                else:
                    self.assertFalse(cells & points, (site.address, other))
            occupied.setdefault(building, set()).update(cells)

    def test_trim_only_behind_the_new_frontages(self):
        for group, x, y, inside, frontage, base in (
                (461093, 0, 0, (141, 392), (141, 400), 12),
                (460771, 0, 0, (-450, -142), (-450, -156), 14),
                (460690, 0, 0, (-550, 27), (-544, 27), 14),
                (461191, 435, 258, (6, 37), (6, 43), 14)):
            yaw = -13 if group == 461191 else -16
            basis, origin = placement(x, y, 0, yaw, 1)
            pts = np.array([(*inside, 0), (*frontage, 0), (1100, 100, 0)]) @ basis + origin
            h = np.full(3, 84, np.int16)
            for prefix in ('City tower', 'Survey block'):
                cells = city.reserve(f'{prefix} {group}', h, pts[:, 0], pts[:, 1])
                np.testing.assert_array_equal(cells, [base, 0, 84])
            np.testing.assert_array_equal(h, [84, 84, 84])

    def test_full_columns_stay_clear_of_road_rail_and_water(self):
        west, north, east, south = -650, -440, 540, 504
        blocked = _reserve((west, north, east, south))
        x, y, _ = np.floor(np.concatenate(self.mesh.columns)).astype(int).T
        self.assertTrue(((x >= west) & (x < east) & (y >= north) & (y < south)).all())
        self.assertFalse(blocked[y-north, x-west].any())

    def test_mesh_budget_normals_and_paired_lighting(self):
        q = self.quads
        # The two neighbourhoods have separate budgets to guard against
        # extra subdivisions while adding lower, detailed office facades.
        west = Mesh()
        city._west_blocks(west, placement)
        west_quads = sum(map(len, west.chunks))
        self.assertLess(len(q)-west_quads, 14500)
        self.assertLess(self.mesh.offset-west.offset, 310000)
        self.assertLess(west_quads, 5800)
        self.assertLess(west.offset, 318000)
        self.assertTrue((q['role'] == 1).all())
        self.assertTrue(np.cross(q['u'].astype(float), q['v']).any(axis=1).all())
        self.assertTrue((q['start'] + q['width'].astype(int)*q['height'] <= self.mesh.offset).all())
        day, night = [np.concatenate(parts).astype(int) for parts in self.mesh.pixels]
        self.assertEqual(day.shape, (self.mesh.offset, 3))
        self.assertEqual(day.shape, night.shape)
        self.assertGreater(((day[:, 2]-day[:, 0] >= 24) & (day[:, 1]-day[:, 0] >= 10)).mean(), .35)
        self.assertGreater((night.max(axis=1) > 160).mean(), .02)
        self.assertLess((night.max(axis=1) > 160).mean(), .14)
        self.assertLess(night.mean(), day.mean())


if __name__ == '__main__':
    unittest.main()
