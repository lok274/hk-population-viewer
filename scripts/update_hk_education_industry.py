#!/usr/bin/env python3
"""Refresh the EDB school counts and pupil-teacher ratios from official workbooks."""
import argparse
import json
import os
import re
import tempfile
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'education-auto-data.js'
PREFIX = 'export default '
URL = 'https://www.edb.gov.hk/attachment/en/about-edb/publication-stat/figures/{}.xlsx'
SPECS = {
    'kg': ('Kindergarten Education', 5, 'No. of kindergartens', 15, 'Pupil-teacher ratio'),
    'pri': ('Primary Education', 5, 'No. of schools', 14, 'Pupil-teacher ratio'),
    'sec': ('Secondary Education', 5, 'No. of schools', 17, 'Pupil-teacher ratio'),
    'special': ('Special Education', 6, 'No. of schools', 19, 'Pupil-teacher ratio of schools of special education'),
}


def read_workbook(name, spec):
    data = download(URL.format(name))
    if len(data) > 2_000_000 or not data.startswith(b'PK'):
        raise ValueError(f'{name}: unexpected workbook')
    book = load_workbook(BytesIO(data), data_only=True, read_only=True)
    if book.sheetnames != ['English']:
        raise ValueError(f'{name}: unexpected sheets')
    sheet = book['English']
    if sheet.cell(1, 1).value != spec[0]:
        raise ValueError(f'{name}: unexpected title')
    school_row, school_label, ratio_row, ratio_label = spec[1:]
    if not any(isinstance(c.value, str) and c.value.strip() == school_label for c in sheet[school_row]):
        raise ValueError(f'{name}: unexpected school row')
    if not isinstance(sheet.cell(ratio_row, 1).value, str) or not sheet.cell(ratio_row, 1).value.startswith(ratio_label):
        raise ValueError(f'{name}: unexpected ratio row')
    notes = [str(c.value) for row in sheet.iter_rows() for c in row if c.value is not None]
    if not any('mid-September' in x for x in notes):
        raise ValueError(f'{name}: reference-date note changed')
    methodology = {
        'kg': ('Figures cover local kindergartens, but not non-local kindergartens', 'half-day equivalent unit'),
        'pri': ('Figures exclude international schools', 'include principals and regular/contract teachers', 'exclude temporary/supply teachers'),
        'sec': ('Figures exclude international schools', 'include principals and regular/contract teachers', 'exclude temporary/supply teachers'),
        'special': ('Figures exclude statistics of the ESF special school', 'principals and regular/contract teachers', 'temporary/supply teachers'),
    }
    if any(not any(phrase in note for note in notes) for phrase in methodology[name]):
        raise ValueError(f'{name}: statistical coverage or methodology changed')
    revised_note = any('All figures related to teachers are revised.' in x for x in notes)
    records = []
    for col in range(1, sheet.max_column + 1):
        header = sheet.cell(4, col).value
        if header is None:
            continue
        match = re.fullmatch(r'(\d{4})/(\d{2})(\*)?', str(header).strip())
        if not match:
            raise ValueError(f'{name}: unexpected school-year header {header!r}')
        year = int(match.group(1))
        if int(match.group(2)) != (year + 1) % 100 or (match.group(3) and not revised_note):
            raise ValueError(f'{name}: invalid school year or revision')
        school = sheet.cell(school_row, col).value
        ratio = sheet.cell(ratio_row, col).value
        if not isinstance(school, int) or isinstance(school, bool) or school <= 0:
            raise ValueError(f'{name}: invalid number of schools')
        match_ratio = re.fullmatch(r'(\d+(?:\.\d+)?):1', str(ratio).strip())
        if not match_ratio or float(match_ratio.group(1)) <= 0:
            raise ValueError(f'{name}: invalid pupil-teacher ratio')
        records.append({'year': year, 'schools': school, 'ratio': float(match_ratio.group(1)),
                        'ratioStatus': '修訂數字' if match.group(3) else '表列數字'})
    if len(records) != 6 or [r['year'] for r in records] != list(range(records[0]['year'], records[0]['year'] + 6)):
        raise ValueError(f'{name}: expected six consecutive school years')
    if records[0]['year'] == 2020 and not any('2020/21 school year refer to the position as at mid-October' in x for x in notes):
        raise ValueError(f'{name}: 2020 reference-date note changed')
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true', help='write validated changed snapshot')
    args = parser.parse_args()
    text = TARGET.read_text(encoding='utf-8')
    if not text.startswith(PREFIX) or not text.rstrip().endswith(';'):
        raise ValueError('Unexpected existing snapshot format')
    old = json.loads(text[len(PREFIX):].rstrip()[:-1])
    candidate = {name: read_workbook(name, spec) for name, spec in SPECS.items()}
    years = [r['year'] for r in candidate['kg']]
    if any([r['year'] for r in rows] != years for rows in candidate.values()):
        raise ValueError('Education Bureau workbooks have different school years; preserve old snapshot')
    if any(candidate[k][-1]['year'] < old[k][-1]['year'] for k in SPECS):
        raise ValueError('Older education data; preserve old snapshot')
    if candidate == old:
        print('EDB school counts and teacher ratios validated; no observations changed.')
        return
    print('EDB school counts and teacher ratios validated; observations changed.')
    if args.write:
        content = PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n'
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET.parent, delete=False) as out:
            temp = out.name
            out.write(content)
        try:
            os.replace(temp, TARGET)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


if __name__ == '__main__':
    main()
