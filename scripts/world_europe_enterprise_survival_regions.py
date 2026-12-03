"""Refresh Eurostat three-year enterprise survival by NUTS 2 region."""

import argparse
from datetime import datetime, timezone
import json
import math
import re
import sys
from urllib.parse import urlencode

from world_development_sdg import request
from world_enterprise_dynamics import FLAG_LABELS, geography_mapping
from world_snapshot import read_catalog, read_topic, write_topic


TOPIC = 'europe-enterprise-survival-regions'
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/bd_size_r'
SOURCE = 'https://ec.europa.eu/eurostat/databrowser/view/bd_size_r/default/table?lang=en'
METHOD = 'https://ec.europa.eu/eurostat/cache/metadata/en/bd_sims.htm'
INDICATOR = 'ENT_SRVLR_BRTH_Y3_PC'
SCOPE = 'B-S_X_O_S94'
DIMENSIONS = ['freq', 'sizeclas', 'indic_sbs', 'nace_r2', 'geo', 'time']


def data_url(geo=None):
    params = [('lang', 'en'), ('freq', 'A'), ('sizeclas', 'TOTAL'),
              ('indic_sbs', INDICATOR), ('nace_r2', SCOPE), ('sinceTimePeriod', '2021')]
    if geo:
        params.append(('geo', geo))
    return f'{API}?{urlencode(params)}'


def dimension_codes(dataset, name, count):
    indices = dataset['dimension'][name]['category']['index']
    if not isinstance(indices, dict) or set(indices.values()) != set(range(count)):
        raise ValueError(f'Unexpected Eurostat BD_SIZE_R {name} dimension')
    return sorted(indices, key=indices.get)


def source_data():
    dataset = json.loads(request(data_url()))
    extension = dataset.get('extension', {})
    if (dataset.get('class') != 'dataset' or dataset.get('id') != DIMENSIONS
            or extension.get('id') != 'BD_SIZE_R' or extension.get('agencyId') != 'ESTAT'):
        raise ValueError('Unexpected Eurostat BD_SIZE_R dataset identity')
    dimensions = dict(zip(DIMENSIONS, (dimension_codes(dataset, name, count)
                                       for name, count in zip(DIMENSIONS, dataset['size'], strict=True)),
                          strict=True))
    for name, expected in [('freq', 'A'), ('sizeclas', 'TOTAL'),
                           ('indic_sbs', INDICATOR), ('nace_r2', SCOPE)]:
        if dimensions[name] != [expected]:
            raise ValueError(f'Unexpected Eurostat BD_SIZE_R filter: {name}')
    updated = dataset.get('updated')
    if not isinstance(updated, str):
        raise ValueError('Eurostat BD_SIZE_R has no update time')
    timestamp = datetime.fromisoformat(updated)
    if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
        raise ValueError('Unexpected Eurostat BD_SIZE_R update time')
    periods = dimensions['time']
    if not periods or any(not re.fullmatch(r'20[0-9]{2}', period)
                          or not 2021 <= int(period) <= timestamp.year for period in periods):
        raise ValueError('Unexpected Eurostat BD_SIZE_R observation period')
    definitions = dataset['dimension']['indic_sbs']['category']['label']
    if 'enterprise births three years ago' not in definitions[INDICATOR]:
        raise ValueError('Eurostat BD_SIZE_R indicator definition changed')
    labels = dataset['dimension']['geo']['category']['label']
    flags = extension.get('status', {}).get('label', {})
    values, status = dataset.get('value'), dataset.get('status', {})
    if not isinstance(values, dict) or not isinstance(status, dict):
        raise ValueError('Unexpected Eurostat BD_SIZE_R observations')
    observations = {}
    total = math.prod(dataset['size'])
    for key in values.keys() | status.keys():
        if not re.fullmatch(r'0|[1-9][0-9]*', key) or int(key) >= total:
            raise ValueError(f'Unexpected Eurostat BD_SIZE_R cell: {key}')
        flat = int(key)
        fields = {}
        for name in reversed(DIMENSIONS):
            flat, position = divmod(flat, len(dimensions[name]))
            fields[name] = dimensions[name][position]
        geo, period = fields['geo'], fields['time']
        value, flag = values.get(key), status.get(key, '')
        if value is not None and (type(value) not in (float, int)
                                  or not math.isfinite(value) or not 0 <= value <= 100):
            raise ValueError(f'Invalid Eurostat BD_SIZE_R survival rate: {geo}/{period}')
        if not isinstance(flag, str) or (flag and flag not in flags):
            raise ValueError(f'Unrecognised Eurostat BD_SIZE_R flag: {flag}')
        observations[geo, period] = value, flag
    return updated, dimensions, labels, flags, observations, definitions[INDICATOR]


def observation(period, value, flag, flags):
    notes = [f'成立批次：{int(period) - 3} 年。'] if value is not None or flag else []
    if flag:
        notes.append(f'Eurostat {flag}: {flags[flag]}.')
        local = '、'.join(FLAG_LABELS[character] for character in flag if character in FLAG_LABELS)
        status = f'{local or flags[flag]}（Eurostat {flag}）'
        if 'b' in flag:
            status = 'B · ' + status
    else:
        status = ''
    return [period, value, status, ' '.join(notes)]


def build_snapshot():
    updated, dimensions, labels, flags, observations, definition = source_data()
    codes = geography_mapping(read_catalog())
    released = datetime.fromisoformat(updated).date().isoformat()
    periods = dimensions['time']
    grouped = {}
    for geo in dimensions['geo']:
        if len(geo) != 4 or geo[:2] not in codes or not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{2}', geo):
            continue
        # Regions are NUTS 2. They are not country rows or NUTS 1/3 subdivisions.
        rows = [observation(period, *observations.get((geo, period), (None, '')), flags)
                for period in periods]
        if not any(row[1] is not None for row in rows):
            continue
        if geo not in labels or not labels[geo].strip():
            raise ValueError(f'Eurostat BD_SIZE_R region has no label: {geo}')
        country = codes[geo[:2]]
        grouped.setdefault(country, []).append({
            'id': f'europe-enterprise-survival-{geo.lower()}',
            'topic': 'development', 'provider': 'Eurostat',
            'label': labels[geo], 'unit': '%',
            'description': ('該地區新成立企業三年後仍營運的比例。分母為三年前成立的企業；'
                            '觀察年與成立批次分開。採 Eurostat 統計企業、全部僱員規模，'
                            '涵蓋 NACE Rev. 2 工業、建造業及市場服務，排除公共行政與會籍組織活動。'),
            'frequency': '年度', 'periodLabel': '存活觀察年',
            'indicator': f'BD_SIZE_R · {INDICATOR} · {geo} · TOTAL · {SCOPE}',
            'source': SOURCE, 'sourceDownload': data_url(geo), 'methodology': METHOD,
            'sourceOrganization': 'Eurostat 歐盟統計局',
            'sourceNote': (f'Eurostat BD_SIZE_R; NUTS 2 {geo} ({labels[geo]}). {definition}. '
                           'NACE Rev. 2 B-S_X_O_S94, all employment size classes.'),
            'databaseUpdatedAt': released, 'sourceVersionLabel': 'Eurostat 數據更新日',
            'data': {country: rows},
        })
    groups = []
    for country, series in sorted(grouped.items()):
        series.sort(key=lambda item: item['id'])
        groups.append({'id': country, 'label': country,
                       'latestObservation': max(int(row[0]) for item in series
                                                for row in item['data'][country] if row[1] is not None),
                       'series': series})
    if len(groups) < 20 or sum(len(group['series']) for group in groups) < 200:
        raise ValueError('Eurostat BD_SIZE_R regional coverage is unexpectedly small')
    return {'databaseUpdatedAt': released, 'sourceUpdatedAt': updated,
            'coverage': {'economies': len(groups),
                         'regions': sum(len(group['series']) for group in groups),
                         'firstPeriod': min(periods), 'latestPeriod': max(periods)},
            'groups': groups}


def review(snapshot, previous):
    if previous.get('sourceUpdatedAt'):
        old_time = datetime.fromisoformat(previous['sourceUpdatedAt'])
        if datetime.fromisoformat(snapshot['sourceUpdatedAt']) < old_time:
            raise ValueError('Eurostat BD_SIZE_R release moved backwards')
    old = {item['id']: item for group in previous.get('groups', []) for item in group['series']}
    current = {item['id']: item for group in snapshot['groups'] for item in group['series']}
    added = revised = 0
    for series_id, old_series in old.items():
        if series_id not in current:
            raise ValueError(f'Eurostat BD_SIZE_R region disappeared: {series_id}')
        old_data = next(iter(old_series['data'].values()))
        new_data = {row[0]: row for row in next(iter(current[series_id]['data'].values()))}
        for row in old_data:
            if row[1] is None or row[0] < snapshot['coverage']['firstPeriod']:
                continue
            if row[0] not in new_data or new_data[row[0]][1] is None:
                raise ValueError(f'Eurostat BD_SIZE_R observation disappeared: {series_id}/{row[0]}')
            revised += new_data[row[0]] != row
    for series_id, series in current.items():
        old_periods = {row[0] for row in next(iter(old[series_id]['data'].values())) if row[1] is not None} if series_id in old else set()
        added += sum(row[1] is not None and row[0] not in old_periods
                     for row in next(iter(series['data'].values())))
    print(f'Eurostat BD_SIZE_R: {snapshot["coverage"]["economies"]} economies; '
          f'{snapshot["coverage"]["regions"]} NUTS 2 regions; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated candidate snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        previous = read_topic(TOPIC)
        snapshot = build_snapshot()
        review(snapshot, previous)
        if snapshot == previous:
            print('Eurostat BD_SIZE_R snapshot is up to date.')
        elif args.write:
            write_topic(TOPIC, snapshot)
            print('Wrote Eurostat BD_SIZE_R regional candidate snapshot.')
        else:
            print('Eurostat BD_SIZE_R has changes. Run with --write to save.')
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.exit(1, f'Eurostat BD_SIZE_R: {error}\n')


if __name__ == '__main__':
    main()
