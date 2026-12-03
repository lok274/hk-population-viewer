"""Refresh OECD regional opportunity gaps and World Bank GDIM education cohorts."""

import argparse
from collections import defaultdict
import csv
from datetime import date
from decimal import Decimal
import io
import json
import re
import sys
from urllib.parse import urlencode
from xml.etree import ElementTree

from world_development_sdg import request
from world_snapshot import annual_window, read_catalog, read_topic, write_topic


OECD_API = 'https://sdmx.oecd.org/public/rest/'
OECD_AGENCY = 'OECD.CFE.EDS'
OECD_GEOGRAPHY = 'https://www.oecd.org/en/data/datasets/oecd-geographical-definitions.html'
GDIM_CATALOG = ('https://datacatalog.worldbank.org/search/dataset/0050771/'
                'global-database-on-intergenerational-mobility')
GDIM_FILES = 'https://datacatalogfiles.worldbank.org/ddh-published/0050771/'
REGIONAL_SNAPSHOT = 'development-regional-opportunity'
MOBILITY_SNAPSHOT = 'development-intergenerational'
YEAR_FLOOR = 2010

REGIONAL = {
    'oecd-tl2-disposable-income-high-low': {
        'flow': 'DSD_REG_ECO@DF_INC',
        'title': 'Income - Regions',
        'filters': {'MEASURE': 'B6N', 'ACTIVITY': '_T', 'PRICES': 'Q', 'UNIT_MEASURE': 'USD_PPP_PS'},
        'label': '地區人均淨可支配收入高低倍數',
        'unit': '倍',
        'description': '同一年有數據的大型地區中，最高人均淨可支配收入除以最低。收入以固定價格及購買力平價美元計算，使用全國價格和購買力換算，地區物價差異仍可能影響生活水平。',
        'coverageFloor': 30,
    },
    'oecd-tl2-employment-rate-gap': {
        'flow': 'DSD_REG_LAB@DF_RATES',
        'title': 'Labour indicators rates - Regions',
        'filters': {'MEASURE': 'EMP_RATIO', 'AGE': 'Y15T64', 'SEX': '_T', 'UNIT_MEASURE': 'PT_POP_SUB'},
        'label': '地區就業率最高與最低差距',
        'unit': '個百分點',
        'description': '同一年有數據的大型地區中，最高減最低。就業率是 15 至 64 歲人口中就業者的比例，男女合計。各地按 OECD 所列本地調查口徑。',
        'coverageFloor': 32,
    },
    'oecd-tl2-broadband-access-gap': {
        'flow': 'DSD_REG_SOC@DF_BROADBAND',
        'title': 'Internet broadband access - Regions',
        'filters': {'MEASURE': 'BB_ACC', 'AGE': '_Z', 'SEX': '_Z', 'UNIT_MEASURE': 'PT_HH'},
        'label': '地區住戶寬頻接達率最高與最低差距',
        'unit': '個百分點',
        'description': '同一年有數據的大型地區中，住戶可使用互聯網寬頻的比例最高減最低。指標量度住戶接達，網速和使用頻率須另查。',
        'coverageFloor': 26,
    },
}

MOBILITY = {
    'gdim-education-upward-mobility': (
        'CAT', '學歷超越父母的比例', '%',
        '雙親均未達高等教育（ISCED 5–8）的人中，達到比父母較高一方更高教育級別的比例。教育分五級，由未達小學至高等教育。',
    ),
    'gdim-education-parent-child-persistence': (
        'COR', '父母與子女受教育年期相關系數', '相關系數',
        '比較子女受教育年期與父母較高一方的受教育年期。系數越接近 1，兩代受教育年期的正向關聯越強。',
    ),
    'gdim-education-bottom-to-top': (
        'BHQ4_randomtiebreak', '父母學歷後半組別的子女進入首四分之一', '%',
        '父母在同代受教育年期排名後一半的子女中，在自己同代排名進入首四分之一的比例。相同年期的排名按世界銀行已發布的隨機分列方法處理。',
    ),
}

REGIONAL_STATUS = {
    'A': '',
    'B': '時間序列斷點',
    'D': '定義有差異',
    'E': '估算',
    'P': '暫定',
    'U': '可靠性較低',
}
SURVEY_STATUS = {
    'Retrospective question': '回溯詢問父母教育',
    'Co-residents only': '只觀察同住家庭成員，或影響代表性',
    'Mix': '混合回溯及同住資料',
}


def csv_rows(payload, required):
    reader = csv.DictReader(io.StringIO(payload.decode('utf-8-sig')), strict=True)
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not required.issubset(fields):
        raise ValueError('Unexpected official CSV columns')
    for row in reader:
        # The v3 GDIM CSV ends with a single non-data export marker.
        if row.get('country') == 'System.IO.MemoryStream' and all(
                value is None for field, value in row.items() if field != 'country'):
            continue
        if None in row or any(value is None for value in row.values()):
            raise ValueError('Malformed official CSV row')
        yield row


def latest_oecd_version(flow):
    structure = ElementTree.fromstring(request(f'{OECD_API}dataflow/{OECD_AGENCY}/{flow}/latest'))
    matches = [item for item in structure.findall('.//{*}Dataflow')
               if item.get('agencyID') == OECD_AGENCY and item.get('id') == flow]
    if len(matches) != 1 or not re.fullmatch(r'\d+(?:\.\d+)+', matches[0].get('version', '')):
        raise ValueError(f'Unexpected OECD dataflow metadata: {flow}')
    return matches[0].get('version')


def build_regional(codes, previous):
    now = date.today()
    checked = previous.get('databaseUpdatedAt', now.isoformat())
    series = {}
    for series_id, spec in REGIONAL.items():
        flow = spec['flow']
        version = latest_oecd_version(flow)
        filters = {
            'FREQ': 'A', 'TERRITORIAL_LEVEL': 'TL2', 'TERRITORIAL_TYPE': '_Z',
            'UNIT_MULT': '0', **spec['filters'],
        }
        dimensions = ['A', 'TL2', '', '_Z', *spec['filters'].values()]
        download = (f'{OECD_API}v1/data/{OECD_AGENCY},{flow},{version}/{".".join(dimensions)}'
                    f'?startPeriod={YEAR_FLOOR}&format=csvfilewithlabels')
        source = 'https://data-explorer.oecd.org/vis?' + urlencode({
            'df[ag]': OECD_AGENCY, 'df[ds]': 'dsDisseminateFinalDMZ',
            'df[id]': flow, 'df[vs]': version, 'lc': 'en',
        })
        ratio = spec['unit'] == '倍'
        required = {'STRUCTURE_ID', 'COUNTRY', 'REF_AREA', 'Reference area', 'TIME_PERIOD',
                    'OBS_VALUE', 'OBS_STATUS', *filters}
        if ratio:
            required.update(('REF_YEAR_PRICE', 'CURRENCY'))
        regions = defaultdict(dict)
        base_years = set()
        for row in csv_rows(request(download), required):
            code, region, year = (row[field] for field in ('COUNTRY', 'REF_AREA', 'TIME_PERIOD'))
            flag = row['OBS_STATUS']
            if (row['STRUCTURE_ID'] != f'{OECD_AGENCY}:{flow}({version})'
                    or any(row[field] != value for field, value in filters.items())
                    or not re.fullmatch(r'[A-Z]{3}', code)
                    or not re.fullmatch(r'[A-Z0-9_]+', region) or region == code
                    or not re.fullmatch(r'\d{4}', year) or not YEAR_FLOOR <= int(year) <= now.year
                    or not row['Reference area'].strip()):
                raise ValueError(f'Unexpected OECD regional series row: {flow}/{code}/{region}/{year}')
            if region.endswith('ZZ') and row['Reference area'].endswith(', not regionalised'):
                continue  # OECD accounting residual, not a resident region.
            if not row['OBS_VALUE']:
                continue
            if flag not in REGIONAL_STATUS:
                raise ValueError(f'Unexpected OECD regional status: {flow}/{flag}')
            value = Decimal(row['OBS_VALUE'])
            if not value.is_finite() or (not ratio and not 0 <= value <= 100):
                raise ValueError(f'Invalid OECD regional value: {flow}/{code}/{region}/{year}')
            if ratio:
                price_year = row['REF_YEAR_PRICE']
                if not re.fullmatch(r'\d{4}', price_year) or int(price_year) > now.year or row['CURRENCY'] != 'USD':
                    raise ValueError(f'Invalid regional income price reference year: {code}/{year}')
                base_years.add(price_year)
            if code not in codes:
                continue
            group = regions[code, year]
            if region in group:
                raise ValueError(f'Duplicate OECD regional observation: {flow}/{code}/{region}/{year}')
            group[region] = (value, row['Reference area'].strip(), flag)
        if ratio and len(base_years) != 1:
            raise ValueError('OECD regional income price-year consistency changed')
        eligible = {(code, year): group for (code, year), group in regions.items() if len(group) >= 2}
        if not eligible:
            raise ValueError(f'No comparable regional observations: {flow}')
        latest = max(int(year) for _, year in eligible)
        window = [str(year) for year in annual_window(latest)]
        economy_codes = sorted({code for code, year in eligible if year in window})
        if len(economy_codes) < spec['coverageFloor']:
            raise ValueError(f'Unexpected OECD regional coverage: {flow}/{len(economy_codes)}')
        data = {}
        coverage = {}
        for code in economy_codes:
            data[code] = []
            coverage[code] = {}
            for year in window:
                group = eligible.get((code, year))
                if group is None:
                    data[code].append([year, None, '', '至少需要兩個有數據的 TL2 地區。'])
                    continue
                extremes = sorted(group.items(), key=lambda entry: (entry[1][0], entry[0]))
                (_, (low, low_name, _)), (_, (high, high_name, _)) = extremes[0], extremes[-1]
                coverage[code][year] = len(group)
                if ratio and low <= 0:
                    note = f'{len(group)} 個地區有數據，最低 {low_name} 為 {low:,.2f}。最低值須大於零才可計算倍數。'
                    data[code].append([year, None, '', note])
                    continue
                value = round(high / low, 4) if ratio else high - low
                statuses = {flag for _, _, flag in group.values() if flag != 'A'}
                status = '網站計算'
                if statuses:
                    status += '，含 OECD ' + '、'.join(REGIONAL_STATUS[flag] for flag in sorted(statuses))
                raw_unit = f' 購買力平價美元（{next(iter(base_years))} 年價格）' if ratio else '%'
                if low == high:
                    note = f'{len(group)} 個有數據地區同為 {high:,.2f}{raw_unit}，包括 {low_name}、{high_name}。'
                else:
                    low_ties = sum(entry[0] == low for entry in group.values())
                    high_ties = sum(entry[0] == high for entry in group.values())
                    low_tie_note = f'（共 {low_ties} 地區並列）' if low_ties > 1 else ''
                    high_tie_note = f'（共 {high_ties} 地區並列）' if high_ties > 1 else ''
                    note = (f'{len(group)} 個地區有數據。最高 {high_name}{high_tie_note} '
                            f'{high:,.2f}{raw_unit}，最低 {low_name}{low_tie_note} {low:,.2f}{raw_unit}。')
                data[code].append([year, float(value), status, note])
        series[series_id] = {
            'id': series_id, 'topic': 'development', 'provider': 'OECD',
            'label': spec['label'], 'unit': spec['unit'], 'frequency': '年度',
            'description': (spec['description'] + ' 表內列明有數據的地區數，覆蓋及邊界可隨年份改變。'),
            'indicator': 'TL2 · ' + ' · '.join(spec['filters'].values()),
            'source': source, 'sourceDownload': download, 'methodology': OECD_GEOGRAPHY,
            'sourceOrganization': 'OECD 地區、城市及地方資料庫',
            'sourceNote': (f'OECD Regions, Cities and Local Areas database, {spec["title"]}, '
                           f'SDMX {version}, accessed on {checked}. Website calculation: '
                           + ('maximum divided by minimum' if ratio else 'maximum minus minimum')
                           + ' across reporting TL2 regions in each country and year, excluding accounting residuals.'),
            'sourceVersionLabel': '快照核對日', 'databaseUpdatedAt': checked,
            'dataflowVersion': version, 'regionalCoverage': coverage, 'data': data,
        }
    return {'databaseUpdatedAt': checked, 'series': series}


def gdim_metadata():
    page = request(GDIM_CATALOG).decode('utf-8')
    script = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', page, re.S)
    if not script:
        raise ValueError('World Bank GDIM catalogue metadata unavailable')
    record = json.loads(script[1])['props']['pageProps']['dataset']
    if (record['dataset_unique_id'] != '0050771'
            or record['identification']['acronym'] != 'GDIM'
            or record['constraints']['security']['classification'] != 'Public'
            or record['constraints']['license']['license_id'] != 'Creative Commons Attribution 4.0'):
        raise ValueError('Unexpected World Bank GDIM dataset identity or licence')
    released = date.fromisoformat(record['last_updated_date'][:10]).isoformat()
    if released > date.today().isoformat():
        raise ValueError('Unexpected World Bank GDIM release date')

    def resource(file_format, name):
        resources = [item['url'] for item in record['Resources']
                     if item['format'] == file_format and name in item['name'] and item['isDownload']]
        pattern = re.escape(GDIM_FILES) + r'([1-9]\d*)/DR\d+/GDIM_[a-zA-Z0-9_\-]+\.' + file_format.lower()
        match = re.fullmatch(pattern, resources[0]) if len(resources) == 1 else None
        if not match:
            raise ValueError(f'Unexpected World Bank GDIM {file_format} distribution')
        return resources[0], int(match[1])

    download, version = resource('CSV', 'GDIM Data File')
    methodology, methods_version = resource('PDF', 'Description of the Global Database')
    if version != methods_version:
        raise ValueError('World Bank GDIM data and methodology releases disagree')
    citation = record['identification']['citation']
    if not isinstance(citation, str) or not citation.strip():
        raise ValueError('World Bank GDIM citation unavailable')
    return released, version, download, methodology, citation.strip()


def build_mobility(codes, previous):
    released, version, download, methodology, citation = gdim_metadata()
    if version < previous.get('edition', 0) or released < previous.get('databaseUpdatedAt', ''):
        raise ValueError('World Bank GDIM release moved backwards')
    data = {item: defaultdict(dict) for item in MOBILITY}
    required = {'code', 'cohort', 'parent', 'child', 'survey', 'year', 'status', 'obs',
                *(spec[0] for spec in MOBILITY.values())}
    periods = set()
    seen = set()
    for row in csv_rows(request(download), required):
        if row['parent'] != 'max' or row['child'] != 'all':
            continue
        code, cohort = row['code'], row['cohort']
        status = SURVEY_STATUS.get(row['status'])
        if (not re.fullmatch(r'[A-Z]{3}', code) or not re.fullmatch(r'\d{3}0', cohort)
                or not 1940 <= int(cohort) < date.today().year
                or not re.fullmatch(r'\d{4}', row['year']) or int(row['year']) <= int(cohort) + 9
                or int(row['year']) > date.fromisoformat(released).year
                or not row['survey'].strip() or not row['obs'].isdigit()
                or int(row['obs']) <= 0 or status is None or (code, cohort) in seen):
            raise ValueError(f'Unexpected World Bank GDIM survey group: {code}/{cohort}')
        seen.add((code, cohort))
        periods.add(int(cohort))
        if code not in codes:
            continue
        note = f'{row["survey"]}（{row["year"]} 年調查），這組共有 {int(row["obs"]):,} 筆紀錄。{status}。'
        for series_id, (field, _, unit, _) in MOBILITY.items():
            if not row[field]:
                continue
            estimate = Decimal(row[field])
            lower = -1 if unit == '相關系數' else 0
            if not estimate.is_finite() or not lower <= estimate <= 1:
                raise ValueError(f'Invalid World Bank GDIM estimate: {field}/{code}/{cohort}')
            value = estimate if unit == '相關系數' else estimate * 100
            data[series_id][code][cohort] = [cohort, float(round(value, 6)), '世界銀行調查估算', note]
    if not set(range(1940, 1990, 10)).issubset(periods):
        raise ValueError('World Bank GDIM historical cohorts missing')
    cohorts = [str(year) for year in range(min(periods), max(periods) + 1, 10)]
    series = {}
    for series_id, (field, label, unit, description) in MOBILITY.items():
        if len(data[series_id]) < 140:
            raise ValueError(f'Unexpected World Bank GDIM coverage: {field}')
        series[series_id] = {
            'id': series_id, 'topic': 'development', 'provider': 'World Bank GDIM',
            'label': label, 'unit': unit,
            'description': description + ' 男女合計。按出生年代分組，具體調查年份見表內註記。',
            'frequency': '十年出生組別', 'periodLabel': '出生組別', 'yearStep': 10,
            'indicator': f'{field} · parent=max · child=all',
            'source': GDIM_CATALOG, 'sourceDownload': download, 'methodology': methodology,
            'sourceOrganization': '世界銀行全球代際流動數據庫（GDIM，教育）',
            'sourceNote': f'{citation} Dataset version {version}. Licence: CC BY 4.0.',
            'sourceVersionLabel': '資料庫發布日', 'databaseUpdatedAt': released,
            'data': {code: [observations.get(cohort, [cohort, None, '', '官方未提供這個出生組別的估算。'])
                            for cohort in cohorts] for code, observations in sorted(data[series_id].items())},
        }
    return {'edition': version, 'databaseUpdatedAt': released, 'series': series}


def review(snapshot, previous):
    for series_id, series in snapshot['series'].items():
        old = previous.get('series', {}).get(series_id, {})
        old_version = old.get('dataflowVersion')
        if old_version and tuple(map(int, series['dataflowVersion'].split('.'))) < tuple(
                map(int, old_version.split('.'))):
            raise ValueError(f'OECD regional dataflow moved backwards: {series_id}')
        sample = next(iter(series['data'].values()))
        first, last = sample[0][0], sample[-1][0]
        if old and max(row[0] for rows in old['data'].values() for row in rows) > last:
            raise ValueError(f'Official observation period moved backwards: {series_id}')
        current = {(code, row[0]): row[1:] for code, rows in series['data'].items()
                   for row in rows if row[1] is not None}
        existing = {(code, row[0]): row[1:] for code, rows in old.get('data', {}).items()
                    for row in rows if row[1] is not None and row[0] >= first}
        if existing.keys() - current.keys():
            code, period = min(existing.keys() - current.keys())
            raise ValueError(f'Official observation disappeared: {series_id}/{code}/{period}')
        for code, periods in old.get('regionalCoverage', {}).items():
            for period, count in periods.items():
                if period >= first and series['regionalCoverage'].get(code, {}).get(period, 0) < count:
                    raise ValueError(f'OECD regional coverage shrank: {series_id}/{code}/{period}')
        added = len(current.keys() - existing.keys())
        revised = sum(current[key] != value for key, value in existing.items())
        print(f'review: {series_id}: {first}–{last}; economies={len(series["data"])}; '
              f'observations={len(current)}; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', required=True, choices=('regional', 'mobility'))
    parser.add_argument('--write', action='store_true', help='Write the validated snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    name, build = (REGIONAL_SNAPSHOT, build_regional) if args.provider == 'regional' else (
        MOBILITY_SNAPSHOT, build_mobility)
    previous = read_topic(name)
    codes = {item['code'] for item in read_catalog()['economies']}
    snapshot = build(codes, previous)
    review(snapshot, previous)
    if snapshot == previous:
        print(f'{name}: no verified changes.')
        return
    if args.provider == 'regional':
        before = snapshot['databaseUpdatedAt']
        checked = date.today().isoformat()
        snapshot['databaseUpdatedAt'] = checked
        for series in snapshot['series'].values():
            series['databaseUpdatedAt'] = checked
            series['sourceNote'] = series['sourceNote'].replace(f'accessed on {before}', f'accessed on {checked}')
    if args.write:
        write_topic(name, snapshot)
        print(f'{name}: wrote validated changes.')
    else:
        print(f'{name}: verified changes available.')


if __name__ == '__main__':
    main()
