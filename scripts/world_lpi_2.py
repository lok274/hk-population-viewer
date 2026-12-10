"""Refresh six core LPI 2.0 indicators from the World Bank Data360 CSV."""

import argparse
import csv
from datetime import date
from hashlib import sha256
from io import StringIO
import math
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from world_snapshot import read_catalog, read_topic, write_topic


URL = 'https://data360files.worldbank.org/data360-data/data/WB_LPI_20/WB_LPI_20_WIDEF.csv'
METHODOLOGY = 'https://lpi.worldbank.org/en/about/methodology'
TOPIC = 'development-lpi-logistics'
# Code, CSV metric, CSV unit, label, display unit, meaning.
SPECS = [
    ('AV_PRTN', '_Z', 'PRTN', '直達航空貨運夥伴經濟體', '個', '可透過直達航空貨運連接的經濟體數目。'),
    ('AV_DT', 'MD', 'D', '航空進口停留時間（中位數）', '日', '貨物在進口機場可提取至清關離開機場的時間。'),
    ('CT_MC', '_Z', 'PRTN', '直達海運夥伴經濟體', '個', '可透過直達定期貨櫃船服務連接的經濟體數目。'),
    ('CT_DT_M', 'MD', 'D', '貨櫃進口港口停留時間（中位數）', '日', '進口貨櫃卸船後至離開港口的時間。'),
    ('PC_B2B', '_Z', 'PRTN', '企業間郵遞夥伴經濟體', '個', '可透過企業間國際郵遞直接連接的經濟體數目。'),
    ('PO_B2B', 'MD', 'D', '企業間郵件本地派遞時間（中位數）', '日', '企業間郵件到達進口國交換局後至首次嘗試或完成派遞的時間。'),
]


def download():
    with urlopen(Request(URL, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}), timeout=60) as response:
        if urlsplit(response.url).hostname != 'data360files.worldbank.org':
            raise ValueError('LPI 2.0 CSV redirected outside the World Bank host')
        payload = response.read(8 * 1024 * 1024 + 1)
    if not 1_000_000 < len(payload) <= 8 * 1024 * 1024:
        raise ValueError('LPI 2.0 CSV size is outside the reviewed range')
    return payload


def build(payload, codes):
    reader = csv.DictReader(StringIO(payload.decode('utf-8-sig')), strict=True)
    required = {'REF_AREA', 'INDICATOR', 'METRIC', 'UNIT_MEASURE', 'FREQ', 'OBS_STATUS', 'DATABASE_ID', 'INDICATOR_LABEL', 'METRIC_LABEL'}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise ValueError('LPI 2.0 CSV columns changed')
    years = sorted(name for name in reader.fieldnames if re.fullmatch(r'20\d{2}', name))
    if years[:2] != ['2023', '2024']:
        raise ValueError('LPI 2.0 published years changed unexpectedly')
    specs = {row[0]: row for row in SPECS}
    observations = {code: {} for code in specs}
    seen = set()
    for row in reader:
        indicator = row['INDICATOR']
        if indicator not in specs or row['METRIC'] != specs[indicator][1]:
            continue
        code = row['REF_AREA']
        if code not in codes:
            continue
        if (indicator, code) in seen:
            raise ValueError(f'Duplicate LPI 2.0 row: {indicator}/{code}')
        seen.add((indicator, code))
        if (row['UNIT_MEASURE'] != specs[indicator][2] or row['FREQ'] != 'A'
                or row['OBS_STATUS'] != 'A' or row['DATABASE_ID'] != 'WB_LPI_20'
                or row['METRIC_LABEL'] != ('Median' if specs[indicator][1] == 'MD' else 'Not Applicable')):
            raise ValueError(f'LPI 2.0 series definition changed: {indicator}/{code}')
        points = []
        for year in years:
            raw = row[year]
            value = float(raw) if raw else None
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError(f'Invalid LPI 2.0 value: {indicator}/{code}/{year}')
            points.append([year, value, '正常值' if value is not None else '缺數', ''])
        observations[indicator][code] = points
    if any(len(rows) < 100 for rows in observations.values()):
        raise ValueError('LPI 2.0 core indicator coverage is incomplete')
    series = {}
    for indicator, metric, _, label, unit, description in SPECS:
        key = 'lpi2-' + indicator.lower().replace('_', '-')
        series[key] = {
            'id': key, 'topic': 'logistics', 'indicator': indicator + '/' + metric,
            'label': label, 'unit': unit, 'description': description,
            'frequency': 'A', 'source': 'https://lpi.worldbank.org/en/indicator/' + indicator,
            'sourceDownload': URL,
            'methodology': METHODOLOGY, 'sourceOrganization': '世界銀行 LPI 2.0',
            'sourceNote': 'LPI 2.0 依實際貨運及郵遞追蹤資料編製。時間採中位數；不能與截至 2023 年的舊版主觀調查評分接成同一系列。', 'sourceNoteLanguage': 'zh-Hant',
            'databaseUpdatedAt': 'Data360 LPI 2.0', 'data': observations[indicator],
        }
    return {'databaseUpdatedAt': 'Data360 LPI 2.0', 'source': URL,
            'sourceHash': sha256(payload).hexdigest(), 'series': series}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {entry['code'] for entry in read_catalog()['economies']}
    previous = read_topic(TOPIC)
    candidate = build(download(), codes)
    if previous:
        for key, item in previous['series'].items():
            incoming = candidate['series'][key]['data']
            for code, rows in item['data'].items():
                new_rows = {row[0]: row[1] for row in incoming.get(code, [])}
                if any(row[1] is not None and new_rows.get(row[0]) is None for row in rows):
                    raise ValueError(f'Published LPI 2.0 value disappeared: {key}/{code}')
    old = {key: previous.get(key) for key in candidate}
    changed = old != candidate
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **candidate})
    print(f'LPI 2.0: {len(candidate["series"])} core series; changed={changed}')
    if changed:
        print('review: 世界銀行 LPI 2.0：核對六項核心指標的 2023／2024 數值與修訂。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        sys.exit(f'LPI 2.0 refresh failed, preserving snapshot: {error}')
