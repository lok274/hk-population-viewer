#!/usr/bin/env python3
"""Refresh population educational attainment from the Education Bureau workbook."""
import argparse
import json
import os
import tempfile
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'education-attainment-data.js'
PREFIX = 'export default '
URL = 'https://www.edb.gov.hk/attachment/en/about-edb/publication-stat/figures/educational-attainment.xlsx'
ROWS = [(4, 'Primary and below'), (5, 'Secondary'), (7, 'Diploma/Certificate course'),
        (8, 'Sub-degree course'), (9, 'Degree course')]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    text = TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError('Invalid existing attainment snapshot')
    old = json.loads(text[len(PREFIX):-1])
    body = download(URL)
    if len(body) > 2_000_000 or not body.startswith(b'PK'):
        raise ValueError('Unexpected attainment workbook')
    book = load_workbook(BytesIO(body), read_only=True, data_only=True)
    if book.sheetnames != ['English']:
        raise ValueError('Unexpected attainment workbook sheets')
    sheet = book['English']
    if sheet.cell(1, 1).value != 'Distribution of Educational Attainment of Population Aged 15 and Over':
        raise ValueError('Unexpected attainment scope or title')
    for number, label in ROWS:
        if not any(isinstance(c.value, str) and c.value.strip().startswith(label) for c in sheet[number]):
            raise ValueError(f'Unexpected attainment category: {label}')
    notes = ' '.join(str(cell.value) for row in sheet.iter_rows() for cell in row if cell.value is not None)
    if not all(note in notes for note in ('General Household Survey', 'mid-year population estimates', 'regardless of whether he/she had completed the course', 'Figures may not add up to the total due to rounding')):
        raise ValueError('Attainment methodology changed')
    years = []
    for col in range(4, sheet.max_column + 1):
        year = sheet.cell(3, col).value
        if year is None:
            continue
        if not isinstance(year, int) or isinstance(year, bool) or not 1900 <= year <= 2100:
            raise ValueError('Invalid attainment year')
        values = [sheet.cell(row, col).value for row, _ in ROWS]
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100 for v in values):
            raise ValueError(f'Invalid attainment observation: {year}')
        if abs(sum(values) - 100) > 0.21:
            raise ValueError(f'Attainment shares outside rounding range: {year}')
        years.append({'year': year, 'values': values})
    if len(years) != 6 or [row['year'] for row in years] != list(range(years[0]['year'], years[0]['year'] + 6)):
        raise ValueError('Expected six consecutive attainment years')
    if years[-1]['year'] < old[-1]['year']:
        raise ValueError('Older attainment data')
    if years == old:
        print('EDB educational attainment validated; no observations changed.')
        return
    print('EDB educational attainment validated; observations changed.')
    if args.write:
        content = PREFIX + json.dumps(years, ensure_ascii=False, indent=2) + ';\n'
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
