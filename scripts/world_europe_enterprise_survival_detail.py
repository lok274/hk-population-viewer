"""Refresh Eurostat enterprise survival by NACE industry for European economies."""

import argparse
from collections import defaultdict
import json
import math
import re
import sys
from urllib.parse import urlencode

from world_development_sdg import request
from world_enterprise_dynamics import (
    API, DIMENSIONS, METHOD, SOURCE, geography_mapping, observation_row,
    ordered_codes, release_timestamp,
)
from world_snapshot import DATA_DIR, _write_js, read_catalog, read_topic, write_topic


SNAPSHOT = 'europe-enterprise-survival-industries'
COVERAGE = DATA_DIR / 'europe-enterprise-survival-coverage.js'
COVERAGE_PREFIX = 'export const coveredEconomies = '
AGES = {'Y3': ('三年存活率', 3), 'Y5': ('五年存活率', 5)}
# Disjoint NACE Rev. 2 sections in Eurostat's business-demography scope.
INDUSTRIES = {
    'B': '採礦及採石業', 'C': '製造業', 'D': '電力及燃氣供應',
    'E': '供水、污水及廢物處理', 'F': '建造業', 'G': '批發及零售業',
    'H': '運輸及倉儲業', 'I': '住宿及餐飲業', 'J': '資訊及通訊業',
    'K': '金融及保險業', 'L': '房地產業', 'M': '專業、科學及技術服務',
    'N': '行政及支援服務', 'P': '教育', 'Q': '醫療及社會工作',
    'R': '藝術、娛樂及康樂', 'S95': '電腦及個人用品維修',
    'S96': '其他個人服務',
}


def data_url(nace=None, age=None):
    filters = [('lang', 'en'), ('freq', 'A'), ('sizeclas', 'TOTAL'),
               ('indic_sbs', 'ENT_SRVLR_BRTH_PC')]
    filters += [('age', item) for item in ((age,) if age else AGES)]
    filters += [('nace_r2', item) for item in ((nace,) if nace else INDUSTRIES)]
    return f'{API}?{urlencode(filters)}'


def read_observations():
    dataset = json.loads(request(data_url()))
    if dataset.get('id') != DIMENSIONS or dataset.get('class') != 'dataset':
        raise ValueError('Unexpected Eurostat BD_SIZE dimensions')
    extension = dataset['extension']
    if extension.get('id') != 'BD_SIZE' or extension.get('agencyId') != 'ESTAT':
        raise ValueError('Unexpected Eurostat dataset identity')
    release = release_timestamp(dataset['updated'])
    size = dataset['size']
    dimensions = dict(zip(DIMENSIONS, (ordered_codes(dataset, name, count)
                                       for name, count in zip(DIMENSIONS, size, strict=True)), strict=True))
    if (dimensions['freq'] != ['A'] or dimensions['sizeclas'] != ['TOTAL']
            or dimensions['indic_sbs'] != ['ENT_SRVLR_BRTH_PC']
            or set(dimensions['age']) != set(AGES)
            or set(dimensions['nace_r2']) != set(INDUSTRIES)):
        raise ValueError('Unexpected Eurostat industry or survival series coverage')
    periods = dimensions['time']
    if any(not re.fullmatch(r'[0-9]{4}', period) or not 2000 <= int(period) <= release.year
           for period in periods):
        raise ValueError('Unexpected Eurostat observation year')
    values = dataset['value']
    flags = dataset.get('status', {})
    flag_labels = extension.get('status', {}).get('label', {})
    if not isinstance(values, dict) or not isinstance(flags, dict):
        raise ValueError('Unexpected Eurostat sparse observations')

    observations = defaultdict(dict)
    anomalies = {}
    total_cells = math.prod(size)
    for key in values.keys() | flags.keys():
        if not re.fullmatch(r'0|[1-9][0-9]*', key) or int(key) >= total_cells:
            raise ValueError(f'Invalid Eurostat observation index: {key}')
        flat = int(key)
        fields = {}
        for name in reversed(DIMENSIONS):
            flat, offset = divmod(flat, len(dimensions[name]))
            fields[name] = dimensions[name][offset]
        value, flag = values.get(key), flags.get(key, '')
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)
                                  or value < 0):
            raise ValueError(f'Invalid Eurostat survival rate: {fields}')
        if not isinstance(flag, str) or (flag and not isinstance(flag_labels.get(flag), str)):
            raise ValueError(f'Unrecognised Eurostat flag: {flag!r}')
        identity = fields['nace_r2'], fields['age']
        if value is not None and value > 100:
            anomalies[identity, fields['geo'], fields['time']] = value
            value = None
        observations[identity][fields['geo'], fields['time']] = value, flag
    labels = dataset['dimension']['nace_r2']['category']['label']
    return dataset['updated'], observations, flag_labels, labels, anomalies


def build_snapshot(codes):
    updated, observations, flags, nace_labels, anomalies = read_observations()
    date = release_timestamp(updated).date().isoformat()
    reported_years = [int(period) for records in observations.values()
                      for (geo, period), (value, _) in records.items()
                      if geo in codes and value is not None]
    if not reported_years:
        raise ValueError('No mapped Eurostat industry survival observations')
    latest = max(reported_years)
    periods = [str(year) for year in range(latest - 9, latest + 1)]
    groups = []
    for nace, label in INDUSTRIES.items():
        series = []
        latest_group = None
        for age, (age_label, lag) in AGES.items():
            records = observations[nace, age]
            geos = {geo for (geo, period), (value, _) in records.items()
                    if geo in codes and period in periods and value is not None}
            if not geos:
                continue
            data = {}
            for geo in sorted(geos, key=codes.get):
                rows = []
                for period in periods:
                    row = observation_row(period, *records.get((geo, period), (None, '')),
                                          flags, geo, lag)
                    raw = anomalies.get(((nace, age), geo, period))
                    if raw is not None:
                        row[2] = 'Eurostat 原值超過 100%，暫不繪製'
                        row[3] = f'Eurostat 原值 {raw}%；超過 100%，需人工核對定義或原表。'
                    rows.append(row)
                data[codes[geo]] = rows
                latest_for_geo = max(int(row[0]) for row in rows if row[1] is not None)
                latest_group = max(latest_group or 0, latest_for_geo)
            series.append({
                'id': f'europe-enterprise-survival-{nace.lower()}-{lag}y',
                'topic': 'development', 'provider': 'Eurostat',
                'label': age_label, 'unit': '%',
                'description': (f'{label}中，觀察年仍營運的企業佔 {lag} 年前同批新成立企業的比例。'
                                '按統計企業而非個別營業場所計；只涵蓋 Eurostat 企業人口統計的市場活動。'
                                '各地有數據的年份不同，2021 年起覆蓋及方法有變動。'),
                'frequency': '年度', 'periodLabel': '存活觀察年',
                'indicator': f'BD_SIZE · ENT_SRVLR_BRTH_PC · {age} · {nace} · TOTAL',
                'source': SOURCE, 'sourceDownload': data_url(nace, age), 'methodology': METHOD,
                'sourceOrganization': 'Eurostat 歐盟統計局',
                'sourceNote': (f'Source: Eurostat, Business demography by size class and NACE Rev. 2 activity '
                               f'(BD_SIZE). {nace}: {nace_labels[nace]}. '
                               'Enterprise survival cohort, all employee size classes.'),
                'databaseUpdatedAt': date, 'sourceVersionLabel': 'Eurostat 數據更新日',
                'data': data,
            })
        if series:
            groups.append({'id': nace, 'label': label, 'source': SOURCE,
                           'latestObservation': latest_group, 'series': series})
    if len(groups) < 16:
        raise ValueError(f'Unexpected Eurostat industry coverage: {len(groups)} groups')
    in_window = sum(period in periods and geo in codes
                    for (_, geo, period) in anomalies)
    print(f'Eurostat survival values above 100%: {len(anomalies)} in source, '
          f'{in_window} in snapshot window held for review')
    return {'databaseUpdatedAt': date, 'sourceUpdatedAt': updated,
            'firstPeriod': periods[0], 'latestPeriod': periods[-1], 'groups': groups}


def review(snapshot, previous):
    old_updated = previous.get('sourceUpdatedAt')
    if old_updated and release_timestamp(snapshot['sourceUpdatedAt']) < release_timestamp(old_updated):
        raise ValueError('Eurostat source release moved backwards')
    old_series = {series['id']: series for group in previous.get('groups', []) for series in group['series']}
    new_ids = {series['id'] for group in snapshot['groups'] for series in group['series']}
    for series_id in old_series.keys() - new_ids:
        if any(row[1] is not None and row[0] >= snapshot['firstPeriod']
               for rows in old_series[series_id]['data'].values() for row in rows):
            raise ValueError(f'Eurostat industry series disappeared: {series_id}')
    added = revised = 0
    for group in snapshot['groups']:
        for series in group['series']:
            old_data = old_series.get(series['id'], {}).get('data', {})
            for code in old_data.keys() | series['data'].keys():
                old = {row[0]: row for row in old_data.get(code, []) if row[1] is not None}
                new = {row[0]: row for row in series['data'].get(code, []) if row[1] is not None}
                for period, row in old.items():
                    if period < snapshot['firstPeriod']:
                        continue
                    if period not in new:
                        raise ValueError(f'Eurostat observation disappeared: {series["id"]}/{code}/{period}')
                    revised += new[period] != row
                added += len(new.keys() - old.keys())
    print(f'Eurostat industry survival: groups={len(snapshot["groups"])}; '
          f'periods={snapshot["firstPeriod"]}–{snapshot["latestPeriod"]}; '
          f'added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        snapshot = build_snapshot(geography_mapping(read_catalog()))
        previous = read_topic(SNAPSHOT)
        review(snapshot, previous)
        covered = sorted({code for group in snapshot['groups'] for series in group['series']
                          for code, rows in series['data'].items() if any(row[1] is not None for row in rows)})
        expected_coverage = COVERAGE_PREFIX + json.dumps(covered, ensure_ascii=False, indent=2) + ';\n'
        coverage_changed = not COVERAGE.exists() or COVERAGE.read_text(encoding='utf-8') != expected_coverage
        if snapshot == previous and not coverage_changed:
            print('Eurostat industry survival snapshot is up to date.')
        elif args.write:
            if snapshot != previous:
                write_topic(SNAPSHOT, snapshot)
            if coverage_changed:
                _write_js(COVERAGE, COVERAGE_PREFIX, covered, indent=2)
            print('Wrote validated Eurostat industry survival snapshot.')
        else:
            print('Eurostat industry survival data has changes. Run with --write to save.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'Eurostat industry survival: {error}\n')


if __name__ == '__main__':
    main()
