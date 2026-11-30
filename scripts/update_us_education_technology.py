"""Update independent NCES, Census and NCSES education/research snapshots."""
import argparse
import csv
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'us-education-technology-snapshot.js'
PREFIX = 'window.US_EDUCATION_TECH = '
HOSTS = {'nces.ed.gov', 'ncses.nsf.gov', 'www2.census.gov'}


def fetch(url, limit=20_000_000, partial=False):
    source = urlsplit(url)
    if source.scheme != 'https' or source.hostname not in HOSTS:
        raise ValueError('Unexpected official URL')
    headers = {'User-Agent': 'Mozilla/5.0'}
    if partial:
        headers['Range'] = 'bytes=0-8191'
    with urlopen(Request(url, headers=headers), timeout=25) as response:
        final = urlsplit(response.url)
        if final.scheme != 'https' or final.hostname != source.hostname:
            raise ValueError('Unexpected official redirect')
        data = response.read(limit if partial else limit + 1)
        if not partial and len(data) > limit:
            raise ValueError('Official response too large')
        return data


def acs():
    now = datetime.now(timezone.utc).year
    rows = []
    base = 'https://www2.census.gov/programs-surveys/acs/summary_file/'
    listing = fetch(base, limit=1_000_000).decode('utf-8')
    years = sorted({int(y) for y in re.findall(r'href="(20\d{2})/"', listing) if 2020 < int(y) < now}, reverse=True)[:5]
    if not years: raise ValueError('ACS year directory index invalid')
    for year in years:
        directory = f'https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/'
        index = fetch(directory, limit=1_000_000).decode('utf-8')
        if 'Index of' not in index: raise ValueError('ACS official index invalid')
        if '5YRData/' not in index:
            if '1YRData/' in index: continue
            raise ValueError(f'ACS {year} release index has no recognised data folders')
        url = f'{directory}5YRData/acsdt5y{year}-b15003.dat'
        raw = fetch(url, limit=8192, partial=True).decode('utf-8-sig')
        lines = raw.splitlines()
        if len(lines) < 2:
            raise ValueError('ACS national row missing')
        national = list(csv.DictReader(lines[:2], delimiter='|'))[0]
        if national['GEO_ID'] != '0100000US':
            raise ValueError('ACS geography is not United States')
        values = [int(national[f'B15003_E{i:03d}']) for i in range(1, 26)]
        if min(values) < 0 or sum(values[1:]) != values[0]:
            raise ValueError('ACS attainment categories do not sum to total')
        rows.append({'year': year, 'period': f'{year-4}–{year}', 'sourceUrl': url,
                     'total': values[0], 'categories': [sum(values[1:16]), sum(values[16:18]),
                     sum(values[18:21]), sum(values[21:25])]})
    if not rows:
        raise ValueError('No accessible ACS 5-year B15003 file')
    return sorted(rows, key=lambda row: row['year'])


def research():
    index = 'https://ncses.nsf.gov/data-collections/national-patterns'
    text = fetch(index, limit=2_000_000).decode('utf-8')
    cycles = {tuple(map(int, m)) for m in re.findall(r'/data-collections/national-patterns/(20\d\d)-(20\d\d)', text)}
    cycles = {pair for pair in cycles if pair[1] == pair[0] + 1 and pair[1] < datetime.now(timezone.utc).year}
    if not cycles:
        raise ValueError('NCSES latest cycle not found')
    first, last = max(cycles)
    cycle_url = f'{index}/{first}-{last}'
    release = fetch(cycle_url, limit=2_000_000).decode('utf-8')
    paths = set(re.findall(r'(/pubs/nsf\d+/assets/data-tables/tables/nsf\d+-tab001\.xlsx)', release, re.I))
    if len(paths) != 1:
        raise ValueError('NCSES Table 1 workbook missing or ambiguous')
    url = urljoin(cycle_url, paths.pop())
    book = load_workbook(BytesIO(fetch(url)), data_only=True, read_only=True)
    sheet = book['Table 1']
    rows = []
    for row in sheet.iter_rows(values_only=True):
        item = row[0]
        if isinstance(item, (float, int)) and item == int(item):
            year, mark = int(item), ''
        else:
            match = re.fullmatch(r'(20\d\d)([a-z]?)', str(item))
            if not match:
                continue
            year, mark = int(match[1]), match[2]
        if not 2000 <= year <= last:
            continue
        value, ratio = row[4], row[6]
        if not isinstance(value, (int, float)) or not isinstance(ratio, (int, float)) or value <= 0 or not 0 <= ratio <= 20:
            raise ValueError(f'Invalid NCSES observation {year}')
        if mark not in ('', 'e', 'f'):
            raise ValueError(f'Unknown NCSES status {mark}')
        rows.append({'year': year, 'value': value, 'ratio': ratio,
                     'status': {'': '官方表列', 'e': '部分數據暫定', 'f': '含估計數據'}[mark]})
    rows = sorted(rows, key=lambda row: row['year'])[-10:]
    if not rows or rows[-1]['year'] != last or len({x['year'] for x in rows}) != len(rows):
        raise ValueError('NCSES latest period invalid')
    return {'sourceUrl': cycle_url, 'downloadUrl': url, 'observations': rows}


def finance():
    base = 'https://www2.census.gov/programs-surveys/school-finances/tables/'
    listing = fetch(base, limit=1_000_000).decode('utf-8')
    years = sorted({int(y) for y in re.findall(r'href="(20\d{2})/"', listing) if int(y) < datetime.now(timezone.utc).year})
    if not years or years[-1] < 2024: raise ValueError('School finance index invalid')
    rows = []
    for year in years[-3:]:
        url = f'{base}{year}/secondary-education-finance/elsec{year%100:02d}_sumtables.xlsx'
        book = load_workbook(BytesIO(fetch(url)), data_only=True, read_only=True)
        sheet = book['1']; table = list(sheet.iter_rows(values_only=True))
        header = ' '.join(str(v) for row in table[:9] for v in row if v is not None)
        if f'Fiscal Year {year}' not in header or 'Thousand dollars' not in header or 'Elementary-secondary expenditure' not in header:
            raise ValueError(f'School finance {year} heading mismatch')
        national = [row for row in table if row[0] is not None and str(row[0]).strip().startswith('United States.')]
        if len(national) != 1: raise ValueError('School finance national row ambiguous')
        row = national[0]
        if any(not isinstance(row[i], (int, float)) or row[i] <= 0 for i in (6, 7, 8)):
            raise ValueError('School finance expenditure invalid')
        rows.append({'year': year, 'expenditure': row[6], 'current': row[7], 'capital': row[8],
                     'sourceUrl': url, 'status': '官方表列'})
    return rows


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.inrow = self.incell = False
        self.row = []
        self.cell = []
        self.rows = []
    def handle_starttag(self, tag, attrs):
        if tag == 'tr': self.inrow, self.row = True, []
        elif self.inrow and tag in ('td', 'th'): self.incell, self.cell = True, []
    def handle_data(self, text):
        if self.incell: self.cell.append(text)
    def handle_endtag(self, tag):
        if self.incell and tag in ('td', 'th'):
            self.row.append(' '.join(''.join(self.cell).split()))
            self.incell = False
        elif tag == 'tr' and self.inrow:
            self.rows.append(self.row)
            self.inrow = False


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.hrefs.append(href)


def ccd(existing):
    current = datetime.now(timezone.utc).year
    rows = {r['startYear']: r for r in existing}
    index_url = 'https://nces.ed.gov/ccd/data_tables.asp'
    index = Links()
    index_html = fetch(index_url, limit=4_000_000).decode('utf-8-sig')
    index.feed(index_html)
    print('NCES INDEX DEBUG', [line.strip()[:400] for line in index_html.splitlines() if re.search(r'<script|ng-|\.js|data_tables|dt\.link', line, re.I)][:100])
    controller = fetch(urljoin(index_url, 'datatables/Scripts/app/dataTable-controller.js'), limit=1_000_000).decode('utf-8-sig')
    print('NCES CONTROLLER', controller)
    api = json.loads(fetch('https://nces.ed.gov/ccd/datatables/api/DataTables/0/not%20applicable/0/0', limit=10_000_000))
    print('NCES API KEYS', list(api))
    print('NCES API SUMMARY TABLES', [row for row in api.get('dataTableModels', []) if 'summary_2.asp' in str(row.get('link', '')).lower()])
    print('NCES INDEX RELEVANT LINKS', [href for href in index.hrefs if 'table' in href.lower() or '2024' in href.lower()])
    urls = {}
    for href in index.hrefs:
        url = urljoin(index_url, href)
        parsed = urlsplit(url)
        match = re.fullmatch(r'/ccd/tables/(20\d\d)(\d\d)_summary_2\.asp', parsed.path, re.I)
        if parsed.scheme != 'https' or parsed.hostname != 'nces.ed.gov' or not match:
            continue
        year = int(match[1])
        if int(match[2]) != (year + 1) % 100 or year >= current:
            raise ValueError('NCES index school year invalid')
        if year in urls and urls[year] != url:
            raise ValueError('NCES index has ambiguous table links')
        urls[year] = url
    if not urls or max(urls) < max(rows):
        raise ValueError('NCES index missing current school tables')
    # Re-read each known year, even if the index no longer links it. An error
    # must retain the entire school group rather than masquerade as no update.
    for year, row in rows.items():
        urls.setdefault(year, row['sourceUrl'])
    for year, url in sorted(urls.items()):
        if year < min(rows):
            continue
        html = fetch(url, limit=4_000_000).decode('utf-8-sig')
        plain = unescape(re.sub(r'<[^>]+>', ' ', html))
        if not re.search(rf'School\s+year\s+{year}\s*[–-]\s*{(year+1)%100:02d}', plain, re.I):
            raise ValueError(f'NCES {year} table heading mismatch')
        parser = Tables(); parser.feed(html)
        matches = [r for r in parser.rows if r and re.sub(r'\s+', ' ', r[0]).startswith('United States')]
        if len(matches) != 1:
            raise ValueError('NCES national row missing or ambiguous')
        values = [re.sub(r'\s+', '', v).replace(',', '') for v in matches[0][1:] if v.strip()]
        if len(values) != 5:
            raise ValueError('NCES national table shape changed')
        def numeric(s):
            if s in ('‡', '—', '–', '†'): return None
            if not re.fullmatch(r'\d+(?:\.\d+)?', s): raise ValueError('NCES value is not numeric')
            return float(s) if '.' in s else int(s)
        schools, districts, students, teachers, ratio = map(numeric, values)
        if not schools or not students: raise ValueError('NCES essential data missing')
        rows[year] = {'startYear': year, 'period': f'{year}–{year+1}', 'schools': schools,
                      'districts': districts, 'students': students, 'teachers': teachers,
                      'ratio': ratio, 'sourceUrl': url, 'status': '官方表列'}
    return [rows[y] for y in sorted(rows)[-10:]]


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'): raise ValueError('Invalid snapshot')
    old = json.loads(raw[len(PREFIX):-1]); new = dict(old); failures = []
    for name, func in [('attainment', acs), ('research', research), ('finance', finance), ('schools', lambda: ccd(old['schools']))]:
        try:
            candidate = func()
            old_period = (old['research']['observations'][-1]['year'] if name == 'research' else
                          old[name][-1].get('startYear', old[name][-1].get('year')))
            new_period = (candidate['observations'][-1]['year'] if name == 'research' else
                          candidate[-1].get('startYear', candidate[-1].get('year')))
            if new_period < old_period: raise ValueError('Official latest period moved backwards')
            new[name] = candidate
            print('OK', name, new_period)
        except Exception as error:
            failures.append(f'{name}: {error}')
            print('Source failed; old values retained:', name, error, file=sys.stderr)
    if new != old:
        new['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
        print('Official candidate changed; human review required')
        if args.write:
            temp = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET.parent, delete=False) as f:
                    temp = f.name; f.write(PREFIX + json.dumps(new, ensure_ascii=False, indent=2) + ';\n')
                os.replace(temp, TARGET)
            finally:
                if temp and os.path.exists(temp): os.unlink(temp)
    else: print('Education and technology snapshot unchanged')
    if failures: sys.exit(1)


if __name__ == '__main__':
    try: main()
    except Exception as error:
        print('Education and technology update failed:', error, file=sys.stderr)
        sys.exit(1)
