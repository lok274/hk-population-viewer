"""Fetch validated prefecture series from Japan's Statistics Dashboard."""
import argparse
from datetime import date
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'japan-prefectures-snapshot.js'
API = 'https://dashboard.e-stat.go.jp/api/1.0/Json/getData?'
# id, cycle, unit code, survey code; the exact series and original figures are checked.
SERIES = {
    'population': ('0201010000000010000', '3', '090', '20020101'),
    'unemployment': ('0301100000020020010', '4', '001', '00200502'),
    'fertility': ('0203010010000020010', '3', '000', '00450011'),
    'physicians': ('1505040000000110010', '4', '090', '00200502'),
}


def read_existing():
    if not TARGET.exists():
        return {'checkedAt': '', 'series': {}}
    text = TARGET.read_text(encoding='utf-8')
    if not text.startswith('export default ') or not text.rstrip().endswith(';'):
        raise ValueError('Unexpected snapshot format')
    return json.loads(text[len('export default '):].rstrip()[:-1])


def fetch(key, spec):
    code, cycle, unit, survey = spec
    params = {'Lang': 'EN', 'IndicatorCode': code, 'RegionalRank': '3', 'Cycle': cycle,
              'IsSeasonalAdjustment': '1', 'TimeFrom': '2016' + ('CY00' if cycle == '3' else 'FY00')}
    request = Request(API + urlencode(params), headers={'User-Agent': 'Japan-prefecture-statistics/1.0'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=90) as response:
                if response.geturl().split('/')[2] != 'dashboard.e-stat.go.jp':
                    raise ValueError('Unexpected redirect')
                data = json.load(response)
            break
        except (OSError, ValueError) as error:
            if attempt == 2:
                raise ValueError(f'{key}: {error}') from error
            time.sleep(2 ** attempt)
    result = data['GET_STATS']
    if result['RESULT']['status'] != '0':
        raise ValueError(f"{key}: {result['RESULT']['errorMsg']}")
    objs = result['STATISTICAL_DATA']['DATA_INF']['DATA_OBJ']
    if not isinstance(objs, list):
        objs = [objs]
    rows = {}
    for obj in objs:
        v = obj['VALUE']
        if (v['@indicator'], v['@cycle'], v['@unit'], v['@stat'], v['@regionRank'], v['@isSeasonal']) != (code, cycle, unit, survey, '3', '1'):
            raise ValueError(f'{key}: unexpected series metadata')
        area, token = v['@regionCode'], v['@time']
        match = re.fullmatch(r'(\d{4})(CY|FY)00', token)
        if not re.fullmatch(r'(0[1-9]|[1-3][0-9]|4[0-7])000', area) or not match or match[2] != ('CY' if cycle == '3' else 'FY'):
            raise ValueError(f'{key}: unexpected region or period')
        if int(match[1]) > date.today().year:
            raise ValueError(f'{key}: future period')
        value = v['$']
        if value in ('-', '…', '...', '***', 'X'):
            number = None
        elif not re.fullmatch(r'-?\d+(?:\.\d+)?', value):
            raise ValueError(f'{key}: unsupported missing/status value {value}')
        else:
            number = float(value)
        if number is not None and (not math.isfinite(number) or number < 0):
            raise ValueError(f'{key}: invalid number')
        status = v.get('@isProvisional')
        if status not in ('0', '1'):
            raise ValueError(f'{key}: unexpected status {status}')
        item = [match[1], int(number) if number is not None and number.is_integer() else number, status]
        dest = rows.setdefault(area[:2], [])
        if any(old[0] == item[0] for old in dest):
            raise ValueError(f'{key}: duplicate observation')
        dest.append(item)
    if set(rows) != {f'{i:02}' for i in range(1, 48)}:
        raise ValueError(f'{key}: not all 47 prefectures present')
    for entries in rows.values():
        entries.sort(key=lambda x: x[0])
        del entries[:-10]
    return rows


def fetch_cao(table):
    root = 'https://www.esri.cao.go.jp/jp/sna/data/data_list/kenmin/files/'
    with urlopen(Request(root + 'files_kenmin.html', headers={'User-Agent': 'Japan-prefecture-statistics/1.0'}), timeout=90) as response:
        if response.geturl().split('/')[2] != 'www.esri.cao.go.jp':
            raise ValueError('Unexpected Cabinet Office redirect')
        index = response.read().decode('utf-8')
    years = [int(x) for x in re.findall(r'main_(\d{4})\.html', index)]
    if not years or max(years) > date.today().year:
        raise ValueError('No valid Cabinet Office year')
    year = max(years)
    url = root + f'contents/tables/{year}/soukatu{table}.xlsx'
    with urlopen(Request(url, headers={'User-Agent': 'Japan-prefecture-statistics/1.0'}), timeout=90) as response:
        if response.geturl().split('/')[2] != 'www.esri.cao.go.jp':
            raise ValueError('Unexpected Cabinet Office redirect')
        content = response.read()
    sheet = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)['実数']
    data = list(sheet.values)
    title = {1: '県内総生産', 7: '県民所得', 10: '県内就業者数'}[table]
    if title not in str(data[0]) or len(data) < 53:
        raise ValueError('Unexpected Cabinet Office table')
    columns = [(i, value) for i, value in enumerate(data[4]) if isinstance(value, int) and 2016 <= value <= year]
    if not columns or columns[-1][1] != year:
        raise ValueError('Unexpected Cabinet Office year headings')
    rows = {}
    for row in data[6:]:
        code = str(row[0]).zfill(2)
        if not re.fullmatch(r'0[1-9]|[1-3][0-9]|4[0-7]', code):
            continue
        if code in rows:
            raise ValueError('Duplicate prefecture in Cabinet Office table')
        values = []
        for col, yr in columns[-10:]:
            value = row[col]
            if value in (None, '-', '…', '...', '***', 'X'):
                value = None
            elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError('Invalid Cabinet Office observation')
            values.append([str(yr), value, '0'])
        rows[code] = values
    if set(rows) != {f'{i:02}' for i in range(1, 48)}:
        raise ValueError('Missing prefecture in Cabinet Office table')
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    original = read_existing()
    result = dict(original['series'])
    failures = []
    sources = {**SERIES, 'gdp': None, 'income': None, 'employed': None}
    for key, spec in sources.items():
        try:
            candidate = fetch_cao({'gdp': 1, 'income': 7, 'employed': 10}[key]) if spec is None else fetch(key, spec)
            old = result.get(key, {})
            if old and any(int(candidate[area][-1][0]) < int(old[area][-1][0]) for area in old):
                raise ValueError('latest year has moved backwards')
            for area, previous in old.items():
                available = {row[0] for row in candidate[area]}
                if any(row[0] >= candidate[area][0][0] and row[0] not in available for row in previous):
                    raise ValueError(f'{area}: historical periods disappeared')
            result[key] = candidate
            print(f'{key}: {candidate["13"][-1][0]} Tokyo={candidate["13"][-1][1]}')
        except Exception as error:
            failures.append(f'{key}: {type(error).__name__}: {error}')
            print(failures[-1], file=sys.stderr)
    changed = result != original['series']
    if args.write and changed:
        if set(result) != set(sources):
            raise ValueError('Cannot create incomplete first snapshot')
        out = {'checkedAt': date.today().isoformat(), 'series': result}
        TARGET.write_text('export default ' + json.dumps(out, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed} written={args.write and changed}')
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
