"""Refresh national population and ACS household-size snapshots for review."""

import argparse
import csv
from datetime import datetime, timezone
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist' / 'us-population-snapshot.js'
PREFIX = 'window.US_POPULATION_SNAPSHOT = '
AGE_BANDS = ((0, 14, '0–14 歲'), (15, 24, '15–24 歲'), (25, 64, '25–64 歲'), (65, 100, '65 歲或以上'))


def get(url, limit, partial=False):
    headers = {'User-Agent': 'hk-population-viewer'}
    if partial:
        headers['Range'] = 'bytes=0-8191'
    with urlopen(Request(url, headers=headers), timeout=45) as response:
        parsed = urlsplit(response.geturl())
        if parsed.scheme != 'https' or parsed.hostname != 'www2.census.gov':
            raise ValueError('Unexpected Census redirect')
        data = response.read(limit + 1)
        if not partial and len(data) > limit:
            raise ValueError('Census file exceeds size limit')
        return data[:limit].decode('utf-8-sig')


def catalogue(url):
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as response:
        parsed = urlsplit(response.geturl())
        if parsed.scheme != 'https' or parsed.hostname != 'www.census.gov':
            raise ValueError('Unexpected Census catalogue redirect')
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError('Census catalogue exceeds size limit')
        return data.decode('utf-8-sig')


def population():
    # The Census population-estimate series changes its base after each census.
    # Stop rather than silently retaining the 2020s series in the next decade.
    if datetime.now(timezone.utc).year >= 2030:
        raise ValueError('2020s population catalogue requires review for the 2030 census vintage')
    page = catalogue('https://www.census.gov/data/tables/time-series/demo/popest/2020s-national-detail.html')
    matches = re.findall(r'https://www2\.census\.gov/programs-surveys/popest/datasets/2020-(\d{4})/national/asrh/nc-est(\d{4})-agesex-res\.csv', page)
    available = {int(left) for left, right in matches if left == right}
    if not available:
        raise ValueError('No accessible Census population vintage')
    vintage = max(available)
    url = f'https://www2.census.gov/programs-surveys/popest/datasets/2020-{vintage}/national/asrh/nc-est{vintage}-agesex-res.csv'
    raw = get(url, 1_000_000)
    rows = list(csv.DictReader(StringIO(raw)))
    by_key = {(row['SEX'], row['AGE']): row for row in rows}
    expected = {(str(sex), str(age)) for sex in range(3) for age in range(101)} | {(str(sex), '999') for sex in range(3)}
    if len(rows) != len(expected) or set(by_key) != expected:
        raise ValueError('Census age/sex categories do not match expected coverage')
    years = range(max(2020, vintage - 9), vintage + 1)
    observations = []
    for yr in years:
        col = f'POPESTIMATE{yr}'
        amounts = {(sex, age): int(row[col]) for (sex, age), row in by_key.items()}
        if any(value < 0 for value in amounts.values()):
            raise ValueError('Invalid population count')
        for sex in ('0', '1', '2'):
            if sum(amounts[(sex, str(age))] for age in range(101)) != amounts[(sex, '999')]:
                raise ValueError('Census age groups do not sum to population')
        if any(amounts[('0', str(age))] != amounts[('1', str(age))] + amounts[('2', str(age))] for age in (*range(101), 999)):
            raise ValueError('Census sex categories do not sum to total')
        observations.append({'year': yr, 'total': amounts[('0', '999')],
                             'sex': [{'label': '男性', 'value': amounts[('1', '999')]}, {'label': '女性', 'value': amounts[('2', '999')]}],
                             'age': [{'label': label, 'value': sum(amounts[('0', str(age))] for age in range(start, end + 1))} for start, end, label in AGE_BANDS]})
    return {'vintage': vintage, 'sourceUrl': url, 'observations': observations}


def household(acs_year):
    directory = 'prototype' if acs_year <= 2020 else 'table-based-SF/data'
    url = f'https://www2.census.gov/programs-surveys/acs/summary_file/{acs_year}/{directory}/5YRData/acsdt5y{acs_year}-b25009.dat'
    lines = get(url, 8192, True).splitlines()
    rows = list(csv.DictReader(lines[:2], delimiter='|'))
    if len(rows) != 1 or (rows[0].get('GEO_ID') or rows[0].get('#GEO_ID')) != '0100000US':
        raise ValueError('ACS national household row not found')
    row = rows[0]
    def estimate(index):
        key = f'B25009_E{index:03d}' if 'B25009_E001' in row else f'B25009_{index:03d}E'
        return int(row[key])
    total = estimate(1)
    owner = estimate(2)
    renter = estimate(10)
    sizes = [estimate(i) + estimate(i + 8) for i in range(3, 10)]
    if total <= 0 or owner < 0 or renter < 0 or any(n < 0 for n in sizes) or owner + renter != total or sum(sizes) != total:
        raise ValueError('ACS household counts do not sum to total')
    return {'year': acs_year, 'period': f'{acs_year-4}–{acs_year}', 'sourceUrl': url, 'total': total,
            'sizes': [{'label': f'{i} 人住戶' if i < 7 else '7 人或以上住戶', 'value': value} for i, value in enumerate(sizes, 1)]}


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if SNAPSHOT.exists():
        raw = SNAPSHOT.read_text(encoding='utf-8')
        if not raw.startswith(PREFIX) or not raw.rstrip().endswith(';'):
            raise ValueError('Invalid population snapshot')
        previous = json.loads(raw[len(PREFIX):].rstrip()[:-1])
    else:
        previous = {'checkedAt': '', 'population': None, 'households': []}
    candidate = dict(previous)
    errors = []
    try:
        new = population()
        if previous['population'] and new['vintage'] < previous['population']['vintage']:
            raise ValueError('Population vintage moved backwards')
        candidate['population'] = new
        print(f"OK Census population vintage {new['vintage']}")
    except Exception as error:
        errors.append(f'Census population: {error}')
    old = {row['year']: row for row in previous['households']}
    latest = datetime.now(timezone.utc).year - 1
    for year in range(max(2018, latest - 9), latest + 1):
        try:
            if year > max(old, default=2024):
                try:
                    page = catalogue(f'https://www.census.gov/programs-surveys/acs/data/summary-file/{year}.html')
                except HTTPError as error:
                    if error.code == 404:
                        print(f'ACS {year} catalogue has not been found')
                        continue
                    raise
                directory = f'https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/5YRData/'
                if directory not in page:
                    print(f'ACS {year} five-year file is not listed in the official catalogue')
                    continue
            old[year] = household(year)
            print(f'OK ACS household {year-4}–{year}')
        except Exception as error:
            errors.append(f'ACS {year}: {error}')
    candidate['households'] = [old[year] for year in sorted(old)[-10:]]
    if not candidate['population'] or not candidate['households']:
        errors.append('Population or household observations unavailable')
    if candidate != previous:
        candidate['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
        print('Population candidate changed')
        if args.write:
            name = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=SNAPSHOT.parent, delete=False) as out:
                    name = out.name
                    out.write(PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n')
                os.replace(name, SNAPSHOT)
            finally:
                if name and os.path.exists(name):
                    os.unlink(name)
    else:
        print('Population snapshot unchanged')
    for error in errors:
        print(f'Official source failed: {error}', file=sys.stderr)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'Population refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
