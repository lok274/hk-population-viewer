"""Refresh global WDI series and World Bank economy metadata."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from update_southeast_asia import SPECS as SOUTHEAST_ASIA_SPECS
from world_resource_wdi import RESOURCE_WDI_GROUP_BY_ID, RESOURCE_WDI_SPECS, RESOURCE_WDI_UNITS
from world_snapshot import ROOT, annual_window, read_catalog, read_js, read_topic, write_catalog, write_topic

API = 'https://api.worldbank.org/v2/'
M49_PATH = ROOT / 'scripts/world-economy-continents.json'
WDI_METADATA_PATH = ROOT / 'dist/southeast-asia-snapshot.js'
WDI_METADATA_PREFIX = 'export const southeastAsiaSnapshot = '
PER_PAGE = 20000
HISTORY_YEARS = 12
MAX_INDICATORS_PER_REQUEST = 5
KNOWN_CONTINENTS = {'africa', 'asia', 'europe', 'north-america', 'south-america', 'oceania', 'antarctica'}
GEOGRAPHY_SPECS = [
    ('land-area', 'geography', '土地面積', 'AG.LND.TOTL.K2', '平方公里', '土地面積扣除內陸水域。測量或統計範圍修訂也可令數字有變。'),
    ('population-density', 'geography', '人口密度', 'EN.POP.DNST', '每平方公里土地人口', '以年中人口除以土地面積。數字是整個經濟體的平均密度。'),
    ('agricultural-land', 'geography', '農業用地比例', 'AG.LND.AGRI.ZS', '佔土地面積 %', '包括耕地、永久作物用地及永久牧地。'),
]
DEVELOPMENT_WDI_SPECS = [
    ('food-insecurity-moderate-severe', 'living', '中度或嚴重糧食不足人口比例', 'SN.ITK.MSFI.ZS', '%', 'FAO 糧食不安全體驗量表估計；衡量人口中生活於中度或嚴重糧食不足住戶的比例。'),
    ('intentional-homicides', 'living', '故意殺人受害率', 'VC.IHR.PSRC.P5', '人／十萬人口', '聯合國毒品和犯罪問題辦公室彙編的故意殺人受害者，按每十萬人口表示。各地登記制度和完整度可能不同。'),
    ('government-interest-revenue-share', 'fiscal', '中央政府利息開支佔收入', 'GC.XPN.INTP.RV.ZS', '佔政府收入 %', '當期中央政府利息開支佔收入的比例，未計本金。部分經濟體只涵蓋中央政府預算帳目。世界銀行公布的匯總值採用中位數。'),
    ('reserves-months-of-imports', 'economy', '總儲備相當於進口月數', 'FI.RES.TOTL.MO', '月', '按全年貨品及服務進口平均月額，換算官方總儲備相當於多少個月的進口。總儲備包括貨幣黃金。'),
    ('gdp-per-capita-ppp-real', 'economy', '實質人均 GDP（購買力平價）', 'NY.GDP.PCAP.PP.KD', '2021 年不變購買力平價國際元／人', '按固定價格及購買力平價計算每人平均經濟產出。居民所得由收入指標另行衡量。'),
    ('household-consumption-per-capita-ppp-real', 'living', '實質人均住戶及相關非牟利機構消費（購買力平價）', 'NE.CON.PCAP.PP.KD', '2021 年不變購買力平價國際元／人', '按人口平均計算住戶及服務住戶的非牟利機構最終消費，並扣除物價變動。'),
    ('income-share-bottom-20', 'living', '最低五分之一人口的收入或消費份額', 'SI.DST.FRST.20', '%', '按住戶調查的收入或消費排序，顯示最低 20% 人口在調查總額所佔份額。口徑以來源註記為準。'),
    ('income-share-top-20', 'living', '最高五分之一人口的收入或消費份額', 'SI.DST.05TH.20', '%', '按住戶調查的收入或消費排序，顯示最高 20% 人口在調查總額所佔份額。口徑以來源註記為準。'),
    ('employment-to-population', 'labour', '15 歲或以上人口就業比率（ILO 模型估計）', 'SL.EMP.TOTL.SP.ZS', '%', '15 歲或以上就業人士佔同齡人口比例，分母包括未參與勞動市場的人士。'),
    ('water-stress', 'environment', '淡水使用壓力', 'ER.H2O.FWST.ZS', '%', '淡水取用量佔可用可再生淡水資源比例。可用量扣除環境所需水量，比例可以超過 100%。'),
]
SPECS = [*SOUTHEAST_ASIA_SPECS, *GEOGRAPHY_SPECS, *DEVELOPMENT_WDI_SPECS, *RESOURCE_WDI_SPECS]
ECONOMY_ONLY_WDI_INDICATORS = {'income-share-bottom-20', 'income-share-top-20'}
CONSTANT_2021_PPP_INDICATORS = {'NY.GDP.PCAP.PP.KD', 'NE.CON.PCAP.PP.KD'}


def request_json(path, params):
    query = urlencode({**params, 'format': 'json'})
    request = Request(API + path + '?' + query, headers={
        'Accept': 'application/json',
        'User-Agent': 'Global-Economy-Statistics-Viewer/1.0',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if not response.geturl().startswith(API):
                    raise ValueError('Unexpected World Bank API redirect')
                return json.load(response)
        except (OSError, ValueError, json.JSONDecodeError) as error:
            if attempt == 2:
                raise ValueError(f'World Bank API request failed: {path}: {error}') from error
            time.sleep(2 ** attempt)


def api_records(path, params=None, report_pages=False):
    params = dict(params or {})
    params['per_page'] = PER_PAGE
    first_meta = None
    records = []
    pages = None
    for page in range(1, 1000):
        response = request_json(path, {**params, 'page': page})
        if not isinstance(response, list) or len(response) != 2 or not isinstance(response[0], dict):
            raise ValueError(f'Unexpected World Bank API response: {path}')
        meta, rows = response
        try:
            response_page = int(meta['page'])
            response_pages = int(meta['pages'])
            total = int(meta['total'])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f'Invalid World Bank pagination metadata: {path}') from error
        if response_page != page or (rows is not None and not isinstance(rows, list)):
            raise ValueError(f'Invalid World Bank API page: {path}')
        if first_meta is None:
            first_meta = meta
            pages = response_pages
            if pages == 0 and total == 0:
                return meta, []
        elif (response_pages != pages or total != int(first_meta['total']) or
              meta.get('lastupdated') != first_meta.get('lastupdated')):
            raise ValueError(f'World Bank response changed during pagination: {path}')
        records.extend(rows or [])
        if report_pages:
            print(f'WDI API page {page}/{pages}: {len(records)}/{total} rows', flush=True)
        if page >= pages:
            if len(records) != total:
                raise ValueError(f'Incomplete World Bank API response: {path}')
            return first_meta, records
    raise ValueError(f'Too many World Bank API pages: {path}')


def read_continent_map():
    obj = json.loads(M49_PATH.read_text(encoding='utf-8'))
    if not isinstance(obj.get('continents'), dict) or not isinstance(obj.get('exceptions'), dict):
        raise ValueError('Invalid UN M49 continent mapping')
    if not obj.get('source', '').startswith('https://unstats.un.org/'):
        raise ValueError('Unexpected continent mapping source')
    if any(value not in KNOWN_CONTINENTS for value in obj['continents'].values()):
        raise ValueError('Unknown continent code in UN M49 mapping')
    return obj


def valid_code(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Z0-9]{3}', value) is not None


def optional_coordinate(value, lower, upper):
    if value in (None, ''):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and lower <= number <= upper else None


def fetch_catalog(continent_map):
    _, countries = api_records('country')
    _, regions = api_records('region')
    _, income_levels = api_records('incomelevel')
    economies = []
    for row in countries:
        code = str(row.get('id', '')).upper()
        region = row.get('region') or {}
        region_id = str(region.get('id', '')).upper()
        if region_id in ('', 'NA'):
            continue
        if not valid_code(code) or code not in continent_map['continents']:
            raise ValueError(f'Economy is missing a reviewed UN M49 continent mapping: {code}')
        income = row.get('incomeLevel') or {}
        economies.append({
            'code': code,
            'name': str(row.get('name') or code),
            'iso2': str(row.get('iso2Code') or ''),
            'continent': continent_map['continents'][code],
            'region': region_id,
            'regionName': str(region.get('value') or ''),
            'income': str(income.get('id') or ''),
            'incomeName': str(income.get('value') or ''),
            'latitude': optional_coordinate(row.get('latitude'), -90, 90),
            'longitude': optional_coordinate(row.get('longitude'), -180, 180),
        })
    if len(economies) < 200 or len({row['code'] for row in economies}) != len(economies):
        raise ValueError('World Bank economy catalogue is incomplete or contains duplicate codes')
    aggregates = []
    for row in regions:
        code = str(row.get('code') or '').upper()
        name = str(row.get('name') or '')
        if valid_code(code) and name:
            aggregates.append({'code': code, 'name': name, 'kind': 'region'})
    for row in income_levels:
        code = str(row.get('id') or '').upper()
        name = str(row.get('value') or row.get('name') or '')
        if code != 'INX' and valid_code(code) and name:
            aggregates.append({'code': code, 'name': name, 'kind': 'income'})
    aggregates = sorted({row['code']: row for row in aggregates}.values(), key=lambda row: row['code'])
    if not any(row['code'] == 'WLD' for row in aggregates):
        raise ValueError('World aggregate is missing from the World Bank region catalogue')
    codes = {row['code'] for row in economies} | {row['code'] for row in aggregates}
    return {
        'economies': sorted(economies, key=lambda row: (row['continent'], row['name'].casefold(), row['code'])),
        'aggregates': aggregates,
        'codes': codes,
    }


def read_wdi_metadata():
    snapshot = read_js(WDI_METADATA_PATH, WDI_METADATA_PREFIX)
    series = snapshot.get('series')
    if not isinstance(series, dict):
        raise ValueError('Southeast Asia WDI metadata snapshot is unavailable')
    for key, topic, _, indicator, unit, _ in [*GEOGRAPHY_SPECS, *DEVELOPMENT_WDI_SPECS, *RESOURCE_WDI_SPECS]:
        _, rows = api_records('indicator/' + indicator, {'source': 2})
        if len(rows) != 1 or rows[0].get('id') != indicator or str((rows[0].get('source') or {}).get('id')) != '2':
            raise ValueError(f'{indicator}: unexpected WDI indicator metadata')
        if indicator in CONSTANT_2021_PPP_INDICATORS and 'constant 2021 international $' not in str(rows[0].get('name', '')):
            raise ValueError(f'{indicator}: WDI purchasing-power parity base year changed; review the unit before updating')
        if indicator == 'GC.XPN.INTP.RV.ZS' and rows[0].get('name') != 'Interest payments (% of revenue)':
            raise ValueError(f'{indicator}: WDI government interest metric changed; review the unit before updating')
        if topic == 'resources' and not str(rows[0].get('name', '')).endswith(RESOURCE_WDI_UNITS[unit]):
            raise ValueError(f'{indicator}: WDI resources unit changed; review the unit before updating')
        series[key] = {
            'indicator': indicator,
            'source': f'https://data.worldbank.org/indicator/{indicator}',
            'sourceNote': rows[0].get('sourceNote'),
            'sourceOrganization': rows[0].get('sourceOrganization'),
        }
    result = {}
    for key, topic, label, indicator, unit, description in SPECS:
        item = series.get(key)
        source = f'https://data.worldbank.org/indicator/{indicator}'
        if (not isinstance(item, dict) or item.get('indicator') != indicator or
                item.get('source') != source or not isinstance(item.get('sourceNote'), str) or
                not item['sourceNote'].strip() or not isinstance(item.get('sourceOrganization'), str) or
                not item['sourceOrganization'].strip()):
            raise ValueError(f'{key}: missing verified WDI source metadata')
        result[indicator] = {
            'id': key, 'topic': topic, 'label': label, 'indicator': indicator,
            'unit': unit, 'description': description, 'source': source,
            'sourceNote': item['sourceNote'], 'sourceOrganization': item['sourceOrganization'],
        }
        if key == 'government-interest-revenue-share':
            result[indicator]['methodology'] = (
                'https://databank.worldbank.org/metadataglossary/world-development-indicators/series/GC.XPN.INTP.RV.ZS'
            )
        if key in RESOURCE_WDI_GROUP_BY_ID:
            result[indicator]['resourceGroup'] = RESOURCE_WDI_GROUP_BY_ID[key]
    return result


def prepare_series(spec, metadata, raw, target_codes):
    key = spec[0]
    valid_periods = [int(period) for values in raw.values() for period, point in values.items() if point[0] is not None]
    if not valid_periods:
        raise ValueError(f'{key}: no observations for any World Bank economy or aggregate')
    latest = max(valid_periods)
    periods = [str(year) for year in annual_window(latest)]
    data = {
        code: [[period, *(raw.get(code, {}).get(period, [None, '', '']))] for period in periods]
        for code in sorted(target_codes)
    }
    return {**metadata, 'databaseUpdatedAt': '', 'frequency': 'A', 'data': data}


def backfill_series(series, start, end, target_codes, expected_version):
    indicator = series['indicator']
    print(f'Backfilling {indicator}: {start}–{end}', flush=True)
    meta, records = api_records(
        'country/all/indicator/' + indicator,
        {'source': 2, 'date': f'{start}:{end}', 'footnote': 'y'},
        report_pages=True,
    )
    if meta.get('lastupdated') != expected_version:
        raise ValueError(f'{indicator}: WDI database version changed during backfill')
    points = {code: {} for code in target_codes}
    for row in records:
        if (row.get('indicator') or {}).get('id') != indicator:
            raise ValueError(f'{indicator}: unexpected backfill indicator')
        code = str(row.get('countryiso3code') or '').upper()
        period = row.get('date')
        if code not in target_codes:
            continue
        if not isinstance(period, str) or not re.fullmatch(r'\d{4}', period) or not start <= int(period) <= end:
            raise ValueError(f'{indicator}:{code}: invalid backfill period')
        value = row.get('value')
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
            raise ValueError(f'{indicator}:{code}:{period}: invalid backfill value')
        status = row.get('obs_status') or ''
        footnote = row.get('footnote') or ''
        if not isinstance(status, str) or len(status) > 80 or not isinstance(footnote, str) or len(footnote) > 10000:
            raise ValueError(f'{indicator}:{code}:{period}: invalid backfill status or footnote')
        if period in points[code]:
            raise ValueError(f'{indicator}:{code}:{period}: duplicate backfill observation')
        points[code][period] = [period, value, status, footnote]
    periods = {row[0] for rows in series['data'].values() for row in rows}
    for code, rows in series['data'].items():
        by_period = {row[0]: row for row in rows}
        for period in periods:
            if start <= int(period) <= end:
                by_period[period] = points[code].get(period, [period, None, '', ''])
        series['data'][code] = [by_period[period] for period in sorted(by_period)]


def observation_changes(previous, incoming):
    """Record comparable historical changes without treating a failed request as a withdrawal."""
    first_retained = min(row[0] for rows in incoming['data'].values() for row in rows)
    changes = []
    for code, old_rows in previous.get('data', {}).items():
        new_by_period = {row[0]: row for row in incoming.get('data', {}).get(code, [])}
        for old_row in old_rows:
            period = old_row[0]
            if period < first_retained:
                continue
            new_row = new_by_period.get(period, [period, None, '', ''])
            if old_row[1:] == new_row[1:]:
                continue
            withdrawal = old_row[1] is not None and new_row[1] is None
            changes.append({
                'kind': 'suspected_withdrawal' if withdrawal else 'revision',
                'series': incoming['id'], 'indicator': incoming['indicator'], 'economy': code,
                'period': period, 'oldValue': old_row[1], 'newValue': new_row[1],
                'oldStatus': old_row[2], 'newStatus': new_row[2],
                'oldFootnote': old_row[3], 'newFootnote': new_row[3],
                'oldWdiVersion': previous.get('databaseUpdatedAt', ''),
                'newWdiVersion': incoming['databaseUpdatedAt'],
                'source': incoming['source'],
            })
    return changes


def write_withdrawal_review(path, current, verified_series):
    """Keep unresolved withdrawals until their series can be checked again."""
    prior = []
    if path.exists():
        saved = json.loads(path.read_text(encoding='utf-8'))
        if (not isinstance(saved, dict) or saved.get('source') != API
                or not isinstance(saved.get('withdrawals'), list)):
            raise ValueError('Existing WDI withdrawal review has an unexpected structure')
        prior = saved['withdrawals']
        required = {'kind', 'series', 'indicator', 'economy', 'period',
                    'oldValue', 'newValue', 'oldWdiVersion', 'newWdiVersion', 'source'}
        if any(not isinstance(row, dict) or not required.issubset(row)
               or row['kind'] != 'suspected_withdrawal' or row['oldValue'] is None
               or row['newValue'] is not None
               or not isinstance(row['series'], str)
               or row['source'] != f'https://data.worldbank.org/indicator/{row["indicator"]}'
               for row in prior):
            raise ValueError('Existing WDI withdrawal review has invalid records')
    def identity(row):
        return row['series'], row['economy'], row['period']

    prior_by_identity = {identity(row): row for row in prior}
    if len(prior_by_identity) != len(prior):
        raise ValueError('Existing WDI withdrawal review contains duplicate observations')
    unresolved = [row for row in prior if row['series'] not in verified_series]
    for row in current:
        earlier = prior_by_identity.get(identity(row))
        # An updated WDI database date alone should not rewrite a pending PR
        # every day. The stored version is the first one showing this change.
        if (earlier and {k: v for k, v in earlier.items() if k != 'newWdiVersion'}
                == {k: v for k, v in row.items() if k != 'newWdiVersion'}):
            unresolved.append(earlier)
        else:
            unresolved.append(row)
    unresolved.sort(key=lambda row: (row['indicator'], row['economy'], row['period']))
    if unresolved:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            'source': API, 'reviewState': 'pending', 'withdrawals': unresolved,
        }, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    elif path.exists():
        path.unlink()
    return len(unresolved)


def report_development_changes(old_topics, topics, economies):
    def values(snapshot, topic, key):
        series = snapshot.get(topic, {}).get('series', {}).get(key, {})
        return {
            (code, year): (value, status, note)
            for code, rows in series.get('data', {}).items() if code in economies
            for year, value, status, note in rows if value is not None
        }

    def coverage(points):
        if not points:
            return '有值經濟體 0，年份 —'
        codes, years = zip(*points)
        return f'有值經濟體 {len(set(codes))}，年份 {min(years)}–{max(years)}'

    for key, topic, label, indicator, _, _ in [*DEVELOPMENT_WDI_SPECS, *RESOURCE_WDI_SPECS]:
        old = values(old_topics, topic, key)
        new = values(topics, topic, key)
        added = len(new.keys() - old.keys())
        revised = sum(old[point] != new[point] for point in old.keys() & new.keys())
        print(f'review: - WDI {label}（{indicator}）：{coverage(old)} → {coverage(new)}。新增 {added} 筆，修訂 {revised} 筆。')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--review-file', type=Path,
                        help='Write changed historical WDI observations for human review.')
    parser.add_argument('--withdrawal-file', type=Path,
                        help='Track suspected withdrawals in a review-only PR candidate.')
    args = parser.parse_args()
    today = date.today()
    continent_map = read_continent_map()
    old_catalog = read_catalog()
    topic_names = sorted({spec[1] for spec in SPECS})
    old_topics = {topic: read_topic(topic) for topic in topic_names}
    catalogue = fetch_catalog(continent_map)
    new_catalog = {
        'source': 'https://api.worldbank.org/v2/country',
        'continentSource': continent_map['source'],
        'continentMappingCheckedAt': continent_map['checkedAt'],
        'economies': catalogue['economies'],
        'aggregates': catalogue['aggregates'],
        'indicators': [{
            'id': spec[0], 'topic': spec[1], 'label': spec[2],
            'indicator': spec[3], 'unit': spec[4], 'description': spec[5],
            'source': f'https://data.worldbank.org/indicator/{spec[3]}',
            **({'comparable': False} if spec[0] in ECONOMY_ONLY_WDI_INDICATORS else {}),
        } for spec in SPECS],
    }
    if {row['code'] for row in catalogue['economies']} != set(continent_map['continents']):
        raise ValueError('UN M49 map and World Bank economy list differ; review the map before refresh')

    metadata = read_wdi_metadata()

    current_year = today.year
    fetched = {}
    versions = set()
    batch_errors = []
    specs_by_key = {spec[0]: spec for spec in SPECS}
    for offset in range(0, len(SPECS), MAX_INDICATORS_PER_REQUEST):
        batch = SPECS[offset:offset + MAX_INDICATORS_PER_REQUEST]
        print(f'Downloading WDI batch {offset // MAX_INDICATORS_PER_REQUEST + 1} '
              f'of {(len(SPECS) + MAX_INDICATORS_PER_REQUEST - 1) // MAX_INDICATORS_PER_REQUEST}: '
              f'{len(batch)} indicators', flush=True)
        try:
            data_meta, raw_batch = api_records(
                'country/all/indicator/' + ';'.join(spec[3] for spec in batch),
                {'source': 2, 'date': f'{current_year - HISTORY_YEARS}:{current_year}', 'footnote': 'y'},
                report_pages=True,
            )
            updated = data_meta.get('lastupdated')
            if not isinstance(updated, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', updated):
                raise ValueError('Invalid WDI database update date')
            versions.add(updated)
            rows_by_indicator = {spec[3]: {code: {} for code in catalogue['codes']} for spec in batch}
            for row in raw_batch:
                indicator = (row.get('indicator') or {}).get('id')
                code = str(row.get('countryiso3code') or '').upper()
                period = row.get('date')
                if indicator not in rows_by_indicator:
                    raise ValueError('Unexpected indicator in WDI response')
                if code not in catalogue['codes']:
                    continue
                if not valid_code(code) or not isinstance(period, str) or not re.fullmatch(r'\d{4}', period) or not current_year - HISTORY_YEARS <= int(period) <= current_year:
                    raise ValueError(f'{indicator}: invalid economy or period')
                values = rows_by_indicator[indicator][code]
                if period in values:
                    raise ValueError(f'{indicator}:{code}:{period}: duplicate WDI observation')
                value = row.get('value')
                if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                    raise ValueError(f'{indicator}:{code}:{period}: invalid WDI value')
                status = row.get('obs_status') or ''
                footnote = row.get('footnote') or ''
                if not isinstance(status, str) or len(status) > 80 or not isinstance(footnote, str) or len(footnote) > 10000:
                    raise ValueError(f'{indicator}:{code}:{period}: invalid WDI status or footnote')
                values[period] = [value, status, footnote]
            for spec in batch:
                code = spec[3]
                if code not in metadata:
                    continue
                series = prepare_series(spec, metadata[code], rows_by_indicator[code], catalogue['codes'])
                series['databaseUpdatedAt'] = updated
                fetched[spec[0]] = series
            print(f'Loaded {len(raw_batch)} WDI observations; database version {updated}', flush=True)
        except Exception as error:
            batch_errors.append((batch, str(error)))
    if len(versions) != 1:
        raise ValueError(f'WDI database version changed during refresh: {sorted(versions)}')
    query_start = current_year - HISTORY_YEARS
    database_version = next(iter(versions))
    for key, series in list(fetched.items()):
        first_period = min(int(row[0]) for rows in series['data'].values() for row in rows)
        if first_period < query_start:
            try:
                backfill_series(series, first_period, query_start - 1, catalogue['codes'], database_version)
            except Exception as error:
                fetched.pop(key, None)
                batch_errors.append(([specs_by_key[key]], str(error)))

    errors = []
    review_records = []
    verified_series = set()
    for batch, message in batch_errors:
        errors.append(f'{batch[0][0]}–{batch[-1][0]}: {message}')
    topics = {}
    for topic in topic_names:
        previous_snapshot = old_topics.get(topic, {})
        previous = previous_snapshot.get('series', {})
        series = {}
        for spec in SPECS:
            key, item_topic = spec[0], spec[1]
            if item_topic != topic:
                continue
            incoming = fetched.get(key)
            if incoming is None:
                if key in previous:
                    series[key] = previous[key]
                continue
            old = previous.get(key)
            if old and old.get('indicator') != incoming.get('indicator'):
                errors.append(f'{key}: WDI indicator identity changed')
                series[key] = old
                continue
            if old and old.get('databaseUpdatedAt', '') > incoming['databaseUpdatedAt']:
                errors.append(f'{key}: WDI database version moved backwards')
                series[key] = old
                continue
            changes = observation_changes(old, incoming) if old else []
            verified_series.add(key)
            withdrawals = [row for row in changes if row['kind'] == 'suspected_withdrawal']
            for row in changes:
                row['snapshotAction'] = 'retained' if withdrawals else 'candidate'
            review_records.extend(changes)
            if withdrawals:
                first = withdrawals[0]
                errors.append(f'{key}: {len(withdrawals)} published values may have been withdrawn; '
                              f'first {first["economy"]}/{first["period"]}; old series retained for review')
                series[key] = old
                continue
            if old and {k: v for k, v in old.items() if k != 'databaseUpdatedAt'} == {k: v for k, v in incoming.items() if k != 'databaseUpdatedAt'}:
                series[key] = old
            else:
                series[key] = incoming
        expected = {spec[0] for spec in SPECS if spec[1] == topic}
        missing = expected - set(series)
        if missing:
            raise ValueError(f'{topic}: no validated data or previous snapshot for {sorted(missing)}')
        same_series = previous == series
        topics[topic] = previous_snapshot if same_series else {
            'checkedAt': today.isoformat(),
            'databaseUpdatedAt': next(iter(versions)),
            'series': series,
        }

    report_development_changes(old_topics, topics, {row['code'] for row in catalogue['economies']})

    if args.review_file and review_records:
        args.review_file.parent.mkdir(parents=True, exist_ok=True)
        args.review_file.write_text(json.dumps({
            'checkedAt': today.isoformat(), 'source': API, 'wdiVersion': database_version,
            'changes': sorted(review_records, key=lambda row: (row['indicator'], row['economy'], row['period'])),
        }, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    if review_records:
        withdrawn = sum(row['kind'] == 'suspected_withdrawal' for row in review_records)
        print(f'WDI historical review: revisions={len(review_records) - withdrawn}; '
              f'suspected_withdrawals={withdrawn}; no suspected withdrawal was published as null')
    if args.write and args.withdrawal_file:
        pending = write_withdrawal_review(
            args.withdrawal_file,
            [row for row in review_records if row['kind'] == 'suspected_withdrawal'],
            verified_series,
        )
        print(f'WDI tracked withdrawal review: pending={pending}')

    catalog_same = {k: old_catalog.get(k) for k in new_catalog} == new_catalog
    data_changed = any(old_topics.get(topic) != snapshot for topic, snapshot in topics.items())
    changed = not catalog_same or data_changed
    if not changed:
        final_catalog = old_catalog
    else:
        final_catalog = {
            **new_catalog,
            'checkedAt': today.isoformat() if not catalog_same else old_catalog.get('checkedAt', today.isoformat()),
            'dataCheckedAt': today.isoformat() if data_changed else old_catalog.get('dataCheckedAt', today.isoformat()),
        }
    print(f'economies={len(catalogue["economies"])}; aggregates={len(catalogue["aggregates"])}; series={len(fetched)}; changed={changed}; failed={len(errors)}')
    for error in errors:
        print(error, file=sys.stderr)
    if changed and args.write:
        write_catalog(final_catalog)
        for topic, snapshot in topics.items():
            write_topic(topic, snapshot)
    return int(bool(errors))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except Exception as error:
        print(f'World economy refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
