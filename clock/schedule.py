"""Refresh the offline start times only. Run explicitly when the season changes."""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import sys
from urllib.request import urlopen

def games(year):
    url = ('https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=141'
           f'&season={year}&gameTypes=R&hydrate=venue')
    with urlopen(url, timeout=20) as response:
        dates = json.load(response)['dates']
    result = []
    for date in dates:
        for g in date['games']:
            if g['teams']['home']['team']['id'] != 141 or g['venue']['name'] != 'Rogers Centre':
                continue
            if g['status']['detailedState'] in ('Postponed','Cancelled') or g['status'].get('startTimeTBD'):
                continue
            result.append(g['gameDate'])
    if not result:
        raise ValueError(f'No published starts for {year}')
    return sorted(set(result))

if __name__ == '__main__':
    starts = {}
    for year in sys.argv[1:] or ('2026','2027'):
        for start in games(int(year)):
            local = datetime.fromisoformat(start.replace('Z','+00:00')).astimezone(ZoneInfo('America/Toronto'))
            starts.setdefault(str(local.date()),[]).append(start)
    Path(__file__).with_name('data').joinpath('games.json').write_text(json.dumps(starts,indent=2)+'\n')
