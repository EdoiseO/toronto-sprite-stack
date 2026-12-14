"""Regression checks for the four Harbour Square silhouettes and grouped lamps."""
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image

import orbit_harbour_square as square
from orbit_export import Mesh, PITCH, placement, save_colour
from orbit_landmarks import reserve


class HarbourSquareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.day, raw = square.volume()
        empty = SimpleNamespace(objects=[], vol={})
        cls.night = square.shade(raw, empty)
        cls.lit = square.grouped_windows(cls.day, cls.night)
        cls.solid = cls.day[..., 3] > 0

    def test_only_the_two_original_parcels_are_reserved(self):
        mesh = Mesh()
        h = np.array([[0, 22, 108, 114]])
        x = np.array([[641, 643, 645, 647]])
        y = np.full_like(x, 291)
        for name in square.PARCELS:
            self.assertFalse(reserve(mesh, name, h, x, y).any())
        np.testing.assert_array_equal(mesh.signature_roofs[(y+2000)//2, (x+2000)//2], h > 0)
        np.testing.assert_array_equal(reserve(mesh, 'Survey block 461313', h, x, y), h)

    def test_four_wings_and_low_gardens(self):
        np.testing.assert_array_equal(self.solid, self.lit[..., 3] > 0)
        self.assertEqual(len(self.solid), 57)
        self.assertEqual(self.solid.sum(), 137187)
        self.assertFalse(self.solid[:, (0,-1), :].any() or self.solid[:, :, (0,-1)].any())
        # The lobby recess is the only overhang. Trees and vents sit on roofs.
        overhangs = (self.solid[1:] & ~self.solid[:-1]).any(axis=(1,2))
        np.testing.assert_array_equal(np.flatnonzero(overhangs), [1])

        def height(u, v):
            x = square.C*u + square.S*v
            y = -square.S*u + square.C*v
            i = int((x-square.WEST)//square.PITCH)
            j = int((y-square.NORTH)//square.PITCH)
            return (np.flatnonzero(self.solid[:,j,i])[-1] + 1)*square.PITCH

        for x, y in ((423,543), (423,615), (544,618), (592,609)):
            self.assertGreaterEqual(height(x, y), 110)
        self.assertEqual(height(424, 580), 10)
        self.assertIn(height(565, 566), (22, 24, 26))

    def test_lights_follow_glass_and_preserve_existing_emitters(self):
        np.testing.assert_array_equal(self.lit, square.grouped_windows(self.day, self.night))
        existing = self.night[...,3] == 254
        np.testing.assert_array_equal(self.lit[existing], self.night[existing])
        new = (self.lit[...,3] == 254) & ~existing
        self.assertEqual(new.sum(), 745)
        self.assertGreater((new[:,:,:-1] & new[:,:,1:]).sum(), 50)
        self.assertGreater((new[:,:-1,:] & new[:,1:,:]).sum(), 100)
        self.assertFalse(new[:3].any() or new[53:].any() or new[::2].any())
        inside = (self.solid[:,1:-1,:-2] & self.solid[:,1:-1,2:] &
                  self.solid[:,:-2,1:-1] & self.solid[:,2:,1:-1])
        self.assertFalse((new[:,1:-1,1:-1] & inside).any())

    def test_all_faces_and_their_colours_share_the_grid(self):
        mesh = Mesh()
        mesh.voxel(self.day, self.lit, placement(*square.CENTRE, 0, 0, square.PITCH),
                   1, underside=True)
        q = np.concatenate(mesh.chunks)
        for key in ('origin', 'u', 'v'):
            self.assertFalse((q[key] % (PITCH*square.PITCH)).any())
        self.assertTrue((q['role'] == 1).all())
        self.assertEqual(mesh.offset, sum(int(w)*int(h) for w, h in zip(q['width'], q['height'])))
        for atlas in mesh.pixels:
            self.assertEqual(np.concatenate(atlas).shape, (mesh.offset, 3))

    def test_pinned_night_palette_can_be_reused_in_place(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'orbit-night.png'
            image = Image.new('P', (2, 1))
            palette = [c for value in range(256) for c in (value, value, value)]
            image.putpalette(palette)
            image.save(path)
            save_colour(np.array([[[0,0,0],[160,160,160]]], np.uint8), path, path)
            with Image.open(path) as written:
                self.assertEqual(written.getpalette(), palette)
                self.assertEqual(written.getpixel((1,0)), 160)


if __name__ == '__main__':
    unittest.main()
