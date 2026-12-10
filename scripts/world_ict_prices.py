"""Refresh ITU fixed and mobile broadband affordability from its official workbook."""

import argparse
from datetime import date
from io import BytesIO
import math
import re
import sys
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_snapshot import read_catalog, read_topic, write_topic


SOURCE = 'https://www.itu.int/en/ITU-D/Statistics/Pages/ICTprices/default.aspx'
TOPIC = 'development-itu-technology'
SPECS = {
    'i154_FBB5_GNI': ('fixed-broadband-affordability', '固定寬頻 5GB 套餐價格', 2018, None),
    'i271mb_2GB_GNI': ('mobile-broadband-2gb-affordability', '流動數據 2GB 套餐價格', 2021, 2024),
    'i271mb_5GB_GNI': ('mobile-broadband-5gb-affordability', '流動數據 5GB 套餐價格', 2025, None),
}


def download(url, limit):
    with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}), timeout=70) as response:
        if urlsplit(response.url).hostname != 'www.itu.int':
            raise ValueError('ITU workbook redirected outside official host')
        payload = response.read(limit + 1)
    if not 100 < len(payload) <= limit:
        raise ValueError('ITU workbook download size changed')
    return payload


def latest_workbook():
    html = download(SOURCE, 2_000_000).decode('utf-8', 'ignore')
    matches = re.findall(r'(/en/ITU-D/Statistics/Documents/ICT_Prices/ITU_ICTPriceBaskets_2008-(20\d\d)\.xlsx)', html)
    if not matches:
        raise ValueError('ITU official price workbook link missing')
    path, edition = max(matches, key=lambda entry: int(entry[1]))
    if not 2025 <= int(edition) <= date.today().year:
        raise ValueError('ITU workbook edition outside expected years')
    return urljoin(SOURCE, path), int(edition)


def build(payload, codes, url, edition):
    workbook = load_workbook(BytesIO(payload), read_only=True, data_only=True)
    sheet_name = f'economies_2008-{edition}'
    if sheet_name not in workbook:
        raise ValueError('ITU economy worksheet changed')
    rows = workbook[sheet_name].iter_rows(values_only=True)
    header = next(rows)
    if header[:5] != ('IsoCode', 'Economy', 'Code', 'Basket name', 'Unit'):
        raise ValueError('ITU workbook headings changed')
    years = {year: index for index, year in enumerate(header) if type(year) is int and 2008 <= year <= edition}
    if set(years) != set(range(2008, edition + 1)):
        raise ValueError('ITU workbook year columns changed')
    data = {code: {} for code in SPECS}
    seen = set()
    for row in rows:
        if row[2] not in SPECS or row[0] not in codes:
            continue
        iso3, metric = row[0], row[2]
        if not re.fullmatch(r'[A-Z]{3}', iso3) or row[4] != 'GNIpc':
            raise ValueError(f'ITU code or unit changed: {iso3}/{metric}')
        if (metric, iso3) in seen:
            raise ValueError(f'Duplicate ITU economy: {iso3}/{metric}')
        seen.add((metric, iso3))
        first, last = SPECS[metric][2:]
        last = last or edition
        points = []
        for year in range(first, last + 1):
            raw = row[years[year]]
            if raw in ('NA', None, ''):
                value = None
            elif isinstance(raw, (float, int)) and not isinstance(raw, bool):
                value = float(raw)
            else:
                raise ValueError(f'Unexpected ITU cell: {iso3}/{metric}/{year}')
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError(f'Invalid ITU value: {iso3}/{metric}/{year}')
            points.append([str(year), value, 'ITU 公布值' if value is not None else '缺數', ''])
        if any(point[1] is not None for point in points):
            data[metric][iso3] = points
    if any(len(country_rows) < 80 for country_rows in data.values()):
        raise ValueError('ITU official basket country coverage fell below 80')
    series = {}
    for code, (key, label, first, last) in SPECS.items():
        last = last or edition
        series[key] = {
            'id': key, 'topic': 'technology', 'indicator': code, 'label': label,
            'unit': '每月人均國民總收入的 %', 'frequency': 'A',
            'description': 'ITU 價格籃子佔每月人均國民總收入的百分比；不是住戶實際帳單。',
            'source': SOURCE, 'sourceDownload': url, 'sourceOrganization': '國際電信聯盟（ITU）',
            'sourceNote': f'{first}–{last} 年價格籃子；2025 年流動數據籃子由 2GB 改為 5GB，兩個系列不可接成一條走勢。',
            'sourceNoteLanguage': 'zh-Hant', 'databaseUpdatedAt': f'ITU ICT Price Basket 2008–{edition}',
            'data': data[code],
        }
    return {'databaseUpdatedAt': f'ITU ICT Price Basket 2008–{edition}', 'sourceDownload': url, 'series': series}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {row['code'] for row in read_catalog()['economies']}
    url, edition = latest_workbook()
    result = build(download(url, 5_000_000), codes, url, edition)
    old = read_topic(TOPIC)
    if old and result['databaseUpdatedAt'] < old['databaseUpdatedAt']:
        raise ValueError('ITU workbook edition regressed')
    changed = {key: old.get(key) for key in result} != result
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **result})
    print(f'ITU prices: {len(result["series"])} series; changed={changed}')
    if changed:
        print('review: ITU 寬頻價格：核對各地 5GB 固網、2GB 及 5GB 流動價格和籃子版本。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'ITU price refresh failed, preserving snapshot: {error}')
