"""Refresh ABS business-entry survival rates by industry and state."""

import argparse
from datetime import date
from io import BytesIO
import json
import math
import re
import sys
from urllib.parse import urljoin

from openpyxl import load_workbook

from world_development_sdg import request
from world_snapshot import read_topic, write_topic


LATEST = ('https://www.abs.gov.au/statistics/economy/business-indicators/'
          'counts-australian-businesses-including-entries-and-exits/latest-release')
ROOT = LATEST.rsplit('/', 1)[0] + '/'
METHOD = 'https://www.abs.gov.au/methodologies/counts-australian-businesses-including-entries-and-exits-methodology'
TOPICS = {
    'industry': 'australia-enterprise-survival-industries',
    'state': 'australia-enterprise-survival-states',
    'national': 'development-enterprise-au',
}
INDUSTRIES = {
    'Agriculture, Forestry and Fishing': ('A', '農林漁業'),
    'Mining': ('B', '採礦業'),
    'Manufacturing': ('C', '製造業'),
    'Electricity, Gas, Water and Waste Services': ('D', '電力、燃氣、水及廢物處理'),
    'Construction': ('E', '建造業'),
    'Wholesale Trade': ('F', '批發業'),
    'Retail Trade': ('G', '零售業'),
    'Accommodation and Food Services': ('H', '住宿及餐飲服務'),
    'Transport, Postal and Warehousing': ('I', '運輸、郵政及倉儲'),
    'Information Media and Telecommunications': ('J', '資訊媒體及電訊'),
    'Financial and Insurance Services': ('K', '金融及保險服務'),
    'Rental, Hiring and Real Estate Services': ('L', '租賃及房地產服務'),
    'Professional, Scientific and Technical Services': ('M', '專業、科學及技術服務'),
    'Administrative and Support Services': ('N', '行政及支援服務'),
    'Public Administration and Safety': ('O', '公共行政及安全'),
    'Education and Training': ('P', '教育及培訓'),
    'Health Care and Social Assistance': ('Q', '醫療保健及社會援助'),
    'Arts and Recreation Services': ('R', '藝術及康樂服務'),
    'Other Services': ('S', '其他服務'),
}
STATES = {
    'New South Wales': ('NSW', '新南威爾士州'),
    'Victoria': ('VIC', '維多利亞州'),
    'Queensland': ('QLD', '昆士蘭州'),
    'South Australia': ('SA', '南澳州'),
    'Western Australia': ('WA', '西澳州'),
    'Tasmania': ('TAS', '塔斯曼尼亞州'),
    'Northern Territory': ('NT', '北領地'),
    'Australian Capital Territory': ('ACT', '澳洲首都領地'),
}


def current_release():
    html = request(LATEST).decode('utf-8')
    pattern = (r'href="(/statistics/economy/business-indicators/'
               r'counts-australian-businesses-including-entries-and-exits/'
               r'jul([0-9]{4})-jun([0-9]{4})/8165DC01\.xlsx)"')
    match = re.search(pattern, html, re.I)
    if not match:
        raise ValueError('ABS latest release has no Data cube 1 workbook')
    start, end = int(match.group(2)), int(match.group(3))
    if end != start + 4 or end > date.today().year:
        raise ValueError('Unexpected ABS latest release period')
    return end, urljoin('https://www.abs.gov.au', match.group(1))


def workbook_for(end):
    return urljoin(ROOT, f'jul{end - 4}-jun{end}/8165DC01.xlsx')


def parse_table(sheet, names, edition):
    rows = list(sheet.values)
    if not rows or not any('8165.0 Counts of Australian Businesses' in str(cell)
                           for row in rows[:4] for cell in row if cell is not None):
        raise ValueError(f'ABS {edition} {sheet.title} is not an ABS workbook')
    header = next((row for row in rows[:8] if 'Entries in ' in str(row[1])), None)
    if header is None or len(header) < 8:
        raise ValueError(f'ABS {edition} {sheet.title} entry header changed')
    cohort = re.fullmatch(r'Entries in ([0-9]{4})-([0-9]{2})', str(header[1]))
    if not cohort or int(cohort.group(1)) != edition - 4 or int(cohort.group(2)) != (edition - 3) % 100:
        raise ValueError(f'ABS {edition} {sheet.title} cohort changed')
    for age, column in [(1, 3), (2, 5), (3, 7)]:
        if (header[column - 1] != f'Survived to June {edition - 3 + age}'
                or str(header[column]).lower() != 'survival rate'):
            raise ValueError(f'ABS {edition} {sheet.title} survival columns changed')
    result = {}
    for row in rows:
        english = row[0]
        if english not in names:
            continue
        if english in result:
            raise ValueError(f'Duplicate ABS {edition} {sheet.title} category: {english}')
        key, label = names[english]
        values = []
        for age, column in [(1, 3), (2, 5), (3, 7)]:
            raw = row[column]
            if isinstance(raw, str):
                try:
                    value = float(raw.replace(',', ''))
                except ValueError as error:
                    raise ValueError(f'Invalid ABS survival rate: {english}/{age}/{raw}') from error
            else:
                value = raw
            if type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= 100:
                raise ValueError(f'Invalid ABS survival rate: {english}/{age}/{value}')
            values.append([str(edition - 3 + age), value, '',
                           f'進入統計範圍批次：{edition - 4}–{edition - 3} 財年；ABS {edition} 版。'])
        result[key] = {'label': label, 'english': english, 'rows': values}
    if set(result) != {key for key, _ in names.values()}:
        raise ValueError(f'ABS {edition} {sheet.title} categories changed')
    return result


def read_release(edition, url):
    raw = request(url)
    if not raw.startswith(b'PK\x03\x04'):
        raise ValueError(f'ABS {edition} workbook is not XLSX')
    workbook = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    if not {'Table 3', 'Table 6'} <= set(workbook.sheetnames):
        raise ValueError(f'ABS {edition} survival tables missing')
    industries = parse_table(workbook['Table 3'], INDUSTRIES, edition)
    states = parse_table(workbook['Table 6'], STATES, edition)
    national_industry = parse_table(workbook['Table 3'], {'All Industries': ('AUS', '澳洲')}, edition)
    national_state = parse_table(workbook['Table 6'], {'Australia': ('AUS', '澳洲')}, edition)
    if national_industry['AUS']['rows'] != national_state['AUS']['rows']:
        raise ValueError(f'ABS {edition} national rates disagree between tables 3 and 6')
    return {'industry': industries, 'state': states, 'national': national_industry}


def old_rows(previous, scope, key, age):
    if scope == 'national':
        series = previous.get('series', {}).get(f'aus-enterprise-survival-{age}y', {})
        return series.get('data', {}).get('AUS', [])
    group = next((item for item in previous.get('groups', []) if item['id'] == key), None)
    series = next((item for item in group['series'] if item['id'] == f'aus-enterprise-survival-{key.lower()}-{age}y'), None) if group else None
    return series.get('data', {}).get(key, []) if series else []


def make_series(scope, key, label, english, age, releases, previous, latest, latest_url):
    data = {row[0]: row for row in old_rows(previous, scope, key, age)}
    for edition, release in releases.items():
        row = release[scope][key]['rows'][age - 1]
        data[row[0]] = row
    # The current and two preceding editions are rechecked; older rows remain
    # traceable to their original ABS release when they roll out of this window.
    timeline = [data[period] for period in sorted(data)]
    identifier = f'aus-enterprise-survival-{age}y' if scope == 'national' else f'aus-enterprise-survival-{key.lower()}-{age}y'
    category = '澳洲全國' if scope == 'national' else ('澳洲行業「' + label + '」' if scope == 'industry' else '澳洲州／領地「' + label + '」')
    table = 3 if scope in ('industry', 'national') else 6
    return {
        'id': identifier, 'topic': 'development', 'provider': 'ABS',
        'label': f'{age}年存活率', 'unit': '%',
        'description': (f'{category}在同一財年進入統計範圍的市場業務，'
                        f'到其後第 {age} 年 6 月仍有經濟活動的比例。進入包括新設及重新活躍；包括沒有僱員的業務；'
                        '排除一般政府、澳洲儲備銀行及服務住戶的非牟利機構。'),
        'frequency': '年度', 'periodLabel': '存活觀察年（6 月）',
        'indicator': f'ABS 8165.0 · Data cube 1 · Table {table} · {english} · age {age}',
        'source': LATEST, 'sourceDownload': latest_url, 'methodology': METHOD,
        'sourceOrganization': '澳洲統計局（Australian Bureau of Statistics）',
        'sourceNote': (f'ABS Counts of Australian Businesses, including Entries and Exits, '
                       f'Data cube 1 Table {table}; {english}; original published survival rate, '
                       'not computed from rounded counts. ' +
                       ' '.join(workbook_for(year) for year in sorted(releases))),
        'databaseUpdatedAt': str(latest), 'sourceVersionLabel': '原表最新觀察年',
        'data': {key: timeline},
    }


def build_snapshot(scope, releases, previous, latest, latest_url):
    if scope == 'national':
        series = {f'aus-enterprise-survival-{age}y': make_series(scope, 'AUS', '澳洲',
                    'All Industries', age, releases, previous, latest, latest_url)
                  for age in (1, 2, 3)}
        return {'databaseUpdatedAt': str(latest), 'series': series}
    names = INDUSTRIES if scope == 'industry' else STATES
    groups = []
    for english, (key, label) in names.items():
        series = [make_series(scope, key, label, english, age, releases, previous, latest, latest_url)
                  for age in (1, 2, 3)]
        groups.append({'id': key, 'label': label, 'source': LATEST,
                       'latestObservation': latest, 'series': series})
    return {'databaseUpdatedAt': str(latest), 'groups': groups}


def review(snapshot, previous, scope):
    if int(previous.get('databaseUpdatedAt', '0')) > int(snapshot['databaseUpdatedAt']):
        raise ValueError('ABS publication year moved backwards')
    old = previous.get('series', {}) if scope == 'national' else {
        item['id']: item for group in previous.get('groups', []) for item in group['series']}
    current = snapshot['series'] if scope == 'national' else {
        item['id']: item for group in snapshot['groups'] for item in group['series']}
    added = revised = 0
    for identifier, series in current.items():
        old_data = {row[0]: row for row in next(iter(old.get(identifier, {}).get('data', {'_': []}).values()))}
        new_data = {row[0]: row for row in next(iter(series['data'].values()))}
        if old_data.keys() - new_data.keys():
            raise ValueError(f'ABS historical observation disappeared: {identifier}')
        added += len(new_data.keys() - old_data.keys())
        revised += sum(new_data[period] != row for period, row in old_data.items())
    print(f'ABS {scope}: {len(current)} series; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write validated candidate snapshots.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        latest, latest_url = current_release()
        releases = {year: read_release(year, latest_url if year == latest else workbook_for(year))
                    for year in range(max(2024, latest - 2), latest + 1)}
        for scope, topic in TOPICS.items():
            previous = read_topic(topic)
            snapshot = build_snapshot(scope, releases, previous, latest, latest_url)
            review(snapshot, previous, scope)
            if snapshot == previous:
                print(f'ABS {scope} snapshot is up to date.')
            elif args.write:
                write_topic(topic, snapshot)
                print(f'Wrote ABS {scope} candidate snapshot.')
            else:
                print(f'ABS {scope} has changes. Run with --write to save.')
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
        parser.exit(1, f'ABS business survival: {error}\n')


if __name__ == '__main__':
    main()
