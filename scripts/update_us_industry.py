"""Refresh the U.S. industry snapshot from BEA and BLS official sources."""
import argparse
import csv
from datetime import datetime, timezone
from io import BytesIO, StringIO
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from openpyxl import load_workbook

from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist/us-industry-snapshot.js'
BEA_URL = 'https://apps.bea.gov/regional/zip/SAGDP.zip'
GROWTH_URL = 'https://apps.bea.gov/industry/Release/XLS/GDPxInd/ValueAdded.xlsx'
BLS_URL = 'https://data.bls.gov/cew/data/api/{}/a/area/US000.csv'
PREFIX = 'export default '
GOVERNMENT_OWNERSHIP = {'1': 'federal', '2': 'state', '3': 'local'}

# BEA SAGDP2 line, BEA published annual-update table line, QCEW private NAICS sector.
INDUSTRIES = {
    'agriculture': ('農林漁業', '3', '3', '11'),
    'mining': ('採礦及石油天然氣', '6', '4', '21'),
    'utilities': ('公用事業', '10', '5', '22'),
    'construction': ('建造', '11', '6', '23'),
    'manufacturing': ('製造', '12', '7', '31-33'),
    'wholesale': ('批發', '34', '10', '42'),
    'retail': ('零售', '35', '11', '44-45'),
    'transport': ('運輸及倉儲', '36', '12', '48-49'),
    'information': ('資訊', '45', '13', '51'),
    'finance': ('金融及保險', '51', '15', '52'),
    'realestate': ('房地產及租賃', '56', '16', '53'),
    'professional': ('專業、科學及技術服務', '60', '18', '54'),
    'management': ('企業管理', '64', '19', '55'),
    'administration': ('行政支援及廢物管理', '65', '20', '56'),
    'education': ('教育服務', '69', '22', '61'),
    'health': ('醫療及社會援助', '70', '23', '62'),
    'arts': ('藝術、娛樂及休閒', '76', '25', '71'),
    'hospitality': ('住宿及餐飲', '79', '26', '72'),
    'other': ('其他服務', '82', '27', '81'),
    'government': ('政府及政府企業', '83', '28', None),
}

# Source names guard against changes to line numbering or classification.
BEA_NAMES = [
    'Agriculture, forestry, fishing and hunting', 'Mining, quarrying, and oil and gas extraction',
    'Utilities', 'Construction', 'Manufacturing', 'Wholesale trade', 'Retail trade',
    'Transportation and warehousing', 'Information', 'Finance and insurance',
    'Real estate and rental and leasing', 'Professional, scientific, and technical services',
    'Management of companies and enterprises', 'Administrative and support and waste management and remediation services',
    'Educational services', 'Health care and social assistance', 'Arts, entertainment, and recreation',
    'Accommodation and food services', 'Other services (except government and government enterprises)',
    'Government and government enterprises',
]
GROWTH_NAMES = [
    'Agriculture, forestry, fishing, and hunting', 'Mining', 'Utilities', 'Construction',
    'Manufacturing', 'Wholesale trade', 'Retail trade', 'Transportation and warehousing',
    'Information', 'Finance and insurance', 'Real estate and rental and leasing',
    'Professional, scientific, and technical services', 'Management of companies and enterprises',
    'Administrative and waste management services', 'Educational services',
    'Health care and social assistance', 'Arts, entertainment, and recreation',
    'Accommodation and food services', 'Other services, except government', 'Government',
]

SOURCES = {
    'bea': {'name': 'BEA · 全國行業增加值（SAGDP2 的 United States 行）',
            'url': BEA_URL,
            'notes': '現價百萬美元；GDP 比例由同期行業值除以同表全國總額計算。美國行並非各州加總：政府及總額包含海外聯邦軍事與文職活動。'},
    'bls': {'name': 'BLS · 季度就業及工資普查（年度數據）',
            'url': 'https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm',
            'notes': '私營僱主全年平均受保障職位數及每份職位平均年薪，未季調；不包括自僱人士。分類及覆蓋與 BEA 不完全一致。年度比較可能受行業分類變更影響；QCEW 並非專為時間序列設計。'},
    'blsGovernment': {'name': 'BLS · 政府僱主總計及各級分項（季度就業及工資普查年度數據）',
                      'url': 'https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm',
                      'notes': '政府僱主所有行業的總計及聯邦、州、地方各級分項，包括公立學校、醫院及郵政；不包括現役軍人。職位數及名義平均年薪為官方表列，未季調。按僱主所有權分類，與 BEA 政府及政府企業增加值的行業範圍不同。'},
}


def parse_bea():
    with ZipFile(BytesIO(download(BEA_URL))) as z:
        files = [n for n in z.namelist() if re.fullmatch(r'SAGDP2_US_\d{4}_\d{4}\.csv', n)]
        if len(files) != 1:
            raise ValueError('Expected one BEA U.S. GDP file')
        rows = list(csv.DictReader(StringIO(z.read(files[0]).decode('utf-8-sig'))))
    selected = {}
    expected = {'1'} | {v[1] for v in INDUSTRIES.values()}
    for row in rows:
        line = row.get('LineCode')
        if line not in expected:
            continue
        if line in selected or row['GeoFIPS'].strip(' "') != '00000' or row['TableName'] != 'SAGDP2' or row['Unit'] != 'Millions of current dollars':
            raise ValueError('Unexpected BEA geography, table, units or duplicate line')
        selected[line] = row
    if set(selected) != expected:
        raise ValueError('Missing BEA industry lines')
    for (_, line, _, _), name in zip(INDUSTRIES.values(), BEA_NAMES):
        if selected[line]['Description'].strip() != name:
            raise ValueError(f'BEA line {line} no longer matches {name}')
    years = sorted(k for k in selected['1'] if k and re.fullmatch(r'\d{4}', k) and selected['1'][k].strip() not in ('', '(NA)', '(D)', '(L)'))[-10:]
    if len(years) != 10 or any(int(b) != int(a) + 1 for a, b in zip(years, years[1:])):
        raise ValueError('BEA does not provide ten consecutive years')
    result = {}
    for key, (_, line, _, _) in INDUSTRIES.items():
        values, shares = [], []
        for year in years:
            raw = selected[line][year].strip()
            if raw in ('', '(NA)', '(D)', '(L)'):
                values.append([year, None, raw or 'unavailable'])
                shares.append([year, None, raw or 'unavailable'])
                continue
            value, total = float(raw.replace(',', '')), float(selected['1'][year].replace(',', ''))
            if not math.isfinite(value) or not 0 <= value <= total or total <= 0:
                raise ValueError(f'Invalid BEA observation {key} {year}')
            values.append([year, value, 'published'])
            shares.append([year, round(value / total * 100, 4), 'calculated'])
        result[key] = {'valueAdded': values, 'share': shares}
    return result


def parse_growth():
    workbook = load_workbook(BytesIO(download(GROWTH_URL)), read_only=True, data_only=True)
    try:
        if 'TVA101-A' not in workbook.sheetnames:
            raise ValueError('BEA annual industry growth sheet missing')
        rows = list(workbook['TVA101-A'].iter_rows(values_only=True))
    finally:
        workbook.close()
    if (len(rows) < 10 or rows[0][0] != 'Percent Changes in Chain-Type Quantity Indexes for Value Added by Industry'
            or rows[1][0] != '[Percent change]' or rows[3][0] != 'Bureau of Economic Analysis'
            or rows[7][0] != 'Line'):
        raise ValueError('Unexpected BEA growth sheet title, units or layout')
    window = re.fullmatch(r'Annual data from (\d{4}) to (\d{4})', str(rows[2][0]))
    if not window:
        raise ValueError('Unexpected BEA growth time range')
    first, last = map(int, window.groups())
    columns = rows[7][3:]
    if (last - first < 9 or last >= datetime.now(timezone.utc).year
            or list(columns) != [str(year) for year in range(first, last + 1)]):
        raise ValueError('Unexpected BEA annual growth columns')
    published = re.fullmatch(r'Data published ([A-Za-z]+ \d{1,2}, \d{4})', str(rows[4][0]))
    if not published:
        raise ValueError('Missing BEA growth publication date')
    date = datetime.strptime(published.group(1), '%B %d, %Y').date()
    if date > datetime.now(timezone.utc).date():
        raise ValueError('BEA growth publication date is in the future')
    years = [str(year) for year in range(last - 9, last + 1)]
    result = {}
    for key, name in zip(INDUSTRIES, GROWTH_NAMES):
        matches = [row for row in rows[8:] if isinstance(row[1], str) and row[1].strip() == name]
        if len(matches) != 1:
            raise ValueError(f'Unexpected BEA growth row: {name}')
        values = matches[0][-10:]
        if len(values) != 10:
            raise ValueError(f'Incomplete BEA growth row: {name}')
        observations = []
        for year, value in zip(years, values):
            if value is None or value in ('...', '(NA)', '(D)', '(L)'):
                observations.append([year, None, str(value or 'unavailable')])
            elif (isinstance(value, (int, float)) and not isinstance(value, bool)
                  and math.isfinite(value) and abs(value) <= 100):
                observations.append([year, value, 'published'])
            else:
                raise ValueError(f'Invalid BEA real growth for {key} {year}')
        result[key] = observations
        if not any(row[1] is not None for row in observations):
            raise ValueError(f'No BEA growth observations for {key}')
    if all(rows[-1][1] is None for rows in result.values()):
        raise ValueError('BEA growth is missing for every industry in the latest year')
    metadata = {'name': 'BEA · 各行業實質增加值按年變動（TVA101-A）', 'url': GROWTH_URL,
                'releaseDate': date.isoformat(),
                'notes': f'官方表列百分比；全部十年採用同一版資料。原表發布日期：{date.isoformat()}。'}
    return result, metadata


def parse_bls(today):
    by_year = []
    household_by_year = []
    household_errors = []
    for year in range(today.year - 11, today.year):
        try:
            text = download(BLS_URL.format(year)).decode('utf-8-sig')
        except ValueError as exc:
            if year == today.year - 1 and 'HTTP Error 404' in str(exc):
                continue
            raise
        wanted = {entry[3] for entry in INDUSTRIES.values() if entry[3]} | {'government', *GOVERNMENT_OWNERSHIP.values()}
        rows = {}
        household = None
        for row in csv.DictReader(StringIO(text)):
            code = row['industry_code']
            if row['area_fips'] != 'US000':
                continue
            if row['own_code'] == '5' and row['agglvl_code'] == '18' and code == '814110':
                try:
                    if household is not None or row['size_code'] != '0' or row['qtr'] != 'A' or row['year'] != str(year):
                        raise ValueError('unexpected or duplicate row')
                    disclosure = row['disclosure_code'].strip()
                    if disclosure not in ('', 'N'):
                        raise ValueError('unknown disclosure code')
                    values = [None, None, None] if disclosure else [int(row[k]) for k in ('annual_avg_estabs', 'annual_avg_emplvl', 'avg_annual_pay')]
                    if any(value is not None and value < 0 for value in values):
                        raise ValueError('negative value')
                    household = (*values, disclosure or 'published')
                except (KeyError, TypeError, ValueError) as error:
                    household_errors.append((str(year), str(error)))
                continue
            if row['own_code'] == '8' and row['agglvl_code'] == '95' and code == '10':
                code = 'government'
            elif row['own_code'] in GOVERNMENT_OWNERSHIP and row['agglvl_code'] == '11' and code == '10':
                code = GOVERNMENT_OWNERSHIP[row['own_code']]
            elif row['own_code'] != '5' or row['agglvl_code'] != '14' or code not in wanted:
                continue
            if row['size_code'] != '0' or row['qtr'] != 'A' or row['year'] != str(year) or code in rows:
                raise ValueError(f'Unexpected BLS annual row {code} {year}')
            disclosure = row['disclosure_code'].strip()
            if disclosure not in ('', 'N'):
                raise ValueError(f'Unexpected BLS disclosure code for {code} {year}')
            if disclosure:
                rows[code] = (None, None, disclosure)
            else:
                employment, pay = int(row['annual_avg_emplvl']), int(row['avg_annual_pay'])
                if employment < 0 or pay < 0:
                    raise ValueError(f'Invalid BLS values {code} {year}')
                rows[code] = (employment, pay, 'published')
        if set(rows) != wanted:
            raise ValueError(f'BLS is missing a private industry or government level for {year}')
        by_year.append((str(year), rows))
        if household is None:
            household_errors.append((str(year), 'household row missing'))
        household_by_year.append((str(year), household))
    by_year = by_year[-10:]
    if len(by_year) != 10:
        raise ValueError('BLS did not provide ten annual observations')
    result = {}
    for key, (_, _, _, code) in INDUSTRIES.items():
        if key == 'government':
            code = 'government'
        elif not code:
            raise ValueError(f'BLS industry mapping missing: {key}')
        result[key] = {'employment': [[year, rows[code][0], rows[code][2]] for year, rows in by_year],
                       'annualPay': [[year, rows[code][1], rows[code][2]] for year, rows in by_year]}
    breakdown = {level: {'employment': [[year, rows[level][0], rows[level][2]] for year, rows in by_year],
                         'annualPay': [[year, rows[level][1], rows[level][2]] for year, rows in by_year]}
                 for level in GOVERNMENT_OWNERSHIP.values()}
    household_by_year = household_by_year[-10:]
    included_years = {year for year, _ in household_by_year}
    household_errors = [f'{year}: {error}' for year, error in household_errors if year in included_years]
    household_data = None
    if not household_errors:
        household_data = {key: [[year, values[index], values[3]] for year, values in household_by_year]
                          for index, key in enumerate(('establishments', 'employment', 'annualPay'))}
    return result, breakdown, household_data, household_errors


def validate(snapshot, previous=None):
    if set(snapshot['industries']) != set(INDUSTRIES):
        raise ValueError('Unexpected industry list')
    for key, data in snapshot['industries'].items():
        if data['nameZh'] != INDUSTRIES[key][0] or data['beaLine'] != INDUSTRIES[key][1]:
            raise ValueError(f'Incorrect industry metadata: {key}')
        if set(data['series']) != {'valueAdded', 'share', 'realGrowth', 'employment', 'annualPay'}:
            raise ValueError(f'Incorrect industry series: {key}')
        for field, rows in data['series'].items():
            periods = [row[0] for row in rows]
            if periods != sorted(set(periods)) or any(not re.fullmatch(r'\d{4}', p) for p in periods):
                raise ValueError(f'Invalid periods: {key}/{field}')
            if any(int(b) != int(a) + 1 for a, b in zip(periods, periods[1:])):
                raise ValueError(f'Nonconsecutive periods: {key}/{field}')
            if any(v is not None and (not math.isfinite(v) or (field != 'realGrowth' and v < 0) or (field == 'share' and v > 100)) for _, v, _ in rows):
                raise ValueError(f'Invalid value: {key}/{field}')
            if previous:
                old = previous['industries'][key]['series'][field]
                if old and (not rows or rows[-1][0] < old[-1][0]):
                    raise ValueError(f'Older observation: {key}/{field}')
        if key == 'government':
            breakdown = data.get('breakdown')
            old_breakdown = previous['industries'][key].get('breakdown') if previous else None
            if old_breakdown and not breakdown:
                raise ValueError('Government breakdown is missing')
            if breakdown is not None:
                if set(breakdown) != set(GOVERNMENT_OWNERSHIP.values()):
                    raise ValueError('Unexpected government levels')
                for level, series in breakdown.items():
                    if set(series) != {'employment', 'annualPay'}:
                        raise ValueError(f'Unexpected government series: {level}')
                    for field, rows in series.items():
                        if [row[0] for row in rows] != [row[0] for row in data['series'][field]] or len(rows) != 10:
                            raise ValueError(f'Unexpected government years: {level}/{field}')
                        if any((value is None and status != 'N') or (value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0 or status != 'published')) for _, value, status in rows):
                            raise ValueError(f'Invalid government observation: {level}/{field}')
                        if old_breakdown and rows[-1][0] < old_breakdown[level][field][-1][0]:
                            raise ValueError(f'Older government observation: {level}/{field}')
    household = snapshot.get('privateHouseholds')
    if household is not None:
        if set(household) != {'establishments', 'employment', 'annualPay'}:
            raise ValueError('Unexpected private household series')
        for field, rows in household.items():
            periods = [row[0] for row in rows]
            if len(rows) != 10 or periods != sorted(set(periods)) or any(not re.fullmatch(r'\d{4}', period) for period in periods) or any(int(b) != int(a) + 1 for a, b in zip(periods, periods[1:])):
                raise ValueError(f'Unexpected private household years: {field}')
            if any((value is None and status != 'N') or (value is not None and (type(value) is not int or value < 0 or status != 'published')) for _, value, status in rows):
                raise ValueError(f'Invalid private household observation: {field}')
            old_household = previous and previous.get('privateHouseholds')
            if old_household and rows[-1][0] < old_household[field][-1][0]:
                raise ValueError(f'Older private household observation: {field}')


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = None
    if SNAPSHOT.exists():
        text = SNAPSHOT.read_text(encoding='utf-8')
        if not text.startswith(PREFIX) or not text.endswith(';\n'):
            raise ValueError('Invalid snapshot module')
        old = json.loads(text[len(PREFIX):-2])
        validate(old)
    if args.check:
        if old is None:
            raise ValueError('Snapshot not found')
        print('Validated U.S. industry snapshot.')
        return
    today = datetime.now(timezone.utc).date()
    bea = parse_bea()
    growth, growth_source = parse_growth()
    old_release = old and old['sources']['growth'].get('releaseDate')
    if old_release and growth_source['releaseDate'] < old_release:
        raise ValueError('Older BEA growth release would replace newer revisions')
    bls, breakdown, household, household_errors = parse_bls(today)
    industries = {key: {'nameZh': spec[0], 'beaLine': spec[1], 'series': {**bea[key], 'realGrowth': growth[key], **bls[key]}} for key, spec in INDUSTRIES.items()}
    industries['government']['breakdown'] = breakdown
    result = {'checkedAt': today.isoformat(), 'sources': {**SOURCES, 'growth': growth_source}, 'industries': industries}
    if household:
        result['privateHouseholds'] = household
    elif old and old.get('privateHouseholds'):
        result['privateHouseholds'] = old['privateHouseholds']
    if result.get('privateHouseholds'):
        latest_household = result['privateHouseholds']['employment'][-1][0]
        result['sources']['blsHouseholds'] = {
            'name': f'BLS · {latest_household} 年全國 QCEW 原始資料（NAICS 814110）',
            'url': BLS_URL.format(latest_household),
            'notes': '私營家庭住戶僱主，年度平均機構及受保障職位、名義平均年薪；不包括部分家庭僱工。'}
    validate(result, old)
    if old and result['industries'] == old['industries'] and result['sources'] == old['sources'] and result.get('privateHouseholds') == old.get('privateHouseholds'):
        print('No observations changed.')
        if household_errors:
            raise ValueError('Private household source failed: ' + '; '.join(household_errors))
        return
    print('Validated BEA industry values and growth, and BLS private industry and government employment and pay.')
    if args.write:
        with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=SNAPSHOT.parent, delete=False) as out:
            temp = Path(out.name)
            try:
                out.write(PREFIX + json.dumps(result, ensure_ascii=False, indent=2) + ';\n')
            except Exception:
                temp.unlink(missing_ok=True)
                raise
        os.replace(temp, SNAPSHOT)
    if household_errors:
        raise ValueError('Private household source failed; previous values retained: ' + '; '.join(household_errors))


if __name__ == '__main__':
    main()
