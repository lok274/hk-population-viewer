"""Update local wage purchasing power and household spending snapshots."""

import argparse
import csv
from datetime import date
from html import unescape
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import BadZipFile

from openpyxl import load_workbook


TARGET = Path(__file__).resolve().parents[1] / 'dist/southeast-asia-living-snapshot.js'
PREFIX = 'export const southeastAsiaLiving = '
MY_WAGES = 'https://open.dosm.gov.my/data-catalogue/wages_real_state_citizen'
MY_WAGES_CSV = 'https://storage.dosm.gov.my/labour/wages_real_state_citizen.csv'
MY_RELEASE = 'https://open.dosm.gov.my/publications/household_expenditure_'
MY_WORKBOOK = 'https://storage.dosm.gov.my/hies/household_expenditure_'
MY_2022 = 'https://www.dosm.gov.my/uploads/release-content/file_20260312101549.pdf#page=114'
SG_WAGES = 'https://stats.mom.gov.sg/statistics/income/annual-wage-changes/'
SG_MEDIAN = 'https://stats.mom.gov.sg/statistics/income/'
SG_SPENDING_ID = 'd_b019b2a59996e9c7dd926898e16a7412'
SG_SPENDING = f'https://data.gov.sg/datasets/{SG_SPENDING_ID}/view'
SG_SPENDING_API = f'https://data.gov.sg/api/action/datastore_search?resource_id={SG_SPENDING_ID}&limit=100'
PUBLISHED = '官方公布'
PRELIMINARY = '暫定'
MIN_YEAR = 2015

# The 2024 DOSM comparison exhibit presents 2022 on the same classification.
MY_GROUPS = [
    ('food', 'Food and Beverages', '食品及飲品', 16.3),
    ('alcohol-tobacco', 'Alcoholic Beverages and Tobacco', '酒精飲品及煙草', 1.8),
    ('clothing', 'Clothing and Footwear', '衣履', 2.7),
    ('housing', 'Housing, Water, Electricity, Gas and Other Fuels', '住房、水電及燃料', 23.2),
    ('furnishing', 'Furnishings, Household Equipment and Routine Household Maintenance', '家具、家居設備及日常保養', 4.7),
    ('health', 'Health', '醫療保健', 2.7),
    ('transport', 'Transport', '交通', 11.3),
    ('communication', 'Information and Communication', '資訊及通訊', 6.6),
    ('recreation', 'Recreation, Sport and Culture', '康樂、體育及文化', 3.0),
    ('education', 'Education Services', '教育服務', 1.3),
    ('restaurants', 'Restaurants and Accommodation Services', '餐飲及住宿服務', 16.1),
    ('insurance', 'Insurance and Financial Services', '保險及金融服務', 4.0),
    ('other', 'Personal Care, Social Protection and Miscellaneous Goods and Services', '個人護理、社會保障及其他', 6.1),
]

SG_GROUPS = [
    ('food', 'Food And Food Serving Services', '食物及餐飲服務'),
    ('clothing', 'Clothing And Footwear', '衣履'),
    ('housing', 'Housing And Related Expenditure', '住房及相關開支'),
    ('health', 'Health', '醫療保健'),
    ('transport', 'Transport', '交通'),
    ('communication', 'Information And Communication', '資訊及通訊'),
    ('recreation', 'Recreation, Sport And Culture', '康樂、體育及文化'),
    ('education', 'Education', '教育'),
    ('accommodation', 'Accommodation Services', '住宿服務'),
    ('insurance', 'Insurance And Financial Services', '保險及金融服務'),
    ('other', 'Others', '其他'),
]


def fetch(url, optional=False):
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; regional-statistics-dashboard/1.0)'})
            with urlopen(request, timeout=30) as response:
                data = response.read(10_000_001)
            if len(data) > 10_000_000:
                raise ValueError(f'Unexpected response size: {url}')
            return data
        except HTTPError as error:
            if optional and error.code == 404:
                return None
            if attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def value(raw, low, high):
    if isinstance(raw, bool) or raw is None:
        raise ValueError('Invalid numeric value')
    number = float(raw)
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f'Out-of-range value: {raw}')
    return number


def observation(year, number, status=PUBLISHED, source=None):
    if not MIN_YEAR <= year <= date.today().year:
        raise ValueError(f'Invalid year: {year}')
    point = {'year': str(year), 'value': number, 'status': status}
    if source:
        point['source'] = source
    return point


def series(id, label, unit, description, source, points):
    years = [point['year'] for point in points]
    if not years or len(set(years)) != len(years) or all(point['value'] is None for point in points):
        raise ValueError(f'Missing or duplicate years: {id}')
    return {
        'id': id, 'label': label, 'unit': unit, 'description': description, 'source': source,
        'observations': sorted(points, key=lambda point: point['year']),
    }


def malaysia_wages(_prior):
    rows = csv.DictReader(StringIO(fetch(MY_WAGES_CSV).decode('utf-8-sig')))
    cols = [('wages_median_real', 'real-pay-median', '實質月薪中位數'), ('wages_mean_real', 'real-pay-mean', '平均實質月薪')]
    if rows.fieldnames != ['state', 'date', *(col for col, *_ in cols)]:
        raise ValueError('Unexpected DOSM wages columns')
    national = []
    for row in rows:
        if row['state'] == 'Malaysia':
            year = int(re.fullmatch(r'(\d{4})-01-01', row['date']).group(1))
            if year >= MIN_YEAR:
                national.append((year, row))
    description = '馬來西亞統計局工資調查，涵蓋 15 至 64 歲馬來西亞公民僱員主職。扣除物價變動，以 2010 年價格表示；不包括花紅或僱主社會保障供款。'
    return [
        series(id, label, '令吉／月（2010 年價格）', description, MY_WAGES,
               [observation(year, value(row[col], 1, 1_000_000)) for year, row in national])
        for col, id, label in cols
    ]


def clean_html(fragment):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', fragment)).replace('\u200b', '').split())


def singapore_wages(prior):
    page = fetch(SG_WAGES).decode('utf-8')
    if 'Survey on Annual Wage Changes' not in page:
        raise ValueError('Missing MOM wage survey scope')
    rows = []
    for table in re.findall(r'<table\b[^>]*>(.*?)</table>', page, re.S):
        candidate = [
            [clean_html(cell) for cell in re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', row, re.S)]
            for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', table, re.S)
        ]
        if candidate and len(candidate[0]) > 2 and all(re.fullmatch(r'\d{4}', cell) for cell in candidate[0][1:]):
            if rows:
                raise ValueError('Duplicate MOM wage table')
            rows = candidate
    if not rows:
        raise ValueError('Missing MOM wage table')
    years = [int(cell) for cell in rows[0][1:]]
    if years != list(range(years[0], years[-1] - 1, -1)):
        raise ValueError('Unexpected MOM annual periods')
    description = '新加坡人力部年度工資變動調查，涵蓋至少 10 名僱員的私營機構中，連續受僱最少一年的全職居民僱員。按年變動已扣除物價變動。'
    result = []
    for row_title, id, label, extra in (
        ('Total Wage Change Including Employer CPF Contributions (%)', 'real-total-wage-growth', '實質總工資按年變動', '總工資包括僱主公積金供款。'),
        ('Basic Wage Change (%)', 'real-basic-wage-growth', '實質基本工資按年變動', '基本工資不含花紅、津貼、加班費或僱主公積金供款。'),
    ):
        matches = [rows[i + 2] for i, row in enumerate(rows[:-2]) if row and row[0] == row_title]
        if len(matches) != 1 or matches[0][0] != 'Real^' or len(matches[0]) != len(years) + 1:
            raise ValueError(f'Unexpected MOM definition: {row_title}')
        points = [observation(year, value(raw, -99, 100)) for year, raw in zip(years, matches[0][1:]) if year >= MIN_YEAR]
        result.append(series(id, label, '%', description + extra, SG_WAGES, points))

    return result + [singapore_median(next((item for item in prior if item['id'] == 'real-employment-income-median'), None))]


def singapore_median(prior):
    page = fetch(SG_MEDIAN).decode('utf-8')
    pattern = (r'<h3\b[^>]*>([^<]+)</h3>\s*<p\b[^>]*>'
               r'Real Median Income Growth \(Year-on-Year\)\s*\|\s*'
               r'\((\d{4})\s*[-–]\s*(\d{4})(ᵖ)?\)</p>')
    matches = re.findall(pattern, page)
    if len(matches) != 1:
        raise ValueError('Missing or duplicated MOM annual median income headline')
    text, before, current, provisional = matches[0]
    change = re.fullmatch(r'([+−-]?\d+(?:\.\d+)?)%[↑↓]?', text.strip())
    if not change or int(current) != int(before) + 1:
        raise ValueError('Unexpected MOM median income headline')
    points = {point['year']: point for point in prior['observations']} if prior else {}
    points[current] = observation(int(current), value(change.group(1).replace('−', '-'), -99, 100),
                                  PRELIMINARY if provisional else PUBLISHED)
    return series('real-employment-income-median', '實質月入中位數按年變動', '%',
                  '新加坡人力部綜合勞動人口調查，年中全職就業居民包括僱員及自僱人士，收入含僱主或平台營運商的公積金供款。按年變動已扣除物價變動。',
                  SG_MEDIAN, list(points.values()))


def singapore_spending(_prior):
    response = json.loads(fetch(SG_SPENDING_API))
    data = response['result']
    if response['success'] is not True or data['resource_id'] != SG_SPENDING_ID or len(data['records']) != data['total']:
        raise ValueError('Missing or truncated SingStat expenditure data')
    years = sorted(int(field['id']) for field in data['fields']
                   if re.fullmatch(r'\d{4}', field['id']) and int(field['id']) >= MIN_YEAR)
    if not years:
        raise ValueError('Missing SingStat household survey years')
    rows = {row['DataSeries'].strip(): row for row in data['records']}
    if len(rows) != len(data['records']):
        raise ValueError('Duplicate SingStat expenditure labels')
    for year in years:
        total = value(rows['Total'][str(year)], 100, 100)
        parts = sum(value(rows[key][str(year)], 0, 100) for _, key, _ in SG_GROUPS)
        if abs(parts - total) > 0.6:
            raise ValueError(f'Unexpected Singapore expenditure total in {year}: {parts}')
    description = '新加坡統計局住戶開支調查，每月住戶開支的分類比例。住房及相關開支包括自置居所的估算租金，食物包括外出餐飲。只列調查年度。'
    return [
        series(id, label, '%', description, SG_SPENDING,
               [observation(year, value(rows[key][str(year)], 0, 100)) for year in years])
        for id, key, label in SG_GROUPS
    ]


def malaysia_workbook(year, url):
    book = load_workbook(BytesIO(fetch(url)), read_only=True, data_only=True)
    try:
        sheet = book['1.5']
        title = ' '.join(str(sheet['A2'].value).split())
        if title != f'Table 1.5: Composition of monthly household consumption expenditure by strata, Malaysia, {year}':
            raise ValueError('Unexpected DOSM household expenditure sheet title')
        if 'Total' not in str(sheet['D6'].value).splitlines() or sheet['E7'].value != '(%)':
            raise ValueError('Missing DOSM national percentage column')
        shares = {}
        for code, category, _, _, share in sheet.iter_rows(min_row=9, max_row=60, max_col=5, values_only=True):
            if code is None:
                continue
            index = int(code)
            if not 1 <= index <= len(MY_GROUPS) or index in shares:
                raise ValueError('Unexpected or duplicate DOSM expenditure group')
            if str(category).strip().splitlines()[-1].casefold() != MY_GROUPS[index - 1][1].casefold():
                raise ValueError(f'Changed DOSM expenditure classification: {category}')
            shares[index] = value(share, 0, 100)
        if len(shares) != len(MY_GROUPS) or abs(sum(shares.values()) - 100) > 0.6:
            raise ValueError('Incomplete DOSM household expenditure components')
        return shares
    finally:
        book.close()


def malaysia_spending(_prior):
    # OpenDOSM serves the selected official edition in its publication-page metadata.
    editions = {}
    for year in range(2024, date.today().year + 1):
        page = fetch(f'{MY_RELEASE}{year}', optional=year != 2024)
        if page is None:
            continue
        state = re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
        if not state:
            raise ValueError(f'Missing OpenDOSM publication metadata for {year}')
        publication = json.loads(state[1])['props']['pageProps']['pub']
        wanted = f'{MY_WORKBOOK}{year}.xlsx'
        files = [file['resource_link'] for file in publication['resources'] if file['resource_type'] == 'excel']
        if publication['title'] != f'[{year}] Household Expenditure' or files != [wanted]:
            raise ValueError(f'Unexpected OpenDOSM expenditure workbook for {year}')
        editions[year] = malaysia_workbook(year, wanted)
    description = '馬來西亞統計局住戶開支調查，全國住戶每月消費開支的分類比例。住房包括自置居所估算租金；餐飲及住宿服務另列。2022 年採 2024 年報告比較表的數字。'
    return [
        series(id, label, '%', description + ('2022 年餐飲及住宿服務佔比在報告比較表為 16.1%，發布摘要列 16.9%。' if id == 'restaurants' else ''), f'{MY_RELEASE}{max(editions)}',
               [observation(2022, history, source=MY_2022)] +
               [observation(year, round(shares[index], 1), source=f'{MY_RELEASE}{year}')
                for year, shares in editions.items()])
        for index, (id, _, label, history) in enumerate(MY_GROUPS, 1)
    ]


def preserve_history(old, new, keep_older=False):
    current = {item['id']: item for item in new}
    for item in old:
        if item['id'] not in current:
            raise ValueError(f"Previously published series disappeared: {item['id']}")
        incoming = current[item['id']]['observations']
        observations = {point['year']: point for point in incoming}
        earliest = min(observations)
        for point in item['observations']:
            later = observations.get(point['year'])
            # MOM publishes a moving decade, while our snapshots retain earlier verified years.
            if keep_older and len(observations) >= 10 and point['year'] < earliest:
                incoming.append(point)
                continue
            if later is None or (point['value'] is not None and later['value'] is None):
                raise ValueError(f"Previously published value disappeared: {item['id']} {point['year']}")
            if point['status'] == PUBLISHED and later['status'] == PRELIMINARY:
                raise ValueError(f"Published value reverted to provisional: {item['id']} {point['year']}")
        incoming.sort(key=lambda point: point['year'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    previous = {}
    if TARGET.exists():
        raw = TARGET.read_text(encoding='utf-8').strip()
        if not raw.startswith(PREFIX) or not raw.endswith(';'):
            raise ValueError('Invalid living snapshot')
        previous = json.loads(raw[len(PREFIX):-1])['data']
    updated = {country: dict(previous.get(country, {})) for country in ('MY', 'SG')}
    failed = 0
    for country, topic, collect in (
        ('MY', 'wages', malaysia_wages), ('MY', 'spending', malaysia_spending),
        ('SG', 'wages', singapore_wages), ('SG', 'spending', singapore_spending),
    ):
        try:
            prior = updated[country].get(topic, [])
            fresh = collect(prior)
            preserve_history(prior, fresh, keep_older=(country, topic) == ('SG', 'wages'))
            updated[country][topic] = fresh
            print(f'{country}:{topic} {len(fresh)} series')
        except (KeyError, TypeError, AttributeError, ValueError, OSError, BadZipFile) as error:
            print(f'{country}:{topic}: {error}; keeping previous data', file=sys.stderr)
            failed += 1
    changed = updated != previous
    complete = all(set(groups) == {'wages', 'spending'} for groups in updated.values())
    written = args.write and changed and complete
    if written:
        snapshot = {'checkedAt': date.today().isoformat(), 'data': updated}
        TARGET.write_text(PREFIX + json.dumps(snapshot, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed}; written={written}; failed={failed}')
    return int(failed > 0)


if __name__ == '__main__':
    sys.exit(main())
