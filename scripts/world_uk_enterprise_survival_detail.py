"""Refresh UK enterprise survival by broad industry and region from ONS."""

import argparse
from datetime import datetime
from io import BytesIO
import math
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_snapshot import read_topic, write_topic


SOURCE = ('https://www.ons.gov.uk/businessindustryandtrade/business/'
          'activitysizeandlocation/datasets/businessdemographyreferencetable')
METHOD = ('https://www.ons.gov.uk/businessindustryandtrade/business/'
          'activitysizeandlocation/methodologies/businessdemographyqmi')
DOWNLOAD_PATH = ('/businessindustryandtrade/business/activitysizeandlocation/'
                 'datasets/businessdemographyreferencetable/current/')
TOPICS = {
    'industry': ('uk-enterprise-survival-industries', 'Table 4.2'),
    'region': ('uk-enterprise-survival-regions', 'Table 4.1'),
}
NATIONAL_TOPIC = 'development-enterprise-uk'
REGIONS = {
    'North East': ('E12000001', '英格蘭東北部'),
    'North West': ('E12000002', '英格蘭西北部'),
    'Yorkshire and The Humber': ('E12000003', '約克郡與亨伯'),
    'East Midlands': ('E12000004', '英格蘭東米德蘭'),
    'West Midlands': ('E12000005', '英格蘭西米德蘭'),
    'East': ('E12000006', '英格蘭東部'),
    'London': ('E12000007', '倫敦'),
    'South East': ('E12000008', '英格蘭東南部'),
    'South West': ('E12000009', '英格蘭西南部'),
    'Wales': ('W92000004', '威爾斯'),
    'Scotland': ('S92000003', '蘇格蘭'),
    'Northern Ireland': ('N92000002', '北愛爾蘭'),
    'Total': ('GBR', '英國全國'),
}
INDUSTRIES = {
    'Production': ('production', '生產業'),
    'Construction': ('construction', '建造業'),
    'Motor trades': ('motor-trades', '汽車銷售及維修'),
    'Wholesale': ('wholesale', '批發業'),
    'Retail': ('retail', '零售業'),
    'Transport and storage (inc. postal)': ('transport-storage', '運輸及倉儲（含郵政）'),
    'Accommodation and food services': ('accommodation-food', '住宿及餐飲服務'),
    'Information and communication': ('information-communication', '資訊及通訊業'),
    'Finance and insurance (Excl 6420)': ('finance-insurance', '金融及保險業（不含 SIC 6420）'),
    'Property': ('property', '房地產業'),
    'Professional, scientific and technical': ('professional-scientific', '專業、科學及技術服務'),
    'Business administration and support services': ('business-support', '行政及支援服務'),
    'Education': ('education', '教育業'),
    'Health': ('health', '醫療保健業'),
    'Arts, entertainment, recreation and other services': ('arts-other', '藝術、娛樂及其他服務'),
    'Total': ('GBR', '英國全國'),
}


def get_bytes(url, *, limit):
    with urlopen(Request(url, headers={'User-Agent': 'GlobalEconomiesDataUpdater/1.0'}),
                 timeout=45) as response:
        content = response.read(limit + 1)
        if len(content) > limit:
            raise ValueError('ONS response exceeds size limit')
        return content


def current_workbook():
    page = get_bytes(SOURCE, limit=1_000_000).decode('utf-8')
    candidates = set(re.findall(
        r'https://www\.ons\.gov\.uk/file\?uri=/businessindustryandtrade/business/'
        r'activitysizeandlocation/datasets/businessdemographyreferencetable/current/'
        r'[^"<>\s]+\.xlsx', page))
    if len(candidates) != 1:
        raise ValueError('ONS current workbook link is missing or ambiguous')
    url = candidates.pop()
    parts = urlsplit(url)
    if (parts.scheme != 'https' or parts.netloc != 'www.ons.gov.uk'
            or parts.path != '/file' or not parts.query.startswith('uri=' + DOWNLOAD_PATH)
            or not parts.query.endswith('.xlsx')):
        raise ValueError('Unexpected ONS workbook URL')
    raw = get_bytes(url, limit=50_000_000)
    if not raw.startswith(b'PK\x03\x04'):
        raise ValueError('ONS workbook is not an XLSX file')
    return url, load_workbook(BytesIO(raw), read_only=True, data_only=True)


def workbook_version(book):
    title = book['Cover']['A2'].value
    match = re.fullmatch(r'Business Demography (20\d{2})', str(title))
    if not match:
        raise ValueError(f'Unexpected ONS workbook title: {title}')
    edition = int(match.group(1))
    published = book['Contents']['A4'].value
    date_match = re.fullmatch(r'Date published: (\d{1,2})(?:st|nd|rd|th) ([A-Za-z]+) (20\d{2})',
                             str(published))
    if not date_match:
        raise ValueError(f'Unexpected ONS publication date: {published}')
    day, month, year = date_match.groups()
    released = datetime.strptime(f'{day} {month} {year}', '%d %B %Y').date().isoformat()
    if int(year) < edition:
        raise ValueError('ONS workbook release predates its edition')
    return edition, released


def read_table(book, sheet, edition, labels):
    rows = list(book[sheet].values)
    if (not str(rows[0][0]).startswith(sheet + ' - Survival Of Newly Born Enterprises')
            or rows[3][1] != 'Births'
            or '1-year' not in str(rows[3][3])
            or '5-year' not in str(rows[3][11])
            or len(rows) != 4 + 5 * (len(labels) + 1)):
        raise ValueError(f'Unexpected ONS {sheet} layout')
    observations = {name: {age: [] for age in range(1, 6)} for name in labels}
    totals = {}
    for block in range(5):
        cohort = edition - 5 + block
        first = 4 + block * (len(labels) + 1)
        if rows[first][0] != cohort:
            raise ValueError(f'Unexpected ONS {sheet} birth cohort: {rows[first][0]}')
        found = set()
        for row in rows[first + 1:first + 1 + len(labels)]:
            name = str(row[0]).strip()
            if name not in labels or name in found:
                raise ValueError(f'Unexpected ONS {sheet} group: {name}')
            found.add(name)
            births = row[1]
            if type(births) not in (int, float) or births <= 0:
                raise ValueError(f'Invalid ONS births: {sheet}/{cohort}/{name}')
            for age in range(1, 6):
                count, rate = row[age * 2], row[age * 2 + 1]
                if age > edition - cohort:
                    if count not in (None, ':') or rate not in (None, ':'):
                        raise ValueError(f'ONS future survival unexpectedly filled: {sheet}/{cohort}/{name}')
                    continue
                if count in (None, ':') and rate in (None, ':'):
                    value = None
                elif (type(count) in (int, float) and type(rate) in (int, float)
                      and math.isfinite(count) and math.isfinite(rate)
                      and 0 <= count <= births and 0 <= rate <= 100):
                    # The ONS workbook displays these calculated percentages to one decimal.
                    value = round(rate, 1)
                else:
                    raise ValueError(f'Invalid ONS survival: {sheet}/{cohort}/{name}/{age}')
                observations[name][age].append([
                    str(cohort + age), value, '' if value is not None else '缺數',
                    f'成立批次：{cohort} 年。' + ('ONS 原表缺數。' if value is None else ''),
                ])
                if name == 'Total':
                    totals[cohort, age] = value
        if found != labels.keys():
            raise ValueError(f'Missing ONS {sheet} groups for {cohort}')
    return observations, totals


def build_groups(scope, observations, source_url, released):
    labels = INDUSTRIES if scope == 'industry' else REGIONS
    groups = []
    for english, (key, label) in labels.items():
        if scope == 'industry' and english == 'Total':
            continue
        series = []
        for age in range(1, 6):
            rows = observations[english][age]
            if not rows or not any(row[1] is not None for row in rows):
                raise ValueError(f'ONS has no usable survival observations for {scope}/{english}/{age}')
            series.append({
                'id': f'uk-enterprise-survival-{scope}-{key.lower()}-{age}y',
                'topic': 'development', 'provider': 'ONS',
                'label': f'{age}年存活率', 'unit': '%',
                'description': (f'{label}在同一年新成立的英國企業，{age}年後仍有營業額或僱員的比例。'
                                'ONS 涵蓋 VAT 及／或 PAYE 註冊企業，包含沒有僱員的企業。'),
                'frequency': '年度', 'periodLabel': '存活觀察年',
                'indicator': f'ONS Business demography · {english} · {age}-year survival',
                'source': SOURCE, 'sourceDownload': source_url, 'methodology': METHOD,
                'sourceOrganization': '英國國家統計局（Office for National Statistics）',
                'sourceNote': ('ONS Business demography reference table '
                               + ('4.2 broad industry' if scope == 'industry' else '4.1 region')
                               + '. VAT/PAYE registered enterprises; counts are control rounded to base 5. '
                               'Percentages are shown to the workbook display precision of one decimal. '
                               'Each percentage follows a birth cohort; years in the series are survival years.'),
                'databaseUpdatedAt': released, 'sourceVersionLabel': 'ONS 公布日期',
                'data': {key: rows},
            })
        groups.append({'id': key, 'label': label, 'source': SOURCE,
                       'latestObservation': max(int(row[0]) for item in series
                                                for row in item['data'][key] if row[1] is not None),
                       'series': series})
    return groups


def review(snapshot, previous, scope):
    old_groups = {group['id']: group for group in previous.get('groups', [])}
    new_groups = {group['id']: group for group in snapshot['groups']}
    if old_groups and old_groups.keys() != new_groups.keys():
        raise ValueError(f'ONS {scope} group coverage changed')
    if (previous.get('databaseUpdatedAt')
            and snapshot['databaseUpdatedAt'] < previous['databaseUpdatedAt']):
        raise ValueError('ONS publication date moved backwards')
    added = revised = 0
    for key, group in new_groups.items():
        old_series = {item['id']: item for item in old_groups.get(key, {}).get('series', [])}
        for item in group['series']:
            new = {row[0]: row for row in item['data'][key]}
            old = {row[0]: row for row in old_series.get(item['id'], {}).get('data', {}).get(key, [])}
            for period, row in old.items():
                if period >= min(new) and period not in new:
                    raise ValueError(f'ONS {scope} observation disappeared: {key}/{period}')
                if period in new:
                    revised += row != new[period]
            added += len(new.keys() - old.keys())
    print(f'review: ONS {scope}: {len(new_groups)} groups; added={added}; revised={revised}; '
          f'edition={snapshot["editionYear"]}; release={snapshot["databaseUpdatedAt"]}')


def national_snapshot(region_snapshot):
    national = next(group for group in region_snapshot['groups'] if group['id'] == 'GBR')
    series = {}
    for age, item in enumerate(national['series'], 1):
        key = f'uk-enterprise-survival-{age}y'
        series[key] = {**item, 'id': key}
    return {'databaseUpdatedAt': region_snapshot['databaseUpdatedAt'],
            'editionYear': region_snapshot['editionYear'], 'series': series}


def review_national(snapshot, previous):
    if (previous.get('databaseUpdatedAt')
            and snapshot['databaseUpdatedAt'] < previous['databaseUpdatedAt']):
        raise ValueError('ONS national publication date moved backwards')
    for key, item in snapshot['series'].items():
        new = {row[0]: row for row in item['data']['GBR']}
        old = {row[0]: row for row in previous.get('series', {}).get(key, {}).get('data', {}).get('GBR', [])}
        for period, row in old.items():
            if period >= min(new) and period not in new:
                raise ValueError(f'ONS national observation disappeared: {key}/{period}')
            if period in new and row != new[period]:
                print(f'review: ONS UK national {key} revised {period}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=TOPICS, required=True)
    parser.add_argument('--write', action='store_true', help='Write validated ONS snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    topic, sheet = TOPICS[args.scope]
    try:
        previous = read_topic(topic)
        source_url, book = current_workbook()
        edition, released = workbook_version(book)
        industry, industry_totals = read_table(book, 'Table 4.2', edition, INDUSTRIES)
        region, region_totals = read_table(book, 'Table 4.1', edition, REGIONS)
        if industry_totals != region_totals:
            raise ValueError('ONS national totals differ between industry and region tables')
        observations = industry if args.scope == 'industry' else region
        snapshot = {'databaseUpdatedAt': released, 'editionYear': edition,
                    'groups': build_groups(args.scope, observations, source_url, released)}
        review(snapshot, previous, args.scope)
        if args.scope == 'region':
            national = national_snapshot(snapshot)
            old_national = read_topic(NATIONAL_TOPIC)
            review_national(national, old_national)
        if snapshot != previous:
            if args.write:
                write_topic(topic, snapshot)
                print(f'Wrote ONS {args.scope} candidate snapshot.')
            else:
                print(f'ONS {args.scope} has changes. Run with --write to save.')
        else:
            print(f'ONS {args.scope} snapshot is up to date.')
        if args.scope == 'region':
            if national != old_national:
                if args.write:
                    write_topic(NATIONAL_TOPIC, national)
                    print('Wrote ONS UK national candidate snapshot.')
                else:
                    print('ONS UK national snapshot has changes. Run with --write to save.')
    except (OSError, ValueError, KeyError, IndexError) as error:
        parser.exit(1, f'ONS {args.scope}: {error}\n')


if __name__ == '__main__':
    main()
