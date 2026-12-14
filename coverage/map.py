"""Browse the Toronto review map and local 3D player, or export a portable copy."""
import argparse
from base64 import b64encode
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import webbrowser

import github_read
import grid
import rules
from map_inputs import fingerprint

# Ordered legend. Rechecks are a hint on top of unreviewed, never a seventh state.
KEY = {'unreviewed': ('Unreviewed', '#c8d2d8', '·'),
       'needs-work': ('Needs work', '#ff9064', '!'),
       'claimed': ('Claimed', '#70b9ff', '●'),
       'in-review': ('In review', '#c8a1ff', '…'),
       'ok': ('OK', '#9adbb6', '✓'),
       'approved': ('Approved', '#50d4cf', '★')}
RECHECK = '#ffcd61'
HERE = grid.HERE
REPO = 'https://github.com/' + rules.REPO


def read_board(live):
    if live:
        data, _ = github_read.live()
    else:
        data = grid.checked()
        rules.release_expired(data, rules.now())
    return dict(rows=rules.records(data), live=live, asOf=rules.now().isoformat())


def current():
    saved = json.loads((HERE / 'places.json').read_text(encoding='utf-8'))
    return saved['source'] == fingerprint()


def dumps(data):
    # Including a closing script tag in a finding must never create markup.
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':')).replace(
        '<', r'\u003c')


def reference():
    """Generate the hosted reader's geometry and expiry contract from the local grid."""
    header = grid.collection([])
    del header['features']
    return dict(gridHeader=header, claimDays=rules.TERM.days,
                eastEdges=[grid.lonlat(x, grid.NORTH)[0] for x in [*grid.X_EDGES, grid.EAST]],
                southEdges=[grid.lonlat(grid.WEST, y)[1] for y in [*grid.Y_EDGES, grid.SOUTH]])


def page(board, server=False, online=False, stale=False, hosted=False):
    def read(name):
        return (HERE / name).read_text(encoding='utf-8')
    places = json.loads(read('places.json'))
    payload = dict(board=board, server=server, online=online, stale=stale, key=KEY, recheck=RECHECK,
                   west=grid.WEST, north=grid.NORTH, size=grid.SIZE, side=grid.SIDE,
                   repo=REPO, branch=rules.BRANCH, **places)
    style, code = read('map.css'), read('map.js')
    if hosted:
        payload.update(hosted=True, reference=reference(), server=True, online=True)
        style += read('hosted.css')
        code = read('public_board.js') + '\n' + code
        image = 'toronto.webp'
    else:
        image = 'data:image/webp;base64,' + b64encode((HERE / 'toronto.webp').read_bytes()).decode('ascii')
    return (read('map.html').replace('/*STYLE*/', style)
            .replace('/*CODE*/', code).replace('/*IMAGE*/', image)
            .replace('/*DATA*/', dumps(payload))).encode()


def build_player(root):
    # Use the project's normal build and static-file allowlist. No transit service.
    sys.path.insert(0, str(grid.ROOT / 'clock'))
    try:
        from serve import build, handler as player
    finally:
        sys.path.pop(0)
    build(root, web=True)
    # A separate, temporary viewport for the phone test. The same scripts run
    # with the canvas filling 346 × 208 CSS pixels. Keep renderer errors visible.
    phone_css = b"""<style>
        main > :not(#art), #art > :not(canvas, #message), #art::after { display:none!important }
        #art { position:fixed!important; inset:0!important; width:100vw!important;
               height:100vh!important; aspect-ratio:auto!important; border-radius:0!important }
    </style>"""
    (root / 'phone.html').write_bytes((root / 'index.html').read_bytes().replace(
        b'<body>', phone_css + b'<body>', 1))
    return player


def handler(root, online):
    stale = not current()
    player = build_player(root)

    class Map(player(root, None)):
        def do_GET(self):
            port = self.server.server_port
            if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                return self.send_error(403, 'Use the local address printed in the terminal')
            if self.path == '/':
                content = page(read_board(False), server=True, online=online, stale=stale)
                mime = 'text/html'
            elif self.path == '/tiles':
                # Only the bundled UI can initiate a read. No user-supplied commands,
                # repository names, refs, tokens or paths pass through the server.
                if (self.headers.get('X-Toronto-Map') != '1' or
                        self.headers.get('Sec-Fetch-Site') not in (None, 'same-origin')):
                    return self.send_error(403)
                try:
                    content = dumps(read_board(online)).encode()
                except (OSError, ValueError, TypeError, KeyError, AttributeError):
                    return self.send_error(503, 'Coverage unavailable')
                mime = 'application/json'
            else:
                return super().do_GET()
            self.send_response(200)
            self.send_header('Content-Type', mime + '; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Length', str(len(content)))
            self.end_headers()
            try:
                self.wfile.write(content)
            except (BrokenPipeError, ConnectionResetError):
                pass

    return Map


def serve(args):
    with TemporaryDirectory(prefix='toronto-coverage-') as folder:
        app = handler(Path(folder), not args.offline)
        with ThreadingHTTPServer(('127.0.0.1', args.port), app) as server:
            address = f'http://127.0.0.1:{server.server_port}/'
            print(f'Toronto coverage · {address}\nPress Ctrl+C to stop.', flush=True)
            if not args.no_open:
                webbrowser.open(address)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline', action='store_true', help='read only the local register')
    parser.add_argument('--check', action='store_true', help='compare the map inputs with this checkout')
    parser.add_argument('--no-open', action='store_true', help='print the URL without opening it')
    parser.add_argument('--port', type=int, default=0, help='choose a local port (automatic by default)')
    parser.add_argument('--html', type=Path, help='save a standalone HTML snapshot instead of serving')
    parser.add_argument('--png', type=Path, help='save a status overlay (requires Pillow 10.1+)')
    args = parser.parse_args()
    try:
        if args.check or args.html or args.png:
            if not current():
                parser.exit(1, 'The scene changed. Run python3 coverage/render.py to update the map.\n')
            if args.check:
                print('Map and search inputs match this checkout.')
                return
        if not (args.html or args.png):
            return serve(args)
        board = read_board(not args.offline)
        if args.html:
            args.html.write_bytes(page(board))
            print(f'Saved {args.html}')
        if args.png:
            from overlay import draw
            draw(board, KEY, RECHECK).save(args.png, format='PNG')
            print(f'Saved {args.png}')
    except ImportError as exc:
        parser.exit(1, f'{exc}. The PNG export needs Pillow with WebP support.\n')
    except (ValueError, OSError, TypeError, KeyError) as exc:
        parser.exit(1, f'{exc}\nCheck the local register and connection. Use --offline for a local copy.\n')


if __name__ == '__main__':
    main()
