"""Refresh OECD real median income and low-income housing indicators independently."""

import argparse
import csv
from datetime import date
from email.utils import parsedate_to_datetime
import io
import json
import math
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from world_snapshot import annual_window, read_catalog, read_topic, write_topic


IDD = 'https://www.oecd.org/en/data/datasets/income-and-wealth-distribution-database.html'
IDD_QUERY = (
    'https://sdmx.oecd.org/public/rest/data/OECD.WISE.INE,DSD_WISE_IDD@DF_IDD,/'
    '.A.INC_DISP.MEDIAN.XDC_HH_EQ._T.METH2012.D_CUR.?startPeriod=2015&dimensionAtObservation=AllDimensions&format=csvfile'
)
CPI = 'https://data.worldbank.org/indicator/FP.CPI.TOTL'
AHD = 'https://www.oecd.org/en/data/datasets/oecd-affordable-housing-database.html'
AHD_XLSX = 'https://webfs.oecd.org/Els-com/Affordable_Housing_Database/HC1-2-Housing-costs-over-income.xlsx'
AHD_METHOD = 'https://webfs.oecd.org/Els-com/Affordable_Housing_Database/HC1-2-Housing-costs-over-income.pdf'
TOPICS = {'income': 'development-household-income', 'housing': 'development-housing-burden'}
IDD_DIMENSIONS = {
    'DATAFLOW': 'OECD.WISE.INE:DSD_WISE_IDD@DF_IDD(1.0)',
    'FREQ': 'A', 'MEASURE': 'INC_DISP', 'STATISTICAL_OPERATION': 'MEDIAN', 'UNIT_MEASURE': 'XDC_HH_EQ',
    'AGE': '_T', 'METHODOLOGY': 'METH2012', 'DEFINITION': 'D_CUR', 'POVERTY_LINE': '_Z', 'PRICE_BASE': 'V',
    'UNIT_MULT': '', 'CONF_STATUS': '',
}
IDD_FLAGS = {
    'A': '按 OECD 表列收入及 CPI 計算（A）',
    'P': '按 OECD 暫定收入及 CPI 計算（P）',
    'E': '按 OECD 估算收入及 CPI 計算（E）',
    'B': '來源收入統計斷點 B',
}
LABEL_OVERRIDES = {
    'Bulgaria': 'BGR', 'Cyprus': 'CYP', 'Czechia': 'CZE', 'Korea': 'KOR',
    'Slovak Republic': 'SVK', 'Türkiye': 'TUR', 'United Kingdom': 'GBR', 'United States': 'USA',
}
HOUSING_NOTES = {
    **dict.fromkeys(
        ('CHL', 'COL', 'MEX', 'KOR', 'USA'),
        'OECD 註明此地分母採總收入。',
    ),
    'GBR': '淨收入未就地方議會稅及住房補助調整。',
    'TUR': '淨收入未扣除個人所得稅。',
    'JPN': '資料按調查受訪者統計。',
    'CYP': '資料涵蓋塞浦路斯共和國政府實際管轄的地區。',
}
TENANT_ROW = 'Rent (private and subsidised)'


def download(url):
    expected_host = urlsplit(url).hostname
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent': 'GlobalEconomiesData/1.0'})
            with urlopen(request, timeout=45) as response:
                actual = urlsplit(response.geturl())
                if actual.scheme != 'https' or actual.hostname != expected_host:
                    raise ValueError('Unexpected redirect for ' + expected_host)
                data = response.read(12_000_001)
                if not data or len(data) > 12_000_000:
                    raise ValueError('Missing or oversized response from ' + expected_host)
                return data, response.headers.get('Last-Modified')
        except (URLError, TimeoutError) as error:
            if attempt == 2 or (isinstance(error, HTTPError) and error.code < 500 and error.code != 429):
                raise
            time.sleep(2 ** attempt)


def annual_cpi(codes):
    url = ('https://api.worldbank.org/v2/country/all/indicator/FP.CPI.TOTL?source=2'
           f'&date=2015:{date.today().year}&format=json&per_page=10000&footnote=y')
    raw, _ = download(url)
    meta, records = json.loads(raw)
    release = meta.get('lastupdated', '')
    if meta.get('page') != 1 or meta.get('pages') != 1 or meta.get('sourceid') != '2' or len(records) != meta.get('total'):
        raise ValueError('Incomplete WDI CPI response')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', release):
        raise ValueError('Missing WDI CPI release date')
    data = {}
    for row in records:
        code, year, value = row['countryiso3code'], row['date'], row['value']
        if code not in codes:
            continue
        if (row['indicator']['id'] != 'FP.CPI.TOTL' or not re.fullmatch(r'\d{4}', year) or (code, year) in data
                or (value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value <= 0))):
            raise ValueError(f'Invalid WDI CPI observation: {code} {year}')
        data[code, year] = (value, row.get('obs_status', ''), row.get('footnote') or '')
    return data, release


def income_observations(codes):
    raw, _ = download(IDD_QUERY)
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), strict=True)
    columns = {*IDD_DIMENSIONS, 'REF_AREA', 'TIME_PERIOD', 'OBS_VALUE', 'CURRENCY', 'OBS_STATUS'}
    if not columns.issubset(reader.fieldnames or []):
        raise ValueError('Unexpected OECD income structure')
    data = {}
    for row in reader:
        if any(row.get(field) != expected for field, expected in IDD_DIMENSIONS.items()):
            raise ValueError('Unexpected OECD income dimensions')
        code, year, currency = row['REF_AREA'], row['TIME_PERIOD'], row['CURRENCY']
        if code not in codes:
            continue
        if (not re.fullmatch(r'[A-Z]{3}', currency) or not re.fullmatch(r'\d{4}', year)
                or not 2015 <= int(year) < date.today().year or (code, year) in data):
            raise ValueError(f'Invalid OECD income observation: {code} {year}')
        flag = row['OBS_STATUS']
        if flag not in IDD_FLAGS:
            raise ValueError('Unknown OECD income status: ' + flag)
        numeric = float(row['OBS_VALUE'])
        if not math.isfinite(numeric) or numeric <= 0:
            raise ValueError(f'Nonpositive OECD median income for {code} {year}')
        data[code, year] = (numeric, currency, flag)
    return data


def make_series(series_id, label, unit, description, source, download_url, method, version, source_note):
    return {
        'id': series_id, 'topic': 'development', 'provider': 'OECD', 'label': label, 'unit': unit,
        'description': description, 'frequency': '年度', 'source': source, 'sourceDownload': download_url,
        'methodology': method, 'sourceOrganization': 'OECD', 'databaseUpdatedAt': version,
        'sourceNote': source_note,
    }


def income_snapshot(codes, previous):
    nominal = income_observations(codes)
    prices, cpi_release = annual_cpi(codes)
    print('WDI CPI dataset version: ' + cpi_release)
    matched = {
        key: (amount, currency, flag, *prices[key])
        for key, (amount, currency, flag) in nominal.items()
        if prices.get(key, (None,))[0] is not None
    }
    if len({code for code, _ in matched}) < 30:
        raise ValueError('OECD median income has unexpectedly narrow coverage')
    latest = max(int(year) for _, year in matched)
    previous_date = previous.get('databaseUpdatedAt')
    checked = previous_date or date.today().isoformat()
    series = make_series(
        'oecd-real-median-disposable-income', '實質住戶可支配收入中位數', '指數',
        '可支配收入計入轉移支付並扣除稅項，按住戶人數調整。按同年物價指數扣除通脹，再以各地 2019 年或最早有配對數字的一年為 100。用於比較同一經濟體的收入走勢。',
        IDD, IDD_QUERY, CPI, checked,
        'OECD Income Distribution Database, current-definition disposable income median in national currency '
        'per equivalised household. Deflated using the World Bank WDI consumer price index for the same '
        'economy and year. The series base year is given for each observation.',
    )
    series['sourceVersionLabel'] = '快照核對日'
    series['data'] = {}
    for code in sorted(codes):
        available = {year: info for (area, year), info in matched.items() if area == code}
        currencies = {entry[1] for entry in available.values()}
        if len(currencies) > 1:
            raise ValueError(f'Multiple nominal currency regimes for {code}, review OECD conversion first')
        base_year = '2019' if '2019' in available else min(available, default=None)
        base = available[base_year][0] / available[base_year][3] if base_year else None
        rows = []
        for year in map(str, annual_window(latest)):
            if year not in available:
                missing = '同年消費物價指數缺數。' if (code, year) in nominal else ''
                rows.append([year, None, '', missing])
                continue
            amount, currency, status, cpi, cpi_status, cpi_note = available[year]
            real_index = round((amount / cpi) / base * 100, 2)
            note = (
                f'{base_year} 年＝100。名義中位數 {amount:,.8f}'.rstrip('0').rstrip('.') +
                f' {currency}。同年 CPI {cpi:.9g}。'
            )
            if cpi_status:
                note += ' WDI CPI 狀態：' + cpi_status + '。'
            if cpi_note:
                note += ' WDI CPI 註記：' + cpi_note
            rows.append([year, real_index, IDD_FLAGS[status], note])
        series['data'][code] = rows
    snapshot = {'databaseUpdatedAt': checked, 'series': {series['id']: series}}
    if snapshot != previous:
        snapshot['databaseUpdatedAt'] = date.today().isoformat()
        series['databaseUpdatedAt'] = snapshot['databaseUpdatedAt']
    return snapshot


def extract_housing(workbook, names, tenant):
    if tenant:
        sheet = workbook['HC12_A2']
        title, year_row, data_start = 'HC1.2.A2.', 4, 6
        measure = 'Median of housing burden'
    else:
        sheet = workbook['HC12_A3_b']
        title, year_row, data_start = 'HC1.2.A3_b', 3, 4
        measure = 'population in the bottom quintile'
    if sheet.max_column > 250 or sheet.max_row > 500:
        raise ValueError('Unexpected OECD housing workbook size')
    rows = list(sheet.values)
    if not str(rows[0][0]).startswith(title) or measure not in str(rows[1][0]):
        raise ValueError('Unexpected OECD housing annex title')
    cols = [(col, value) for col, value in enumerate(rows[year_row]) if type(value) == int]
    years = [year for _, year in cols]
    if not years or years != list(range(years[0], years[-1] + 1)) or years[0] > 2015 or years[-1] >= date.today().year:
        raise ValueError('Invalid OECD housing years')
    if tenant and any(rows[year_row + 1][col] != 'bottom quintile' for col, _ in cols):
        raise ValueError('OECD housing column does not mean bottom income quintile')
    countries = {}
    seen = set()
    current = None
    for row in rows[data_start:]:
        label = str(row[0] or '').strip()
        if not label:
            continue
        if label.startswith('.. Not available') or label.startswith('Notes:'):
            break
        if label in names:
            current = names[label]
            if current in seen:
                raise ValueError('Duplicate OECD housing area: ' + label)
            seen.add(current)
            if tenant:
                continue
        elif not tenant or label not in (TENANT_ROW, 'Owner with mortgage'):
            raise ValueError('Unexpected OECD housing area/tenure label: ' + label)
        elif label != TENANT_ROW:
            continue
        if current is None or current in countries:
            raise ValueError('Missing or duplicate OECD housing row context: ' + label)
        countries[current] = {}
        for col, year in cols:
            value = row[col]
            if value is None or value in ('', '..', 'I'):
                continue
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or (not tenant and value > 1):
                raise ValueError(f'Invalid OECD housing ratio for {current} in {year}')
            countries[current][year] = round(value * 100, 8)
    if sum(any(values) for values in countries.values()) < 25:
        raise ValueError('OECD housing table has unexpectedly narrow coverage')
    return countries, max(max(values) for values in countries.values() if values)


def housing_snapshot(names, codes):
    from openpyxl import load_workbook

    raw, last_modified = download(AHD_XLSX)
    if not last_modified:
        raise ValueError('Missing OECD housing workbook timestamp')
    version = parsedate_to_datetime(last_modified).date().isoformat()
    workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    snapshot = {'databaseUpdatedAt': version, 'series': {}}
    for tenant, series_id, label, description, annex in (
        (True, 'oecd-low-income-tenant-rent-burden', '低收入租戶租金佔收入中位數',
         '比較收入最低五分之一的租戶，取租金佔住戶收入比例的中位數。合併私人及資助租屋，收入一般採可支配收入，個別地方按註記。', 'HC1.2.A2'),
        (False, 'oecd-low-income-housing-overburden', '低收入人口住屋負擔過重比例',
         '收入最低五分之一人口中，住戶按揭及租金支出超過收入四成的人口比例。涵蓋各類住屋權屬，收入一般採可支配收入，個別地方按註記。', 'HC1.2.A3_b'),
    ):
        countries, latest = extract_housing(workbook, names, tenant)
        series = make_series(
            series_id, label, '%', description, AHD, AHD_XLSX, AHD_METHOD, version,
            f'OECD Affordable Housing Database, HC1.2 Housing costs over income, annex {annex}. '
            'The selected column covers the bottom income quintile. See OECD workbook notes for '
            'local definitions and breaks in series. Figures are published as ratios and displayed as percentages.',
        )
        series['sourceVersionLabel'] = '官方工作簿日期'
        series['data'] = {}
        for code in sorted(codes):
            observations = countries.get(code, {})
            rows = []
            for year in annual_window(latest):
                value = observations.get(year)
                note = HOUSING_NOTES.get(code, '') if value is not None else ''
                status = '表列數字' if value is not None else ''
                if code == 'HUN' and value is None and 2019 <= year <= 2024:
                    note = 'OECD 註明這段期間的數字尚待修訂。'
                if value is not None and code == 'USA' and year in (2020, 2021):
                    status = '統計斷點 B'
                    note += ' 2020 年美國調查採用實驗性權重。'
                if value is not None and code == 'MEX' and year == 2016:
                    status = '統計斷點 B'
                    note += ' 2016 年的收入定義有變。'
                if value is not None and code == 'DEU' and year == 2015:
                    status = '統計斷點 B'
                    note += ' 2015 年起資料來源有變。'
                rows.append([str(year), value, status, note.strip()])
            series['data'][code] = rows
        snapshot['series'][series_id] = series
    workbook.close()
    return snapshot


def review_snapshot(snapshot, previous):
    if snapshot['databaseUpdatedAt'] < previous.get('databaseUpdatedAt', ''):
        raise ValueError('OECD source version moved backwards')
    for series_id, series in snapshot['series'].items():
        old_data = previous.get('series', {}).get(series_id, {}).get('data', {})
        window = next(iter(series['data'].values()))
        first, last = window[0][0], window[-1][0]
        added = revised = coverage = 0
        for code, rows in series['data'].items():
            old = {row[0]: row[1:] for row in old_data.get(code, []) if row[1] is not None}
            new = {row[0]: row[1:] for row in rows if row[1] is not None}
            removed = {year for year in old.keys() - new.keys() if year >= first}
            if removed:
                raise ValueError(f'{series_id}: OECD observation disappeared for {code} {min(removed)}')
            coverage += bool(new)
            added += len(new.keys() - old.keys())
            revised += sum(new[year] != old[year] for year in new.keys() & old.keys())
        print(f'review: {series_id} {first}–{last}; economies={coverage}; added={added}; revised={revised}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', choices=TOPICS, required=True)
    parser.add_argument('--write', action='store_true', help='Write the validated provider snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    economies = read_catalog()['economies']
    codes = {item['code'] for item in economies}
    topic = TOPICS[args.provider]
    previous = read_topic(topic)
    if args.provider == 'income':
        snapshot = income_snapshot(codes, previous)
    else:
        names = {item['name']: item['code'] for item in economies}
        names.update(LABEL_OVERRIDES)
        snapshot = housing_snapshot(names, codes)
    review_snapshot(snapshot, previous)
    if snapshot == previous:
        print(f'{topic} is up to date.')
    elif args.write:
        write_topic(topic, snapshot)
        print(f'Wrote validated {topic} snapshot.')
    else:
        print(f'{topic} has changes. Run with --write to save.')


if __name__ == '__main__':
    main()
