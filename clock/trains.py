"""Compact the three published GTFS schedules into Union Station calls.

Use local copies from the official developer pages after agreeing to their
respective terms. Only rail calls are included. No API key or network fetch
is needed by the resulting player. See rail.md for sources and refresh steps.
"""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timedelta, time, timezone
from html import unescape
import io
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo
from zipfile import ZipFile

TORONTO = ZoneInfo('America/Toronto')
DAY = timedelta(days=1)
WEEK = 'monday tuesday wednesday thursday friday saturday sunday'.split()
OUT = Path(__file__).resolve().parent/'data'/'union.json'
AGREEMENT = 'https://www.gotransit.com/en/partner-with-us/software-developers'


def records(feed, table):
    with feed.open(table+'.txt') as stream:
        yield from csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8-sig', newline=''))


def date(value):
    return datetime.strptime(value, '%Y%m%d').date()


def calendar(feed, first, last):
    services = defaultdict(set)
    if 'calendar.txt' in feed.namelist():
        for row in records(feed, 'calendar'):
            d = max(first, date(row['start_date']))
            until = min(last, date(row['end_date']))
            while d <= until:
                if row[WEEK[d.weekday()]] == '1':
                    services[row['service_id']].add(d)
                d += DAY
    if 'calendar_dates.txt' in feed.namelist():
        for row in records(feed, 'calendar_dates'):
            d = date(row['date'])
            if first <= d <= last:
                days = services[row['service_id']]
                if row['exception_type'] == '1':
                    days.add(d)
                elif row['exception_type'] == '2':
                    days.discard(d)
    return services


def instant(d, value):
    # GTFS measures from local noon minus twelve elapsed hours. An hour over
    # 23 continues into the following day, including across a clock change.
    h, m, s = map(int, value.split(':'))
    noon = datetime.combine(d, time(12), TORONTO).astimezone(timezone.utc)
    return (noon + timedelta(hours=h-12, minutes=m, seconds=s)).astimezone(TORONTO)


def pattern(feed, agency):
    info = next(records(feed, 'feed_info'))
    first, last = map(date, (info['feed_start_date'], info['feed_end_date']))
    if next(records(feed, 'agency'))['agency_timezone'] != TORONTO.key:
        raise ValueError('Unexpected service day time zone')
    routes = {r['route_id']:r for r in records(feed, 'routes') if r['route_type']=='2'}
    stops = {r['stop_id']:r for r in records(feed, 'stops')}
    union = '119' if agency == 'via' else 'UN'
    if abs(float(stops[union]['stop_lon'])+79.38) > .01 or abs(float(stops[union]['stop_lat'])-43.645) > .01:
        raise ValueError('Union Station changed stop ID')
    trips = {r['trip_id']:r for r in records(feed, 'trips') if r['route_id'] in routes}
    paths = defaultdict(list)
    for r in records(feed, 'stop_times'):
        if r['trip_id'] in trips:
            paths[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'],r['arrival_time'],r['departure_time']))

    # Long-distance arrivals can leave several service days before the
    # published coverage opens (e.g. the Canadian at 110:29).
    span = max((int((t or '0:').split(':')[0])//24 for path in paths.values()
                for _, stop, a, b in path if stop == union for t in (a,b)), default=0)
    days = calendar(feed, first - span*DAY, last)
    calls = defaultdict(list)
    for key, trip in trips.items():
        ordered = sorted(paths[key])
        route = routes[trip['route_id']]
        line = route['route_short_name']
        for i, (_, stop, arr, dep) in enumerate(ordered):
            if stop != union:
                continue
            for inbound, moment, j, terminal in ((1,arr,i-1,0),(0,dep,i+1,-1)):
                if not 0 <= j < len(ordered):
                    continue
                neighbour = stops[ordered[j][1]]
                side = -1 if float(neighbour['stop_lon']) < float(stops[union]['stop_lon']) else 1
                destination = stops[ordered[terminal][1]]['stop_name']
                if agency == 'regional':
                    # A northbound line can curve across Union's longitude.
                    side = 1 if line in ('LE','ST','RH') else -1
                    lane = 1 if side == 1 else 0
                    destination = destination.removesuffix(' GO').replace(' GO Centre', ' Centre')
                    name = route['route_long_name']
                elif agency == 'airport':
                    side, lane, destination, name = -1, 2, 'Pearson Airport', 'Airport'
                else:
                    lane, name = 3, 'VIA Rail'
                number = trip.get('trip_short_name') or key.split('-')[-1]
                for day in days[trip['service_id']]:
                    dt = instant(day, moment)
                    if not first <= dt.date() <= last:
                        continue
                    midnight = datetime.combine(dt.date(), time.min, TORONTO)
                    seconds = int(dt.timestamp()-midnight.timestamp())
                    link = () if agency == 'via' else (key[9:], (day-dt.date()).days)
                    calls[dt.date().isoformat()].append((seconds,lane,side,inbound,number,destination,name,*link))
    if not calls:
        raise ValueError('No Union Station rail trips in '+agency)
    # Most consecutive dates share the same timetable.
    groups = {}
    dates = {}
    for d, rows in sorted(calls.items()):
        key = tuple(sorted(rows))
        dates[d] = groups.setdefault(key, len(groups))
    print(agency, first, last, sum(map(len,calls.values())), 'calls,', len(groups), 'patterns')
    return dict(first=str(first), last=str(last), dates=dates, patterns=list(groups))


def notice(page):
    # Obtain the required redistribution notice verbatim from §3 of the
    # publisher's agreement. Stop for review if the wording changes.
    body = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', page)).split())
    match = re.search(r'Data used in this product or service is provided.*?currency of the data used in this product or service\.', body)
    if not match or len(match[0]) > 480:
        raise ValueError('Review the current Metrolinx notice at '+AGREEMENT)
    return match[0]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='Directory with GO-GTFS.zip, UP-GTFS.zip and viarail.zip')
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    from urllib.request import urlopen
    with urlopen(AGREEMENT, timeout=20) as response:
        data = {'notice':notice(response.read().decode('utf8'))}
    for agency, filename in [('regional','GO-GTFS.zip'),('airport','UP-GTFS.zip'),('via','viarail.zip')]:
        with ZipFile(args.directory/filename) as feed:
            data[agency] = pattern(feed, agency)
    args.output.write_text(json.dumps(data, separators=(',',':'), ensure_ascii=False)+'\n', encoding='utf-8')
