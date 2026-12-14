"""Run from the root with python3 -m unittest discover -s coverage."""
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import grid
import scene_grid


class GridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blank = grid.build()
        cls.tiles = cls.blank['features'][:1024]
        cls.points = cls.blank['features'][1024:]

    def test_checked_in_map_preserves_layout_and_contributor_data(self):
        data = grid.read()
        grid.check(data)
        self.assertEqual(grid.encode(data).encode(), grid.FILE.read_bytes())

    def test_initial_state_and_surface(self):
        rows = self.blank['features']
        self.assertEqual(len(set(f['id'] for f in rows)), 1046)
        self.assertEqual(Counter(f['properties']['surface'] for f in self.tiles),
                         {'land': 640, 'mixed': 152, 'water': 232})
        for f in rows:
            p = f['properties']
            self.assertEqual(f['id'], p['id'])
            self.assertEqual([p[k] for k in ('status', 'owner', 'claimed_at', 'pr', 'notes')],
                             ['unreviewed', None, None, None, ''])

    def test_create_never_overwrites_an_existing_file(self):
        with TemporaryDirectory() as folder, patch.object(grid, 'build', return_value=self.blank):
            path = Path(folder) / 'tiles.geojson'
            grid.initialise(path)
            self.assertEqual(grid.read(path), self.blank)
            path.write_text('a claim in progress')
            with self.assertRaises(FileExistsError):
                grid.initialise(path)
            self.assertEqual(path.read_text(), 'a claim in progress')

    def test_closed_counterclockwise_exact_neighbours(self):
        self.assertEqual(self.blank['bbox'],
                         [-79.41174863, 43.62355559, -79.36090253, 43.66042261])
        rings = [f['geometry']['coordinates'][0] for f in self.tiles]
        vertices = set()
        for i, ring in enumerate(rings):
            r, c = divmod(i, 32)
            self.assertEqual(self.tiles[i]['id'], f'R{r+1:02d}-C{c+1:02d}')
            nw, sw, se, ne, close = ring
            self.assertEqual(nw, close)
            self.assertLess(nw[0], ne[0])
            self.assertGreater(nw[1], sw[1])
            if c:
                self.assertEqual([nw, sw], [rings[i-1][3], rings[i-1][2]])
            if r:
                self.assertEqual([nw, ne], rings[i-32][1:3])
            for point, dx, dy in zip(ring, (0, 0, 1, 1), (0, 1, 1, 0)):
                vertices.add(tuple(point))
                x, y = scene_grid.local(point)
                self.assertAlmostEqual(x, -1984 + (c+dx)*128, delta=.0006)
                self.assertAlmostEqual(y, -1984 + (r+dy)*128, delta=.0006)
        self.assertEqual(len(vertices), 33**2)

    def test_seams_and_outer_edges(self):
        self.assertEqual(grid.tile_id(-1984, -1984), 'R01-C01')
        self.assertEqual(grid.tile_id(2111.875, 2111.875), 'R32-C32')
        for edge in range(-1856, 2112, 128):
            before = math.nextafter(edge, -math.inf)
            after = math.nextafter(edge, math.inf)
            self.assertEqual(grid.tile_id(edge, edge), grid.tile_id(after, after))
            self.assertEqual(len({grid.tile_id(x, y)
                                  for x in (before, edge) for y in (before, edge)}), 4)
        for invalid in (-1984.125, 2112, math.inf, math.nan):
            for x, y in ((invalid, 0), (0, invalid)):
                with self.assertRaises(ValueError):
                    grid.tile_id(x, y)

    def test_stops_use_model_coordinates_including_seams(self):
        expr = "JSON.stringify(require('./preview/tools/street-review.cjs').all.map(p=>p.position))"
        stops = json.loads(subprocess.check_output(['node', '-p', expr], cwd=grid.ROOT))
        self.assertGreater(len(stops), 0)
        for x, y, _ in stops:
            r, c = (y + 1984) // 128, (x + 1984) // 128
            self.assertEqual(grid.tile_id(x, y), self.tiles[int(r*32 + c)]['id'])
        self.assertEqual(grid.tile_id(-14, -192), 'R15-C16')

    def test_home_tiles_use_scene_anchors(self):
        tiles = {f['id'] for f in self.tiles}
        points = {f['id']: f for f in self.points}
        for key, tile in {'TOWER': 'R16-C16', 'STADIUM': 'R17-C15', 'STATION': 'R14-C20',
                          'AQUARIUM': 'R16-C17', 'MTCC-SOUTH': 'R16-C17', 'SIMCOE': 'R14-C17',
                          'PARK': 'R17-C17', 'TURNTABLE': 'R17-C17', 'SKYTOWER': 'R15-C24',
                          'CIBC-141': 'R13-C22', 'CIBC-81': 'R15-C22',
                          'CONCORD-WEST': 'R17-C12', 'CONCORD-EAST': 'R17-C13'}.items():
            self.assertEqual(points['L-' + key]['properties']['home_tile'], tile)
        self.assertEqual(points['L-TOWER']['geometry']['coordinates'], list(grid.ORIGIN))
        for f in self.points:
            p = f['properties']
            self.assertEqual(f['geometry']['type'], 'Point')
            self.assertEqual(grid.tile_id(*scene_grid.local(f['geometry']['coordinates'])), p['home_tile'])
            self.assertTrue(set(p['other_tiles']) <= tiles - {p['home_tile']})
        self.assertIn('R17-C16', points['L-STADIUM']['properties']['other_tiles'])

    def test_edit_review_fields_only(self):
        with patch.object(grid, 'build', side_effect=AssertionError('must not read art')):
            data = deepcopy(self.blank)
            row = data['features'][0]
            row['properties'].update(status='needs-work', notes='Look at the roof')
            grid.check(data)
            self.assertEqual(row['properties']['notes'], 'Look at the roof')
            for change in (dict(status='done'), dict(pr=True), dict(notes=['x']),
                           dict(surface='paved'), dict(id='R01-C02')):
                bad = deepcopy(data)
                bad['features'][0]['properties'].update(change)
                with self.assertRaises(ValueError):
                    grid.check(bad)
            data['features'][-1]['properties'].update(status='claimed', owner='second')
            with self.assertRaisesRegex(ValueError, 'home tile'):
                grid.check(data)
            data['features'][1] = row
            with self.assertRaisesRegex(ValueError, 'R01-C02'):
                grid.check(data)
            with self.assertRaises(ValueError):
                grid.unique_keys([('status', 'ok'), ('status', 'approved')])

    def test_claims_on_neighbours_merge(self):
        with TemporaryDirectory() as folder:
            paths = [Path(folder) / label for label in ('left', 'base', 'right')]
            for path, index in zip(paths, (495, None, 496)):
                data = deepcopy(self.blank)
                if index is not None:
                    data['features'][index]['properties'].update(
                        status='claimed', owner=path.name, claimed_at='2026-12-14T00:00:00Z')
                path.write_text(grid.encode(data))
            merged = json.loads(subprocess.check_output(['git', 'merge-file', '-p', *paths]))
            grid.check(merged)
            self.assertEqual([f['properties']['owner'] for f in merged['features'][495:497]],
                             ['left', 'right'])

    def test_art_drift_and_review_preservation(self):
        data = deepcopy(self.blank)
        data['features'][0]['properties'].update(status='in-review', pr=123, notes='Check this',
                                                owner='person', claimed_at='2026-12-14T00:00:00Z')
        rows = {f['id']: f for f in data['features']}
        rows['L-STADIUM']['properties'].update(status='needs-work', notes='Roofline')
        rows['R01-C01']['properties']['surface'] = 'mixed'
        rows['L-STADIUM']['geometry']['coordinates'] = grid.lonlat(-168.75, 114.5)
        with patch.object(grid, 'build', return_value=deepcopy(self.blank)):
            grid.check(data)
            fresh, changes, blocked = grid.compare(data)
        self.assertEqual(changes, ['R01-C01: surface', 'L-STADIUM: point'])
        self.assertFalse(blocked)
        grid.check(fresh)
        for old, new in zip(data['features'], fresh['features']):
            for field in grid.INITIAL:
                self.assertEqual(old['properties'][field], new['properties'][field])
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'tiles.geojson'
            path.write_text(grid.encode(data))
            with self.assertRaisesRegex(ValueError, 'Retry'):
                grid.save(fresh, b'older version', path)
            self.assertEqual(grid.checked(path), data)
            grid.save(fresh, path.read_bytes(), path)
            self.assertEqual(grid.checked(path), fresh)

    def test_home_cannot_move_during_review(self):
        moved = deepcopy(self.blank)
        stadium = next(f for f in moved['features'] if f['id'] == 'L-STADIUM')
        stadium['geometry']['coordinates'] = grid.lonlat(-40, 114.5)
        stadium['properties'].update(home_tile='R17-C16', other_tiles=['R17-C15'])
        grid.check(moved)
        for key in ('L-STADIUM', 'R17-C15', 'R17-C16'):
            data = deepcopy(self.blank)
            row = next(f for f in data['features'] if f['id'] == key)
            row['properties'].update(status='in-review', pr=11)
            if key.startswith('R'):
                row['properties'].update(owner='person', claimed_at='2026-12-14T00:00:00Z')
            with patch.object(grid, 'build', return_value=deepcopy(moved)):
                self.assertEqual(grid.compare(data)[2], ['L-STADIUM'])

    def test_check_with_only_python_and_the_geojson(self):
        with TemporaryDirectory() as folder:
            tmp = Path(folder)
            for name in ('grid.py', 'tiles.geojson'):
                (tmp / name).write_bytes((grid.HERE / name).read_bytes())
            subprocess.run([sys.executable, '-B', '-S', 'grid.py', '--check'], cwd=tmp,
                           capture_output=True, check=True)


if __name__ == '__main__':
    unittest.main()
