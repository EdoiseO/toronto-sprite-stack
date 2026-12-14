"""Run from the root with python3 -m unittest discover -s coverage."""
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import grid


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
                x, y = grid.local(point)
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
            self.assertEqual(grid.tile_id(*grid.local(f['geometry']['coordinates'])), p['home_tile'])
            self.assertTrue(set(p['other_tiles']) <= tiles - {p['home_tile']})
        self.assertIn('R17-C16', points['L-STADIUM']['properties']['other_tiles'])

    def test_edit_review_fields_only(self):
        with patch.object(grid, 'build', side_effect=lambda: deepcopy(self.blank)):
            data = deepcopy(self.blank)
            row = data['features'][0]
            row['properties'].update(status='needs-work', notes='Look at the roof')
            grid.check(data)
            self.assertEqual(row['properties']['notes'], 'Look at the roof')
            for change in (dict(status='done'), dict(pr=True), dict(notes=['x']),
                           dict(surface='water'), dict(id='R01-C02')):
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


if __name__ == '__main__':
    unittest.main()
