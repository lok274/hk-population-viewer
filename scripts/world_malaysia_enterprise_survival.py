"""Refresh Malaysian registered-company cohort survival from DOSM workbooks."""

import argparse
from collections import defaultdict
from datetime import datetime
from html import unescape
from io import BytesIO
import math
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_snapshot import read_topic, write_topic


INDEX = 'https://www.dosm.gov.my/portal-main/release-subthemes/social-indicators'
SEED = 'https://www.dosm.gov.my/uploads/release-content/file_20260331135135.xlsx'
TOPICS = {
    'national': 'development-malaysia-enterprise-survival',
    'industry': 'malaysia-enterprise-survival-industries',
    'state': 'malaysia-enterprise-survival-states',
}
AGES = (1, 2, 3, 4, 5)
INDUSTRIES = {
    'Agriculture': ('AGRI', '農林漁業'),
    'Mining and quarrying': ('MINING', '採礦及採石業'),
    'Manufacturing': ('MANUFACTURING', '製造業'),
    'Construction': ('CONSTRUCTION', '建造業'),
    'Services': ('SERVICES', '服務業'),
}
STATES = {
    'Johor': ('MY-01', '柔佛'), 'Kedah': ('MY-02', '吉打'),
    'Kelantan': ('MY-03', '吉蘭丹'), 'Melaka': ('MY-04', '馬六甲'),
    'Negeri Sembilan': ('MY-05', '森美蘭'), 'Pahang': ('MY-06', '彭亨'),
    'Pulau Pinang': ('MY-07', '檳城'), 'Perak': ('MY-08', '霹靂'),
    'Perlis': ('MY-09', '玻璃市'), 'Selangor': ('MY-10', '雪蘭莪'),
    'Terengganu': ('MY-11', '登嘉樓'), 'Sabah': ('MY-12', '沙巴'),
    'Sarawak': ('MY-13', '砂拉越'),
    'W.P. Kuala Lumpur': ('MY-14', '吉隆坡聯邦直轄區'),
    'W.P. Labuan': ('MY-15', '納閩聯邦直轄區'),
    'W.P. Putrajaya': ('MY-16', '布城聯邦直轄區'),
}


def request(url, limit=1_000_000):
    if urlparse(url).hostname != 'www.dosm.gov.my':
        raise ValueError(f'Non-DOSM source: {url}')
    with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}),
                 timeout=60) as response:
        final = response.geturl()
        if urlparse(final).hostname != 'www.dosm.gov.my':
            raise ValueError(f'Unexpected DOSM redirect: {final}')
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError(f'DOSM response exceeds {limit} bytes: {final}')
        return raw, final


def latest_release():
    index = request(INDEX)[0].decode('utf-8')
    match = re.search(r'<a href="([^"]*release-content/business-demography-\d{4})"[^>]*>'
                      r'(?:(?!</a>).)*?<h5[^>]*>Business Demography</h5>', index, re.S)
    if not match:
        raise ValueError('DOSM latest Business Demography link missing')
    source = urljoin(INDEX, unescape(match.group(1)))
    edition = int(re.search(r'-(\d{4})$', source).group(1))
    page = request(source)[0].decode('utf-8')
    released = re.search(r'Latest Release\s*:\s*(\d{1,2} [A-Za-z]+ \d{4})', page)
    data = re.search(r'<div id="data"[^>]*>.*?<a[^>]*href="([^"]*release-document-log\?'
                     r'release_document_id=\d+[^"]*)"', page, re.S)
    if not released or not data:
        raise ValueError('DOSM release date or official XLSX link missing')
    if page.count('<div id="publication"') != 1:
        raise ValueError('DOSM full-publication section missing or duplicated')
    publication = page.split('<div id="publication"', 1)[1]
    reports = re.findall(r'href="([^"]*release-document-log\?release_document_id=\d+[^"]*)"',
                         publication)
    if len(reports) != 1:
        raise ValueError('DOSM full-publication PDF link missing or ambiguous')
    release_date = datetime.strptime(released.group(1), '%d %B %Y').date().isoformat()
    if int(release_date[:4]) < edition:
        raise ValueError('DOSM publication date precedes reference year')
    report_link = urljoin(source, unescape(reports[0]))
    if urlparse(report_link).hostname != 'www.dosm.gov.my':
        raise ValueError(f'Non-DOSM publication link: {report_link}')
    with urlopen(Request(report_link, headers={
            'User-Agent': 'Global-Economy-Statistics-Viewer/1.0',
            'Range': 'bytes=0-15'}), timeout=60) as response:
        method = response.geturl()
        size = re.fullmatch(r'bytes 0-15/(\d+)', response.headers.get('Content-Range', ''))
        filename = re.fullmatch(r'/uploads/release-content/file_(\d{4})\d{10}\.pdf',
                                urlparse(method).path)
        if (response.status != 206 or urlparse(method).hostname != 'www.dosm.gov.my'
                or response.headers.get_content_type() != 'application/pdf'
                or not size or not 100_000 < int(size.group(1)) < 50_000_000
                or response.read(16)[:5] != b'%PDF-'
                or not filename or not edition <= int(filename.group(1)) <= datetime.now().year):
            raise ValueError(f'Unexpected DOSM full-publication PDF: {method}')
    prose = re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', page)))
    headline = re.search(
        r'five-year survival rate for enterprises established in (\d{4}) '
        r'and surviving until (\d{4}) stood at (\d+(?:\.\d+)?) per cent',
        prose, re.I)
    if not headline or (int(headline.group(1)), int(headline.group(2))) != (edition - 5, edition):
        raise ValueError('DOSM release headline does not identify the latest five-year cohort')
    return (edition, source, urljoin(source, unescape(data.group(1))),
            release_date, float(headline.group(3)), method)


def workbook(url):
    raw, final = request(url, limit=5_000_000)
    if not final.endswith('.xlsx') or not raw.startswith(b'PK\x03\x04'):
        raise ValueError(f'DOSM data is not XLSX: {final}')
    return load_workbook(BytesIO(raw), read_only=True, data_only=True), final


def reading(row, births_index, count_index, rate_index, birth_year, age, edition):
    births, count, rate = row[births_index], row[count_index], row[rate_index]
    if birth_year + age > edition:
        if count not in (None, 0, '-', '–') or rate not in (None, 0, '-', '–'):
            raise ValueError(f'Unexpected future DOSM survival value: {birth_year}/{age}')
        return None
    if not isinstance(births, (int, float)) or births <= 0:
        raise ValueError(f'Invalid DOSM cohort size: {birth_year}/{births}')
    if not isinstance(count, (int, float)) or not 0 <= count <= births:
        raise ValueError(f'Invalid DOSM survivor count: {birth_year}/{age}/{count}')
    if not isinstance(rate, (int, float)) or not math.isfinite(rate) or not 0 <= rate <= 100:
        raise ValueError(f'Invalid DOSM survival rate: {birth_year}/{age}/{rate}')
    if abs(rate - count / births * 100) > 0.051:
        raise ValueError(f'DOSM survivor count/rate mismatch: {birth_year}/{age}')
    return round(rate, 1)


def collect(workbook_file, edition, legacy):
    names = ('JADUAL_5', 'JADUAL_6', 'JADUAL_8') if legacy else (
        'JADUAL_2.1', 'JADUAL_2.2', 'JADUAL_2.3')
    if not set(names) <= set(workbook_file.sheetnames):
        raise ValueError(f'DOSM survival worksheets changed: {workbook_file.sheetnames}')
    if not legacy:
        headings = (
            (names[0], 2, 1, f'Number and survival rates for enterprise births in {edition - 5}-{edition - 1}'),
            (names[1], 2, 1, f'Number and survival rates by sector and sub-sector for enterprise births in {edition - 5}'),
            (names[2], 2, 2, f'Number and survival rates by state for enterprise births in {edition - 5}'),
        )
        for sheet, row, column, expected in headings:
            if expected not in str(workbook_file[sheet].cell(row, column).value):
                raise ValueError(f'DOSM survival table heading changed: {sheet}')
        for sheet, row in ((names[0], 5), (names[1], 6), (names[2], 6)):
            for age in AGES:
                column = 9 + 4 * (age - 1)
                if 'Survival rate' not in str(workbook_file[sheet].cell(row, column).value):
                    raise ValueError(f'DOSM survival rate column changed: {sheet}/{age}')
    result = {scope: {} for scope in TOPICS}
    cohort_sizes = {scope: defaultdict(dict) for scope in TOPICS}

    # Table 5 / Table 2.1: national birth cohorts.
    for row in workbook_file[names[0]].iter_rows(values_only=True):
        birth = row[1 if legacy else 2]
        if not isinstance(birth, int) or birth < 2000 or birth >= edition:
            continue
        births_index = 2 if legacy else 4
        if birth in cohort_sizes['national']['MYS']:
            raise ValueError(f'Duplicate DOSM national birth cohort: {birth}')
        cohort_sizes['national']['MYS'][birth] = row[births_index]
        for age in AGES:
            count_index = (4 + 2 * (age - 1)) if legacy else (6 + 4 * (age - 1))
            rate_index = count_index + (1 if legacy else 2)
            value = reading(row, births_index, count_index, rate_index, birth, age, edition)
            if value is not None:
                result['national'][('MYS', age, birth)] = value

    # Table 6 / Table 2.2: the five broad, mutually exclusive sectors.
    rows = list(workbook_file[names[1]].iter_rows(values_only=True))
    birth = None
    for index, row in enumerate(rows):
        title = row[0]
        if isinstance(title, str):
            match = re.search(r'(?:Enterprise Births in|enterprise births in) (\d{4})', title)
            if match:
                birth = int(match.group(1))
        category = str(row[1]).strip() if row[1] is not None else ''
        if category not in INDUSTRIES:
            continue
        if birth is None:
            raise ValueError('DOSM industry has no birth cohort heading')
        key = INDUSTRIES[category][0]
        values = next((prior for prior in reversed(rows[max(0, index - 3):index])
                       if isinstance(prior[3 if legacy else 4], (int, float))), None)
        if values is None or birth in cohort_sizes['industry'][key]:
            raise ValueError(f'Invalid or duplicate DOSM industry: {category}/{birth}')
        births_index = 3 if legacy else 4
        cohort_sizes['industry'][key][birth] = values[births_index]
        for age in AGES:
            count_index = (5 + 4 * (age - 1)) if legacy else (6 + 4 * (age - 1))
            rate_index = count_index + 2
            value = reading(values, births_index, count_index, rate_index, birth, age, edition)
            if value is not None:
                result['industry'][(key, age, birth)] = value

    # Table 8 / Table 2.3: 13 states and three federal territories.
    birth = None
    for row in workbook_file[names[2]].iter_rows(values_only=True):
        heading = row[0] if legacy else row[1]
        if isinstance(heading, str):
            match = re.search(r'(?:Enterprise Births in|enterprise births in) (\d{4})', heading)
            if match:
                birth = int(match.group(1))
        category = str(row[1 if legacy else 2]).strip() if row[1 if legacy else 2] is not None else ''
        if category not in STATES:
            continue
        if birth is None:
            raise ValueError('DOSM state has no birth cohort heading')
        key = STATES[category][0]
        if birth in cohort_sizes['state'][key]:
            raise ValueError(f'Duplicate DOSM state: {category}/{birth}')
        births_index = 2 if legacy else 4
        cohort_sizes['state'][key][birth] = row[births_index]
        for age in AGES:
            count_index = (3 + 2 * (age - 1)) if legacy else (6 + 4 * (age - 1))
            rate_index = count_index + (1 if legacy else 2)
            value = reading(row, births_index, count_index, rate_index, birth, age, edition)
            if value is not None:
                result['state'][(key, age, birth)] = value

    cohorts = cohort_sizes['national']['MYS']
    expected_cohorts = set(range(2017, 2024)) if legacy else set(range(edition - 5, edition))
    if set(cohorts) != expected_cohorts:
        raise ValueError(f'DOSM national cohort years changed: {set(cohorts)}')
    for scope, expected in [('industry', set(key for key, _ in INDUSTRIES.values())),
                            ('state', set(key for key, _ in STATES.values()))]:
        if set(cohort_sizes[scope]) != expected:
            raise ValueError(f'DOSM {scope} coverage changed')
        for birth, count in cohorts.items():
            if sum(cohort_sizes[scope][key].get(birth, 0) for key in expected) != count:
                raise ValueError(f'DOSM {scope} cohort size disagrees with national: {birth}')
    return result


def previous_series(snapshot, scope, key, age):
    identifier = series_id(scope, key, age)
    if scope == 'national':
        series = snapshot.get('series', {}).get(identifier, {})
    else:
        series = next((item for group in snapshot.get('groups', []) for item in group['series']
                       if item['id'] == identifier), {})
    return series


def series_id(scope, key, age):
    suffix = '' if scope == 'national' else '-' + key.lower()
    return f'mys-registered-company-survival{suffix}-{age}y'


def build_series(scope, key, label, age, observations, previous, edition, source,
                 download, released, method):
    prior = previous_series(previous, scope, key, age)
    old = {row[0]: row for row in prior.get('data', {}).get(
        'MYS' if scope == 'industry' else key, [])}
    versions = [{'label': '2024 年版', 'url': SEED}]
    for item in [*prior.get('sourceVersions', []),
                 {'label': f'{edition} 年版', 'url': download}]:
        if (not isinstance(item, dict) or urlparse(item.get('url', '')).hostname != 'www.dosm.gov.my'
                or not item.get('label')):
            raise ValueError(f'Invalid DOSM source version: {item}')
        if item['url'] not in {known['url'] for known in versions}:
            versions.append({'label': item['label'], 'url': item['url']})
    for (geo, years, period), (value, version) in observations[scope].items():
        if (geo, years) != (key, age):
            continue
        year = str(period)
        if year not in old or old[year][1] != value:
            old[year] = [year, value, '',
                         f'公司登記出生年：{period}；存活觀察年：{period + age}；DOSM {version} 版。']
    rows = [old[period] for period in sorted(old)]
    if not rows or int(rows[-1][0]) != edition - age:
        raise ValueError(f'DOSM {scope}/{key}/{age} latest observation missing')
    area = '馬來西亞全國' if scope == 'national' else (
        f'馬來西亞行業「{label}」' if scope == 'industry' else f'馬來西亞州／直轄區「{label}」')
    table = '2.1' if scope == 'national' else ('2.2' if scope == 'industry' else '2.3')
    return {
        'id': series_id(scope, key, age), 'topic': 'development', 'provider': 'DOSM',
        'label': f'{age}年存活率', 'unit': '%',
        'description': (f'{area}同一年新登記的公司，到第 {age} 年仍未從公司註冊處除名的比例。'
                        '涵蓋按馬來西亞《公司法》註冊的公司；「存活」按法律登記狀態判定，'
                        '不能直接視作仍有營業額或僱員，亦不包括所有個體商戶。'),
        'frequency': '年度', 'periodLabel': '公司登記出生年',
        'indicator': f'DOSM Business Demography · Table {table} · {key} · {age}-year survival',
        'source': source, 'sourceDownload': download, 'sourceVersions': versions,
        'methodology': method,
        'sourceOrganization': '馬來西亞統計局（Department of Statistics Malaysia）',
        'sourceNote': (f'DOSM《Business Demography {edition}》，{released} 發布，表 {table}。'
                       '「新生」是公司註冊處的新登記，不等於有經濟活動的新企業。'
                       '橫軸是公司登記出生年，實際觀察年為出生年加存活年期。'
                       '沿用官方一位小數的存活率；尚未到觀察年的批次不當作零。'
                       f'方法連結為 DOSM {edition} 年版完整報告；新年度口徑須於待審 PR 核對。'),
        'sourceNoteLanguage': 'zh-Hant',
        'databaseUpdatedAt': str(edition), 'sourceVersionLabel': '原表存活觀察截止年',
        'data': {'MYS' if scope == 'industry' else key: rows},
    }


def build_snapshot(scope, observations, previous, edition, source, download, released, method):
    if scope == 'national':
        series = {series_id(scope, 'MYS', age): build_series(
            scope, 'MYS', '馬來西亞', age, observations, previous, edition,
            source, download, released, method) for age in AGES}
        return {'databaseUpdatedAt': str(edition), 'latestObservation': edition,
                'latestBirthYear': edition - 1, 'series': series}
    categories = INDUSTRIES if scope == 'industry' else STATES
    groups = []
    for english, (key, label) in categories.items():
        series = [build_series(scope, key, label, age, observations, previous,
                               edition, source, download, released, method) for age in AGES]
        groups.append({'id': key, 'label': label, 'source': source,
                       'latestObservation': edition, 'latestBirthYear': edition - 1,
                       'series': series})
    return {'databaseUpdatedAt': str(edition), 'latestObservation': edition,
            'latestBirthYear': edition - 1, 'groups': groups}


def data_changes(snapshot, previous):
    def index(value):
        series = value.get('series', {}).values() if 'series' in value else (
            item for group in value.get('groups', []) for item in group['series'])
        return {(item['id'], geography, row[0]): row[1]
                for item in series for geography, rows in item['data'].items() for row in rows}

    current, old = index(snapshot), index(previous)
    if old.keys() - current.keys():
        raise ValueError('DOSM historical observations disappeared')
    added = len(current.keys() - old.keys())
    revised = sum(current[key] != value for key, value in old.items())
    return added, revised


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write validated candidate snapshots.')
    args = parser.parse_args()
    edition, source, document, released, headline, method = latest_release()
    if edition < 2025:
        raise ValueError(f'DOSM latest release is older than supported format: {edition}')
    if edition > 2025:
        print(f'review: DOSM {edition} | METHOD REVIEW REQUIRED: confirm registration, '
              f'survival and classification definitions against the new full report | {method}')
    seed_book, _ = workbook(SEED)
    current_book, current_url = workbook(document)
    seed = collect(seed_book, 2024, legacy=True)
    current = collect(current_book, edition, legacy=False)
    observations = {scope: {key: (value, 2024) for key, value in seed[scope].items()}
                    for scope in TOPICS}
    for scope in TOPICS:
        observations[scope].update({key: (value, edition) for key, value in current[scope].items()})
    if current['national'][('MYS', 5, edition - 5)] != headline:
        raise ValueError('DOSM workbook national five-year rate disagrees with release headline')
    snapshots = {}
    for scope, topic in TOPICS.items():
        previous = read_topic(topic)
        if int(previous.get('databaseUpdatedAt', '0')) > edition:
            raise ValueError(f'DOSM {scope} release moved backwards')
        snapshot = build_snapshot(scope, observations, previous, edition,
                                  source, current_url, released, method)
        snapshots[topic] = (snapshot, previous)
        groups = snapshot.get('groups', [])
        added, revised = data_changes(snapshot, previous)
        count = len(snapshot.get('series', {})) if not groups else sum(len(g['series']) for g in groups)
        print(f'review: DOSM {edition} | {scope} | groups={len(groups) if groups else 1} '
              f'| series={count} | added={added} | revised={revised} '
              f'| changed={snapshot != previous} | source={source} '
              f'| workbook={current_url} | methodology={method}')
    for topic, (snapshot, previous) in snapshots.items():
        if snapshot != previous and args.write:
            write_topic(topic, snapshot)
            print(f'Wrote {topic}.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'DOSM survival update skipped: {error}', file=sys.stderr)
        raise SystemExit(1) from error
