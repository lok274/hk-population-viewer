"""Refresh real per-capita wealth accounts from World Bank source 59."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
import re
import sys
import time
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from world_snapshot import DATA_DIR, _write_js, read_catalog, read_topic, write_topic


TOPIC = 'development-wealth'
PROVIDER = 'CWON'
API = 'https://api.worldbank.org/v2'
DATASET = 'https://datacatalog.worldbank.org/search/dataset/0042066/wealth-accounting'
METHODOLOGY = 'https://www.worldbank.org/en/publication/the-changing-wealth-of-nations'
UNIT = '連鎖 2019 年美元／人'
FIRST_YEAR = 1995
SERIES = (
    ('NW.TOW.PC', 'real-comprehensive-wealth', '實質人均綜合財富',
     '反映人均生產、人力、自然資本及對外資產負債的整體變化。世銀按各類資產的價值比重計算連鎖指數。',
     'National comprehensive wealth per capita index'),
    ('NW.PCA.PC', 'real-produced-capital', '實質人均生產資本',
     '涵蓋機器、設備、樓宇等人造資產及城市土地。',
     'Produced capital per capita'),
    ('NW.HCA.PC', 'real-human-capital', '實質人均人力資本',
     '以工作人口一生預期收入的現值估算人力資本，再按人口換算。',
     'Human capital per capita'),
    ('NW.NCA.TOTL.PC', 'real-renewable-natural-capital', '實質人均可再生自然資本',
     '涵蓋農地、森林與生態服務、漁業等有估值的可再生自然資產。',
     'Renewable natural capital per capita, total'),
    ('NW.NCA.SSOI.PC', 'real-nonrenewable-natural-capital', '實質人均不可再生自然資本',
     '涵蓋石油、天然氣、煤和有估值的金屬及礦物。',
     'Nonrenewable natural capital per capita, total'),
)


def request(path, **params):
    url = f'{API}/{path}?' + urlencode({'format': 'json', **params})
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                return json.load(response)
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))


def fetch_series(definition, codes):
    indicator, series_id, label, description, official_label = definition
    expected_label = official_label + ' (real chained 2019 US$)'
    path = f'country/all/indicator/{indicator}'
    params = {'source': 59, 'per_page': 10000}

    def fetch_page(page):
        payload = request(path, page=page, **params)
        if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
            raise ValueError(f'{indicator}: invalid response')
        return payload

    header, records = fetch_page(1)
    version = str(date.fromisoformat(header['lastupdated']))
    pages, total = int(header['pages']), int(header['total'])
    if not 1 <= pages <= 20 or total < 1000 or header['sourceid'] != '59':
        raise ValueError(f'{indicator}: unexpected source or coverage')
    for page in range(2, pages + 1):
        next_header, next_records = fetch_page(page)
        if any(next_header[key] != header[key] for key in ('sourceid', 'pages', 'total', 'lastupdated')):
            raise ValueError(f'{indicator}: source changed during pagination')
        records.extend(next_records)
    if len(records) != total:
        raise ValueError(f'{indicator}: partial response {len(records)}/{total}')

    data = {}
    for record in records:
        if record['indicator'] != {'id': indicator, 'value': expected_label}:
            raise ValueError(f'{indicator}: definition or price base changed')
        code, year = record['countryiso3code'], record['date']
        if not code and record['country']['id'] == 'CD':
            code = 'COD'
        if not re.fullmatch(r'[A-Z]{3}', code) or not re.fullmatch(r'[0-9]{4}', year):
            raise ValueError(f'{indicator}: unexpected geography or period {code}/{year}')
        value = record['value']
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError(f'{indicator}: invalid wealth value {code}/{year}')
        if int(year) < FIRST_YEAR or int(year) > date.today().year:
            raise ValueError(f'{indicator}: unexpected wealth reference year {year}')
        if code not in codes:
            continue
        observations = data.setdefault(code, {})
        if year in observations:
            raise ValueError(f'{indicator}: duplicate {code}/{year}')
        status = record['obs_status']
        observations[year] = [year, value, status, '']

    covered = sum(any(row[1] is not None for row in rows.values()) for rows in data.values())
    if covered < 130:
        raise ValueError(f'{indicator}: insufficient coverage ({covered})')
    first, last = min(year for rows in data.values() for year in rows), max(year for rows in data.values() for year in rows)
    if first != str(FIRST_YEAR):
        raise ValueError(f'{indicator}: first year is {first}')
    return {
        'id': series_id, 'indicator': indicator, 'topic': 'development', 'label': label, 'unit': UNIT,
        'source': DATASET, 'sourceDownload': f'{API}/{path}?' + urlencode({'format': 'json', **params}),
        'sourceNote': expected_label + '. See The Changing Wealth of Nations methodology for the chained volume index.',
        'sourceOrganization': 'World Bank · Wealth Accounts (CWON)', 'methodology': METHODOLOGY,
        'sourceVersionLabel': '世銀 API 版本日期', 'databaseUpdatedAt': version,
        'description': description + ' 同年跨國讀數以市場匯率折算，未按各地物價水平調整。',
        'data': {code: [rows.get(str(year), [str(year), None, '', '']) for year in range(int(first), int(last) + 1)]
                 for code, rows in sorted(data.items())},
    }


def verify_retained_coverage(current, previous):
    for key, prior in previous.items():
        item = current[key]
        for code, rows in prior['data'].items():
            before = {row[0] for row in rows if row[1] is not None}
            after = {row[0] for row in item['data'].get(code, []) if row[1] is not None}
            missing = sorted(before - after)
            if missing:
                raise ValueError(f"{key}: {code} lost values for {', '.join(missing)}; inspect the official revision")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {item['code'] for item in read_catalog()['economies']}
    with ThreadPoolExecutor(max_workers=3) as executor:
        items = list(executor.map(lambda definition: fetch_series(definition, codes), SERIES))
    series = {item['id']: item for item in items}
    versions = {item['databaseUpdatedAt'] for item in items}
    if len(versions) != 1:
        raise ValueError(f'CWON version changed during extraction: {sorted(versions)}')
    version = versions.pop()
    previous = read_topic(TOPIC)
    if version < previous.get('databaseUpdatedAt', ''):
        raise ValueError(f'CWON returned an older version: {version}')
    previous_series = previous.get('series', {})
    verify_retained_coverage(series, previous_series)
    snapshot = {'databaseUpdatedAt': version, 'series': series}
    changed = snapshot != previous
    for item in items:
        rows = [row for records in item['data'].values() for row in records if row[1] is not None]
        periods = min(row[0] for row in rows), max(row[0] for row in rows)
        count = sum(any(row[1] is not None for row in records) for records in item['data'].values())
        prior = previous_series.get(item['id'], {}).get('data', {})
        added = revised = 0
        for code, records in item['data'].items():
            old_rows = {row[0]: row for row in prior.get(code, [])}
            for row in records:
                if row[1] is None:
                    continue
                old = old_rows.get(row[0])
                if old is None or old[1] is None:
                    added += 1
                elif old != row:
                    revised += 1
        print(f"review: CWON {item['indicator']} ({version}): {periods[0]}–{periods[1]}, "
              f'{count} economies; new values={added}, revised values or flags={revised}.')
    if args.write and changed:
        write_topic(TOPIC, snapshot)
    if args.write:
        catalogue = [
            {'id': item['id'], 'label': item['label'], 'unit': UNIT, 'topic': 'development',
             'snapshot': TOPIC, 'provider': PROVIDER, 'comparisonGroup': '長期財富'}
            for item in items
        ]
        _write_js(DATA_DIR / f'{TOPIC}-catalog.js', 'export const wealthIndicators = ', catalogue, indent=2)
    print(f'CWON: {len(series)} series, snapshot changed={changed}')


if __name__ == '__main__':
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError) as error:
        print(f'CWON retained the previous snapshot: {error}', file=sys.stderr)
        raise SystemExit(1)
