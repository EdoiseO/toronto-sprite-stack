"""Refresh game starts and opponents together from MLB's regular-season schedule."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import sys
from urllib.request import urlopen


def games(year):
    url = ('https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141'
           f'&season={year}&gameTypes=R&hydrate=venue,team')
    with urlopen(url, timeout=25) as response:
        dates = json.load(response)['dates']
    result = {}
    for date in dates:
        for g in date['games']:
            if g['teams']['home']['team']['id'] != 141 or g['venue']['name'] != 'Rogers Centre':
                continue
            if g['status']['detailedState'] in ('Postponed','Cancelled') or g['status'].get('startTimeTBD'):
                continue
            team = g['teams']['away']['team']
            result[g['gameDate']] = [g['gamePk'], team['abbreviation'], team['name']]
    if not result:
        raise ValueError(f'No published starts for {year}')
    return result


if __name__ == '__main__':
    opponents, starts = {}, {}
    for year in sys.argv[1:] or ('2026','2027'):
        opponents.update(games(int(year)))
    for start in sorted(opponents):
        local = datetime.fromisoformat(start.replace('Z','+00:00')).astimezone(ZoneInfo('America/Toronto'))
        starts.setdefault(str(local.date()),[]).append(start)
    data = Path(__file__).with_name('data')
    (data/'games.json').write_text(json.dumps(starts,indent=2)+'\n')
    (data/'opponents.json').write_text(json.dumps(opponents,sort_keys=True,indent=2)+'\n')
