"""Refresh annual mid-year Hong Kong population from C&SD table 110-01001."""
import argparse
import datetime as dt
from decimal import Decimal
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

DESTINATION = Path(__file__).resolve().parents[1] / 'dist' / 'population-snapshot.js'
PREFIX = 'export default '
URL = 'https://www.censtatd.gov.hk/api/get.php?id=110-01001&lang=en&full_series=1'
SOURCE = {'title': '政府統計處表 110-01001：按性別及年齡組別劃分的人口', 'url': 'https://www.censtatd.gov.hk/tc/web_table.html?id=110-01001'}
GROUPS = {'under15': ['0-4', '5-9', '10-14'], 'age15to34': ['15-19', '20-24', '25-29', '30-34'],
          'age35to64': ['35-39', '40-44', '45-49', '50-54', '55-59', '60-64'],
          'age65plus': ['65-69', '70-74', '75-79', '80-84', '85_and_over']}


def read_previous():
    if not DESTINATION.exists():
        return None
    content = DESTINATION.read_text(encoding='utf-8').strip()
    if not content.startswith(PREFIX) or not content.endswith(';'):
        raise ValueError('Unexpected existing population snapshot')
    return json.loads(content[len(PREFIX):-1])


def fetch(today):
    request = Request(URL, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with urlopen(request, timeout=45) as response:
        data = json.load(response)
    header = data['header']
    if header['status']['code'] != 0 or header['title'] != 'Population by sex and age group' or 'Census and Statistics Department' not in header['source']:
        raise ValueError('Unexpected population source or table status')
    age_codes = {code for group in GROUPS.values() for code in group}
    needed = {('', ''), ('M', ''), ('F', '')} | {('', code) for code in age_codes}
    observations = {}
    for item in data['dataSet']:
        period = item.get('period')
        if item.get('sv') != 'POP' or item.get('svDesc') != "Number ('000)" or not isinstance(period, str) or not period.endswith('06'):
            continue
        if len(period) != 6 or not period.isdigit() or int(period[:4]) < 2020:
            continue
        key = (item.get('SEX'), item.get('AGE'))
        if key not in needed:
            continue
        if item.get('freq') != 'H' or int(period[:4]) > today.year:
            raise ValueError(f'Unexpected period or frequency: {period}')
        if item.get('SEXDesc') != {'': 'Total', 'M': 'Male', 'F': 'Female'}[key[0]]:
            raise ValueError(f'Unexpected sex label: {period}/{key}')
        if key[1] == '' and item.get('AGEDesc') != 'Total':
            raise ValueError(f'Unexpected age label: {period}/{key}')
        expected_age = '≥85' if key[1] == '85_and_over' else key[1].replace('-', ' - ')
        if key[1] and item.get('AGEDesc') != expected_age:
            raise ValueError(f'Unexpected age classification: {period}/{key}')
        number, symbol = item.get('figure'), item.get('sd_value')
        if not isinstance(number, (int, float)) or isinstance(number, bool) or not math.isfinite(number) or number < 0 or symbol not in ('', 'p'):
            raise ValueError(f'Unusable population observation: {period}/{key}/{symbol}')
        year = int(period[:4])
        group = observations.setdefault(year, {})
        if key in group:
            raise ValueError(f'Duplicate observation: {period}/{key}')
        group[key] = (Decimal(str(number)), symbol)
    years = sorted(observations)
    if len(years) < 2 or years != list(range(2020, years[-1] + 1)):
        raise ValueError('Population years are incomplete')
    records = []
    for year in years:
        values = observations[year]
        if set(values) != needed:
            raise ValueError(f'Population observations missing in {year}')
        def read(key):
            return float(values[key][0])
        def status(keys):
            return '含暫定數字' if any(values[key][1] == 'p' for key in keys) else '官方表列'
        total = read(('', ''))
        sex = {'male': read(('M', '')), 'female': read(('F', '')),
               'status': status([('M', ''), ('F', '')]), 'source': SOURCE}
        age = {name: float(sum((values[('', code)][0] for code in codes), Decimal(0))) for name, codes in GROUPS.items()}
        age.update(status=('由含暫定數字的五歲組加總' if any(values[('', code)][1] == 'p' for code in age_codes) else '由官方表列五歲組加總'), source=SOURCE)
        if abs(sex['male'] + sex['female'] - total) > 0.15 or abs(sum(age[name] for name in GROUPS) - total) > 1:
            raise ValueError(f'Population subtotals outside rounding tolerance in {year}')
        records.append({'year': year, 'total': {'thousands': total, 'status': status([('', '')]), 'source': SOURCE}, 'sex': sex, 'age': age})
    return records


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--dry-run', action='store_true')
    action.add_argument('--write', action='store_true')
    args = parser.parse_args()
    previous = read_previous()
    today = dt.datetime.now(dt.timezone.utc).date()
    records = fetch(today)
    if previous and records[-1]['year'] < previous['records'][-1]['year']:
        raise ValueError('Older population observations would replace newer data')
    if previous and records == previous['records']:
        print('Hong Kong population unchanged')
        return
    if args.write:
        content = PREFIX + json.dumps({'checkedAt': today.isoformat(), 'records': records}, ensure_ascii=False, indent=2) + ';\n'
        path = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=DESTINATION.parent, delete=False) as output:
                path = output.name
                output.write(content)
            os.replace(path, DESTINATION)
        finally:
            if path and os.path.exists(path):
                os.unlink(path)
        print('Hong Kong population validated and written')
    else:
        print('Hong Kong population validated; changes available')


if __name__ == '__main__':
    main()
