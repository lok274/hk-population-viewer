#!/usr/bin/env python3
"""Read EDB enrolment and fiscal-year education expenditure workbooks."""
import argparse
import json
import math
import os
import re
import tempfile
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from update_us_economy import download

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / 'dist/education-extra-data.js'
PREFIX = 'export default '
BASE = 'https://www.edb.gov.hk/attachment/en/about-edb/publications-stat/figures/'
ENROL = BASE + 'enrol-by-level.xlsx'
SPENDING = BASE + 'gov-expenditure.xlsx'


def workbook(url, expected_title):
    raw = download(url)
    if not raw.startswith(b'PK') or len(raw) > 2_000_000:
        raise ValueError('Unexpected EDB workbook')
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    if book.sheetnames != ['English'] or book['English'].cell(1, 1).value != expected_title:
        raise ValueError('Unexpected EDB workbook title or sheet')
    return book['English']


def headers(sheet, fiscal=False):
    periods = []
    for column in range(1, sheet.max_column + 1):
        raw = sheet.cell(4, column).value
        if raw is None or raw == 'Level of education':
            continue
        pattern = r'(\d{4})-(\d{2})(?:\s+(Revised Estimates|Estimates))?' if fiscal else r'(\d{4})/(\d{2})'
        match = re.fullmatch(pattern, str(raw).strip())
        if not match or int(match.group(2)) != (int(match.group(1)) + 1) % 100:
            raise ValueError(f'Unexpected EDB period: {raw!r}')
        year = int(match.group(1))
        fiscal_status = {'Revised Estimates': '修訂預算', 'Estimates': '預算', None: '實際開支'}[match.group(3)] if fiscal else None
        periods.append((year, column, fiscal_status))
    years = [x[0] for x in periods]
    if len(years) < 3 or years != list(range(years[0], years[0] + len(years))):
        raise ValueError('EDB school/fiscal year sequence is incomplete')
    return periods


def enrolment():
    sheet = workbook(ENROL, 'Student Enrolment(1) by Level of Education')
    if not any(c.value == 'Thousands' for c in sheet[2]):
        raise ValueError('EDB student units changed')
    labels = {'pre-primary': (5, 'Pre-primary(2)'), 'primary': (6, 'Primary(3)'),
              'secondary': (7, 'Secondary(3)(4)'), 'post-secondary': (8, 'Post-secondary(5)')}
    for row, title in labels.values():
        if str(sheet.cell(row, 1).value).strip() != title:
            raise ValueError(f'EDB student category changed: {title}')
    notes = [str(c.value) for row in sheet.iter_rows() for c in row if c.value is not None]
    for phrase in ('Revised figures.', 'Provisional figures.', 'full-time and part-time students', 'at the end of December'):
        if not any(phrase in note for note in notes): raise ValueError(f'EDB student note changed: {phrase}')
    results = []
    for year, column, _ in headers(sheet):
        items = {}
        for key, (row, _) in labels.items():
            raw = sheet.cell(row, column).value
            match = re.fullmatch(r'(\d+(?:\.\d+)?)([*#]?)', str(raw).strip())
            if not match: raise ValueError(f'Unavailable or invalid EDB student count: {key}/{year}')
            figure = float(match.group(1))
            if not math.isfinite(figure) or figure <= 0: raise ValueError('Invalid EDB student value')
            items[key] = {'value': figure, 'status': {'': '表列數字', '*': '修訂數字', '#': '臨時數字'}[match.group(2)]}
        results.append({'year': year, 'categories': items})
    return results


def spending():
    sheet = workbook(SPENDING, 'Government Expenditure on Education')
    labels = {5: 'Total expenditure on education (HK$ million)', 6: 'As percentage of total government expenditure (%)', 8: 'Recurrent expenditure on education (HK$ million)'}
    if not any(c.value == 'Financial year (April - March)' for c in sheet[3]): raise ValueError('Fiscal period changed')
    for row, label in labels.items():
        if not any(isinstance(c.value, str) and c.value.strip() == label for c in sheet[row]):
            raise ValueError(f'EDB expenditure row changed: {label}')
    results = []
    for year, column, status in headers(sheet, fiscal=True):
        total, share, recurrent = [sheet.cell(row, column).value for row in labels]
        if any(not isinstance(x, (int, float)) or isinstance(x, bool) or not math.isfinite(x) or x < 0 for x in (total, share, recurrent)):
            raise ValueError(f'Unavailable or invalid EDB expenditure: {year}')
        if not isinstance(total, int) or not isinstance(recurrent, int) or recurrent > total or share > 100:
            raise ValueError(f'Invalid EDB expenditure units or relationship: {year}')
        results.append({'year': year, 'total': total, 'recurrent': recurrent, 'share': share, 'status': status})
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = None
    if TARGET.exists():
        text = TARGET.read_text(encoding='utf-8').strip()
        if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Unexpected existing education snapshot')
        old = json.loads(text[len(PREFIX):-1])
    candidate = {'students': enrolment(), 'spending': spending()}
    if old and any(candidate[key][-1]['year'] < old[key][-1]['year'] for key in candidate):
        raise ValueError('Older education source; preserve current snapshot')
    if candidate == old:
        print('EDB enrolment and expenditure validated; no observations changed.')
        return
    print('EDB enrolment and expenditure validated; observations changed.')
    if args.write:
        content = PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n'
        temporary = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET.parent, delete=False) as f:
                temporary = f.name
                f.write(content)
            os.replace(temporary, TARGET)
        finally:
            if temporary and os.path.exists(temporary): os.unlink(temporary)


if __name__ == '__main__': main()
