"""Refresh the arena's 2026–27 home dates and selected events at both venues."""
from datetime import datetime
import json
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

NHL = 'https://api-web.nhle.com/v1/club-schedule-season/TOR/20262027'
NBA = ('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/tor/'
       'schedule?season=2027&seasontype=2')
ARENA = 'Scotiabank Arena'
LOCAL = ZoneInfo('America/Toronto')


def read(url):
    request = Request(url, headers={'User-Agent':'TorontoRailwayLands/1.0','Accept':'application/json'})
    with urlopen(request, timeout=20) as stream:
        return json.load(stream)


def local(instant):
    return datetime.fromisoformat(instant.replace('Z','+00:00')).astimezone(LOCAL).isoformat(timespec='minutes')[:16]


def arena():
    for game in read(NHL)['games']:
        if game['gameType'] != 2 or game['homeTeam']['abbrev'] != 'TOR':
            continue
        if game['venue']['default'] != ARENA or game.get('gameScheduleState') != 'OK':
            continue
        away = game['awayTeam']
        yield local(game['startTimeUTC']), 'NHL', away['abbrev'], away['placeName']['default']+' '+away['commonName']['default']

    for event in read(NBA)['events']:
        game = event['competitions'][0]
        if game.get('venue',{}).get('fullName') != ARENA or game.get('timeValid') is False:
            continue
        teams = {c['homeAway']:c['team'] for c in game['competitors']}
        if teams['home']['abbreviation'] != 'TOR':
            continue
        away = teams['away']
        start = local(event['date'])
        # Follow the arena and team listing when the aggregator differs.
        # https://www.scotiabankarena.com/events/detail/toronto-raptors-vs-washington-wizards-12
        if start=='2026-12-18T19:00' and away['displayName']=='Golden State Warriors':
            start = '2026-12-18T19:30'
        code = {'GS':'GSW','NY':'NYK','SA':'SAS','UTAH':'UTA','NO':'NOP','WSH':'WAS'}.get(
            away['abbreviation'],away['abbreviation'])
        yield start, 'NBA', code, away['displayName']


def extra_dates():
    # Venue event pages under https://www.scotiabankarena.com/events/detail/
    # The fifth value identifies the specific listing and its host arena.
    yield ('2026-12-27T14:00','AHL','BEL','Belleville Senators',
           'toronto-marlies-vs-belleville-senators-7')
    for title, page, dates in (
        ('Trans-Siberian Orchestra','trans-siberian-orchestra-2',('2026-12-29T15:00','2026-12-29T19:30')),
        ('Gracie Abrams','gracie-abrams',('2027-02-18T20:00','2027-02-19T20:00')),
        ('Konstantinos Argiros','konstantinos-argiros',('2027-03-20T20:00',)),
        ('Sam Fender','sam-fender',('2027-04-24T20:00',)),
    ):
        for date in dates:
            yield date, 'Concert', '', title, page


    # https://www.mlb.com/bluejays/tickets/concerts
    # https://www.ticketmaster.ca/artist/781254?venueId=131114
    for month, days in ((2,[12,13,14,19,20,21,26,27,28]), (3,[5,6,7])):
        for day in days:
            yield f'2027-{month:02}-{day:02}T20:00', 'Concert', '', 'Backstreet Boys'


if __name__ == '__main__':
    rows = sorted([*arena(), *extra_dates()])
    for league in ('NHL','NBA','AHL','Concert'):
        count = sum(r[1]==league for r in rows)
        if count==0:
            raise ValueError('No games for '+league)
        print(league, count)
    path = Path(__file__).with_name('data')/'nearby.json'
    path.write_text('[ '+',\n  '.join(json.dumps(r,ensure_ascii=False) for r in rows)+' ]\n', encoding='utf8')
