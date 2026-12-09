"""Build Japan industry candidates from the Cabinet Office's annual national accounts."""
import argparse
import io
import json
import math
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist' / 'japan-industry-snapshot.js'
PREFIX = 'window.JAPAN_INDUSTRY_SNAPSHOT = '
INDEX = 'https://www.esri.cao.go.jp/en/sna/kakuhou/kakuhou_top.html'
INDUSTRIES = [
    ('agriculture', '農林漁業', 'Agriculture, forestry and fishing'),
    ('mining', '採礦業', 'Mining'),
    ('manufacturing', '製造業', 'Manufacturing'),
    ('utilities', '電力、燃氣、供水及廢物處理', 'Electricity, gas and water supply'),
    ('construction', '建造業', 'Construction'),
    ('trade', '批發及零售', 'Wholesale and retail trade'),
    ('transport', '運輸及郵政', 'Transport and postal services'),
    ('accommodation', '住宿及餐飲', 'Accommodation and food service activities'),
    ('information', '資訊及通訊', 'Information and communications'),
    ('finance', '金融及保險', 'Finance and insurance'),
    ('realestate', '房地產', 'Real estate'),
    ('professional', '專業、科研及技術活動', 'Professional, scientific and technical activities'),
    ('public', '公共行政', 'Public administration'),
    ('education', '教育', 'Education'),
    ('health', '醫療及社會工作', 'Human health and social work activities'),
    ('other', '其他服務', 'Other service activities'),
]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.links.append(dict(attrs).get('href', ''))


def fetch(url):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'www.esri.cao.go.jp':
        raise ValueError('Unexpected official URL')
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0 Japan statistics dashboard'}), timeout=90) as response:
        if urlparse(response.url).hostname != parsed.hostname:
            raise ValueError('Redirect left the Cabinet Office domain')
        data = response.read(12_000_001)
        if not data or len(data) > 12_000_000:
            raise ValueError('Empty or oversized official source')
        return data


def links(url):
    parser = Links()
    parser.feed(fetch(url).decode('utf-8'))
    return [urljoin(url, href) for href in parser.links]


def report_url():
    index_links = links(INDEX)
    archives = {url for url in index_links if url.endswith('/files/kako_top.html')}
    if len(archives) != 1:
        raise ValueError('Official annual accounts archive link is missing or ambiguous')
    found = []
    for url in index_links + links(archives.pop()):
        match = re.search(r'/files/(\d{4})/\1annual_report_e\.html$', url)
        if match:
            found.append((int(match[1]), url))
    if not found:
        raise ValueError('Full annual accounts report not found on official archive')
    return max(found)


def workbook(report, year, suffix):
    expected = f'{year}{suffix}_en.xlsx'
    matches = {url for url in links(report) if url.endswith('/' + expected)}
    if len(matches) != 1:
        raise ValueError(f'Missing or ambiguous official table {expected}')
    url = matches.pop()
    return openpyxl.load_workbook(io.BytesIO(fetch(url)), data_only=True, read_only=True), url


def extract(sheet, year, label):
    rows = list(sheet.iter_rows(values_only=True))
    if 'Calendar Year' not in str(rows[2][0]):
        raise ValueError('Table is not a calendar-year series')
    if label not in ' '.join(str(v) for v in rows[3] if v is not None):
        raise ValueError(f'Unexpected unit or series for {sheet.title}')
    years = rows[5]
    expected = list(range(year - 9, year + 1))
    if any(years.count(y) != 1 for y in expected):
        raise ValueError('Missing or duplicated year in official table')
    result = {}
    for number, (identifier, _, english) in enumerate(INDUSTRIES, 1):
        matches = [row for row in rows if isinstance(row[0], str) and re.match(rf'^\s*{number}\.\s+{re.escape(english)}', row[0])]
        if len(matches) != 1:
            raise ValueError(f'Unexpected industry: {identifier} in {sheet.title}')
        values = []
        for y in expected:
            value = matches[0][years.index(y)]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f'Missing or invalid value: {identifier} {y}')
            values.append(value)
        result[identifier] = values
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    year, report = report_url()
    nominal, nominal_url = workbook(report, year, 'fcm3n')
    real, real_url = workbook(report, year, 'fcm3rn')
    labour, labour_url = workbook(report, year, 's3')
    series = {
        'output': extract(nominal['Amount'], year, 'Billion Yen'),
        'growth': extract(real['Changes'], year, 'Percent changes from previous year'),
        'employment': extract(labour['C.Y(1)Employed'], year, 'Ten thousand persons'),
        'hours': extract(labour['C.Y(3)Hours'], year, 'hours'),
    }
    candidate = {'reportYear': year, 'reportUrl': report, 'sources': {'output': nominal_url, 'growth': real_url, 'employment': labour_url, 'hours': labour_url},
                 'years': list(range(year - 9, year + 1)),
                 'industries': [{'id': ident, 'label': label, **{key: values[ident] for key, values in series.items()}} for ident, label, _ in INDUSTRIES]}
    old = None
    if OUTPUT.exists():
        text = OUTPUT.read_text(encoding='utf-8')
        if not text.startswith(PREFIX) or not text.rstrip().endswith(';'):
            raise ValueError('Existing snapshot format is invalid')
        old = json.loads(text[len(PREFIX):].rstrip()[:-1])
        if year < old['reportYear']:
            raise ValueError('Official report would regress the snapshot')
    changed = not old or any(old.get(k) != v for k, v in candidate.items())
    candidate['checkedAt'] = date.today().isoformat() if changed else old['checkedAt']
    if args.write and changed:
        OUTPUT.write_text(PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'Official national accounts {year}; {len(INDUSTRIES)} industries; changed={changed}; written={args.write and changed}')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'Japan industry update failed; existing snapshot retained: {exc}', file=sys.stderr)
        sys.exit(1)
