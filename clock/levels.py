"""Prepare an offline Lake Ontario series from the Coordinating Committee CSV.

Use the Lake Ontario file from https://doi.org/10.5281/zenodo.21908489.
Credit and transformation details are in lake.md. No network access is needed.
"""
import argparse
import csv
from datetime import datetime
from pathlib import Path
import json
from statistics import mean

OUT = Path(__file__).parent/'data'/'lake.json'


def extract(path):
    years = {}
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.reader(f):
            if not row or not row[0][:1].isdigit():
                continue
            dt = datetime.strptime(row[0], '%m/%d/%Y')
            if dt.year < 1991:
                continue
            level = float(row[3])
            series = years.setdefault(dt.year, [])
            if dt.month != len(series)+1 or dt.day != 1 or not 72 < level < 78:
                raise ValueError('Review the date or value at '+row[0])
            series.append(level)
    if (not years or max(years) < 2025 or sorted(years) != list(range(1991,max(years)+1))
            or any(len(values) != 12 for values in years.values())):
        raise ValueError('Expected complete Lake Ontario years from 1991 through at least 2025')
    seasonal = [round(mean(years[y][i] for y in range(1991,2021)),3) for i in range(12)]
    # Include December 2006 for the first interpolation in the date picker.
    return {'normal':seasonal, **{str(y):years[y] for y in sorted(years) if y >= 2006}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    data = extract(args.source)
    lines = [f'  "{key}": '+json.dumps(series) for key,series in data.items()]
    args.output.write_text('{\n'+',\n'.join(lines)+'\n}\n',encoding='utf-8')
