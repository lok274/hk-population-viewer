"""Refresh UNCTADstat country-level merchandise export concentration."""

import argparse
from collections import defaultdict
import csv
from datetime import date
import io
import json
import math
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

from world_development_sdg import request
from world_m49 import area_mapping
from world_snapshot import DATA_DIR, _write_js, annual_window, read_catalog, read_topic, write_topic


TOPIC = 'development-trade-exposure'
CATALOGUE = DATA_DIR / (TOPIC + '-catalog.js')
PREFIX = 'export const tradeExposureIndicators = '
BROWSER = 'https://unctadstat.unctad.org/datacentre/dataviewer/US.'
BULK = 'https://unctadstat-api.unctad.org/bulkdownload/US.'
INSIGHTS = 'https://unctadstat.unctad.org/insights/theme/229'
HEADERS = ('Year', 'Economy', 'Economy Label', 'Flow', 'Flow Label')
PRODUCT = {
    'file': 'ConcentDiversIndices',
    'id': 'unctad-export-product-concentration',
    'label': '商品出口集中度（按產品）',
    'unit': '指數（0–1）',
    'column': 'Concentration Index',
    'headers': HEADERS + (
        'Number of products', 'Number of products Footnote', 'Number of products Missing value',
        'Concentration Index', 'Concentration Index Footnote', 'Concentration Index Missing value',
        'Diversification Index', 'Diversification Index Footnote', 'Diversification Index Missing value',
    ),
    'note': 'UNCTADstat standard export product concentration index, all merchandise, SITC Rev. 3 three-digit products, CC BY 3.0 IGO.',
    'description': '按商品類別量度出口有幾集中。愈接近 1，出口愈集中於少數類別；愈接近 0，分布愈平均。',
}
DESTINATION = {
    'file': 'MerchTheilIndices',
    'id': 'unctad-export-destination-concentration',
    'label': '商品出口目的地集中度（按產品）',
    'unit': 'Theil 指數',
    'column': 'Index',
    'headers': HEADERS + ('Series', 'Series Label', 'Index', 'Index Footnote', 'Index Missing value'),
    'note': 'UNCTADstat market (per product) concentration Theil index, export flow 02 / series 1414, CC BY 3.0 IGO.',
    'description': '在每一種商品內量度出口分布於多少市場，再按產品出口權重綜合。數值愈高，出口目的地愈集中。使用 Theil 指數尺度。',
}
REPORTS = (PRODUCT, DESTINATION)


def download_csv(filename):
    url = f'{BULK}{filename}/US_{filename}'
    data = request(url)
    if len(data) > 3_000_000 or not data.startswith(bytes.fromhex('377abcaf271c')):
        raise ValueError(f'{filename}: expected an official UNCTAD 7z archive')
    member = f'US_{filename}.csv'
    with TemporaryDirectory() as folder:
        archive = Path(folder) / (member + '.7z')
        archive.write_bytes(data)
        seven_zip = shutil.which('7z') or shutil.which('7zz')
        command = ([seven_zip, 'x', '-so', str(archive), member] if seven_zip else
                   ['tar', '-xOf', str(archive), member])
        result = subprocess.run(command, capture_output=True, check=True, timeout=30)
    if not result.stdout or len(result.stdout) > 12_000_000:
        raise ValueError(f'{filename}: invalid extracted UNCTAD data size')
    return result.stdout.decode('utf-8-sig')


def read_series(report, areas, codes, today, version):
    filename = report['file']
    csv_rows = csv.DictReader(io.StringIO(download_csv(filename), newline=''), strict=True)
    if tuple(csv_rows.fieldnames or []) != report['headers']:
        raise ValueError(f'{filename}: unexpected UNCTAD CSV columns')
    matched = defaultdict(dict)
    column = report['column']
    for row in csv_rows:
        if None in row or None in row.values():
            raise ValueError(f'{filename}: invalid UNCTAD CSV row')
        if row['Flow'] != '02':
            continue
        if row['Flow Label'] != 'Exports':
            raise ValueError(f'{filename}: unexpected UNCTAD export flow name')
        if report is DESTINATION:
            if row['Series'] != '1414':
                continue
            if row['Series Label'] != 'Market (per product) concentration Theil index':
                raise ValueError(f'{filename}: unexpected UNCTAD market concentration series')
        area = row['Economy']
        if not re.fullmatch(r'[0-9]{3}', area):
            continue
        code = areas.get(str(int(area)))
        if code is None:
            continue
        period = row['Year']
        if not re.fullmatch(r'[0-9]{4}', period) or not 1995 <= int(period) <= today.year or period in matched[code]:
            raise ValueError(f'{filename}: invalid or duplicate observation {code}/{period}')
        raw = row[column]
        footnote = row[column + ' Footnote']
        missing = row[column + ' Missing value']
        status = '估算' if 'Estimated' in footnote else ''
        number = float(raw) if raw else None
        if number is not None and (missing or not math.isfinite(number) or number < 0 or (report is PRODUCT and number > 1)):
            raise ValueError(f'{filename}: invalid index for {code}/{period}')
        matched[code][period] = [period, number, status, ' '.join(filter(None, [footnote, missing]))]
    observed = {code: [int(year) for year, point in points.items() if point[1] is not None]
                for code, points in matched.items()}
    if sum(bool(years) for years in observed.values()) < 100:
        raise ValueError(f'{filename}: unexpected loss of country coverage')
    latest = max(year for years in observed.values() for year in years)
    periods = [str(year) for year in annual_window(latest)]
    values = {code: [matched[code].get(year, [year, None, '', '']) for year in periods]
              for code in sorted(codes)}
    source = BROWSER + filename
    return ({
        'id': report['id'], 'topic': 'development', 'provider': 'UNCTAD',
        'label': report['label'], 'unit': report['unit'], 'description': report['description'],
        'indicator': f'UNCTADstat US.{filename}', 'frequency': '年度',
        'source': source, 'sourceDownload': f'{BULK}{filename}/US_{filename}', 'methodology': INSIGHTS,
        'sourceOrganization': '聯合國貿易和發展會議資料中心（UNCTADstat）',
        'sourceNote': report['note'], 'databaseUpdatedAt': version, 'sourceVersionLabel': '快照核對日',
        'data': values,
    }, periods)


def check_revision(old, incoming, periods):
    def observations(series):
        return {(code, row[0]): row[1:] for code, rows in series.get('data', {}).items()
                for row in rows if row[0] >= periods[0] and row[1] is not None}

    previous, current = observations(old), observations(incoming)
    if previous.keys() - current.keys():
        code, year = min(previous.keys() - current.keys())
        raise ValueError(f'{incoming["id"]}: published observation disappeared {code}/{year}')
    added = len(current.keys() - previous.keys())
    revised = sum(previous[key] != current[key] for key in previous.keys() & current.keys())
    latest_coverage = sum(year == periods[-1] for _, year in current)
    print(f"review: {incoming['label']} {periods[0]}–{periods[-1]}; "
          f"latest-year coverage={latest_coverage}; added={added}; revised={revised}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    today = date.today()
    codes = {row['code'] for row in read_catalog()['economies']}
    areas = area_mapping(codes)
    previous = read_topic(TOPIC)
    version = previous.get('databaseUpdatedAt', today.isoformat())
    if version > today.isoformat():
        raise ValueError('UNCTAD check date moved backwards')
    entries = {}
    for report in REPORTS:
        entry, periods = read_series(report, areas, codes, today, version)
        check_revision(previous.get('series', {}).get(entry['id'], {}), entry, periods)
        entries[entry['id']] = entry
    snapshot = {'databaseUpdatedAt': version, 'series': entries}
    changed = snapshot != previous
    if changed:
        snapshot['databaseUpdatedAt'] = today.isoformat()
        for entry in entries.values():
            entry['databaseUpdatedAt'] = today.isoformat()
    public_fields = ('id', 'label', 'unit', 'topic', 'provider')
    indicators = [{**{key: value[key] for key in public_fields}, 'snapshot': TOPIC}
                  for value in entries.values()]
    catalogue = PREFIX + json.dumps(indicators, ensure_ascii=False, allow_nan=False, indent=2) + ';\n'
    current_catalogue = CATALOGUE.read_text(encoding='utf-8') if CATALOGUE.exists() else ''
    catalogue_changed = catalogue != current_catalogue
    if not changed and not catalogue_changed:
        print('UNCTADstat trade exposure snapshot and catalogue are up to date.')
    elif args.write:
        if changed:
            write_topic(TOPIC, snapshot)
        if catalogue_changed:
            _write_js(CATALOGUE, PREFIX, indicators, indent=2)
        print('Wrote validated UNCTADstat trade exposure snapshots.')
    else:
        print('UNCTADstat trade exposure has changes. Run with --write to save.')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
