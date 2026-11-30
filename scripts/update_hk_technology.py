"""Refresh Hong Kong R&D statistics from the C&SD annual tables."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'dist' / 'technology-statistics.js'
PREFIX = 'export default '
TABLES = {
    'expenditure': ('710-86001', 'Gross domestic expenditure on R&D by performing sector', 'GRD_EXP', 'HK$ million', '本地研發總開支', '百萬港元'),
    'personnel': ('710-86003', 'Number of R&D personnel by performing sector', 'RD_FTE', 'Number (in full-time equivalent)', '研發人員', '全職當量'),
}


def read_previous():
    if not DESTINATION.exists():
        return None
    content = DESTINATION.read_text(encoding='utf-8')
    if not content.startswith(PREFIX) or not content.rstrip().endswith(';'):
        raise ValueError('Unexpected existing statistics file format')
    return json.loads(content[len(PREFIX):].strip()[:-1])


def fetch_series(spec, today):
    table, title, variable, unit_en, label, unit = spec
    url = f'https://www.censtatd.gov.hk/api/get.php?id={table}&lang=en&full_series=1'
    req = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
    with urlopen(req, timeout=45) as response:
        data = json.load(response)
    header = data['header']
    if header['status']['code'] != 0 or header['title'] != title or 'Census and Statistics Department' not in header['source']:
        raise ValueError(f'Unexpected C&SD table or status: {table}')
    observations = {}
    for row in data['dataSet']:
        if row.get('SECTOR') != '' or row.get('sv') != variable or row.get('svDesc') != unit_en:
            continue
        if row.get('SECTORDesc') != 'Total' or row.get('freq') != 'Y':
            raise ValueError(f'Unexpected sector or frequency: {table}')
        year = row['period']
        if not isinstance(year, str) or len(year) != 4 or not year.isdigit() or int(year) > today.year:
            raise ValueError(f'Unexpected year: {table}/{year}')
        if int(year) < 2018:
            continue
        if year in observations:
            raise ValueError(f'Duplicate year: {table}/{year}')
        value, symbol = row['figure'], row.get('sd_value')
        if value == '' and symbol in ('N.A.', '-'):
            value, status = None, '未有數據' if symbol == 'N.A.' else '不適用'
        elif symbol in ('', '@') and isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0:
            status = '可能修訂' if symbol == '@' else '官方表列'
        else:
            raise ValueError(f'Unexpected value: {table}/{year}/{value}')
        observations[year] = {'year': year, 'value': value, 'status': status}
    years = sorted(observations)
    if not years or len(years) < 2 or years != [str(y) for y in range(2018, int(years[-1]) + 1)]:
        raise ValueError(f'Missing or unexpected annual observations: {table}')
    rows = [observations[year] for year in years[-10:]]
    return {'label': label, 'unit': unit, 'source': f'https://www.censtatd.gov.hk/tc/web_table.html?id={table}',
            'api': url, 'observations': rows}


def main():
    parser = argparse.ArgumentParser()
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--dry-run', action='store_true')
    action.add_argument('--write', action='store_true')
    args = parser.parse_args()
    previous = read_previous()
    today = dt.datetime.now(dt.timezone.utc).date()
    series = {key: fetch_series(spec, today) for key, spec in TABLES.items()}
    if previous:
        for key in TABLES:
            if series[key]['observations'][-1]['year'] < previous['series'][key]['observations'][-1]['year']:
                raise ValueError(f'Older observations: {key}')
    if previous and previous['series'] == series:
        print('C&SD technology statistics unchanged')
        return
    snapshot = {'checkedAt': today.isoformat(), 'series': series}
    if args.write:
        content = PREFIX + json.dumps(snapshot, ensure_ascii=False, indent=2) + ';\n'
        path = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=DESTINATION.parent, delete=False) as output:
                path = output.name
                output.write(content)
            os.replace(path, DESTINATION)
        finally:
            if path and os.path.exists(path):
                os.unlink(path)
        print('C&SD technology statistics validated and written')
    else:
        print('C&SD technology statistics validated; changes available')


if __name__ == '__main__':
    main()
