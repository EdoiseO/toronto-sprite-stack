"""Map checks run offline. Pixel tests additionally use the renderer dependencies."""
from copy import deepcopy
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

import grid
import map as viewer
import rules

try:
    import numpy as np
    from PIL import ImageColor
    import overlay
    import render
except ImportError:
    np = None


class MapTests(unittest.TestCase):
    @unittest.skipUnless((grid.ROOT / 'clock/serve.py').exists(), 'full player checkout')
    def test_stale_map_is_visible_and_cannot_be_exported(self):
        self.assertTrue(viewer.current())
        with patch('map.fingerprint', return_value='changed'):
            self.assertFalse(viewer.current())
            with patch('sys.argv', ['map.py', '--html', 'never.html']), \
                    patch('argparse.ArgumentParser.exit', side_effect=SystemExit(1)) as stop, \
                    patch('map.read_board') as network:
                with self.assertRaises(SystemExit):
                    viewer.main()
            self.assertIn('coverage/render.py', stop.call_args.args[1])
            network.assert_not_called()
            self.assertIn(b'"stale":true', viewer.page(viewer.read_board(False), stale=True))

    def test_portable_map_embeds_all_statuses_as_data(self):
        snapshot = viewer.read_board(False)
        rows = snapshot['rows']
        note = 'Name · </script><script>alert("Hello")</script>'
        rows['R01-C01']['notes'] = note
        html = viewer.page(snapshot).decode()
        self.assertIn('data:image/webp;base64,UklGR', html)
        self.assertNotIn(note, html)
        payload = json.loads(html.split('<script type="application/json" id="data">')[1]
                             .split('</script>')[0])
        self.assertEqual(payload['board'], snapshot)
        self.assertFalse(payload['online'] or payload['server'])
        self.assertEqual(set(payload['key']), set(grid.STATUSES))
        self.assertEqual(len(rows), grid.SIDE**2 + len(grid.POINTS))
        self.assertNotIn('/*CODE*/', html)
        self.assertNotIn('/*STYLE*/', html)

    def test_expiry_in_a_view_keeps_observations(self):
        source = grid.checked()
        rows = rules.records(source)
        rows['R01-C01'].update(status='claimed', owner='tester', pr=None, notes='Check this.',
                               claimed_at='2026-12-01T00:00:00Z')
        rows['R01-C02'].update(rows['R01-C01'], id='R01-C02', pr=222)
        with patch('grid.checked', return_value=deepcopy(source)), \
                patch('rules.now', return_value=grid.timestamp('2026-12-15T00:00:00Z')):
            result = viewer.read_board(False)['rows']
        self.assertEqual((result['R01-C01']['status'], result['R01-C01']['notes']),
                         ('unreviewed', 'Check this.'))
        self.assertEqual(result['R01-C02']['status'], 'claimed')

    def test_pending_map_keeps_pr_and_owner(self):
        data = grid.checked()
        rules.records(data)['R02-C03'].update(status='in-review', owner='artist', pr=14,
                                              claimed_at='2026-12-01T00:00:00Z')
        with patch('github_read.live', return_value=(data, {'R02-C03': 14})) as live:
            board = viewer.read_board(True)
        live.assert_called_once_with()
        self.assertTrue(board['live'])
        row = board['rows']['R02-C03']
        self.assertEqual((row['status'], row['owner'], row['pr']), ('in-review', 'artist', 14))

    def test_search_locations_and_paired_cameras(self):
        places = json.loads((grid.HERE / 'places.json').read_text(encoding='utf-8'))
        stops = {}
        for street, n, x, y, code, a, b in places['stops']:
            self.assertNotIn(code, stops)
            stops[code] = (street, n, grid.tile_id(x, y))
            self.assertTrue(all(len(pose) == 6 for pose in (a, b)))
        self.assertEqual(len(stops), 1041)
        for _, x, y, *_ in places['sites']:
            grid.tile_id(x, y)
        for key, (street, n, tile) in {
            'a2fae85198832645': ('Wellington Street West', 17, 'R13-C17'),
            '8dc3494352ca38ca': ('Front Street West', 22, 'R14-C18'),
        }.items():
            self.assertEqual(stops[key], (street, n, tile))

    @unittest.skipUnless((grid.ROOT / 'clock/serve.py').exists(), 'full player checkout')
    def test_loopback_map_uses_exact_routes_and_no_credentials_in_pages(self):
        with TemporaryDirectory() as directory:
            app = viewer.handler(Path(directory), True)
            app.log_message = lambda *args: None
            with ThreadingHTTPServer(('127.0.0.1', 0), app) as server:
                thread = Thread(target=server.serve_forever, daemon=True)
                thread.start()

                def fetch(path, **headers):
                    conn = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                    try:
                        conn.request('GET', path, headers=headers)
                        response = conn.getresponse()
                        return response.status, response.read()
                    finally:
                        conn.close()

                try:
                    self.assertEqual(fetch('/')[0], 200)
                    self.assertEqual(fetch('/', Host=f'localhost:{server.server_port}')[0], 200)
                    self.assertEqual(fetch('/', Host='localhost:1')[0], 403)
                    self.assertEqual(fetch('/', Host=f'localhost.invalid:{server.server_port}')[0], 403)
                    self.assertEqual(fetch('/', Host='outside.invalid')[0], 403)
                    self.assertEqual(fetch('/../.git/config')[0], 404)
                    self.assertEqual(fetch('/tiles')[0], 403)
                    self.assertIn(b'100vw!important', fetch('/phone.html')[1])
                    self.assertNotIn(b'100vw!important', fetch('/index.html')[1])
                    header = {'X-Toronto-Map': '1'}
                    self.assertEqual(fetch('/tiles', **header, **{'Sec-Fetch-Site': 'cross-site'})[0], 403)
                    with patch('github_read.live', side_effect=OSError('private diagnostic')):
                        status, result = fetch('/tiles', **header)
                    self.assertEqual(status, 503)
                    self.assertNotIn(b'private diagnostic', result)
                    with patch('github_read.live', return_value=(grid.checked(), {})):
                        status, result = fetch('/tiles', **header)
                    self.assertEqual(status, 200)
                    self.assertTrue(json.loads(result)['live'])
                finally:
                    server.shutdown()
                    thread.join()


@unittest.skipIf(np is None, 'install renderer dependencies for pixel tests')
class Pixels(unittest.TestCase):
    def test_projection_and_depth(self):
        quads = np.array([
            ((-8,-8,1), (16,0,0), (0,16,0), 2,2,0,10),  # first visible roof
            ((0,0,8), (8,0,0), (0,8,0), 1,1,0,14),     # higher at SE
            ((0,0,96), (8,0,0), (0,8,0), 1,1,32,15),  # vehicle
            ((0,0,80), (0,8,0), (8,0,0), 1,1,0,16),   # underside
            ((-8,-8,2), (0,0,32), (0,16,0), 1,2,0,17),  # wall
        ], dtype=render.QUAD)
        for scene in (quads, quads[::-1]):
            hits = render.rasterize(scene, [-1,-1,2,1])
            self.assertEqual((hits & 0xffffffff).tolist(), [[10,11,0],[12,14,0]])
        cropped = render.rasterize(quads, [0,-1,1,1])
        self.assertEqual((cropped & 0xffffffff).tolist(), [[11],[14]])

    def test_png_distinguishes_statuses_without_editing_register(self):
        board = viewer.read_board(False)
        for i, status in enumerate(viewer.KEY):
            board['rows'][f'R01-C{i+1:02d}'].update(status=status, notes='')
        board['rows']['R01-C07'].update(status='unreviewed', notes='Review again.')
        before = deepcopy(board)
        image = overlay.draw(board, viewer.KEY, viewer.RECHECK)
        self.assertEqual(board, before)
        pixels = np.asarray(image.crop((88,196,88+64*7,260))).reshape(-1, 3)
        palette = set(map(tuple, pixels))
        for status, (_, color, _) in viewer.KEY.items():
            if status != 'unreviewed':
                self.assertIn(ImageColor.getrgb(color), palette)
        self.assertIn(ImageColor.getrgb(viewer.RECHECK), palette)


if __name__ == '__main__':
    unittest.main()
