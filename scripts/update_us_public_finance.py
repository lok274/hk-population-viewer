"""Refresh US state-and-local finance from the Census Bureau published table."""
import argparse
import csv
from datetime import datetime, timezone
from io import BytesIO, TextIOWrapper
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist/us-public-finance-snapshot.js'
PREFIX = 'window.US_PUBLIC_FINANCE = '
URL = 'https://www2.census.gov/programs-surveys/gov-finances/data/GS00LOCALFIN.zip'
SERIES = {
    'LF0001': ('總收入', 'Revenue - Total Revenue'),
    'LF0008': ('稅收', 'Revenue - General Revenue - From Own Sources - Total Taxes'),
    'LF0107': ('教育直接支出', 'Expenditure - Direct Expenditure - General Expenditure - Education - Total Expenditure'),
    'LF0123': ('公共福利直接支出', 'Expenditure - Direct Expenditure - General Expenditure - Public Welfare - Total Expenditure'),
    'LF0129': ('醫院直接支出', 'Expenditure - Direct Expenditure - General Expenditure - Hospitals - Total Expenditure'),
    'LF0132': ('公共衛生直接支出', 'Expenditure - Direct Expenditure - General Expenditure - Health - Total Expenditure'),
    'LF0141': ('公路直接支出', 'Expenditure - Direct Expenditure - General Expenditure - Highways - Total Expenditures'),
    'LF0231': ('未償還債務', 'Debt - Total Debt Outstanding'),
}


def official_data():
    with urlopen(Request(URL, headers={'User-Agent': 'hk-population-viewer'}), timeout=90) as response:
        final = urlsplit(response.geturl())
        if response.status != 200 or final.scheme != 'https' or final.hostname != 'www2.census.gov':
            raise ValueError('Unexpected Census data response')
        body = response.read(8_000_001)
        if len(body) > 8_000_000:
            raise ValueError('Census archive too large')
    with zipfile.ZipFile(BytesIO(body)) as archive:
        info = archive.getinfo('GS00LOCALFIN.dat')
        if info.file_size > 60_000_000:
            raise ValueError('Census table too large')
        result = {code: {} for code in SERIES}
        with archive.open(info) as stream:
            rows = csv.DictReader(TextIOWrapper(stream, encoding='utf-8-sig', newline=''), delimiter='|')
            required = {'#YEAR','GEO_ID','GEO_LABEL','AGG_DESC','AGG_DESC_LABEL','GOVTYPE','GOVTYPE_LABEL','AMOUNT','AMOUNT_F','AMOUNT_CV','AMOUNT_CV_F'}
            if not required.issubset(rows.fieldnames or []):
                raise ValueError('Census table fields changed')
            for row in rows:
                code = row['AGG_DESC']
                if row['GEO_ID'] != '0100000US' or row['GOVTYPE'] != '001' or code not in SERIES:
                    continue
                if row['GEO_LABEL'] != 'United States' or row['GOVTYPE_LABEL'] != 'State and Local' or row['AGG_DESC_LABEL'] != SERIES[code][1]:
                    raise ValueError(f'Census series definition changed: {code}')
                year = int(row['#YEAR'])
                if year < 2017 or year >= datetime.now(timezone.utc).year or year in result[code]:
                    raise ValueError(f'Unexpected or duplicate year: {code} {year}')
                if row['AMOUNT_F'] or row['AMOUNT_CV_F'] or not row['AMOUNT'].isdigit():
                    raise ValueError(f'Unrecognised status or missing amount: {code} {year}')
                cv = float(row['AMOUNT_CV'])
                if not 0 <= cv <= 100:
                    raise ValueError(f'Invalid coefficient of variation: {code} {year}')
                result[code][year] = {'year': year, 'value': int(row['AMOUNT']), 'cv': cv}
    years = sorted(result['LF0001'])
    if len(years) < 8 or years != list(range(years[0], years[-1] + 1)) or any(sorted(series) != years for series in result.values()):
        raise ValueError('Census annual history incomplete or inconsistent')
    return [{'id': code, 'label': label, 'officialLabel': official, 'observations': [result[code][y] for y in years]}
            for code, (label, official) in SERIES.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = None
    if OUTPUT.exists():
        raw = OUTPUT.read_text(encoding='utf-8')
        if not raw.startswith(PREFIX) or not raw.rstrip().endswith(';'):
            raise ValueError('Invalid existing finance snapshot')
        old = json.loads(raw[len(PREFIX):].rstrip()[:-1])
    series = official_data()
    if old and old['series'][0]['observations'][-1]['year'] > series[0]['observations'][-1]['year']:
        raise ValueError('Source cannot replace a newer snapshot')
    data = {'checkedAt': old['checkedAt'] if old else '', 'source': URL, 'series': series}
    changed = data != old
    if changed:
        data['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
        if args.write:
            name = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=OUTPUT.parent, delete=False) as out:
                    name = out.name
                    out.write(PREFIX + json.dumps(data, ensure_ascii=False, indent=2) + ';\n')
                os.replace(name, OUTPUT)
            finally:
                if name and os.path.exists(name):
                    os.unlink(name)
    print(f'Census state and local finance: {series[0]["observations"][0]["year"]}–{series[0]["observations"][-1]["year"]}; changed={changed}; written={changed and args.write}')


if __name__ == '__main__':
    main()
