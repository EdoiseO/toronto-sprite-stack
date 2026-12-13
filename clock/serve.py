"""Local web player with optional, user-initiated Union Station estimates.

Run python3 clock/serve.py. Set METROLINX_API_KEY in the server environment
to enable Check delays. Never accept a key in an incoming URL.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Lock
import time
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from build import build

BASE = 'https://api.openmetrolinx.com/OpenDataAPI/api/V1/'
FEEDS = {'regional':'Gtfs/Feed/TripUpdates', 'airport':'UP/Gtfs/Feed/TripUpdates'}


def integer(value):
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r'-?\d{1,12}', value):
        return int(value)
    return None


def event(info):
    if not isinstance(info, dict):
        return None
    when, delay = integer(info.get('time')), integer(info.get('delay'))
    if when and when > 1_000_000_000:
        return {'time':when}
    if delay is not None and abs(delay)<=7200:
        return {'delay':delay}
    return None


def union(feed, now):
    """Keep Union stop events and cancellations keyed by exact GTFS trip ID."""
    head = feed['header']
    at = integer(head.get('timestamp'))
    if not at or not -30 <= now-at < 120 or head.get('incrementality') in (1,'DIFFERENTIAL'):
        return None
    trips = {}
    for entity in feed['entity']:
        if entity.get('is_deleted') or entity.get('isDeleted'):
            continue
        item = entity.get('trip_update') or entity.get('tripUpdate') or {}
        descriptor = item.get('trip', {})
        ident = descriptor.get('trip_id') or descriptor.get('tripId')
        if not isinstance(ident,str) or not re.fullmatch(r'\d{8}-(?:[A-Za-z]{2}-)?[A-Za-z0-9]{1,10}',ident):
            continue
        stamp = integer(item.get('timestamp')) or at
        if not -30 <= now-stamp < 120:
            continue
        relation = descriptor.get('schedule_relationship', descriptor.get('scheduleRelationship'))
        if relation in ('CANCELED','DELETED',3,7):
            trips[ident] = {'cancelled':True}
            continue
        for stop in item.get('stop_time_update') or item.get('stopTimeUpdate') or []:
            if (stop.get('stop_id') or stop.get('stopId')) != 'UN':
                continue
            status = stop.get('schedule_relationship',stop.get('scheduleRelationship'))
            if status in ('SKIPPED',1):
                trips[ident] = {'cancelled':True}
            elif status not in ('NO_DATA',2):
                fields = {k:v for k in ('arrival','departure') if (v:=event(stop.get(k)))}
                if fields:
                    trips[ident] = fields
    return {'at':at*1000, 'trips':trips}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read_updates(service, key):
    url = BASE + FEEDS[service] + '?' + urlencode({'key':key})
    req = Request(url, headers={'Accept':'application/json'})
    with build_opener(NoRedirect()).open(req, timeout=5) as response:
        data = json.loads(response.read(8_000_000))
    return union(data,time.time())


class Estimates:
    def __init__(self, key):
        self.key = key
        self.lock = Lock()
        self.last = -float('inf')
        self.data = {}

    def read(self):
        with self.lock:
            if time.monotonic()-self.last >= 30:
                # Separate feeds may be temporarily unavailable. Don't expose
                # upstream error URLs (which contain the access key) to clients.
                data = {}
                with ThreadPoolExecutor(2) as executor:
                    jobs = {k:executor.submit(read_updates,k,self.key) for k in FEEDS}
                    for k, job in jobs.items():
                        try:
                            update = job.result()
                        except (OSError,ValueError,KeyError,TypeError,AttributeError):
                            continue
                        if update:
                            data[k] = update
                self.data, self.last = data, time.monotonic()
            return json.dumps(self.data).encode()


def handler(directory, key):
    estimates = Estimates(key) if key else None
    pages = {p.name:p for p in directory.iterdir() if p.is_file()}

    class Player(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get('Host') not in ('127.0.0.1:'+str(self.server.server_port),
                                                 'localhost:'+str(self.server.server_port)):
                self.send_error(403)
                return
            name = urlsplit(self.path).path.removeprefix('/') or 'index.html'
            if name == 'union-updates.json' and estimates is not None:
                if self.headers.get('Sec-Fetch-Site') not in (None,'same-origin','none'):
                    self.send_error(403)
                    return
                content, mime = estimates.read(), 'application/json'
            elif name in pages:
                content = pages[name].read_bytes()
                mime = mimetypes.guess_type(name)[0] or 'application/octet-stream'
                if name=='index.html' and estimates is not None:
                    content = content.replace(b'<title>', b'<meta name="rail-updates" content="enabled"><title>', 1)
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Length',str(len(content)))
            self.end_headers()
            try:
                self.wfile.write(content)
            except (BrokenPipeError,ConnectionResetError):
                pass
    return Player


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8053)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='railway-player-') as tmp:
        root = Path(tmp)
        build(root, web=True)
        player = handler(root,os.environ.get('METROLINX_API_KEY'))
        with ThreadingHTTPServer(('127.0.0.1',args.port),player) as server:
            print('Toronto is ready at http://127.0.0.1:'+str(server.server_port)+'/', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
