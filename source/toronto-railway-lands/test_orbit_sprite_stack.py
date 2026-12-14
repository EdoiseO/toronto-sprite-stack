"""Keep the local skyline revisions compatible with the original art."""
import gzip
import json
import unittest

import numpy as np

import tower
from district_sites import stretch_axis
from orbit_export import Mesh, OUT, PITCH, QUAD, placement
from orbit_landmarks import (OFFICE, RESIDENTIAL, canada_house, cibc_square,
                             sky_tower)
from orbit_tower import tower_colours


class Stack:
    """Capture the actual day/night volumes before greedy meshing."""
    def voxel(self, day, night, transform, role, **kwargs):
        self.day, self.night, self.role = day, night, role
        self.site = transform
        self.solid = night[..., 3] > 0
        self.rooms = night[..., 3] == 254


def build(fn, *args):
    stack = Stack()
    fn(stack, lambda *pose: pose, *args)
    return stack


class TowerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        artwork = stretch_axis(stretch_axis(tower.model(), 1, 43), 2, 43)
        cls.original = artwork.copy()
        cls.day, cls.night = tower_colours(artwork)
        np.testing.assert_array_equal(artwork, cls.original)
        cls.h = (np.arange(tower.HEIGHT)+.5)*tower.METRES_PER_VOXEL

    def test_stack_profile_and_tip(self):
        self.assertEqual(self.day.shape, (320, 43, 43, 4))
        solid = self.day[..., 3] > 0
        np.testing.assert_array_equal(solid, self.night[..., 3] > 0)
        np.testing.assert_array_equal(solid[self.h >= 318], self.original[self.h >= 318, ..., 3] > 0)
        self.assertTrue(solid[:, 21, 21].all())
        area = solid.sum(axis=(1, 2))
        self.assertTrue(area[0] > area[64] > area[150])
        self.assertTrue(area[200] > area[150] and area[258] > area[248] > area[-1])
        self.assertTrue(np.all(self.day[-1, solid[-1], :3] == tower.LED))
        mesh = Mesh()
        mesh.voxel(self.day, self.night, placement(0, 0, 0, 0, tower.METRES_PER_VOXEL), 3)
        self.assertLess(mesh.offset, 25000)
        self.assertAlmostEqual(np.concatenate(mesh.chunks)['origin'][:, 2].max()/8, 553.33, delta=.07)

    def test_six_open_lanes_and_no_painted_cabs(self):
        shaft = self.day[self.h < 318, ..., :3]
        for paint in (tower.IVORY, tower.MUTED_LIGHT, tower.LED):
            self.assertFalse(np.any(np.all(shaft == paint, axis=-1)))
        y, x = (np.indices(shaft.shape[1:3])-21)*tower.METRES_PER_VOXEL
        for angle in np.radians([96, 216, 336]):
            front = x*np.cos(angle)+y*np.sin(angle)
            side = y*np.cos(angle)-x*np.sin(angle)
            for sign, ink in [(-1, tower.GLASS), (1, tower.TEAL)]:
                lane = (front > 5) & (front < 8.3) & (side*sign > .62) & (side*sign < 3.95)
                self.assertTrue(lane.any())
                self.assertTrue((shaft[:, lane] == ink).all())
                behind = (front > 8.3) & (abs(side) <= 4.1)
                self.assertFalse(self.day[self.h < 318][:, behind, 3].any())
        deck = self.night[(self.h > 342) & (self.h < 354.5)]
        self.assertTrue((deck[..., 0] > 180).any())


class LandmarkStackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.twins = [build(canada_house, west) for west in (True, False)]
        cls.bay = [build(cibc_square, north) for north in (True, False)]
        cls.sky = build(sky_tower)

    def test_podiums_and_crowns_keep_their_addresses(self):
        for stack, (x, y, base, peak) in zip(self.twins+self.bay+[self.sky], [
                (-451, 171, 32, 232), (-409, 133, 32, 204),
                (732, -331, 30, 244), (762, -171, 24, 242),
                (982, -85, 22, 352)]):
            with self.subTest(site=stack.site):
                self.assertEqual(stack.site[:3], (x, y, base))
                self.assertEqual(stack.site[-1], 2)
                self.assertEqual(base + len(stack.solid)*2, peak)
                self.assertTrue(stack.solid.any(axis=(1, 2)).all())
                np.testing.assert_array_equal(stack.solid, stack.day[..., 3] > 0)
                self.assertEqual(stack.role, OFFICE if stack in self.bay else RESIDENTIAL)
        for stack, lower in zip(self.bay, [224, 220]):
            heights = stack.site[2]+2*(len(stack.solid)-stack.solid[::-1].argmax(axis=0))
            self.assertGreater(np.count_nonzero(heights == lower), 100)
        self.assertFalse(np.array_equal(self.twins[0].day[-2].max(axis=(0, 1)),
                                        self.twins[1].day[-2].max(axis=(0, 1))))

    def test_suites_are_stable_and_leave_gaps(self):
        for stack in self.twins+self.bay+[self.sky]:
            with self.subTest(site=stack.site):
                p = np.pad(stack.solid, ((0, 0), (1, 1), (1, 1)))
                wall = stack.solid & ~(p[:, 2:, 1:-1] & p[:, :-2, 1:-1] &
                                       p[:, 1:-1, 2:] & p[:, 1:-1, :-2])
                lit = wall & stack.rooms
                lamps = np.pad(lit, ((0, 0), (1, 1), (1, 1)))
                adjacent = (lamps[:, 2:, 1:-1] | lamps[:, :-2, 1:-1] |
                            lamps[:, 1:-1, 2:] | lamps[:, 1:-1, :-2])
                self.assertGreater((adjacent & lit).sum(), .60*lit.sum())
                self.assertTrue(.035 < lit.sum()/wall.sum() < .15)
                self.assertFalse(lit[::2].any())
                self.assertTrue((~lit[1::2].any(axis=(1, 2))).any())
        np.testing.assert_array_equal(self.sky.night, build(sky_tower).night)

    def test_cibc_fold_lights_stop_at_the_split_roofs(self):
        for stack, lower in zip(self.bay, (224, 220)):
            with self.subTest(site=stack.site):
                rgb = stack.night[..., :3].astype(float)/255
                # Match the ice-blue fixture test used by the player.
                lamp = (rgb[..., 1] > .70) & (rgb[..., 2]-rgb[..., 0] > .27)
                self.assertFalse((lamp & stack.rooms).any())
                self.assertFalse(lamp[-1].any())
                # A deep fixture would turn the recessed wall between
                # the two roof levels into a horizontal stripe.
                self.assertFalse(lamp[:, 3:-3, 3:-3].any())
                both = lamp[:(lower-stack.site[2])//2-1]
                for face in (both[:, :3], both[:, -3:], both[:, :, :3], both[:, :, -3:]):
                    self.assertTrue(face.any(axis=(1, 2)).all())

    def test_sky_setbacks_have_rooms_and_a_recessed_roof(self):
        for start, end in [(22, 66), (66, 190), (190, 284), (284, 338)]:
            k = (start-22)//2
            self.assertTrue(self.sky.rooms[k:(end-22)//2].any())
            if k:
                self.assertLess(self.sky.solid[k].sum(), self.sky.solid[k-1].sum())
        self.assertFalse(self.sky.rooms[-7:].any())
        self.assertTrue((self.sky.solid[-1] & ~self.sky.solid[-2]).sum() == 0)
        self.assertLess(self.sky.solid[-1].sum(), self.sky.solid[-4].sum())


class PackagedSkylineTests(unittest.TestCase):
    def test_six_stacks_keep_their_pitch_and_cast_shadows(self):
        """Catch a stale export or a tower packed at the old density."""
        meta = json.loads((OUT/'orbit.json').read_text())
        self.assertNotIn('facades', meta, 'Package the default skyline, not the district study')
        with gzip.open(OUT/'orbit.gz', 'rb') as stream:
            quads = np.frombuffer(stream.read(meta['quads']*QUAD.itemsize), QUAD)
        self.assertEqual(len(quads), meta['quads'])
        # Each rounded endpoint can move by half a packing unit on each axis.
        tolerance = np.sqrt(3)/PITCH
        for role, pitch in [(3, tower.METRES_PER_VOXEL), (RESIDENTIAL, 2), (OFFICE, 2)]:
            with self.subTest(role=role):
                indices = np.flatnonzero(quads['role'] == role)
                self.assertGreater(len(indices), 0)
                self.assertLess(indices[-1], meta['shadowCount'])
                self.assertLess(indices[-1], meta['reflectionCount'])
                group = quads[indices]
                centres = (group['origin']+(group['u']+group['v'])/2)/PITCH
                sites = {3: [(0, 0)], RESIDENTIAL: [(-451, 171), (-409, 133), (982, -85)],
                         OFFICE: [(732, -331), (762, -171)]}
                for x, y in sites[role]:
                    near = np.hypot(centres[:, 0]-x, centres[:, 1]-y) < 30
                    self.assertTrue((near & (centres[:, 2] > 180)).any(), (role, x, y))
                for direction, count in [('u', 'width'), ('v', 'height')]:
                    length = np.linalg.norm(group[direction].astype(float)/PITCH, axis=1)
                    np.testing.assert_allclose(length, group[count]*pitch, atol=tolerance)
                size = group['width'].astype(int)*group['height']
                self.assertLessEqual(np.max(group['start']+size), meta['texels'])


if __name__ == '__main__':
    unittest.main()
