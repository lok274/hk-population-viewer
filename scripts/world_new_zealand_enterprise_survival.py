"""Refresh Stats NZ enterprise birth-cohort survival rates by industry."""

import argparse
from datetime import date
from io import BytesIO
import json
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_development_sdg import request
from world_snapshot import read_topic, write_topic


RELEASE_ROOT = 'https://www.stats.govt.nz/information-releases/'
METHOD = 'https://datainfoplus.stats.govt.nz/item/nz.govt.stats/bdb02aa2-866e-418f-83e8-342234867a0f'
NATIONAL_TOPIC = 'development-enterprise-nz'
INDUSTRY_TOPIC = 'new-zealand-enterprise-survival-industries'
AGES = (1, 3, 5, 10)
INDUSTRIES = {
    'A': '農林漁業', 'B': '採礦業', 'C': '製造業', 'D': '電力、燃氣、水及廢物處理',
    'E': '建造業', 'F': '批發業', 'G': '零售業', 'H': '住宿及餐飲服務',
    'I': '運輸、郵政及倉儲', 'J': '資訊媒體及電訊', 'K': '金融及保險服務',
    'L': '租賃及房地產服務', 'M': '專業、科學及技術服務', 'N': '行政及支援服務',
    'O': '公共行政及安全', 'P': '教育及培訓', 'Q': '醫療保健及社會援助',
    'R': '藝術及康樂服務', 'S': '其他服務',
}


def latest_release():
    for year in range(date.today().year, 2025, -1):
        url = f'{RELEASE_ROOT}new-zealand-business-demography-statistics-at-february-{year}/'
        try:
            with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}),
                         timeout=45) as response:
                if urlparse(response.geturl()).hostname != 'www.stats.govt.nz':
                    raise ValueError('Unexpected Stats NZ release redirect')
                html = response.read(2_000_001)
        except HTTPError as error:
            if error.code == 404:
                continue
            raise
        if len(html) > 2_000_000:
            raise ValueError('Stats NZ release page exceeds size limit')
        page = html.decode('utf-8').replace('\\/', '/')
        paths = set(re.findall(
            rf'/assets/Uploads/[^"<>\\\s]*new-zealand-business-demography-statistics-at-february-{year}\.xlsx',
            page, re.I))
        if len(paths) != 1:
            raise ValueError(f'Stats NZ {year} workbook link missing or ambiguous')
        return year, url, 'https://www.stats.govt.nz' + paths.pop()
    raise ValueError('No Stats NZ business demography release found since 2026')


def parse_table(book, edition):
    if 'Table 11' not in book:
        raise ValueError('Stats NZ survival table missing')
    rows = list(book['Table 11'].values)
    if (len(rows) < 200 or 'Survival rates' not in str(rows[2][0])
            or 'enterprise births by industry' not in str(rows[2][0])
            or rows[5][0] != 'Industry (ANZSIC06)'):
        raise ValueError('Stats NZ survival table heading changed')
    years = {value: column for column, value in enumerate(rows[6]) if type(value) is int}
    if (not years or sorted(years) != list(range(min(years), edition + 1))
            or max(years) != edition):
        raise ValueError('Stats NZ survival reference years changed')
    result = {'NZL': {}, **{code: {} for code in INDUSTRIES}}
    english = {}
    cohorts = []
    for index, row in enumerate(rows):
        match = re.fullmatch(r'Enterprise births in (20\d{2})', str(row[0]))
        if not match:
            continue
        cohort = int(match.group(1))
        if cohort >= edition or cohort in cohorts:
            raise ValueError(f'Unexpected Stats NZ birth cohort {cohort}')
        cohorts.append(cohort)
        for category_row in rows[index + 1:index + 21]:
            name = str(category_row[0]).strip()
            code = 'NZL' if name == 'All industries' else name[:1]
            if code not in result or (code != 'NZL' and not re.fullmatch(r'[A-S]  .+', name)):
                raise ValueError(f'Unexpected Stats NZ industry: {name}')
            if code in result and cohort in result[code]:
                raise ValueError(f'Duplicate Stats NZ industry/cohort: {code}/{cohort}')
            if code in english and english[code] != name:
                raise ValueError(f'Stats NZ industry name changed within workbook: {code}')
            english[code] = name
            values = {}
            for age in AGES:
                observation_year = cohort + age
                if observation_year not in years:
                    continue
                value = category_row[years[observation_year]]
                if type(value) not in (int, float) or not 0 <= value <= 100:
                    raise ValueError(f'Invalid Stats NZ survival rate: {code}/{cohort}/{age}: {value}')
                values[age] = value
            result[code][cohort] = values
        if any(cohort not in result[code] for code in result):
            raise ValueError(f'Stats NZ {cohort} has missing industry rows')
    if not cohorts or cohorts != list(range(cohorts[0], cohorts[-1] + 1)):
        raise ValueError('Stats NZ birth cohorts missing or out of order')
    if set(english) != set(result) or cohorts[-1] != edition - 2:
        raise ValueError('Stats NZ industry or latest cohort coverage changed')
    if not all(result[code][cohorts[0]].get(10) is not None for code in result):
        raise ValueError('Stats NZ table has no ten-year cohort')
    return result, english


def old_series(previous, scope, code, age):
    identifier = f'nzl-enterprise-survival-{age}y' if scope == 'national' else f'nzl-enterprise-survival-{code.lower()}-{age}y'
    if scope == 'national':
        return previous.get('series', {}).get(identifier, {})
    group = next((item for item in previous.get('groups', []) if item.get('id') == code), {})
    return next((item for item in group.get('series', []) if item.get('id') == identifier), {})


def make_series(scope, code, label, name, age, values, previous, edition, release, download):
    old = old_series(previous, scope, code, age)
    previous_rows = {row[0]: row for row in old.get('data', {}).get('NZL', [])}
    for cohort, rates in values[code].items():
        if age not in rates:
            continue
        period = str(cohort)
        value = rates[age]
        if period not in previous_rows or previous_rows[period][1] != value:
            previous_rows[period] = [period, value, '暫定',
                                     f'{cohort} 年出生；{cohort + age} 年 2 月觀察；Stats NZ {edition} 年版。']
    if not previous_rows:
        raise ValueError(f'No Stats NZ observations for {code}/{age}')
    identifier = f'nzl-enterprise-survival-{age}y' if scope == 'national' else f'nzl-enterprise-survival-{code.lower()}-{age}y'
    subject = '紐西蘭全國' if scope == 'national' else f'紐西蘭「{label}」行業'
    source_versions = {item['url']: item for item in old.get('sourceVersions', [])}
    source_versions[download] = {'label': f'{edition} 年版', 'url': download}
    return {
        'id': identifier, 'topic': 'development', 'provider': 'Stats NZ',
        'label': f'{age}年存活率', 'unit': '%',
        'description': (f'{subject}官方認定的企業出生批次，在出生後第 {age} 年的 2 月仍屬統計範圍的比例；'
                        '每個中間年度也必須仍在範圍內。統計限經濟顯著企業，並非所有企業。'),
        'frequency': '年度', 'periodLabel': '企業出生年（2 月）',
        'indicator': f'Stats NZ Business Demography · Table 11 · {name} · age {age}',
        'source': release, 'sourceDownload': download, 'methodology': METHOD,
        'sourceVersions': list(source_versions.values()),
        'sourceOrganization': '紐西蘭統計局（Stats NZ）',
        'sourceNote': ('Stats NZ Table 11 原表比例；企業出生不等於所有進入（entries）；'
                       '重新活躍是否計入取決於停業期及官方判定。原表全部數值屬暫定，可能在下一版修訂；'
                       '每列註明首次擷取或最近修訂的官方版本。'),
        'sourceNoteLanguage': 'zh-Hant',
        'databaseUpdatedAt': str(edition), 'sourceVersionLabel': '官方工作簿參考年（2 月）',
        'data': {'NZL': [previous_rows[period] for period in sorted(previous_rows)]},
    }


def build_snapshot(scope, values, names, previous, edition, release, download):
    if scope == 'national':
        series = {f'nzl-enterprise-survival-{age}y': make_series(
            scope, 'NZL', '紐西蘭', names['NZL'], age, values, previous, edition, release, download)
            for age in AGES}
        return {'databaseUpdatedAt': str(edition), 'series': series}
    groups = []
    for code, label in INDUSTRIES.items():
        series = [make_series(scope, code, label, names[code], age, values,
                              previous, edition, release, download) for age in AGES]
        groups.append({'id': code, 'label': label, 'source': release,
                       'latestObservation': edition, 'series': series})
    return {'databaseUpdatedAt': str(edition), 'groups': groups}


def review(snapshot, previous, scope):
    if int(previous.get('databaseUpdatedAt', '0')) > int(snapshot['databaseUpdatedAt']):
        raise ValueError('Stats NZ release year moved backwards')
    old = previous.get('series', {}) if scope == 'national' else {
        series['id']: series for group in previous.get('groups', []) for series in group['series']}
    new = snapshot['series'] if scope == 'national' else {
        series['id']: series for group in snapshot['groups'] for series in group['series']}
    added = revised = 0
    for identifier, series in new.items():
        old_rows = {row[0]: row for row in old.get(identifier, {}).get('data', {}).get('NZL', [])}
        new_rows = {row[0]: row for row in series['data']['NZL']}
        if old_rows.keys() - new_rows.keys():
            raise ValueError(f'Stats NZ historical cohort disappeared: {identifier}')
        added += len(new_rows.keys() - old_rows.keys())
        revised += sum(new_rows[period][1] != row[1] for period, row in old_rows.items())
    source = next(iter(new.values()))['sourceDownload']
    print(f'review: Stats NZ scope={scope}; edition={snapshot["databaseUpdatedAt"]}; '
          f'series={len(new)}; added={added}; revised={revised}; source={source}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write validated candidate snapshots.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        edition, release, download = latest_release()
        raw = request(download)
        if not raw.startswith(b'PK\x03\x04') or len(raw) > 20_000_000:
            raise ValueError('Stats NZ workbook is missing, invalid, or too large')
        values, names = parse_table(load_workbook(BytesIO(raw), read_only=True, data_only=True), edition)
        for scope, topic in [('national', NATIONAL_TOPIC), ('industry', INDUSTRY_TOPIC)]:
            previous = read_topic(topic)
            snapshot = build_snapshot(scope, values, names, previous, edition, release, download)
            review(snapshot, previous, scope)
            if snapshot == previous:
                print(f'Stats NZ {scope} snapshot is up to date.')
            elif args.write:
                write_topic(topic, snapshot)
                print(f'Wrote Stats NZ {scope} candidate snapshot.')
            else:
                print(f'Stats NZ {scope} has changes. Run with --write to save.')
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.exit(1, f'Stats NZ enterprise survival: {error}\n')


if __name__ == '__main__':
    main()
