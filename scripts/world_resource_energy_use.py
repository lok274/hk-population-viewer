"""Refresh published UNdata oil, gas and electricity-use observations."""

import argparse
from collections import defaultdict
import csv
from datetime import date
import io
import json
import math
import re
import sys

from world_development_sdg import request
from world_m49 import area_mapping
from world_snapshot import DATA_DIR, _write_js, annual_window, read_catalog, read_topic, write_topic


SNAPSHOT = 'resource-energy-use'
CATALOGUE = DATA_DIR / 'resource-energy-use-catalog.js'
CATALOGUE_PREFIX = 'export const resourceEnergyIndicators = '
API = 'https://data.un.org/WS/rest/data/UNSD,DF_UNDATA_ENERGY/'
SOURCE = 'https://unstats.un.org/unsd/energystats/api/'
METHOD = 'https://unstats.un.org/unsd/energystats/methodology/ires/'
STATUS = {'A': '實際值（A）', 'E': '估算值（E）'}
FIELDS = {
    'DATAFLOW', 'FREQ', 'REF_AREA', 'COMMODITY', 'TRANSACTION', 'TIME_PERIOD',
    'OBS_VALUE', 'UNIT_MULT', 'UNIT_MEASURE', 'OBS_STATUS', 'CONVERSION_FACTOR',
}
# Commodity groups retain the SDMX unit and multiplier without conversion.
COMMODITIES = {
    '4100': ('oil-use', 'Conventional crude oil', 'TN', '3', '千公噸', {
        '01': ('unsd-crude-oil-production', '常規原油產量', 'Production',
               '聯合國統計口徑的常規原油產量。與能源資訊署含油氣田凝析油的原油系列範圍有別。'),
        '03': ('unsd-crude-oil-imports', '常規原油進口', 'Imports',
               '由境外輸入的常規原油。'),
        '04': ('unsd-crude-oil-exports', '常規原油出口', 'Exports',
               '運往境外的常規原油。煉製後的石油產品另有統計。'),
        '086': ('unsd-crude-oil-refining', '煉油投入的常規原油', 'Transformation in oil refineries',
                '煉油廠實際投入加工的常規原油重量。原油可來自本地生產、進口或庫存。'),
    }),
    '3000': ('gas-use', 'Natural Gas (including LNG)', 'TJ', '0', '太焦耳', {
        '01': ('unsd-natural-gas-production', '天然氣生產', 'Production',
               '以能量表示的天然氣生產量，採聯合國統計範圍。'),
        '03': ('unsd-natural-gas-imports', '天然氣進口', 'Imports',
               '從境外輸入的天然氣能量，涵蓋液化天然氣。'),
        '04': ('unsd-natural-gas-exports', '天然氣出口', 'Exports',
               '運往境外的天然氣能量，涵蓋液化天然氣。'),
        '088': ('unsd-natural-gas-power-and-heat', '發電及供熱投入的天然氣',
                'Transformation in electricity, CHP and heat plants',
                '發電廠、熱電聯產及供熱設施用作轉換的天然氣。數值度量投入的天然氣能量。'),
        '121': ('unsd-natural-gas-industry', '工業終端天然氣用量',
                'Consumption by manufacturing, construction and non-fuel industry',
                '製造、建造及非燃料工業直接作能源使用的天然氣。'),
        '1231': ('unsd-natural-gas-households', '住戶終端天然氣用量', 'Consumption by households',
                 '住戶直接使用的天然氣；統計口徑以聯合國能源統計為準。'),
    }),
    '7000': ('electricity-use', 'Total Electricity', 'GWHR', '0', '吉瓦時', {
        '121': ('unsd-electricity-industry', '工業用電',
                'Consumption by manufacturing, construction and non-fuel industry',
                '製造、建造及非燃料工業終端用電。'),
        '122': ('unsd-electricity-transport', '運輸用電', 'Consumption by transport',
                '運輸行業使用的電力能量，例如電氣化鐵路。'),
        '1231': ('unsd-electricity-households', '住戶用電', 'Consumption by households',
                 '住戶終端用電。'),
        '1235': ('unsd-electricity-commerce', '商業及公共服務用電',
                 'Consumption by commerce and public services',
                 '商業及公共服務終端用電。'),
    }),
}


def data_url(commodity, flows, start=1990):
    transactions = '+'.join(flows)
    return f'{API}A..{commodity}.{transactions}/?startPeriod={start}&format=csv'


def observations(commodity, flows, expected_unit, areas, date_checked):
    text = request(data_url(commodity, flows)).decode('utf-8-sig')
    records = csv.DictReader(io.StringIO(text), strict=True)
    if set(records.fieldnames or []) != FIELDS or len(records.fieldnames) != len(FIELDS):
        raise ValueError(f'Unexpected UNdata CSV fields for {commodity}')
    versions = set()
    observations_by_flow = {flow: defaultdict(dict) for flow in flows}
    for row in records:
        flow = row['TRANSACTION']
        reference_area = row['REF_AREA']
        period = row['TIME_PERIOD']
        if (None in row or any(value is None for value in row.values())
                or row['COMMODITY'] != commodity or row['FREQ'] != 'A' or flow not in flows
                or not re.fullmatch(r'[0-9]{3}', reference_area)
                or not re.fullmatch(r'[0-9]{4}', period) or not 1990 <= int(period) < date_checked.year
                or not re.fullmatch(r'UNSD:DF_UNDATA_ENERGY\([0-9]+(?:\.[0-9]+)*\)', row['DATAFLOW'])):
            raise ValueError(f'Unexpected UNdata identity or period: {commodity}/{flow}/{reference_area}/{period}')
        versions.add(row['DATAFLOW'])
        code = areas.get(str(int(reference_area)))
        if code is None:
            continue
        rows = observations_by_flow[flow][code]
        status, value = row['OBS_STATUS'], row['OBS_VALUE']
        if (period in rows or (row['UNIT_MEASURE'], row['UNIT_MULT']) != expected_unit
                or status not in STATUS and (status or value.strip())):
            raise ValueError(f'Unexpected UNdata row: {commodity}/{flow}/{code}/{period}')
        number = float(value) if value.strip() else None
        if number is not None and (not math.isfinite(number) or number < 0):
            raise ValueError(f'Invalid UNdata value: {commodity}/{flow}/{code}/{period}')
        note = 'UNdata 未提供可用數值。' if number is None else ''
        rows[period] = [period, number, STATUS.get(status, ''), note]
    if len(versions) != 1:
        raise ValueError(f'Missing or mixed UNdata dataflow versions for {commodity}')
    return observations_by_flow, versions.pop()


def build_snapshot(codes, areas, date_checked, version_date):
    series = {}
    dataflows = set()
    for commodity, (group, product, unit, multiplier, unit_label, flows) in COMMODITIES.items():
        observations_by_flow, dataflow = observations(commodity, flows, (unit, multiplier), areas, date_checked)
        dataflows.add(dataflow)
        for flow, (series_id, label, english_flow, description) in flows.items():
            countries = observations_by_flow[flow]
            latest = max((int(year) for country in countries.values() for year, row in country.items()
                          if row[1] is not None), default=0)
            if latest < 1999:
                raise ValueError(f'UNdata has no usable observation window for {series_id}')
            periods = [str(year) for year in annual_window(latest)]
            series[series_id] = {
                'id': series_id, 'topic': 'resources', 'resourceGroup': group, 'provider': 'UNSD',
                'label': label, 'unit': unit_label, 'description': description, 'frequency': '年度',
                'indicator': f'UNSD {commodity} / {flow}',
                'source': SOURCE, 'sourceDownload': data_url(commodity, [flow]), 'methodology': METHOD,
                'sourceOrganization': 'UNdata／聯合國統計司能源統計',
                'sourceNote': f'{product} — {english_flow} (UNdata, {dataflow})',
                'databaseUpdatedAt': version_date, 'sourceVersionLabel': '快照核對日',
                'data': {
                    code: [countries.get(code, {}).get(year, [year, None, '', '']) for year in periods]
                    for code in sorted(codes)
                },
            }
    if len(dataflows) != 1:
        raise ValueError('UNdata dataflow version changed between commodity downloads')
    return {'databaseUpdatedAt': version_date, 'series': series}


def review_snapshot(snapshot, previous):
    for series_id, series in snapshot['series'].items():
        data = series['data']
        timeline = next(iter(data.values()))
        first_year, last_year = timeline[0][0], timeline[-1][0]
        old_data = previous.get('series', {}).get(series_id, {}).get('data', {})
        added = revised = 0
        for code, rows in data.items():
            old_observations = {row[0]: row[1:] for row in old_data.get(code, []) if row[1] is not None}
            new_observations = {row[0]: row[1:] for row in rows if row[1] is not None}
            for year, old_observation in old_observations.items():
                if year < first_year:
                    continue
                if year not in new_observations:
                    raise ValueError(f'UNdata observation disappeared for {series_id}/{code}/{year}')
                revised += new_observations[year] != old_observation
            added += len(new_observations.keys() - old_observations.keys())
        coverage = sum(any(row[1] is not None for row in rows) for rows in data.values())
        latest_coverage = sum(rows[-1][1] is not None for rows in data.values())
        print(f'review: {series_id} {first_year}–{last_year}; economies={coverage}; '
              f'latest-year coverage={latest_coverage}; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated energy-use data and catalogue.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    codes = {entry['code'] for entry in read_catalog()['economies']}
    previous = read_topic(SNAPSHOT)
    checked = date.today()
    version_date = previous.get('databaseUpdatedAt', checked.isoformat())
    if version_date > checked.isoformat():
        raise ValueError('UNdata snapshot check date moved backwards')
    snapshot = build_snapshot(codes, area_mapping(codes), checked, version_date)
    review_snapshot(snapshot, previous)
    changed = snapshot != previous
    if changed:
        snapshot['databaseUpdatedAt'] = checked.isoformat()
        for series in snapshot['series'].values():
            series['databaseUpdatedAt'] = checked.isoformat()

    indicators = [
        {**{key: item[key] for key in ('id', 'label', 'unit', 'topic')}, 'snapshot': SNAPSHOT, 'provider': 'UNSD'}
        for item in snapshot['series'].values()
    ]
    expected_catalogue = CATALOGUE_PREFIX + json.dumps(indicators, ensure_ascii=False, allow_nan=False, indent=2) + ';\n'
    current_catalogue = CATALOGUE.read_text(encoding='utf-8') if CATALOGUE.exists() else ''
    catalogue_changed = current_catalogue != expected_catalogue
    if not changed and not catalogue_changed:
        print('UNdata natural-resource use snapshot and catalogue are up to date.')
    elif args.write:
        if changed:
            write_topic(SNAPSHOT, snapshot)
        if catalogue_changed:
            _write_js(CATALOGUE, CATALOGUE_PREFIX, indicators, indent=2)
        print('Wrote validated UNdata natural-resource use snapshot and catalogue.')
    else:
        print('UNdata natural-resource use has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
