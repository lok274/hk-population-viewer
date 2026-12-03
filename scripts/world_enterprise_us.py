"""Refresh U.S. business formation and job gains from the Census BDS release."""

import argparse
import csv
from datetime import date
import io
import re
import sys

from world_development_sdg import request
from world_snapshot import annual_window, read_topic, write_topic


SNAPSHOT = 'development-enterprise-us'
SOURCE = 'https://www.census.gov/programs-surveys/bds/data.Datasets.html'
METHOD = 'https://www.census.gov/programs-surveys/bds/documentation/methodology.html'
DOWNLOAD = 'https://www2.census.gov/programs-surveys/bds/tables/time-series/'
PROVIDER = 'U.S. Census Bureau'
SCOPE_NOTE = '涵蓋美國普查局統計範圍內有僱員的企業及營業場所。全國表不包括波多黎各。'
PERIOD_NOTE = '比較每年包含 3 月 12 日一週的就業記錄。'
FLAGS = {'D': '因保密而隱去', 'S': '因資料可靠性而隱去', 'X': '結構性缺值或零', '': '缺數'}
STARTUP_AGE = 'a) 0'

# Official CSV column, local identity, label, unit, and scope description.
SERIES = {
    'estabs_entry': (
        'us-establishment-openings', '美國新增僱員的營業場所', '個',
        '統計僱員數由零轉為正數的場所，可包括新開業或恢復僱用。普查局剔除資料中識別為短暫停業的情況。'),
    'estabs_exit': (
        'us-establishment-closures', '美國停聘僱員的營業場所', '個',
        '統計僱員數由正數變為零的場所，剔除資料中識別為短暫停業的情況。'
        '企業旗下可有多個場所，例如同一公司旗下多間店舖。'),
    'job_creation_births': (
        'us-establishment-opening-jobs', '美國新增僱員場所帶來的職位', '個',
        '統計由零開始聘用僱員的場所帶來的職位，剔除資料中識別為短暫停業的情況。'
        '這是場所帶來的毛增職位，'
        '全經濟淨增職位要另計其他場所新增及流失的職位。'),
    'firmdeath_firms': (
        'us-firm-closures', '美國終止營運的企業', '間',
        '企業本身連同旗下所有營業場所全面終止營運。純粹因併購而消失的法律實體不計。'),
}
STARTUP_SERIES = {
    'firms': (
        'us-startup-firms', '美國新成立的僱主企業', '間',
        '統計企業年齡為零的僱主企業。企業在成立時旗下所有場所都是新進入統計的場所。'),
    'job_creation_births': (
        'us-startup-opening-jobs', '美國新成立僱主企業帶來的職位', '個',
        '只計企業年齡為零的僱主企業旗下新增僱員的場所。這是毛增職位，'
        '與既有企業的招聘分列。'),
}


def latest_download():
    index = request(SOURCE).decode('utf-8')
    entries = re.findall(r'href=["\'](' + re.escape(DOWNLOAD)
                         + r'(20[0-9]{2})/bds\2\.csv)["\']', index)
    if not entries:
        raise ValueError('No U.S. Census BDS economy-wide file linked from the official dataset page')
    url, year = max(entries, key=lambda entry: entry[1])
    if int(year) > date.today().year:
        raise ValueError(f'Unexpected U.S. Census BDS release year: {year}')
    firm_age_url = f'{DOWNLOAD}{year}/bds{year}_fa.csv'
    if firm_age_url not in index:
        raise ValueError('No U.S. Census BDS firm age file linked for the economy-wide release')
    return url, firm_age_url, int(year)


def read_observations(url, edition, columns, firm_age=None):
    content = request(url).decode('utf-8-sig')
    records = csv.DictReader(io.StringIO(content), strict=True)
    header = records.fieldnames or []
    required = {'year', *columns}
    if firm_age is not None:
        required.add('fage')
    if len(header) != len(set(header)) or not required.issubset(header):
        raise ValueError('Unexpected U.S. Census BDS CSV fields')
    observations = {}
    for record in records:
        period = record['year']
        if (None in record or any(value is None for value in record.values())
                or not re.fullmatch(r'[0-9]{4}', period) or not 1978 <= int(period) <= edition):
            raise ValueError(f'Unexpected U.S. Census BDS year or row: {period!r}')
        if firm_age is not None and record['fage'] != firm_age:
            continue
        if int(period) in observations:
            raise ValueError(f'Duplicate U.S. Census BDS year: {period}')
        row = {}
        for column in columns:
            value = record[column].strip()
            if re.fullmatch(r'[0-9]+', value):
                row[column] = [period, int(value), '', '']
            elif value in FLAGS:
                status = f'{FLAGS[value]}（Census {value}）' if value else FLAGS[value]
                row[column] = [period, None, status, '']
            else:
                raise ValueError(f'Unexpected U.S. Census BDS observation: {period}/{column}/{value!r}')
        observations[int(period)] = row
    if set(observations) != set(range(1978, edition + 1)):
        raise ValueError(f'Incomplete U.S. Census BDS annual release: {url}')
    return observations


def build_series(url, edition, specs, table, firm_age=None):
    observations = read_observations(url, edition, specs, firm_age)
    release = f'{edition} 年版'
    series = {}
    for column, (series_id, label, unit, description) in specs.items():
        if column == 'job_creation_births' and edition == 2023:
            description += '2023 年版的職位數經統計噪音保密。'
        rows = [observations[year][column] for year in annual_window(edition)]
        if not any(row[1] is not None for row in rows):
            raise ValueError(f'Missing U.S. Census BDS series: {column}')
        series[series_id] = {
            'id': series_id, 'topic': 'development', 'provider': PROVIDER,
            'label': label, 'unit': unit, 'description': description + PERIOD_NOTE + SCOPE_NOTE,
            'frequency': '年度', 'periodLabel': '統計年份',
            'indicator': f'BDS {table} · {column}',
            'source': SOURCE, 'sourceDownload': url, 'methodology': METHOD,
            'sourceOrganization': '美國人口普查局（U.S. Census Bureau）',
            'sourceNote': (f'U.S. Census Bureau, Business Dynamics Statistics, {edition} release, '
                           f'{table} table, variable {column}.'),
            'databaseUpdatedAt': release, 'sourceVersionLabel': 'Census BDS 資料版本',
            'data': {'USA': rows},
        }
    return series


def build_snapshot(url, firm_age_url, edition):
    series = build_series(url, edition, SERIES, 'Economy-wide')
    series.update(build_series(firm_age_url, edition, STARTUP_SERIES, 'Firm age (0)', STARTUP_AGE))
    return {'databaseUpdatedAt': f'{edition} 年版', 'edition': edition, 'series': series}


def review(snapshot, previous):
    if snapshot['edition'] < previous.get('edition', 0):
        raise ValueError('The U.S. Census BDS release year moved backwards')
    for series_id, series in snapshot['series'].items():
        rows = series['data']['USA']
        old_rows = previous.get('series', {}).get(series_id, {}).get('data', {}).get('USA', [])
        old = {row[0]: row[1:] for row in old_rows if row[1] is not None}
        new = {row[0]: row[1:] for row in rows if row[1] is not None}
        revised = 0
        for period, value in old.items():
            if period < rows[0][0]:
                continue
            if period not in new:
                raise ValueError(f'U.S. Census BDS observation disappeared: {series_id}/{period}')
            revised += new[period] != value
        print(f'review: {series_id} {rows[0][0]}–{rows[-1][0]}; '
              f'added={len(new.keys() - old.keys())}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    previous = read_topic(SNAPSHOT)
    snapshot = build_snapshot(*latest_download())
    review(snapshot, previous)
    if snapshot == previous:
        print('U.S. Census BDS snapshot is up to date.')
    elif args.write:
        write_topic(SNAPSHOT, snapshot)
        print('Wrote validated U.S. Census BDS snapshot.')
    else:
        print('U.S. Census BDS has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
