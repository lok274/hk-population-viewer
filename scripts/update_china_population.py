"""Propose a ten-year mainland China population snapshot from the official NSDP table."""

import argparse
import datetime as dt
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.request import Request, urlopen

DESTINATION = Path(__file__).resolve().parents[1] / 'dist' / 'china-population-snapshot.js'
SOURCE = 'https://www.stats.gov.cn/english/Statisticaldata/nsdp/201508/t20150831_1238096.html'
PREFIX = 'export const chinaPopulation = '


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.tables = []

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.stack.append({'rows': [], 'row': None, 'cell': None})
        elif self.stack and tag == 'tr':
            self.stack[-1]['row'] = []
        elif self.stack and tag in ('td', 'th') and self.stack[-1]['row'] is not None:
            self.stack[-1]['cell'] = []

    def handle_data(self, data):
        if self.stack and self.stack[-1]['cell'] is not None:
            self.stack[-1]['cell'].append(data)

    def handle_endtag(self, tag):
        if not self.stack:
            return
        table = self.stack[-1]
        if tag in ('td', 'th') and table['cell'] is not None:
            table['row'].append(' '.join(''.join(table['cell']).split()))
            table['cell'] = None
        elif tag == 'tr' and table['row'] is not None:
            table['rows'].append(table['row'])
            table['row'] = None
        elif tag == 'table':
            self.tables.append(self.stack.pop()['rows'])


def read_previous(today):
    content = DESTINATION.read_text(encoding='utf-8').strip()
    if not content.startswith(PREFIX) or not content.endswith(';'):
        raise ValueError('Unexpected China population snapshot format')
    data = json.loads(content[len(PREFIX):-1])
    rows = data.get('population')
    if not isinstance(rows, list) or len(rows) != 10:
        raise ValueError('Existing snapshot must contain ten observations')
    years = []
    for row in rows:
        period, value = row.get('period'), row.get('value')
        if not isinstance(period, str) or not re.fullmatch(r'\d{4}', period):
            raise ValueError('Invalid existing period')
        if type(value) is not int or not 10000 <= value <= 500000:
            raise ValueError('Invalid existing population')
        if not isinstance(row.get('status'), str) or not row['status'] or not row.get('sourceUrl', '').startswith('https://www.stats.gov.cn/'):
            raise ValueError('Invalid existing status or official source')
        years.append(int(period))
    if years != list(range(years[-1] - 9, years[-1] + 1)) or years[-1] > today.year:
        raise ValueError('Existing snapshot periods are incomplete or invalid')
    return data


def fetch(today):
    request = Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'text/html'})
    with urlopen(request, timeout=60) as response:
        if response.status != 200 or not response.geturl().startswith('https://www.stats.gov.cn/'):
            raise ValueError('Unexpected official source response')
        content = response.read(4_000_001)
        if len(content) > 4_000_000:
            raise ValueError('Official source response is too large')
        html = content.decode(response.headers.get_content_charset() or 'utf-8')
    parser = Tables()
    parser.feed(html)
    matches = []
    for table in parser.tables:
        for index, row in enumerate(table):
            if len(row) == 5 and row[2] == 'Population':
                matches.append((table, index))
    if len(matches) != 1:
        raise ValueError('Annual population table is missing or ambiguous')
    table, index = matches[0]
    header = table[index]
    if (header[0] != '' or 'Employment Persons' not in header[1]
            or 'excluding Hong Kong, Macao and Taiwan' not in header[1]
            or 'Average Wage' not in header[3] or 'Average Wage' not in header[4]
            or index < 1 or table[index - 1] != ['Time Series Data -- Annually Data']
            or table[index + 1] != ['10 thousand persons', '10 thousand persons', 'Yuan', 'Yuan']):
        raise ValueError('Annual table header or population unit has changed')
    rows = []
    for row in table[index + 2:]:
        if not row or not re.fullmatch(r'\d{4}', row[0]):
            break
        if len(row) != 5:
            raise ValueError('Unexpected annual table row')
        year = int(row[0])
        if year > today.year:
            raise ValueError('Annual period is in the future')
        if rows and year != rows[-1][0] + 1:
            raise ValueError('Annual periods are duplicated or incomplete')
        raw = row[2].replace(',', '')
        if raw in ('', '-', '—'):
            raise ValueError(f'Population not available for listed year {year}')
        if not re.fullmatch(r'\d+', raw):
            raise ValueError('Invalid or non-contiguous population data')
        value = int(raw)
        if not 10000 <= value <= 500000:
            raise ValueError('Population is outside plausible bounds')
        rows.append((year, value))
    if len(rows) < 10:
        raise ValueError('Fewer than ten years of complete data')
    if rows[-10][0] <= 2019:
        notes = ' '.join(' '.join(row) for row in table[index + 2 + len(rows):])
        if not re.search(r'Population from 2011 to 2019 has been revised.*Seventh National Population Census', notes, re.I):
            raise ValueError('Population revision note changed or missing')
    return rows[-10:]


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    today = dt.datetime.now(dt.timezone.utc).date()
    previous = read_previous(today)
    observations = fetch(today)
    old = {int(row['period']): row for row in previous['population']}
    if observations[-1][0] < int(previous['population'][-1]['period']):
        raise ValueError('Source is older than the current snapshot')
    rows = []
    for year, value in observations:
        before = old.get(year)
        if before and before['value'] == value:
            rows.append(before)
            continue
        status = '按人口普查修訂' if 2011 <= year <= 2019 else '官方表列'
        if before:
            status += '；與上次快照不同'
        rows.append({'period': str(year), 'value': value, 'status': status, 'sourceUrl': SOURCE})
    if rows == previous['population']:
        print('China population unchanged')
        return
    if not args.write:
        print('China population validated; reviewable changes available')
        return
    data = {'checkedAt': today.isoformat(), 'population': rows}
    content = PREFIX + json.dumps(data, ensure_ascii=False, indent=2) + ';\n'
    name = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=DESTINATION.parent, delete=False) as target:
            name = target.name
            target.write(content)
        os.replace(name, DESTINATION)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)
    print('China population validated and written for review')


if __name__ == '__main__':
    main()
