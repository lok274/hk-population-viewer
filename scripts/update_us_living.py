"""Refresh US ACS living-cost estimates, preserving previous years on source errors."""

import argparse
import csv
from datetime import datetime, timezone
from io import StringIO
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist' / 'us-living-snapshot.js'
PREFIX = 'window.US_LIVING_SNAPSHOT = '
TABLES = ('B19001', 'B19013', 'B17001', 'B25070', 'B19083', 'B25091', 'B27010', 'B28002', 'B08006', 'B23027', 'B23006', 'B19055', 'B19056', 'B19057', 'B22003')


def fetch(url, limit, partial=False):
    headers = {'User-Agent': 'hk-population-viewer'}
    if partial:
        headers['Range'] = 'bytes=0-8191'
    with urlopen(Request(url, headers=headers), timeout=45) as response:
        parsed = urlsplit(response.geturl())
        if parsed.scheme != 'https' or parsed.hostname not in ('www.census.gov', 'www2.census.gov'):
            raise ValueError('Unexpected Census redirect')
        data = response.read(limit + 1)
        if not partial and len(data) > limit:
            raise ValueError('Census file too large')
        return data[:limit].decode('utf-8-sig')


def read_table(year, table):
    directory = 'prototype' if year <= 2020 else 'table-based-SF/data'
    url = f'https://www2.census.gov/programs-surveys/acs/summary_file/{year}/{directory}/5YRData/acsdt5y{year}-{table.lower()}.dat'
    rows = list(csv.DictReader(fetch(url, 8192, True).splitlines()[:2], delimiter='|'))
    if len(rows) != 1 or (rows[0].get('GEO_ID') or rows[0].get('#GEO_ID')) != '0100000US':
        raise ValueError(f'{table} national row missing')
    row = rows[0]
    def estimate(index):
        key = f'{table}_E{index:03d}' if f'{table}_E001' in row else f'{table}_{index:03d}E'
        value = float(row[key]) if table == 'B19083' else int(row[key])
        if not math.isfinite(value) or value < 0:
            raise ValueError(f'{table} estimate {index} unavailable')
        return value
    return url, estimate


def observation(year):
    tables = {table: read_table(year, table) for table in TABLES}
    income, median, poverty, rent, gini, owner, health, internet, commute, work, education, social, ssi, assistance, snap = (tables[t][1] for t in TABLES)
    bands = [income(i) for i in range(2, 18)]
    rent_bands = [rent(i) for i in range(2, 12)]
    if income(1) <= 0 or sum(bands) != income(1):
        raise ValueError('Income groups do not sum to household total')
    if poverty(1) <= 0 or poverty(2) > poverty(1):
        raise ValueError('Invalid poverty universe')
    if rent(1) <= 0 or sum(rent_bands) != rent(1) or rent(1) <= rent(11):
        raise ValueError('Invalid rental groups')
    if not 0 <= gini(1) <= 1:
        raise ValueError('Invalid Gini index')
    def poverty_group(below, above):
        count = sum(poverty(i) for i in below)
        universe = count + sum(poverty(i) for i in above)
        if universe <= 0 or count > universe:
            raise ValueError('Invalid poverty age group')
        return {'below': count, 'universe': universe}
    poverty_ages = [poverty_group(list(range(4, 10)) + list(range(18, 24)), list(range(33, 39)) + list(range(47, 53))),
                    poverty_group([15,16,29,30], [44,45,58,59])]
    owners = []
    for total, excluded, first in [(2, 12, 8), (13, 23, 19)]:
        eligible = owner(total) - owner(excluded)
        burdened = sum(owner(i) for i in range(first, first + 4))
        if not 0 <= burdened <= eligible or eligible <= 0:
            raise ValueError('Invalid homeowner costs')
        owners.append({'total': owner(total), 'notComputed': owner(excluded), 'burdened': burdened, 'severelyBurdened': owner(first + 3)})
    if owner(2) + owner(13) != owner(1):
        raise ValueError('Owner groups do not sum')
    ages = [(2,17),(18,33),(34,50),(51,66)]
    health_groups = [{'total': health(total), 'uninsured': health(uninsured)} for total, uninsured in ages]
    if sum(group['total'] for group in health_groups) != health(1) or any(not 0 <= group['uninsured'] <= group['total'] for group in health_groups):
        raise ValueError('Invalid health coverage groups')
    if not 0 <= internet(4) <= internet(2) <= internet(1) or internet(2) + internet(12) + internet(13) != internet(1):
        raise ValueError('Invalid household Internet groups')
    transport = [commute(i) for i in [3,4,8,14,15,16,17]]
    if sum(transport) != commute(1):
        raise ValueError('Invalid commuting groups')
    work_groups = [{'total': work(total), 'fullYearFullTime': work(full)} for total, full in [(3,4),(8,9),(13,14),(18,19),(23,24),(28,29),(33,34)]]
    education_groups = [{'labourForce': education(total), 'unemployed': education(unemployed)} for total, unemployed in [(5,7),(12,14),(19,21),(26,28)]]
    if any(not 0 <= item['fullYearFullTime'] <= item['total'] or item['total'] <= 0 for item in work_groups):
        raise ValueError('Invalid work experience groups')
    if any(not 0 <= item['unemployed'] <= item['labourForce'] or item['labourForce'] <= 0 for item in education_groups):
        raise ValueError('Invalid education employment groups')
    benefit_groups = []
    for table in (social, ssi, assistance, snap):
        if table(1) != income(1) or not 0 <= table(2) <= table(1):
            raise ValueError('Invalid benefit household estimates')
        benefit_groups.append({'total': table(1), 'received': table(2)})
    return {
        'year': year, 'period': f'{year - 4}–{year}',
        'sources': {table: tables[table][0] for table in TABLES},
        'households': income(1), 'incomeBands': bands, 'medianIncome': median(1),
        'povertyUniverse': poverty(1), 'povertyCount': poverty(2),
        'renterTotal': rent(1), 'renterNotComputed': rent(11),
        'renterBurdened': sum(rent(i) for i in range(7, 11)),
        'renterSeverelyBurdened': rent(10),
        'gini': gini(1), 'povertyAges': poverty_ages, 'owners': owners,
        'healthTotal': health(1), 'healthGroups': health_groups,
        'internet': {'total': internet(1), 'broadband': internet(4), 'noAccess': internet(13)},
        'commute': {'total': commute(1), 'groups': transport},
        'workGroups': work_groups, 'educationGroups': education_groups, 'benefitGroups': benefit_groups,
    }


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    if SNAPSHOT.exists():
        raw = SNAPSHOT.read_text(encoding='utf-8')
        if not raw.startswith(PREFIX) or not raw.rstrip().endswith(';'):
            raise ValueError('Invalid snapshot')
        previous = json.loads(raw[len(PREFIX):].rstrip()[:-1])
    else:
        previous = {'checkedAt': '', 'observations': []}
    rows = {row['year']: row for row in previous['observations']}
    errors = []
    latest = datetime.now(timezone.utc).year - 1
    for year in range(max(2021, latest - 5), latest + 1):
        try:
            if year > max(rows, default=2024):
                try:
                    page = fetch(f'https://www.census.gov/programs-surveys/acs/data/summary-file/{year}.html', 2_000_000)
                except HTTPError as error:
                    if error.code == 404:
                        print(f'ACS {year} catalogue is not yet available')
                        continue
                    raise
                directory = f'https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/5YRData/'
                if directory not in page:
                    print(f'ACS {year} five-year file not yet listed in Census catalogue')
                    continue
            rows[year] = observation(year)
            print(f'OK ACS {year - 4}–{year}')
        except Exception as error:
            errors.append(f'ACS {year}: {error}')
    candidate = {'checkedAt': previous['checkedAt'], 'observations': [rows[y] for y in sorted(rows)[-6:]]}
    if not candidate['observations']:
        errors.append('No usable Census observations')
    if candidate != previous:
        candidate['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
        print('Candidate changed')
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
        print('Snapshot unchanged')
    for error in errors:
        print(f'Official source failed, previous period retained: {error}', file=sys.stderr)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'Living-cost refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
