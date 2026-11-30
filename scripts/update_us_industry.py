"""Refresh the U.S. industry snapshot from BEA and BLS official sources."""
import argparse
import csv
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
import math
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

from update_society import Tables
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist/us-industry-snapshot.js'
BEA_URL = 'https://apps.bea.gov/regional/zip/SAGDP.zip'
GROWTH_INDEX = 'https://apps.bea.gov/scb/subjects/national.htm'
BLS_URL = 'https://data.bls.gov/cew/data/api/{}/a/area/US000.csv'
PREFIX = 'export default '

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
            'notes': '私營僱主全年平均受保障職位數及每份職位平均年薪，未季調；不包括自僱人士。分類及覆蓋與 BEA 不完全一致；政府類別未作配對。'},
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


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.content = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.content = []

    def handle_data(self, data):
        if self.href is not None:
            self.content.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((self.href, ' '.join(''.join(self.content).split())))
            self.href = None


def parse_growth():
    index = Links()
    index.feed(download(GROWTH_INDEX).decode('utf-8-sig'))
    reports = []
    for href, title in index.links:
        match = re.fullmatch(r'The (\d{4}) Annual Update of the National Economic Accounts \([A-Za-z]+ \d{4}\)', title)
        if not match:
            continue
        report_year = int(match.group(1))
        if not re.fullmatch(rf'/scb/issues/{report_year}/\d{{2}}-[a-z]+/[a-z0-9-]+\.htm', href):
            raise ValueError('Unexpected BEA annual report link')
        if report_year > datetime.now(timezone.utc).year:
            raise ValueError('BEA annual report is in the future')
        reports.append((report_year, 'https://apps.bea.gov' + href))
    if not reports or len(reports) != len(set(reports)):
        raise ValueError('Missing or duplicate BEA annual reports')
    newest = max(year for year, _ in reports)
    urls = {url for year, url in reports if year == newest}
    if len(urls) != 1:
        raise ValueError('Ambiguous latest BEA annual report')
    url = urls.pop()
    source = download(url).decode('utf-8-sig')
    found = []
    for fragment in re.findall(r'<table\b[^>]*>.*?</table\s*>', source, flags=re.S | re.I):
        caption = re.search(r'<caption\b[^>]*>(.*?)</caption\s*>', fragment, flags=re.S | re.I)
        if not caption:
            continue
        caption_text = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', caption.group(1))).split())
        match = re.fullmatch(r'Table (\d+)\. Real GDP by Industry(?: Group)?: Percent Change From Preceding Period, (\d{4})[–-](\d{4})', caption_text)
        if match:
            found.append((fragment, match))
    if len(found) != 1:
        raise ValueError(f'BEA {newest} annual report does not have exactly one growth table')
    fragment, match = found[0]
    first, last = int(match.group(2)), int(match.group(3))
    if last - first != 4 or last >= newest:
        raise ValueError('Unexpected BEA annual growth window')
    years = [str(year) for year in range(first, last + 1)]
    parser = Tables()
    parser.feed(fragment)
    rows = parser.tables[0]
    if (rows[0] != ['Line', 'Series', 'Share of current-dollar GDP', 'Change from preceding period', 'Revision in percent change']
            or rows[1] != ['Percent', 'Percent', 'Percentage points']
            or rows[2] != [str(last), *years, *years]):
        raise ValueError('Unexpected BEA annual growth table headings, years or units')
    result = {}
    for key, name in zip(INDUSTRIES, GROWTH_NAMES):
        matching = [row for row in rows if len(row) > 1 and row[1] == name]
        if len(matching) != 1 or len(matching[0]) != 13:
            raise ValueError(f'Unexpected BEA growth row: {name}')
        values = [float(value.replace('−', '-')) for value in matching[0][3:8]]
        if any(not math.isfinite(v) or abs(v) > 100 for v in values):
            raise ValueError(f'Invalid BEA real growth for {key}')
        result[key] = [[year, value, 'published'] for year, value in zip(years, values)]
    metadata = {'name': f'BEA · {newest} 年度更新報告表 {match.group(1)}', 'url': url,
                'notes': f'實質增加值按年增長為官方表列；採 {newest} 年度報告的 {first}–{last} 年數字。按官方文章索引尋找更新；若新報告格式改變，會保留舊快照。'}
    return result, metadata


def parse_bls(today):
    by_year = []
    for year in range(today.year - 6, today.year):
        try:
            text = download(BLS_URL.format(year)).decode('utf-8-sig')
        except ValueError as exc:
            if year == today.year - 1 and 'HTTP Error 404' in str(exc):
                continue
            raise
        wanted = {entry[3] for entry in INDUSTRIES.values() if entry[3]}
        rows = {}
        for row in csv.DictReader(StringIO(text)):
            code = row['industry_code']
            if row['area_fips'] != 'US000' or row['own_code'] != '5' or row['agglvl_code'] != '14' or code not in wanted:
                continue
            if row['qtr'] != 'A' or row['year'] != str(year) or code in rows:
                raise ValueError(f'Unexpected BLS annual row {code} {year}')
            if row['disclosure_code']:
                rows[code] = (None, None, row['disclosure_code'])
            else:
                employment, pay = int(row['annual_avg_emplvl']), int(row['avg_annual_pay'])
                if employment < 0 or pay < 0:
                    raise ValueError(f'Invalid BLS values {code} {year}')
                rows[code] = (employment, pay, 'published')
        if set(rows) != wanted:
            raise ValueError(f'BLS is missing a private industry for {year}')
        by_year.append((str(year), rows))
    by_year = by_year[-5:]
    if len(by_year) != 5:
        raise ValueError('BLS did not provide five annual observations')
    result = {}
    for key, (_, _, _, code) in INDUSTRIES.items():
        result[key] = {'employment': [[year, rows[code][0], rows[code][2]] for year, rows in by_year] if code else [],
                       'annualPay': [[year, rows[code][1], rows[code][2]] for year, rows in by_year] if code else []}
    return result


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
    bls = parse_bls(today)
    industries = {key: {'nameZh': spec[0], 'beaLine': spec[1], 'series': {**bea[key], 'realGrowth': growth[key], **bls[key]}} for key, spec in INDUSTRIES.items()}
    result = {'checkedAt': today.isoformat(), 'sources': {**SOURCES, 'growth': growth_source}, 'industries': industries}
    validate(result, old)
    if old and result['industries'] == old['industries'] and result['sources'] == old['sources']:
        print('No observations changed.')
        return
    print('Validated BEA national industry values, annual-report growth, and BLS private employment and pay.')
    if args.write:
        with NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=SNAPSHOT.parent, delete=False) as out:
            temp = Path(out.name)
            try:
                out.write(PREFIX + json.dumps(result, ensure_ascii=False, indent=2) + ';\n')
            except Exception:
                temp.unlink(missing_ok=True)
                raise
        os.replace(temp, SNAPSHOT)


if __name__ == '__main__':
    main()
