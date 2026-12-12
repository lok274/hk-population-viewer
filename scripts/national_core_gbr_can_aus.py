"""Refresh four first-party national indicators for Britain, Canada and Australia.

The generated snapshots supplement, and never replace, WDI comparisons. A source
error leaves that country's last reviewed snapshot untouched.
"""

import argparse
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
import io
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'export const nationalCoreSnapshot = '
TODAY = datetime.now(ZoneInfo('Asia/Hong_Kong')).date().isoformat()
ONS_GENERATOR = 'https://www.ons.gov.uk/generator?format=csv&uri=%2F'
CAN_WDS = 'https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods'
ABS_DATA = 'https://data.api.abs.gov.au/rest/data/ABS,'
ABS_POPULATION_PAGE = 'https://www.abs.gov.au/statistics/people/population/national-state-and-territory-population/latest-release'
ONS_POPULATION_BULLETINS = (
    'peoplepopulationandcommunity/populationandmigration/populationestimates/bulletins/'
)


def fetch(url, hosts, body=None, accept='*/*', limit=12_000_000):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in hosts or parsed.username or parsed.password:
        raise ValueError(f'Unreviewed source URL: {url}')
    headers = {'User-Agent': 'Mozilla/5.0', 'Accept': accept}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    request = Request(url, data=body, headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                final = urlsplit(response.url)
                if final.scheme != 'https' or final.hostname not in hosts:
                    raise ValueError(f'Source redirected outside official host: {response.url}')
                content = response.read(limit + 1)
            break
        except HTTPError as exc:
            if exc.code not in (429, 502, 503, 504) or attempt == 2:
                raise
            try:
                retry_after = int(exc.headers.get('Retry-After', '0'))
            except ValueError:
                retry_after = 0
            time.sleep(min(15, max(3 * 2 ** attempt, retry_after)))
    if not content or len(content) > limit:
        raise ValueError(f'Unexpected source size: {url}')
    return content


def number(raw, low, high):
    if raw in (None, '', '..', '...', 'x', 'F'):
        return None
    try:
        value = Decimal(str(raw).replace(',', '').strip())
    except InvalidOperation as exc:
        raise ValueError(f'Invalid official value: {raw!r}') from exc
    if not value.is_finite() or not low <= value <= high:
        raise ValueError(f'Official value outside reviewed range: {raw!r}')
    return int(value) if value == value.to_integral_value() else float(value)


def period_index(period, frequency):
    year = int(period[:4])
    if frequency == 'annual':
        return year
    if frequency == 'quarterly':
        return year * 4 + int(period[-1]) - 1
    return year * 12 + int(period[-2:]) - 1


def period_from_index(index, frequency):
    if frequency == 'annual':
        return str(index)
    if frequency == 'quarterly':
        return f'{index // 4}-Q{index % 4 + 1}'
    return f'{index // 12}-{index % 12 + 1:02d}'


def window(rows, frequency, size, minimum):
    if not rows:
        raise ValueError('Official source returned no observations')
    by_period = {}
    for row in rows:
        period = row['period']
        if period in by_period:
            raise ValueError(f'Duplicate official period: {period}')
        by_period[period] = row
    indices = [period_index(period, frequency) for period in by_period]
    end = max(indices)
    start = max(min(indices), end - size + 1)
    result = []
    for index in range(start, end + 1):
        period = period_from_index(index, frequency)
        result.append(by_period.get(period, {
            'period': period, 'value': None, 'status': 'unspecified',
            'releaseDate': None, 'missingReason': '官方原表未列此期間'
        }))
    if sum(row['value'] is not None for row in result) < minimum:
        raise ValueError(f'Official series has too few values: {frequency}')
    latest_value = next((row['period'] for row in reversed(result) if row['value'] is not None), None)
    if latest_value is None:
        raise ValueError('Official series contains no numeric value')
    latest_month = 6 if frequency == 'annual' else int(latest_value[-1]) * 3 if frequency == 'quarterly' else int(latest_value[-2:])
    lag = (int(TODAY[:4]) - int(latest_value[:4])) * 12 + int(TODAY[5:7]) - latest_month
    if lag < -1 or lag > {'annual': 18, 'quarterly': 12, 'monthly': 8}[frequency]:
        raise ValueError(f'Official source has stopped updating: {latest_value} ({lag} months old)')
    return result


def observation(period, value, release_date=None, missing_reason='官方原表未提供數值', status='unspecified'):
    return {
        'period': period, 'value': value, 'status': status,
        'releaseDate': release_date,
        'missingReason': missing_reason if value is None else None
    }


def series(spec, observations):
    source = {'agency': spec['agency'], 'url': spec['url'],
              'dataUrl': spec['dataUrl'], 'code': spec['code']}
    if spec.get('versionDate'):
        source['versionDate'] = spec['versionDate']
    if spec.get('statusUrl'):
        source['statusUrl'] = spec['statusUrl']
    return {
        'id': spec['id'], 'labelZh': spec['labelZh'], 'geography': spec['geography'],
        'frequency': spec['frequency'], 'unit': spec['unit'],
        'seasonalAdjustment': spec['seasonalAdjustment'], 'priceBasis': spec['priceBasis'],
        'annualization': spec['annualization'], 'definition': spec['definition'],
        'source': source,
        'observations': observations
    }


MONTHS = {name: index for index, name in enumerate(
    ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'), 1)}
ONS_SPECS = (
    dict(topic='population', id='ons-midyear-population', labelZh='年中常住人口估計',
         geography='英國全國', frequency='annual', unit='人', seasonalAdjustment='not-seasonally-adjusted',
         priceBasis='not-applicable', annualization='not-annualized',
         definition='每年 6 月 30 日通常居住人口估計，包括符合長期居住定義的國際移民；最新年度可能為暫定估計，須看原表發布說明。',
         agency='ONS', path='peoplepopulationandcommunity/populationandmigration/populationestimates/timeseries/ukpop/pop',
         dataset='pop', code='UKPOP', size=10, minimum=6, low=20_000_000, high=100_000_000),
    dict(topic='economy', id='ons-current-gdp', labelZh='季度現價 GDP',
         geography='英國全國', frequency='quarterly', unit='百萬英鎊', seasonalAdjustment='seasonally-adjusted',
         priceBasis='current-prices', annualization='not-annualized',
         definition='市場價格季度 GDP，按當期價格、經季節調整；是該季度金額，不是年率化水平或實質增長。',
         agency='ONS', path='economy/grossdomesticproductgdp/timeseries/ybha/pn2',
         dataset='PN2', code='YBHA', size=40, minimum=20, low=0, high=3_000_000),
    dict(topic='prices', id='ons-cpi-annual-rate', labelZh='整體 CPI 十二個月變動',
         geography='英國全國', frequency='monthly', unit='%', seasonalAdjustment='not-seasonally-adjusted',
         priceBasis='12-month-change', annualization='not-annualized',
         definition='ONS 消費物價指數 CPI 全項目相對上一年同月的變動率；不是當月環比變動。',
         agency='ONS', path='economy/inflationandpriceindices/timeseries/d7g7/mm23',
         dataset='MM23', code='D7G7', size=60, minimum=36, low=-30, high=50),
    dict(topic='labour', id='ons-unemployment-16-plus', labelZh='16 歲或以上失業率',
         geography='英國全國', frequency='monthly', unit='%', seasonalAdjustment='seasonally-adjusted',
         priceBasis='not-applicable', annualization='not-annualized',
         definition='勞動人口調查的 16 歲或以上失業率，季調、三個月移動期間；期間沿用 ONS 時間序列月份標籤，並非單月現場失業率。',
         agency='ONS', path='employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms',
         dataset='LMS', code='MGSX', size=60, minimum=36, low=0, high=40)
)


def ons_period(raw, frequency):
    if frequency == 'annual' and re.fullmatch(r'\d{4}', raw):
        return raw
    match = re.fullmatch(r'(\d{4}) Q([1-4])', raw)
    if frequency == 'quarterly' and match:
        return f'{match[1]}-Q{match[2]}'
    match = re.fullmatch(r'(\d{4}) ([A-Z]{3})', raw)
    if frequency == 'monthly' and match and match[2] in MONTHS:
        return f'{match[1]}-{MONTHS[match[2]]:02d}'
    return None


def ons_population_bulletin(kind):
    url = f'https://www.ons.gov.uk/{ONS_POPULATION_BULLETINS}{kind}/latest'
    html = fetch(url, {'www.ons.gov.uk'}, limit=5_000_000).decode('utf-8', errors='replace')
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    if not canonical:
        raise ValueError(f'ONS population bulletin has no canonical release: {url}')
    final_url = urljoin(url, canonical[1])
    expected = f'/{ONS_POPULATION_BULLETINS}{kind}/mid'
    path = urlsplit(final_url).path
    if not path.startswith(expected) or not re.fullmatch(r'\d{4}', path[len(expected):]):
        raise ValueError(f'ONS population bulletin changed: {final_url}')
    return int(path[len(expected):]), final_url


def fetch_ons(spec):
    data_url = ONS_GENERATOR + quote(spec['path'], safe='')
    rows = list(csv.reader(io.StringIO(fetch(data_url, {'www.ons.gov.uk'}).decode('utf-8-sig', errors='replace'))))
    meta = {row[0]: row[1] for row in rows if len(row) == 2 and row[0] in
            ('CDID', 'Source dataset ID', 'Release date', 'Unit')}
    if meta.get('CDID') != spec['code'] or meta.get('Source dataset ID', '').lower() != spec['dataset'].lower():
        raise ValueError(f'ONS series identity changed: {spec["code"]}')
    if spec['topic'] in ('prices', 'labour') and meta.get('Unit') != '%':
        raise ValueError(f'ONS percentage unit changed: {spec["code"]}')
    if spec['topic'] == 'economy' and meta.get('Unit') != 'm':
        raise ValueError('ONS GDP million-pound unit changed')
    try:
        release_date = datetime.strptime(meta['Release date'], '%d-%m-%Y').date().isoformat()
    except (KeyError, ValueError) as exc:
        raise ValueError(f'ONS release date missing: {spec["code"]}') from exc
    observations = []
    for raw in rows:
        if len(raw) != 2:
            continue
        period = ons_period(raw[0].strip(), spec['frequency'])
        if period:
            observations.append(observation(period, number(raw[1], spec['low'], spec['high'])))
    selected = window(observations, spec['frequency'], spec['size'], spec['minimum'])
    status_url = None
    if spec['topic'] == 'population':
        latest = next(row for row in reversed(selected) if row['value'] is not None)
        provisional_year, provisional_url = ons_population_bulletin('provisionalpopulationestimatefortheuk')
        regular_year, regular_url = ons_population_bulletin('annualmidyearpopulationestimates')
        year = int(latest['period'])
        if provisional_year == year and regular_year < year:
            latest['status'] = 'provisional'
            status_url = provisional_url
        elif regular_year == year:
            status_url = regular_url
        else:
            raise ValueError(f'ONS population release status needs review: {year}')
    return series({**spec,
                   'url': 'https://www.ons.gov.uk/' + spec['path'],
                   'dataUrl': data_url, 'versionDate': release_date,
                   'statusUrl': status_url}, selected)


CAN_SPECS = (
    dict(topic='population', id='statcan-population-july', labelZh='7 月 1 日人口估計',
         geography='加拿大全國', frequency='annual', unit='人', seasonalAdjustment='not-seasonally-adjusted',
         priceBasis='not-applicable', annualization='not-annualized',
         definition='每年 7 月 1 日按年齡及性別編製的加拿大人口估計；原表的參照期欄以該年 1 月 1 日作年度代碼，並非實際估計日期。最近年度可能為初步或修訂後的後普查估計。',
         agency='Statistics Canada', pid=17100005, coordinate='1.1.1.0.0.0.0.0.0.0',
         vector=466668, size=10, minimum=6, low=20_000_000, high=100_000_000, scalar=0, frequency_code=12),
    dict(topic='economy', id='statcan-current-gdp-saar', labelZh='季度現價 GDP（季調年率）',
         geography='加拿大全國', frequency='quarterly', unit='百萬加元', seasonalAdjustment='seasonally-adjusted',
         priceBasis='current-prices', annualization='annualized-level',
         definition='支出法市場價格 GDP 的季度現價水平，經季節調整並按年率表示；不是當季實際金額，也不是實質增長。',
         agency='Statistics Canada', pid=36100104, coordinate='1.2.1.30.0.0.0.0.0.0',
         vector=62305783, size=40, minimum=20, low=100_000, high=8_000_000, scalar=6, frequency_code=9),
    dict(topic='prices', id='statcan-all-items-cpi', labelZh='整體消費物價指數',
         geography='加拿大全國', frequency='monthly', unit='指數（2002＝100）', seasonalAdjustment='not-seasonally-adjusted',
         priceBasis='index-2002', annualization='not-annualized',
         definition='加拿大整體 CPI 月度未季調指數，以 2002 年為 100；指數水平不是按年通脹率。',
         agency='Statistics Canada', pid=18100004, coordinate='2.2.0.0.0.0.0.0.0.0',
         vector=41690973, size=60, minimum=36, low=50, high=500, scalar=0, frequency_code=6),
    dict(topic='labour', id='statcan-unemployment-15-plus', labelZh='15 歲或以上失業率',
         geography='加拿大全國', frequency='monthly', unit='%', seasonalAdjustment='seasonally-adjusted',
         priceBasis='not-applicable', annualization='not-annualized',
         definition='勞動人口調查的全國 15 歲或以上失業人口佔勞動人口比例；按月發布，經季節調整。',
         agency='Statistics Canada', pid=14100287, coordinate='1.7.1.1.1.1.0.0.0.0',
         vector=2062815, size=60, minimum=36, low=0, high=40, scalar=0, frequency_code=6)
)


def fetch_canada():
    request_body = json.dumps([{'vectorId': spec['vector'], 'latestN': spec['size'] + 3}
                               for spec in CAN_SPECS]).encode()
    raw = json.loads(fetch(CAN_WDS, {'www150.statcan.gc.ca'}, request_body, 'application/json'))
    if not isinstance(raw, list) or len(raw) != len(CAN_SPECS):
        raise ValueError('Incomplete Statistics Canada WDS response')
    found = {}
    for entry in raw:
        obj = entry.get('object', {})
        if entry.get('status') != 'SUCCESS' or obj.get('responseStatusCode') != 0:
            raise ValueError('Statistics Canada WDS series failed')
        found[obj.get('vectorId')] = obj
    topics = {}
    for spec in CAN_SPECS:
        obj = found.get(spec['vector'])
        if not obj or int(obj.get('productId', 0)) != spec['pid'] or obj.get('coordinate') != spec['coordinate']:
            raise ValueError(f'Statistics Canada series identity changed: {spec["vector"]}')
        observations = []
        for point in obj.get('vectorDataPoint', []):
            if point.get('frequencyCode') != spec['frequency_code'] or point.get('scalarFactorCode') != spec['scalar']:
                raise ValueError(f'Statistics Canada frequency or scalar changed: {spec["vector"]}')
            raw_period = point.get('refPer', '')
            if not re.fullmatch(r'\d{4}-\d{2}-01', raw_period):
                raise ValueError(f'Invalid Statistics Canada period: {raw_period}')
            year, month = int(raw_period[:4]), int(raw_period[5:7])
            if spec['frequency'] == 'annual':
                if month != 1:
                    raise ValueError('Population annual reference code changed')
                period = str(year)
            elif spec['frequency'] == 'quarterly':
                if month not in (1, 4, 7, 10):
                    raise ValueError('GDP quarter reference code changed')
                period = f'{year}-Q{(month - 1) // 3 + 1}'
            else:
                period = f'{year}-{month:02d}'
            value = number(point.get('value'), spec['low'], spec['high'])
            status_code = point.get('statusCode')
            symbol_code = point.get('symbolCode')
            if symbol_code not in (0, 1, 3) or (value is not None and status_code != 0):
                raise ValueError(f'Statistics Canada source flag needs review: {spec["vector"]}/{raw_period}')
            release = point.get('releaseTime')
            release_date = release[:10] if isinstance(release, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T.*', release) else None
            if point.get('securityLevelCode') not in (0, None):
                value = None
            observations.append(observation(period, value, release_date,
                                            f'官方原表未提供或限制披露（狀態 {status_code}；符號 {symbol_code}）',
                                            {0: 'unspecified', 1: 'preliminary', 3: 'revised'}[symbol_code]))
        source_url = f'https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid={spec["pid"]}01'
        item = series({**spec, 'url': source_url, 'dataUrl': CAN_WDS,
                       'code': f'{spec["pid"]}/{spec["coordinate"]}/v{spec["vector"]}'},
                      window(observations, spec['frequency'], spec['size'], spec['minimum']))
        topics[spec['topic']] = [item]
    return topics


ABS_SPECS = (
    dict(topic='economy', id='abs-current-gdp', labelZh='季度現價 GDP',
         geography='澳洲全國', frequency='quarterly', unit='百萬澳元', seasonalAdjustment='seasonally-adjusted',
         priceBasis='current-prices', annualization='not-annualized',
         definition='澳洲市場價格 GDP 的當季現價總量，經季節調整；不是實質增長或年率化水平。',
         agency='ABS', key='ANA_AGG,1.0.0/M3.GPM.20.AUS.Q',
         checks={'MEASURE': 'M3', 'DATA_ITEM': 'GPM', 'TSEST': '20', 'REGION': 'AUS', 'FREQ': 'Q',
                 'UNIT_MEASURE': 'AUD', 'UNIT_MULT': '6'},
         release='https://www.abs.gov.au/statistics/economy/national-accounts/australian-national-accounts-national-income-expenditure-and-product/latest-release',
         size=40, minimum=20, low=100_000, high=3_000_000, start='2014-Q1'),
    dict(topic='prices', id='abs-all-groups-cpi', labelZh='整體消費物價指數',
         geography='澳洲八個首府城市加權平均', frequency='monthly', unit='指數（2025 年 9 月＝100）',
         seasonalAdjustment='not-seasonally-adjusted', priceBasis='index-sep-2025', annualization='not-annualized',
         definition='ABS 完整月度 CPI 的八個首府城市加權平均，全項目原始指數；不是全國每個城鎮的物價，也不是按年通脹率。2025 年 9 月＝100。',
         agency='ABS', key='CPI,2.0.0/1.10001.10.50.M',
         checks={'MEASURE': '1', 'INDEX': '10001', 'TSEST': '10', 'REGION': '50', 'FREQ': 'M',
                 'UNIT_MEASURE': 'IN', 'BASE_PERIOD': '25'},
         release='https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release',
         size=60, minimum=12, low=50, high=300, start='2025-01'),
    dict(topic='labour', id='abs-unemployment-15-plus', labelZh='15 歲或以上失業率',
         geography='澳洲全國', frequency='monthly', unit='%', seasonalAdjustment='seasonally-adjusted',
         priceBasis='not-applicable', annualization='not-annualized',
         definition='ABS 勞動人口調查的全國 15 歲或以上失業率，月度季調值；按原表 DECIMALS 精度顯示。',
         agency='ABS', key='LF,1.0.0/M13.3.1599.20.AUS.M',
         checks={'MEASURE': 'M13', 'SEX': '3', 'AGE': '1599', 'TSEST': '20', 'REGION': 'AUS',
                 'FREQ': 'M', 'UNIT_MEASURE': 'PCT', 'UNIT_MULT': '0'},
         release='https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release',
         size=60, minimum=36, low=0, high=40, start='2019-01')
)


def fetch_abs_series(spec):
    data_url = ABS_DATA + spec['key'] + '?startPeriod=' + spec['start'] + '&format=csv'
    content = fetch(data_url, {'data.api.abs.gov.au'}, accept='text/csv')
    rows = list(csv.DictReader(io.StringIO(content.decode('utf-8-sig'))))
    if not rows or len(rows) > 1000:
        raise ValueError(f'Unexpected ABS series size: {spec["key"]}')
    observations = []
    expected_flow = 'ABS:' + spec['key'].split('/')[0].replace(',', '(') + ')'
    for row in rows:
        if row.get('DATAFLOW') != expected_flow or any(row.get(k) != v for k, v in spec['checks'].items()):
            raise ValueError(f'ABS series identity or unit changed: {spec["key"]}')
        period = row.get('TIME_PERIOD', '')
        pattern = r'\d{4}-Q[1-4]' if spec['frequency'] == 'quarterly' else r'\d{4}-(0[1-9]|1[0-2])'
        if not re.fullmatch(pattern, period):
            raise ValueError(f'Invalid ABS period: {period}')
        if row.get('OBS_STATUS') not in ('', None):
            raise ValueError(f'ABS status flag needs review: {row["OBS_STATUS"]}')
        value = number(row.get('OBS_VALUE'), spec['low'], spec['high'])
        if value is not None and spec['topic'] == 'labour':
            if row.get('DECIMALS') != '1':
                raise ValueError('ABS unemployment display precision changed')
            value = round(value, 1)
        observations.append(observation(period, value))
    return series({**spec, 'url': spec['release'], 'dataUrl': data_url, 'code': spec['key']},
                  window(observations, spec['frequency'], spec['size'], spec['minimum']))


def fetch_abs_population():
    from openpyxl import load_workbook

    html = fetch(ABS_POPULATION_PAGE, {'www.abs.gov.au'}).decode('utf-8', errors='replace')
    matches = set(re.findall(r'href="([^"]+/310101\.xlsx)"', html, flags=re.I))
    if len(matches) != 1:
        raise ValueError('ABS latest population Table 1 workbook was not unique')
    data_url = urljoin(ABS_POPULATION_PAGE, matches.pop())
    book = load_workbook(io.BytesIO(fetch(data_url, {'www.abs.gov.au'})), read_only=True, data_only=True)
    try:
        sheet = book['Data1']
        headers = list(sheet.iter_rows(min_row=1, max_row=11, values_only=True))
        ids = next(row for row in headers if row[0] == 'Series ID')
        columns = [index for index, value in enumerate(ids) if value == 'A2133251W']
        if len(columns) != 1:
            raise ValueError('ABS national ERP series ID changed')
        column = columns[0]
        if headers[0][column] != 'Estimated Resident Population (ERP) ;  Australia ;' or \
                headers[1][column] != '000' or headers[4][column] != 'Quarter':
            raise ValueError('ABS population geography, unit or frequency changed')
        observations = []
        for row in sheet.iter_rows(min_row=12, values_only=True):
            date = row[0]
            if not isinstance(date, datetime) or date.month not in (3, 6, 9, 12):
                continue
            period = f'{date.year}-Q{date.month // 3}'
            value = number(row[column], 1_000, 100_000)
            observations.append(observation(period, value))
    finally:
        book.close()
    spec = dict(id='abs-estimated-resident-population', labelZh='季末估計常住人口',
                geography='澳洲全國', frequency='quarterly', unit='千人',
                seasonalAdjustment='not-seasonally-adjusted', priceBasis='not-applicable',
                annualization='not-annualized',
                definition='ABS 季末全國估計常住人口，官方 Table 1 以千人及一位小數呈現；最近季度可為初步估計，並非精確到個人的點算。',
                agency='ABS', url=ABS_POPULATION_PAGE, dataUrl=data_url, code='310101.xlsx/Data1/A2133251W')
    return series(spec, window(observations, 'quarterly', 40, 20))


def build(country):
    if country == 'GBR':
        return {spec['topic']: [fetch_ons(spec)] for spec in ONS_SPECS}
    if country == 'CAN':
        return fetch_canada()
    if country == 'AUS':
        topics = {'population': [fetch_abs_population()]}
        for spec in ABS_SPECS:
            topics[spec['topic']] = [fetch_abs_series(spec)]
        return topics
    raise ValueError(f'Unknown national core economy: {country}')


def write_snapshot(country, topics, write):
    target = ROOT / f'dist/world-national-core-{country.lower()}.js'
    prior = None
    if target.exists():
        source = target.read_text(encoding='utf-8').strip()
        if not source.startswith(PREFIX) or not source.endswith(';'):
            raise ValueError(f'Existing national core snapshot is malformed: {target}')
        prior = json.loads(source[len(PREFIX):-1])
    if prior:
        for topic, old_series in prior['topics'].items():
            new_series = {item['id']: item for item in topics.get(topic, [])}
            for old in old_series:
                new = new_series.get(old['id'])
                if not new:
                    raise ValueError(f'Previously published series disappeared: {country}/{topic}/{old["id"]}')
                old_rows = {row['period']: row for row in old['observations']}
                new_rows = {row['period']: row for row in new['observations']}
                if max(new_rows) < max(old_rows):
                    raise ValueError(f'Latest official period moved backwards: {country}/{topic}/{old["id"]}')
                first_new = min(new_rows)
                for period, old_row in old_rows.items():
                    if period < first_new:
                        continue  # the requested window rotated forward
                    new_row = new_rows.get(period)
                    if old_row['value'] is not None and (new_row is None or new_row['value'] is None):
                        raise ValueError(f'Previously published value withdrawn: {country}/{topic}/{old["id"]}/{period}')
                    if new_row and (old_row['value'], old_row['status']) != (new_row['value'], new_row['status']):
                        print(f'review: {country}/{topic}/{old["id"]}/{period} '
                              f'{old_row["value"]} [{old_row["status"]}] -> '
                              f'{new_row["value"]} [{new_row["status"]}]')
    if prior and prior.get('topics') == topics:
        print(f'{country}: no value, source or definition change')
        return False
    output = {'economyCode': country, 'checkedAt': TODAY, 'topics': topics}
    content = PREFIX + json.dumps(output, ensure_ascii=False, separators=(',', ':')) + ';\n'
    if write:
        target.write_text(content, encoding='utf-8')
        print(f'{country}: updated {target.name}')
    else:
        print(f'{country}: candidate differs (use --write to save)')
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--country', choices=('GBR', 'CAN', 'AUS'), action='append')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    failed = []
    for country in args.country or ('GBR', 'CAN', 'AUS'):
        try:
            write_snapshot(country, build(country), args.write)
        except Exception as exc:
            failed.append(country)
            print(f'{country}: official source failed; retained prior snapshot: {exc}', file=sys.stderr)
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
