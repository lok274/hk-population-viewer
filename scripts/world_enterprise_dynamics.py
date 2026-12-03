"""Refresh business demography observations from Eurostat's official BD_SIZE dataset."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
import re
import sys
from urllib.parse import urlencode

from world_development_sdg import request
from world_snapshot import DATA_DIR, _write_js, annual_window, read_catalog, read_topic, write_topic


SNAPSHOT = 'development-enterprise'
CATALOGUE = DATA_DIR / f'{SNAPSHOT}-catalog.js'
CATALOGUE_PREFIX = 'export const enterpriseIndicators = '
COMPARISON_GROUP = '企業存活與職位'
SOURCE = 'https://ec.europa.eu/eurostat/databrowser/view/bd_size/default/table?lang=en'
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/bd_size'
METHOD = 'https://ec.europa.eu/eurostat/cache/metadata/en/bd_sims.htm'
SCOPE = 'B-S_X_O_S94'
DIMENSIONS = ['freq', 'age', 'sizeclas', 'indic_sbs', 'nace_r2', 'geo', 'time']
AGGREGATES = {
    'EU27_2020': ('EUU', '歐盟 27 國（2020 年起成員組合）'),
    'EA21': ('EMU', '歐元區 21 國成員組合'),
}
FLAG_LABELS = {
    'b': '統計斷點', 'c': '保密', 'd': '定義有別', 'e': '估算', 'f': '預測',
    'n': '缺乏足夠統計資料', 'p': '暫定', 's': 'Eurostat 估算', 'u': '可靠性偏低',
    'z': '不適用',
}
SCOPE_NOTE = ('涵蓋 NACE Rev. 2 的工業、建造業及市場服務（B–S，剔除公共行政及國防、'
              '強制社會保障及會籍組織活動）。按 Eurostat 統計企業口徑及全部僱員規模。'
              '各地填報年份有別。')
SURVIVAL_NOTE = ('分母為對應成立年份的新企業數目，分子為同一批企業在觀察年仍營運的數目。'
                 '表內年份是觀察年。企業人口統計在 2021 年起擴大覆蓋；部分較早成立批次因而沒有同口徑的存活率。')

# Official indicator and age, local ID, display label and unit, cohort lag, description.
SERIES = {
    ('ENT_BRTH_NR', 'TOTAL'): (
        'enterprise-births', '新成立企業數目', '間', 0,
        '在該年真正開始經濟活動的企業數目。Eurostat 排除僅因合併、分拆或重組而出現的企業。'),
    ('ENT_DTH_NR', 'TOTAL'): (
        'enterprise-deaths', '終止營運企業數目', '間', 0,
        '於該年終止經濟活動的企業數目。Eurostat 觀察企業會否在兩年內恢復營運，近期數字可能屬暫定。'),
    ('SAL_BRTH_NR', 'TOTAL'): (
        'enterprise-birth-employees', '新成立企業的受僱人數', '人', 0,
        '按新成立企業在成立年聘用的僱員計算。這是新企業的受僱職位規模，只計僱員。'),
    ('EMP_BRTH_NR', 'TOTAL'): (
        'enterprise-birth-persons-employed', '新成立企業的就業人數（含自僱）', '人', 0,
        '包括新成立企業的僱員及自僱人士。這是新企業在成立年支撐的就業人數，'
        '全經濟淨新增職位另須計及其他企業的招聘、縮減及歇業。'),
    ('ENT_SRVLR_BRTH_PC', 'Y3'): (
        'enterprise-survival-3y', '企業三年存活率', '%', 3, SURVIVAL_NOTE),
    ('ENT_SRVLR_BRTH_PC', 'Y5'): (
        'enterprise-survival-5y', '企業五年存活率', '%', 5, SURVIVAL_NOTE),
}


def data_url(indicators, ages):
    filters = [('lang', 'en'), ('freq', 'A'), ('sizeclas', 'TOTAL'), ('nace_r2', SCOPE)]
    filters += [('indic_sbs', code) for code in sorted(indicators)]
    filters += [('age', code) for code in sorted(ages)]
    return f'{API}?{urlencode(filters)}'


def ordered_codes(dataset, name, count):
    category = dataset['dimension'][name]['category']
    indices = category['index']
    if not isinstance(indices, dict) or set(indices.values()) != set(range(count)):
        raise ValueError(f'Unexpected Eurostat BD_SIZE {name} dimension')
    return sorted(indices, key=indices.get)


def release_timestamp(raw):
    if not isinstance(raw, str):
        raise ValueError('Missing Eurostat BD_SIZE release timestamp')
    timestamp = datetime.fromisoformat(raw)
    if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
        raise ValueError(f'Unexpected Eurostat BD_SIZE release timestamp: {raw}')
    return timestamp


def read_observations():
    indicators = {indicator for indicator, _ in SERIES}
    ages = {age for _, age in SERIES}
    dataset = json.loads(request(data_url(indicators, ages)))
    if dataset.get('id') != DIMENSIONS or dataset.get('class') != 'dataset':
        raise ValueError('Unexpected Eurostat BD_SIZE dimensions')
    extension = dataset['extension']
    if extension.get('id') != 'BD_SIZE' or extension.get('agencyId') != 'ESTAT':
        raise ValueError('Unexpected Eurostat dataset identity')
    size = dataset['size']
    dimensions = dict(zip(DIMENSIONS, (ordered_codes(dataset, name, count)
                                       for name, count in zip(DIMENSIONS, size, strict=True)), strict=True))
    if (dimensions['freq'] != ['A'] or dimensions['sizeclas'] != ['TOTAL']
            or dimensions['nace_r2'] != [SCOPE] or set(dimensions['age']) != ages
            or set(dimensions['indic_sbs']) != indicators):
        raise ValueError('Unexpected Eurostat BD_SIZE series coverage')
    release = release_timestamp(dataset['updated'])
    periods = dimensions['time']
    if any(not re.fullmatch(r'[0-9]{4}', period) or not 1990 <= int(period) <= release.year for period in periods):
        raise ValueError('Unexpected Eurostat BD_SIZE observation year')
    values = dataset['value']
    flags = dataset.get('status', {})
    labels = extension.get('status', {}).get('label', {})
    if not isinstance(values, dict) or not isinstance(flags, dict):
        raise ValueError('Unexpected Eurostat BD_SIZE sparse observations')

    series = defaultdict(dict)
    total_cells = math.prod(size)
    for key in values.keys() | flags.keys():
        if not re.fullmatch(r'0|[1-9][0-9]*', key) or int(key) >= total_cells:
            raise ValueError(f'Invalid Eurostat BD_SIZE observation index: {key}')
        flat = int(key)
        fields = {}
        for name in reversed(DIMENSIONS):
            flat, offset = divmod(flat, len(dimensions[name]))
            fields[name] = dimensions[name][offset]
        identity = fields['indic_sbs'], fields['age']
        if identity not in SERIES:
            continue
        geo, period = fields['geo'], fields['time']
        value, flag = values.get(key), flags.get(key, '')
        if value is not None:
            _, _, unit, _, _ = SERIES[identity]
            if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
                    or (value > 100 if unit == '%' else value != int(value))):
                raise ValueError(f'Invalid Eurostat BD_SIZE value: {identity}/{geo}/{period}')
        if not isinstance(flag, str) or (flag and not isinstance(labels.get(flag), str)):
            raise ValueError(f'Unrecognised Eurostat BD_SIZE flag: {flag!r}')
        series[identity][geo, period] = (value, flag)

    definitions = dataset['dimension']['indic_sbs']['category']['label']
    scope_label = dataset['dimension']['nace_r2']['category']['label'][SCOPE]
    return dataset['updated'], series, labels, definitions, scope_label


def geography_mapping(catalogue):
    codes = {item['iso2']: item['code'] for item in catalogue['economies'] if item.get('iso2')}
    codes['EL'] = codes.pop('GR')
    aggregate_codes = {item['code'] for item in catalogue['aggregates']}
    for geo, (code, _) in AGGREGATES.items():
        if code in aggregate_codes:
            codes[geo] = code
    if len(set(codes.values())) != len(codes):
        raise ValueError('Duplicate Eurostat BD_SIZE geography mapping')
    return codes


def observation_row(period, value, flag, flags, geo, lag):
    notes = []
    if lag and (value is not None or flag):
        notes.append(f'成立批次：{int(period) - lag} 年。')
    if geo in AGGREGATES:
        notes.append(f'Eurostat 官方匯總：{AGGREGATES[geo][1]}（{geo}）。')
    if flag:
        notes.append(f'Eurostat {flag}: {flags[flag]}.')
        localized = '、'.join(FLAG_LABELS[c] for c in flag if c in FLAG_LABELS)
        status = f'{localized or flags[flag]}（Eurostat {flag}）'
        if 'b' in flag:
            status = 'B · ' + status  # The shared line chart breaks a series on this flag.
    else:
        status = ''
    return [period, value, status, ' '.join(notes)]


def build_snapshot(codes):
    updated, observations, flags, definitions, scope_label = read_observations()
    release_date = release_timestamp(updated).date().isoformat()
    snapshot = {'databaseUpdatedAt': release_date, 'sourceUpdatedAt': updated, 'series': {}}
    for (indicator, age), (series_id, label, unit, lag, description) in SERIES.items():
        rows = observations[indicator, age]
        reported_years = [int(period) for (geo, period), (value, _) in rows.items()
                          if geo in codes and value is not None]
        if not reported_years:
            raise ValueError(f'Missing Eurostat BD_SIZE observations: {indicator}/{age}')
        periods = [str(year) for year in annual_window(max(reported_years))]
        earliest, latest = periods[0], periods[-1]
        covered_geos = {geo for (geo, period), (value, flag) in rows.items()
                        if geo in codes and earliest <= period <= latest and (value is not None or flag)}
        data = {}
        latest_economies = set()
        economies = set()
        aggregates = set()
        for geo in sorted(covered_geos, key=codes.get):
            code = codes[geo]
            timeline = [observation_row(period, *rows.get((geo, period), (None, '')), flags, geo, lag)
                        for period in periods]
            data[code] = timeline
            if geo in AGGREGATES:
                if any(row[1] is not None for row in timeline):
                    aggregates.add(geo)
                continue
            if any(row[1] is not None for row in timeline):
                economies.add(code)
            if timeline[-1][1] is not None:
                latest_economies.add(code)
        snapshot['series'][series_id] = {
            'id': series_id, 'topic': 'development', 'provider': 'Eurostat',
            'label': label, 'unit': unit, 'description': f'{description}{SCOPE_NOTE}', 'frequency': '年度',
            'periodLabel': '存活觀察年' if lag else '統計年份',
            'indicator': f'{indicator} · {age} · {SCOPE} · TOTAL',
            'source': SOURCE, 'sourceDownload': data_url({indicator}, {age}), 'methodology': METHOD,
            'sourceOrganization': 'Eurostat 歐盟統計局',
            'sourceNote': (f'Source: Eurostat, Business demography by size class (BD_SIZE). '
                           f'{definitions[indicator]}. NACE Rev. 2: {scope_label}. '
                           'All employment size classes. EU27_2020 and EA21 are Eurostat published aggregates.'),
            'databaseUpdatedAt': release_date, 'sourceVersionLabel': 'Eurostat 數據更新日',
            'coverage': {'firstPeriod': earliest, 'latestPeriod': latest, 'economies': len(economies),
                         'latestEconomies': len(latest_economies), 'aggregates': sorted(aggregates)},
            'data': data,
        }
    return snapshot


def review(snapshot, previous):
    before = previous.get('sourceUpdatedAt')
    if before and release_timestamp(snapshot['sourceUpdatedAt']) < release_timestamp(before):
        raise ValueError('Eurostat BD_SIZE release timestamp moved backwards')
    for series_id, series in snapshot['series'].items():
        coverage = series['coverage']
        minimum = 3 if series_id == 'enterprise-survival-5y' else 30
        if coverage['economies'] < minimum:
            raise ValueError(f'Unexpected Eurostat BD_SIZE economy coverage: {series_id}')
        old_data = previous.get('series', {}).get(series_id, {}).get('data', {})
        data = series['data']
        earliest = coverage['firstPeriod']
        latest = coverage['latestPeriod']
        added = revised = 0
        for code in sorted(data.keys() | old_data.keys()):
            old = {row[0]: row[1:] for row in old_data.get(code, []) if row[1] is not None}
            new = {row[0]: row[1:] for row in data.get(code, []) if row[1] is not None}
            for period, value in old.items():
                if period < earliest:
                    continue
                if period not in new:
                    raise ValueError(f'Eurostat BD_SIZE observation disappeared: {series_id}/{code}/{period}')
                revised += new[period] != value
            added += len(new.keys() - old.keys())
        print(f'review: {series_id} {earliest}–{latest}; economies={coverage["economies"]}; '
              f'latest={coverage["latestEconomies"]}; aggregates={",".join(coverage["aggregates"])}; '
              f'added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated snapshot and comparison catalogue.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    previous = read_topic(SNAPSHOT)
    snapshot = build_snapshot(geography_mapping(read_catalog()))
    review(snapshot, previous)
    print(f'Eurostat BD_SIZE release: {snapshot["sourceUpdatedAt"]}')
    indicators = [
        {**{key: series[key] for key in ('id', 'label', 'unit', 'topic', 'provider')},
         'snapshot': SNAPSHOT, 'comparisonGroup': COMPARISON_GROUP}
        for series in snapshot['series'].values()
    ]
    expected = CATALOGUE_PREFIX + json.dumps(indicators, ensure_ascii=False, allow_nan=False, indent=2) + ';\n'
    catalogue_changed = not CATALOGUE.exists() or CATALOGUE.read_text(encoding='utf-8') != expected
    changed = snapshot != previous
    if not changed and not catalogue_changed:
        print('Eurostat business demography snapshot and catalogue are up to date.')
    elif args.write:
        if changed:
            write_topic(SNAPSHOT, snapshot)
        if catalogue_changed:
            _write_js(CATALOGUE, CATALOGUE_PREFIX, indicators, indent=2)
        print('Wrote validated Eurostat business demography snapshot and catalogue.')
    else:
        print('Eurostat business demography data has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
