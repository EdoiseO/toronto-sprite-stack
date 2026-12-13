"""Run with python3 -m unittest test_orbit_map from toronto-railway-lands."""
import gzip
import json
import math
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

import convention
import district_trains as trains
from district_ground import local, read
from orbit_map import (PARK, INFILL, PODIUMS, clear_tracks, platform_lines, site_plan, street_segments,
                       survey_heights, way)
from solar_roof import bowl

DATA = Path(__file__).resolve().parents[2] / 'clock' / 'data'


def _corners(quads):
    """Reconstruct the four projected corners of each packed static face."""
    p, u, v = (quads[k].astype(float)/8 for k in ('origin', 'u', 'v'))
    return np.stack((p, p+u, p+u+v, p+v), axis=1)


def _hits_car(quad, half_width, half_length):
    """Separating axis test in the carriage's horizontal frame."""
    edges = np.diff(quad, axis=0)
    normals = edges[:, ::-1]*[-1, 1]
    axes = np.concatenate((np.eye(2), normals[np.linalg.norm(normals, axis=1) > 0]))
    extent = abs(axes) @ [half_width, half_length]
    projections = axes @ quad.T
    return ((projections.min(axis=1) < extent) & (projections.max(axis=1) > -extent)).all()


class OrbitMapTest(unittest.TestCase):
    def test_coverage_and_survey_units(self):
        survey = read('orbit_detail')
        self.assertEqual(tuple(survey['origin_wgs84']), trains.ORIGIN)
        self.assertGreater(len(survey['railways']), 80)
        for name in INFILL:
            with self.subTest(name=name):
                h, x, y = site_plan(name)
                self.assertTrue(np.any(h))
                self.assertTrue((h % 2 == 0).all())
                self.assertTrue((x % 2 == 1).all() and (y % 2 == 1).all())
                self.assertLess(max(abs(x).max(), abs(y).max()), 1984)

    def test_towers_do_not_fill_their_podiums(self):
        for name, (base, parts) in PODIUMS.items():
            with self.subTest(name=name):
                points = np.concatenate([way(key) for key, _ in parts])
                west, north = points.min(axis=0)//2*2-3
                east, south = points.max(axis=0)+4
                y, x = np.mgrid[north:south:2, west:east:2]
                slab = np.full(x.shape, 280, np.int16)
                slab[0] = 0
                h = survey_heights(name, slab, x, y)
                self.assertEqual(int(h.max()), max(base, max(top for _, top in parts)))
                self.assertTrue((h[0] == 0).all())
                self.assertTrue(np.any(h == base))

    def test_ground_omissions(self):
        names = {name for name, _, _ in street_segments()}
        self.assertTrue({'Iceboat Terrace', 'Navy Wharf Court', 'Harbour Square',
                         'Van de Water Crescent', 'Garrison Rd', 'Spadina Avenue'} <= names)
        # Verify positions directly in the two source layers.
        self.assertLess(math.dist(way(333175197)[1], (310, -193)), 1.)
        p = read('landmarks')['stadium']['lonlat']
        c = np.asarray([local(q) for q in p])
        south = c @ [math.sin(math.radians(16)), math.cos(math.radians(16))]
        self.assertAlmostEqual(np.mean([south.min(), south.max()]),
                               np.dot(PARK, [.275637, .961262]), delta=.5)

    def test_slips_stay_wet_beside_floating_piers_at_low_water(self):
        # In the marina east of the CN Tower the outer piers have water
        # metres deep into the basin on both sides. A dock is not a coast.
        with Image.open(DATA/'orbit-water.png') as source:
            patch = np.asarray(source.crop((1984+245,1984+405,1984+386,1984+595)))
        mask, distance = patch[...,0], patch[...,1].astype(float)-127.5
        dock = mask==64
        next_to = (dock[:-2,1:-1] | dock[2:,1:-1] | dock[1:-1,:-2] | dock[1:-1,2:])
        water = (mask[1:-1,1:-1]==255) & next_to
        self.assertGreater(dock.sum(),200)
        self.assertGreater(np.sum(water & (distance[1:-1,1:-1] > .55*6)),100)
        self.assertTrue((distance[mask==255]>0).all())
        self.assertTrue((distance[mask==0]<0).all())

    def test_platforms_keep_their_surveyed_order(self):
        axes = list(platform_lines())
        self.assertEqual(len(axes),10)
        for east in [405,553,671]:
            north = []
            for a,b in axes:
                self.assertLess(a[0],east)
                self.assertGreater(b[0],east)
                north.append(np.interp(east,*np.asarray([a,b]).T))
            self.assertGreater(min(np.diff(sorted(north))),6)
            self.assertLess(max(north)+.294*east,-22)

    def test_arena_signs_and_vents(self):
        from orbit_export import QUAD
        meta = json.loads((DATA/'orbit.json').read_text())
        self.assertEqual(meta['anchors']['arena'],[646,-96,52])
        with gzip.open(DATA/'orbit.gz','rb') as stream:
            faces = np.frombuffer(stream.read(meta['shadowCount']*QUAD.itemsize), QUAD)
        signs = _corners(faces[faces['role']==9])
        self.assertGreater(len(signs),3)
        self.assertLess(np.linalg.norm(signs[:,:,:2]-[646,-96],axis=-1).max(),80)
        self.assertGreaterEqual(signs[:,:,2].min(),23)
        self.assertLess(signs[:,:,2].max(),48)
        vents = faces[(faces['role']==1)&(faces['origin'][:,2]==53*8)]
        centres = _corners(vents).mean(axis=1)
        self.assertGreaterEqual(np.count_nonzero(np.linalg.norm(centres[:,:2]-[646,-96],axis=1)<55),7)

    def test_car_width_clearance(self):
        # Check all four live lines, not only a camera-facing centre pixel.
        east = (32022790, 1294811994, 1294811983, 1134931396)
        for name, raw, centre, pitch in [
            ('stadium', bowl(), PARK, 1.5),
            ('mtcc_north', convention.north(), (38.8767, -141.5551), 1.55),
        ]:
            d, n = clear_tracks(name, raw, raw, *centre, 0, pitch)
            self.assertTrue(np.array_equal(d, n))
            h, w = d.shape[1:3]
            low = d[:math.ceil(5.44/pitch), :, :, 3].any(0)
            for ids in (trains.GO, trains.VIA, trains.UP_IN, east):
                coords = trains.track(ids).pts
                for a, b in zip(coords, coords[1:]):
                    dx, dy = b-a
                    length = math.hypot(dx, dy)
                    qs = np.linspace(a, b, max(2, math.ceil(length*3)))
                    for delta in [-1.6, 0., 1.6]:
                        p = qs + np.array([-dy, dx])*(delta/length)
                        ix, iy = np.floor((p-centre)/pitch + [w/2, h/2]).astype(int).T
                        valid = (ix >= 0) & (iy >= 0) & (ix < w) & (iy < h)
                        self.assertFalse(low[iy[valid], ix[valid]].any(), (name, a, b))

    def test_exported_trains_clear_the_scene(self):
        """Sweep the actual rendered carriages past walls, piers and platforms."""
        from orbit_export import ACTOR, QUAD
        from orbit_rail import LINES
        meta = json.loads((DATA/'orbit.json').read_text())
        self.assertEqual(tuple(meta['anchors']['stadium'][:2]), PARK)
        with gzip.open(DATA/'orbit.gz', 'rb') as stream:
            quads = np.frombuffer(stream.read(meta['quads']*QUAD.itemsize), QUAD)
            poses = np.frombuffer(stream.read(), '<i2').reshape(meta['samples'], meta['actors'], 4)
        # Light spill uses the parent car's pose column but is wider than the body.
        bodies = quads[:meta['railLightStart']]
        static = quads[quads['role'] < ACTOR]
        z = static['origin'][:, 2].astype(int)
        z += np.minimum(0, static['u'][:, 2]) + np.minimum(0, static['v'][:, 2])
        faces = _corners(static[z < 46])
        faces = faces[faces[:, :, 2].max(axis=1) > .125]
        self.assertEqual(len(meta['rail']), len(LINES))
        for (ids, _, cars), info in zip(LINES, meta['rail']):
            # Reject distant parcels before testing the individual car bodies.
            path = trains.track(ids).pts
            x, y = faces[:, :, 0], faces[:, :, 1]
            side = y - np.interp(x, path[:, 0], path[:, 1])
            corridor = faces[(side.min(1) < 6) & (side.max(1) > -6)]
            lo, hi = corridor.min(1), corridor.max(1)
            for col, (name, _) in enumerate(cars, info['first']):
                car = _corners(bodies[bodies['role'] == ACTOR+col])
                w, length, height = abs(car).max(axis=(0, 1))
                for a, b in zip(poses[:-1, col], poses[1:, col]):
                    if a[3] & 512:
                        continue
                    a0, a1 = np.array([a[2], b[2]]) * math.pi/32767
                    for f in np.arange(0., 1., .125):
                        p = ((1-f)*a[:2] + f*b[:2])/8
                        c = (1-f)*math.cos(a0) + f*math.cos(a1)
                        s = (1-f)*math.sin(a0) + f*math.sin(a1)
                        axes = np.array([[c, -s], [s, c]]) / math.hypot(c, s)
                        dx, dy = abs(axes) @ [w, length]
                        near = ((lo[:, 0] < p[0]+dx) & (hi[:, 0] > p[0]-dx) &
                                (lo[:, 1] < p[1]+dy) & (hi[:, 1] > p[1]-dy) &
                                (lo[:, 2] < height))
                        for poly in corridor[near, :, :2]:
                            self.assertFalse(_hits_car((poly-p) @ axes, w, length), (name, p, poly))


if __name__ == '__main__':
    unittest.main()
