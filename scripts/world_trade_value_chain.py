"""Refresh OECD TiVA export value-added shares for the global economy pages."""

import argparse
from collections import defaultdict
import csv
from datetime import date
import io
import json
import re
import sys
from xml.etree import ElementTree

from world_development_sdg import request
from world_snapshot import DATA_DIR, _write_js, annual_window, read_catalog, read_topic, write_topic


SNAPSHOT = 'development-value-chain'
CATALOGUE = DATA_DIR / 'development-value-chain-catalog.js'
CATALOGUE_PREFIX = 'export const valueChainIndicators = '
REST = 'https://sdmx.oecd.org/sti-public/rest/'
AGENCY = 'OECD.STI.PIE'
FLOW = 'DSD_TIVA_MAINSH@DF_MAINSH'
SOURCE = ('https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.STI.PIE'
          '&df%5Bds%5D=StiDisseminateFinalDMZ&df%5Bid%5D=DSD_TIVA_MAINSH%40DF_MAINSH')
METHOD = 'https://www.oecd.org/en/topics/sub-issues/trade-in-value-added.html'
ESTIMATED = 'OECD 投入產出模型估算'
FIELDS = {
    'DATAFLOW', 'MEASURE', 'REF_AREA', 'ACTIVITY', 'COUNTERPART_AREA',
    'UNIT_MEASURE', 'FREQ', 'TIME_PERIOD', 'OBS_VALUE', 'UNIT_MULT',
}


MEASURES = {
    'EXGR_DVA': (
        'tiva-domestic-value-added-export-share', '出口總額中的本地增加值比例',
        'Domestic value added share of gross exports',
        '全部行業、所有出口目的地。比例按增加值的生產地計算，涵蓋本地各產業的直接及間接貢獻。居民所得另由國民收入統計衡量。',
    ),
    'EXGR_FVA': (
        'tiva-foreign-value-added-export-share', '出口總額中的海外增加值比例',
        'Foreign value added share of gross exports',
        '全部行業、所有出口目的地。比例衡量出口所含境外生產的增加值，例如進口零件、原料和服務中的增加值。',
    ),
}


def latest_edition():
    structure = ElementTree.fromstring(request(f'{REST}dataflow/{AGENCY}/{FLOW}/latest'))
    flows = structure.findall('.//{*}Dataflow')
    if len(flows) != 1:
        raise ValueError('Unexpected number of OECD TiVA dataflows')
    flow = flows[0]
    version = flow.get('version', '')
    if (flow.get('agencyID') != AGENCY or flow.get('id') != FLOW
            or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', version)):
        raise ValueError('Unexpected OECD TiVA dataflow identity')
    name = next((item.text or '' for item in flow.findall('{*}Name')
                 if item.get('{http://www.w3.org/XML/1998/namespace}lang') == 'en'), '')
    edition = re.fullmatch(r'Trade in Value Added \(TiVA\) (20[0-9]{2}) edition: Principal Indicators, shares', name)
    if not edition:
        raise ValueError('Unexpected OECD TiVA edition title')
    return int(edition[1]), version, name


def data_url(version, measures):
    measures = '+'.join(measures)
    return (f'{REST}data/{AGENCY},{FLOW},{version}/{measures}.._T.W.PT_EXGR.A'
            '?startPeriod=1995&dimensionAtObservation=AllDimensions&format=csvfile')


def read_observations(version, edition, codes, checked):
    content = request(data_url(version, MEASURES)).decode('utf-8-sig')
    records = csv.DictReader(io.StringIO(content), strict=True)
    if set(records.fieldnames or []) != FIELDS or len(records.fieldnames) != len(FIELDS):
        raise ValueError('Unexpected OECD TiVA CSV fields')
    values = defaultdict(dict)
    for row in records:
        measure, code, period = row['MEASURE'], row['REF_AREA'], row['TIME_PERIOD']
        if (None in row or any(value is None for value in row.values())
                or row['DATAFLOW'] != f'{AGENCY}:{FLOW}({version})' or measure not in MEASURES
                or not re.fullmatch(r'[A-Z0-9_]+', code)
                or row['ACTIVITY'] != '_T' or row['COUNTERPART_AREA'] != 'W'
                or row['UNIT_MEASURE'] != 'PT_EXGR' or row['UNIT_MULT'] != '0' or row['FREQ'] != 'A'
                or not re.fullmatch(r'[0-9]{4}', period)
                or not 1995 <= int(period) < min(edition, checked.year)):
            raise ValueError(f'Unexpected OECD TiVA row identity: {measure}/{code}/{period}')
        if code not in codes:
            continue
        series = values[code, period]
        if measure in series:
            raise ValueError(f'Duplicate OECD TiVA observation: {measure}/{code}/{period}')
        value = float(row['OBS_VALUE']) if row['OBS_VALUE'].strip() else None
        if value is not None and not 0 <= value <= 100:
            raise ValueError(f'Invalid OECD TiVA export share: {measure}/{code}/{period}')
        series[measure] = value
    for (code, period), pair in values.items():
        domestic = pair.get('EXGR_DVA')
        foreign = pair.get('EXGR_FVA')
        if domestic is not None and foreign is not None and abs(domestic + foreign - 100) > 0.002:
            raise ValueError(f'OECD TiVA published shares do not balance: {code}/{period}')
    return values


def build_snapshot(edition, version, title, checked, observation_date, codes):
    values = read_observations(version, edition, codes, checked)
    series = {}
    for measure, (series_id, label, definition, description) in MEASURES.items():
        years = [int(period) for (_, period), shares in values.items() if shares.get(measure) is not None]
        if not years or max(years) < 2004:
            raise ValueError(f'Missing OECD TiVA observation window: {measure}')
        periods = [str(year) for year in annual_window(max(years))]
        data = {}
        for code in sorted(codes):
            rows = []
            for period in periods:
                value = values.get((code, period), {}).get(measure)
                rows.append([period, value, ESTIMATED if value is not None else '', ''])
            data[code] = rows
        series[series_id] = {
            'id': series_id, 'topic': 'development', 'provider': 'OECD',
            'label': label, 'unit': '%', 'description': description, 'frequency': '年度',
            'indicator': f'{measure} · _T · W · PT_EXGR',
            'source': SOURCE, 'sourceDownload': data_url(version, [measure]), 'methodology': METHOD,
            'sourceOrganization': f'OECD TiVA {edition} 版',
            'sourceNote': (f'OECD ({edition}), {title} (dataset), SDMX {version}, '
                           f'accessed on {observation_date}. {definition}. '
                           'Estimates are based on OECD inter-country input-output tables.'),
            'databaseUpdatedAt': observation_date, 'sourceVersionLabel': '快照核對日',
            'data': data,
        }
    return {'databaseUpdatedAt': observation_date, 'edition': edition, 'dataflowVersion': version, 'series': series}


def review(snapshot, previous):
    for series_id, series in snapshot['series'].items():
        data = series['data']
        timeline = next(iter(data.values()))
        first_year, last_year = timeline[0][0], timeline[-1][0]
        old_data = previous.get('series', {}).get(series_id, {}).get('data', {})
        coverage = sum(any(row[1] is not None for row in rows) for rows in data.values())
        if coverage < 60:
            raise ValueError(f'Unexpected OECD TiVA economy coverage for {series_id}: {coverage}')
        added = revised = 0
        for code, rows in data.items():
            old = {row[0]: row[1:] for row in old_data.get(code, []) if row[1] is not None}
            new = {row[0]: row[1:] for row in rows if row[1] is not None}
            for period, value in old.items():
                if period < first_year:
                    continue
                if period not in new:
                    raise ValueError(f'OECD TiVA observation disappeared: {series_id}/{code}/{period}')
                revised += value != new[period]
            added += len(new.keys() - old.keys())
        latest_coverage = sum(rows[-1][1] is not None for rows in data.values())
        print(f'review: {series_id} {first_year}–{last_year}; economies={coverage}; '
              f'latest-year coverage={latest_coverage}; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated data and comparison catalogue.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    codes = {item['code'] for item in read_catalog()['economies']}
    previous = read_topic(SNAPSHOT)
    checked = date.today()
    edition, version, title = latest_edition()
    if edition > checked.year or edition < previous.get('edition', 0):
        raise ValueError('Unexpected OECD TiVA edition chronology')
    if edition == previous.get('edition') and tuple(map(int, version.split('.'))) < tuple(
            map(int, previous['dataflowVersion'].split('.'))):
        raise ValueError('OECD TiVA dataflow version moved backwards')
    observation_date = previous.get('databaseUpdatedAt', checked.isoformat())
    snapshot = build_snapshot(edition, version, title, checked, observation_date, codes)
    review(snapshot, previous)
    changed = snapshot != previous
    if changed:
        new_date = checked.isoformat()
        snapshot['databaseUpdatedAt'] = new_date
        for series in snapshot['series'].values():
            series['databaseUpdatedAt'] = new_date
            series['sourceNote'] = series['sourceNote'].replace(f'accessed on {observation_date}', f'accessed on {new_date}')
    print(f'OECD TiVA edition={edition}; SDMX version={version}')
    indicators = [
        {**{key: item[key] for key in ('id', 'label', 'unit', 'topic')}, 'snapshot': SNAPSHOT, 'provider': 'OECD'}
        for item in snapshot['series'].values()
    ]
    expected = CATALOGUE_PREFIX + json.dumps(indicators, ensure_ascii=False, allow_nan=False, indent=2) + ';\n'
    catalogue_changed = not CATALOGUE.exists() or CATALOGUE.read_text(encoding='utf-8') != expected
    if not changed and not catalogue_changed:
        print('OECD TiVA value-chain snapshot and catalogue are up to date.')
    elif args.write:
        if changed:
            write_topic(SNAPSHOT, snapshot)
        if catalogue_changed:
            _write_js(CATALOGUE, CATALOGUE_PREFIX, indicators, indent=2)
        print('Wrote validated OECD TiVA value-chain snapshot and catalogue.')
    else:
        print('OECD TiVA value-chain data has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
