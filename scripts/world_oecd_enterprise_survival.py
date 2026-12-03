"""Refresh OECD employer-enterprise survival for every covered catalogue economy."""

import argparse
import csv
from datetime import datetime, timezone
import io
import json
import math
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from world_snapshot import DATA_DIR, _write_js, read_catalog, read_topic, write_topic


FLOW = 'OECD.SDD.TPS:DSD_SDBSBD_ISIC4@DF_BD_EMP_S(1.0)'
API = ('https://sdmx.oecd.org/public/rest/data/'
       'OECD.SDD.TPS,DSD_SDBSBD_ISIC4@DF_BD_EMP_S,1.0/')
SOURCE = ('https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD.TPS&'
          'df%5Bid%5D=DSD_SDBSBD_ISIC4%40DF_BD_EMP_S&df%5Bvs%5D=1.0&lc=en')
METHOD = 'https://www.oecd.org/en/publications/eurostat-oecd-manual-on-business-demography-statistics_9789264041882-en.html'
AGES = {1: '一年', 2: '兩年', 3: '三年', 5: '五年', 10: '十年'}
INDUSTRIES = {
    'B': '採礦及採石業', 'C': '製造業', 'D': '電力及燃氣供應',
    'E': '供水及廢物處理', 'F': '建造業', 'G': '批發及零售業',
    'H': '運輸及倉儲業', 'I': '住宿及餐飲業', 'J': '資訊及通訊業',
    'K': '金融及保險業', 'L': '房地產業', 'M': '專業、科學及技術服務',
    'N': '行政及支援服務', 'P': '教育', 'Q': '醫療及社會工作',
    'R': '藝術、娛樂及康樂', 'S': '其他服務',
}
STATUSES = {
    'A': '一般觀測（OECD A）', 'B': 'B · 統計斷點（OECD B）', 'D': '定義有別（OECD D）',
    'E': '估算（OECD E）', 'P': '暫定（OECD P）',
    'Q': '已抑制，缺數（OECD Q）', 'U': '可靠性偏低（OECD U）',
}
COLUMNS = ['DATAFLOW', 'FREQ', 'REF_AREA', 'MEASURE', 'ACTIVITY', 'SIZE_CLASS',
           'AGE', 'ENT_TYPE', 'BUSINESS_STAGE', 'UNIT_MEASURE', 'TIME_PERIOD',
           'OBS_VALUE', 'DECIMALS', 'OBS_STATUS', 'UNIT_MULT', 'VAR']
SNAPSHOTS = {
    'national': ('development-enterprise-oecd-survival', 'oecd-enterprise-survival-coverage',
                 'oecdSurvivalEconomies'),
    'industry': ('oecd-enterprise-survival-industries', 'oecd-industry-survival-coverage',
                 'oecdIndustrySurvivalEconomies'),
}


def data_url(scope, age=None, industry=None):
    activity = industry or ('BTN' if scope == 'national' else '+'.join(INDUSTRIES))
    ages = f'Y{age}' if age else ('Y3' if scope == 'industry'
                                 else '+'.join(f'Y{years}' for years in AGES))
    key = f'A..ENT.{activity}._T.{ages}.ENT_EMP.ACTIVE.PT_ENT_B'
    return (f'{API}{key}?startPeriod=2005&dimensionAtObservation=AllDimensions&format=csvfile')


def download(url):
    request = Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if (urlparse(response.geturl()).hostname != 'sdmx.oecd.org'
                        or response.headers.get_content_type() != 'application/vnd.sdmx.data+csv'):
                    raise ValueError('Unexpected OECD SDMX redirect or response type')
                raw = response.read(5_000_001)
                if len(raw) > 5_000_000:
                    raise ValueError('OECD survival CSV exceeded expected size')
                return raw.decode('utf-8-sig')
        except (URLError, TimeoutError) as error:
            if isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504):
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def parse_rows(raw, scope, catalogue):
    reader = csv.DictReader(io.StringIO(raw, newline=''))
    if reader.fieldnames != COLUMNS:
        raise ValueError(f'Unexpected OECD SDMX CSV columns: {reader.fieldnames}')
    economies = {item['code']: item for item in catalogue['economies']}
    observations = {}
    for row in reader:
        if (row['DATAFLOW'] != FLOW or row['FREQ'] != 'A' or row['MEASURE'] != 'ENT'
                or row['SIZE_CLASS'] != '_T' or row['ENT_TYPE'] != 'ENT_EMP'
                or row['BUSINESS_STAGE'] != 'ACTIVE' or row['UNIT_MEASURE'] != 'PT_ENT_B'
                or row['UNIT_MULT'] != '0'):
            raise ValueError(f'Unexpected OECD survival series dimensions: {row}')
        activity, geo, age = row['ACTIVITY'], row['REF_AREA'], row['AGE']
        if (scope == 'national' and activity != 'BTN') or (scope == 'industry' and activity not in INDUSTRIES):
            raise ValueError(f'Unexpected OECD activity: {activity}')
        if age not in ({'Y3'} if scope == 'industry' else {f'Y{years}' for years in AGES}):
            raise ValueError(f'Unexpected OECD survival age: {age}')
        if geo not in economies:
            raise ValueError(f'OECD geography absent from site catalogue: {geo}')
        year = row['TIME_PERIOD']
        if not re.fullmatch(r'20[0-9]{2}', year) or int(year) > datetime.now(timezone.utc).year:
            raise ValueError(f'Unexpected OECD survival observation year: {year}')
        if row['VAR'] != f'YS{age[1:]}_R : Survival rate.':
            raise ValueError(f'Unexpected OECD survival variable: {row["VAR"]}')
        status = row['OBS_STATUS']
        if status not in STATUSES:
            raise ValueError(f'Unknown OECD observation status: {status}')
        value = None if status == 'Q' and not row['OBS_VALUE'].strip() else float(row['OBS_VALUE'])
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError(f'Invalid OECD survival value: {row}')
        identity = (activity, age, geo, year)
        if identity in observations:
            raise ValueError(f'Duplicate OECD survival observation: {identity}')
        observations[identity] = (value, status)
    if not observations:
        raise ValueError('OECD survival dataset is empty or unexpectedly old')
    selected = {key: value for key, value in observations.items() if key[2] in economies}
    if not selected:
        raise ValueError('No OECD survival observations for catalogue economies')
    return selected, max(int(key[3]) for key in selected)


def timeline(observations, activity, age, geo):
    available = {year: reading for (a, y, country, year), reading in observations.items()
                 if (a, y, country) == (activity, age, geo)}
    valid = {year: value for year, (value, status) in available.items()
             if status != 'Q' and value <= 100}
    if not valid:
        return []
    latest = max(map(int, valid))
    rows = []
    for year in range(latest - 9, latest + 1):
        period = str(year)
        reading = available.get(period)
        if reading is None:
            rows.append([period, None, '', ''])
            continue
        value, status = reading
        note = f'成立批次：{year - int(age[1:])} 年。'
        if status == 'Q':
            rows.append([period, None, STATUSES[status], note + ' OECD 已抑制原值，不按零計算。'])
        elif value > 100:
            rows.append([period, None, 'OECD 原值超過 100%，暫不繪製',
                         note + f' OECD 原值 {value}%；需人工核對。'])
        else:
            rows.append([period, value, STATUSES[status], note])
    return rows


def series_record(activity, age, data, latest):
    years = int(age[1:])
    industry = INDUSTRIES.get(activity)
    scope = 'national' if activity == 'BTN' else 'industry'
    label = f'僱主企業{AGES[years]}存活率' if not industry else f'{AGES[years]}存活率'
    description = (f'同一批有僱員的新成立企業，{years} 年後仍有僱員的比例。'
                   f'按 OECD 的 {"商業經濟總體（BTN）" if not industry else industry + "（ISIC Rev. 4 " + activity + "）"}口徑。'
                   '統計單位係企業，與美國 BLS 個別營業場所存活率不同。')
    return {
        'id': f'oecd-employer-enterprise-survival-{years}y' if not industry
              else f'oecd-employer-enterprise-survival-{activity.lower()}-{years}y',
        'topic': 'development', 'provider': 'OECD', 'label': label, 'unit': '%',
        'description': description, 'frequency': '年度', 'periodLabel': '存活觀察年',
        'indicator': f'DF_BD_EMP_S · ENT · {activity} · _T · {age} · ENT_EMP · ACTIVE · PT_ENT_B',
        'source': SOURCE, 'sourceDownload': data_url(scope, years, industry=activity if industry else None),
        'methodology': METHOD, 'sourceOrganization': '經濟合作與發展組織（OECD）',
        'sourceNote': ('OECD SDBS Business Demography, Employer enterprise survival, '
                       f'ISIC Rev. 4 {activity}, all sizes, {years}-year cohort survival '
                       'as percentage of corresponding employer enterprise births.'),
        'databaseUpdatedAt': str(latest), 'sourceVersionLabel': '原表全組最新觀察年（各地見圖表）',
        'data': data,
    }


def build_snapshot(scope, observations, newest):
    if scope == 'national':
        series = {}
        for years in AGES:
            age = f'Y{years}'
            geos = sorted({geo for activity, observed_age, geo, _ in observations
                           if (activity, observed_age) == ('BTN', age)})
            data = {geo: rows for geo in geos
                    if (rows := timeline(observations, 'BTN', age, geo))}
            if data:
                record = series_record('BTN', age, data, newest)
                series[record['id']] = record
        if len(series) < 3:
            raise ValueError(f'Unexpected OECD national survival horizons: {len(series)}')
        return {'databaseUpdatedAt': str(newest), 'latestObservation': newest, 'series': series}
    groups = []
    for activity, label in INDUSTRIES.items():
        geos = sorted({geo for a, age, geo, _ in observations if (a, age) == (activity, 'Y3')})
        data = {geo: rows for geo in geos
                if (rows := timeline(observations, activity, 'Y3', geo))}
        if data:
            latest = max(int(row[0]) for rows in data.values() for row in rows if row[1] is not None)
            groups.append({'id': activity, 'label': label, 'source': SOURCE,
                           'latestObservation': latest,
                           'series': [series_record(activity, 'Y3', data, newest)]})
    if len(groups) < 12:
        raise ValueError(f'Unexpected OECD industry survival coverage: {len(groups)}')
    return {'databaseUpdatedAt': str(newest), 'latestObservation': newest, 'groups': groups}


def series_map(snapshot):
    if 'series' in snapshot:
        return snapshot['series']
    return {series['id']: series for group in snapshot.get('groups', []) for series in group['series']}


def review(snapshot, previous):
    if snapshot['latestObservation'] < previous.get('latestObservation', 0):
        raise ValueError('OECD source moved backwards')
    current, old = series_map(snapshot), series_map(previous)
    added = revised = 0
    for series_id, previous_series in old.items():
        if series_id not in current:
            raise ValueError(f'OECD survival series disappeared: {series_id}')
        for geo, old_rows in previous_series['data'].items():
            if geo not in current[series_id]['data']:
                raise ValueError(f'OECD survival geography disappeared: {series_id}/{geo}')
            new_rows = {row[0]: row for row in current[series_id]['data'].get(geo, [])}
            earliest = min(new_rows)
            for old_row in old_rows:
                if old_row[1] is not None and old_row[0] >= earliest:
                    if old_row[0] not in new_rows or new_rows[old_row[0]][1] is None:
                        raise ValueError(f'OECD observation disappeared: {series_id}/{geo}/{old_row[0]}')
                    revised += new_rows[old_row[0]] != old_row
    for series in current.values():
        previous_data = old.get(series['id'], {}).get('data', {})
        for geo, rows in series['data'].items():
            known = {row[0] for row in previous_data.get(geo, []) if row[1] is not None}
            added += sum(row[1] is not None and row[0] not in known for row in rows)
    print(f'OECD employer-enterprise survival: series={len(current)}; '
          f'latest={snapshot["latestObservation"]}; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=SNAPSHOTS, default='national')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        observations, newest = parse_rows(download(data_url(args.scope)), args.scope, read_catalog())
        snapshot = build_snapshot(args.scope, observations, newest)
        name, coverage_name, coverage_export = SNAPSHOTS[args.scope]
        previous = read_topic(name)
        review(snapshot, previous)
        codes = sorted({geo for series in series_map(snapshot).values() for geo in series['data']})
        coverage_path = DATA_DIR / f'{coverage_name}.js'
        prefix = f'export const {coverage_export} = '
        expected = prefix + json.dumps(codes, ensure_ascii=False, indent=2) + ';\n'
        coverage_changed = not coverage_path.exists() or coverage_path.read_text(encoding='utf-8') != expected
        if snapshot == previous and not coverage_changed:
            print('OECD employer-enterprise survival snapshot is up to date.')
        elif args.write:
            if snapshot != previous:
                write_topic(name, snapshot)
            if coverage_changed:
                _write_js(coverage_path, prefix, codes, indent=2)
            print(f'Wrote validated OECD {args.scope} survival snapshot and coverage.')
        else:
            print('OECD employer-enterprise survival data has changes. Run with --write to save.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'OECD employer-enterprise survival: {error}\n')


if __name__ == '__main__':
    main()
