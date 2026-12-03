#!/usr/bin/env python3
"""Refresh the physical fossil-resource snapshot from EIA International Energy Data."""

import argparse
from email.utils import parsedate_to_datetime
import io
import json
import math
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile

from world_snapshot import annual_window, read_catalog, read_topic, write_topic


TOPIC_FILE = 'physical-fuel-resources'
SOURCE = 'https://www.eia.gov/international/data/'
DOWNLOAD = 'https://www.eia.gov/opendata/bulk/INTL.zip'
SERIES = {
    ('57-1', 'TBPD'): (
        'eia-crude-oil-production', '原油及油氣田凝析油產量', '千桶／日（年平均）',
        'Crude oil including lease condensate production', 'thousand barrels per day',
        '每年平均每日生產的原油及油氣田凝析油。',
    ),
    ('26-1', 'BCM'): (
        'eia-dry-natural-gas-production', '乾天然氣產量', '十億立方米／年',
        'Dry natural gas production', 'billion cubic meters',
        '每年生產的乾天然氣，即扣除回注、排放、燃燒及處理損耗等項目後的天然氣。',
    ),
    ('7-1', 'MT'): (
        'eia-coal-production', '煤炭產量', '千公噸／年',
        'Coal production', '1000 metric tons',
        '全年煤炭生產重量。',
    ),
    ('7-6', 'MST'): (
        'eia-coal-reserves', '煤炭儲量', '百萬美制短噸',
        'Coal reserves', 'million short tons',
        'EIA 按參考年發布的煤炭儲量估計。數字可在多個年份沿用同一估計。',
    ),
}
SERIES_CODE = re.compile(r'INTL\.(\d+-\d+)-([A-Z]{3})-([A-Z0-9]+)\.A')
MISSING_NOTES = {
    None: 'EIA 無可用值。',
    '--': 'EIA 未發布數值（--）。',
    'NA': 'EIA 標為無可用值（NA）。',
    'W': 'EIA 標為保密（W）。',
}
MAX_ZIP_BYTES = 40_000_000


def download():
    request = Request(DOWNLOAD, headers={'User-Agent': 'GlobalEconomiesData/1.0'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if response.geturl() != DOWNLOAD:
                    raise ValueError('Unexpected EIA bulk-download URL')
                published = parsedate_to_datetime(response.headers['Last-Modified']).date().isoformat()
                content = response.read(MAX_ZIP_BYTES + 1)
                if len(content) > MAX_ZIP_BYTES:
                    raise ValueError('EIA bulk download exceeds its expected size')
                return content, published
        except (URLError, TimeoutError) as error:
            if attempt == 2 or (isinstance(error, HTTPError) and error.code < 500 and error.code != 429):
                raise
            time.sleep(2 ** attempt)


def read_series(content, economy_codes):
    observations = {key: {} for key in SERIES}
    with ZipFile(io.BytesIO(content)) as archive:
        member = archive.getinfo('INTL.txt')
        if member.file_size > 250_000_000:
            raise ValueError('EIA bulk member exceeds its expected size')
        with archive.open(member) as records:
            for line in records:
                record = json.loads(line)
                match = SERIES_CODE.fullmatch(record.get('series_id', ''))
                if match is None:
                    continue
                product, code, unit = match.groups()
                key = (product, unit)
                if code not in economy_codes or key not in SERIES:
                    continue
                _, _, _, title, source_unit, _ = SERIES[key]
                if (record['geography'] != code or record['f'] != 'A' or record['units'] != source_unit
                        or not record['name'].startswith(title + ', ') or code in observations[key]):
                    raise ValueError(f'Unexpected EIA metadata for {record["series_id"]}')
                rows = {}
                for year, value in record['data']:
                    if not re.fullmatch(r'\d{4}', year) or int(year) in rows:
                        raise ValueError(f'Invalid EIA period {year!r} in {record["series_id"]}')
                    if type(value) in (int, float) and math.isfinite(value) and value >= 0:
                        rows[int(year)] = (value, '', '')
                    elif value in MISSING_NOTES:
                        rows[int(year)] = (None, '', MISSING_NOTES[value])
                    else:
                        raise ValueError(f'Invalid EIA observation {value!r} in {record["series_id"]}')
                observations[key][code] = rows
    return observations


def build_snapshot(published, economy_codes, observations):
    series = {}
    for key, (series_id, label, unit, title, _, description) in SERIES.items():
        countries = observations[key]
        numeric_years = [year for rows in countries.values() for year, row in rows.items() if row[0] is not None]
        if len(countries) < 150 or not numeric_years:
            raise ValueError(f'EIA coverage unexpectedly low for {title}')
        years = annual_window(max(numeric_years))
        series[series_id] = {
            'id': series_id,
            'topic': 'resources',
            'label': label,
            'unit': unit,
            'description': description,
            'indicator': f'EIA INTL.{key[0]}-{key[1]}.A',
            'frequency': '年度',
            'source': SOURCE,
            'sourceDownload': DOWNLOAD,
            'sourceOrganization': '美國能源資訊署（EIA）',
            'sourceNote': f'{title}。EIA 彙整各地資料與估算，發布檔未逐筆標示初值或修訂。',
            'databaseUpdatedAt': published,
            'resourceGroup': '能源資源',
            'data': {
                code: [[str(year), *countries.get(code, {}).get(year, (None, '', ''))] for year in years]
                for code in sorted(economy_codes)
            },
        }
    return {'databaseUpdatedAt': published, 'series': series}


def review_snapshot(snapshot, previous, economy_codes):
    if previous.get('databaseUpdatedAt', '') > snapshot['databaseUpdatedAt']:
        raise ValueError('EIA release date moved backwards')
    for series_id, series in snapshot['series'].items():
        data = series['data']
        timeline = next(iter(data.values()))
        years = {row[0] for row in timeline}
        old_series = previous.get('series', {}).get(series_id, {})
        revised = 0
        for code, old_rows in old_series.get('data', {}).items():
            if code not in economy_codes:
                continue
            new_data = {year: value for year, value, _, _ in data[code]}
            for year, old, _, _ in old_rows:
                if old is None or year < timeline[0][0]:
                    continue
                if year not in years or new_data[year] is None:
                    raise ValueError(f'EIA observation disappeared for {series_id}, {code}, {year}')
                revised += new_data[year] != old
        coverage = sum(any(row[1] is not None for row in rows) for rows in data.values())
        print(f'review: {series_id} {timeline[0][0]}–{timeline[-1][0]}, '
              f'{coverage} economies with observations, {revised} revised values')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated fossil-resource snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    economy_codes = {economy['code'] for economy in read_catalog()['economies']}
    previous = read_topic(TOPIC_FILE)
    content, published = download()
    snapshot = build_snapshot(published, economy_codes, read_series(content, economy_codes))
    review_snapshot(snapshot, previous, economy_codes)
    if snapshot == previous:
        print('EIA fossil-resource snapshot is up to date.')
    elif args.write:
        write_topic(TOPIC_FILE, snapshot)
        print('Wrote validated EIA fossil-resource snapshot.')
    else:
        print('EIA fossil-resource snapshot has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
