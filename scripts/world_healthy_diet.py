"""Refresh FAOSTAT healthy diet cost and unaffordability from its official bulk release."""

import argparse
import csv
from datetime import date
from io import BytesIO, TextIOWrapper
import json
import math
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zipfile import ZipFile

from world_development_sdg import area_mapping
from world_snapshot import read_catalog, read_topic, write_topic


CATALOG = 'https://bulks-faostat.fao.org/production/datasets_E.json'
TOPIC = 'development-fao-living'
SOURCE = 'https://data.fao.org/catalog/dataset/b8f254c0-40a0-4911-90e5-0208c60917dd'
SPECS = {
    '70040': ('healthy-diet-cost', '健康飲食每日成本', '國際元（購買力平價）／人／日',
              'Int$ (PPP) per person per day', '以國際元購買力平價表示的每人每日健康飲食最低成本；不是本地貨幣價格。'),
    '7005': ('healthy-diet-unaffordable', '無力負擔健康飲食的人口比例', '%', '%',
             '按當地收入分布及健康飲食成本估算無力負擔的人口比例。'),
}
FLAGS = {'E': 'FAO 估算', 'O': '缺數', 'Q': '未公開', 'L': '未收集'}


def download(url, limit):
    with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}), timeout=70) as response:
        if urlsplit(response.url).hostname != urlsplit(url).hostname:
            raise ValueError('FAO source redirected to another host')
        payload = response.read(limit + 1)
    if not 100 < len(payload) <= limit:
        raise ValueError('FAO download size outside reviewed range')
    return payload


def build(catalogue, archive, mapping, codes):
    datasets = catalogue.get('Datasets', {}).get('Dataset', [])
    matching = [item for item in datasets if item.get('DatasetCode') == 'CAHD']
    if len(matching) != 1:
        raise ValueError('FAOSTAT CAHD bulk catalog entry missing or duplicated')
    meta = matching[0]
    version, url = meta['DateUpdate'][:10], meta['FileLocation']
    if not re.fullmatch(r'20\d\d-\d\d-\d\d', version) or urlsplit(url).hostname != 'bulks-faostat.fao.org':
        raise ValueError('Unexpected FAOSTAT bulk release metadata')
    with ZipFile(BytesIO(archive)) as zipped:
        names = [name for name in zipped.namelist() if name.endswith('All_Data_(Normalized).csv')]
        if len(names) != 1:
            raise ValueError('FAOSTAT normalized data file missing')
        reader = csv.DictReader(TextIOWrapper(zipped.open(names[0]), encoding='utf-8-sig'))
        required = {'Area Code (M49)', 'Item Code', 'Element', 'Year', 'Release Code', 'Release', 'Unit', 'Value', 'Flag'}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError('FAOSTAT columns changed')
        points = {key: {} for key in SPECS}
        releases = set()
        for row in reader:
            key = row['Item Code']
            if key not in SPECS:
                continue
            if row['Element'] != 'Value' or row['Unit'] != SPECS[key][3]:
                raise ValueError(f'FAOSTAT definition changed: {key}')
            releases.add((row['Release Code'], row['Release']))
            m49 = row['Area Code (M49)'].lstrip("'")
            iso3 = mapping.get(str(int(m49))) if m49.isdecimal() else None
            if iso3 not in codes:
                continue
            year = row['Year']
            if not re.fullmatch(r'20\d\d', year) or row['Flag'] not in FLAGS:
                raise ValueError(f'Invalid FAOSTAT period or flag: {iso3}/{year}')
            raw = row['Value']
            value = float(raw) if raw else None
            if value is not None and (not math.isfinite(value) or value < 0 or (key == '7005' and value > 100)):
                raise ValueError(f'Invalid FAOSTAT value: {key}/{iso3}/{year}')
            if (row['Flag'] == 'E') != (value is not None):
                raise ValueError(f'Inconsistent FAOSTAT missing flag: {key}/{iso3}/{year}')
            economy = points[key].setdefault(iso3, {})
            if year in economy:
                raise ValueError(f'Duplicate FAOSTAT observation: {key}/{iso3}/{year}')
            economy[year] = [year, value, FLAGS[row['Flag']] + '（' + row['Flag'] + '）', '']
    if len(releases) != 1:
        raise ValueError('FAOSTAT rows mix releases')
    release_code, release_label = next(iter(releases))
    if not re.fullmatch(r'[0-9A-Z]{5,12}', release_code):
        raise ValueError('Unexpected FAOSTAT release code')
    series = {}
    for code, (key, label, unit, _, description) in SPECS.items():
        per_economy = points[code]
        if len(per_economy) < 100:
            raise ValueError(f'FAOSTAT {code} country coverage fell below 100')
        years = sorted({year for rows in per_economy.values() for year in rows})[-10:]
        data = {iso3: [rows.get(year, [year, None, '缺數', '']) for year in years]
                for iso3, rows in sorted(per_economy.items()) if any(year in rows for year in years)}
        series[key] = {
            'id': key, 'topic': 'living', 'indicator': code, 'label': label, 'unit': unit,
            'description': description, 'frequency': 'A', 'source': SOURCE, 'sourceDownload': url,
            'sourceOrganization': '聯合國糧農組織 FAOSTAT',
            'sourceNote': f'{release_label}（{release_code}）；各地收入及價格調查年份按原表，缺數不補值。',
            'sourceNoteLanguage': 'zh-Hant', 'databaseUpdatedAt': version, 'data': data,
        }
    return {'databaseUpdatedAt': version, 'releaseCode': release_code, 'sourceDownload': url, 'series': series}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {row['code'] for row in read_catalog()['economies']}
    meta = json.loads(download(CATALOG, 3_000_000))
    entries = [item for item in meta['Datasets']['Dataset'] if item.get('DatasetCode') == 'CAHD']
    if len(entries) != 1:
        raise ValueError('FAOSTAT CAHD catalog missing')
    url = entries[0]['FileLocation']
    if urlsplit(url).hostname != 'bulks-faostat.fao.org':
        raise ValueError('Unexpected FAOSTAT file host')
    result = build(meta, download(url, 5_000_000), area_mapping(codes), codes)
    previous = read_topic(TOPIC)
    if previous and result['databaseUpdatedAt'] < previous['databaseUpdatedAt']:
        raise ValueError('FAOSTAT release regressed')
    old = {key: previous.get(key) for key in result}
    changed = old != result
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **result})
    print(f'FAOSTAT healthy diet {result["releaseCode"]}: {len(result["series"])} series; changed={changed}')
    if changed:
        print('review: FAOSTAT 健康飲食成本及負擔率：核對新版國別覆蓋、單位與修訂。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        sys.exit(f'FAOSTAT refresh failed, preserving snapshot: {error}')
