"""Refresh Southeast Asian labour surveys from ILOSTAT bulk downloads."""
import argparse
import csv
from datetime import date
import gzip
import io
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/southeast-asia-labour-snapshot.js'
PREFIX = 'export const southeastAsiaLabour = '
COUNTRIES = {'BN': 'BRN', 'KH': 'KHM', 'ID': 'IDN', 'LA': 'LAO', 'MY': 'MYS', 'MM': 'MMR', 'PH': 'PHL', 'SG': 'SGP', 'TH': 'THA', 'TL': 'TLS', 'VN': 'VNM'}
SPECS = [
    ('monthly-pay', '僱員平均月薪', 'EAR_EMTA_SEX_NB_A', '本地貨幣／月', '名義平均月薪；統計對象及幣別見來源與註記，並非薪酬中位數。'),
    ('weekly-hours', '就業人士平均實際每週工時', 'HOW_TEMP_SEX_NB_A', '小時／週', '包括僱員及自僱；實際工時可包括主職以外工作，資料來源及對象依各國註記。'),
    ('informal', '非正式就業比例（調查）', 'EMP_NIFL_SEX_RT_A', '%', '按 ILO 既有非正式就業定義及各國調查；與脆弱就業比例不是同一概念。'),
]
SEXES = [('T', '整體'), ('M', '男性'), ('F', '女性')]
HOST = 'https://rplumber.ilo.org'


def download(url):
    for attempt in range(3):
        try:
            request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': '*/*'})
            with urlopen(request, timeout=90) as response:
                return response.read()
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def csv_records(raw):
    return csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))


def dictionary(name):
    query = urlencode({'format': '.csv', 'lang': 'en', 'var': name})
    rows = csv_records(download(f'{HOST}/metadata/dic?{query}'))
    if not rows.fieldnames or name not in rows.fieldnames or f'{name}.label' not in rows.fieldnames:
        raise ValueError(f'Invalid ILO dictionary: {name}')
    result = {r[name]: r[f'{name}.label'] for r in rows if r.get(name) and r.get(f'{name}.label')}
    if not result:
        raise ValueError(f'Empty ILO dictionary: {name}')
    return result


def decode_notes(raw, dictionary_data):
    if not raw:
        return []
    keys = raw.split('_')
    if any(key not in dictionary_data for key in keys):
        raise ValueError(f'Unknown ILO note: {raw}')
    return [dictionary_data[key] for key in keys]


def fetch(spec, dictionaries):
    key, label, code, unit, description = spec
    query = urlencode({'format': '.csv.gz', 'id': code})
    source_url = f'{HOST}/data/indicator?{query}'
    rows = csv_records(gzip.decompress(download(source_url)))
    required = {'ref_area', 'source', 'indicator', 'sex', 'time', 'obs_value', 'obs_status', 'note_indicator', 'note_source'}
    if not rows.fieldnames or not required.issubset(rows.fieldnames):
        raise ValueError(f'Unexpected ILO columns: {code}')
    reverse = {v: k for k, v in COUNTRIES.items()}
    grouped = {sex: {country: {} for country in COUNTRIES} for sex, _ in SEXES}
    for row in rows:
        country = reverse.get(row['ref_area'])
        if not country or row['sex'] not in {'SEX_T', 'SEX_M', 'SEX_F'}:
            continue
        period = row['time']
        if not re.fullmatch(r'\d{4}', period) or int(period) > date.today().year:
            raise ValueError(f'Invalid annual period: {code} {period}')
        if int(period) < date.today().year - 25:
            continue
        if row['indicator'] != code[:-2] or row['source'] not in dictionaries['source']:
            raise ValueError(f'Invalid indicator or source: {code}')
        try:
            value = float(row['obs_value']) if row['obs_value'] else None
        except ValueError as error:
            raise ValueError(f'Invalid observation: {code}') from error
        if value is not None and (not math.isfinite(value) or value < 0 or (key == 'informal' and value > 100) or (key == 'weekly-hours' and value > 168)):
            raise ValueError(f'Invalid observation: {code}')
        notes = decode_notes(row['note_indicator'], dictionaries['note_indicator']) + decode_notes(row['note_source'], dictionaries['note_source'])
        status = row['obs_status']
        sex = row['sex'][-1]
        sources = grouped[sex][country]
        currency_codes = [part for part in row['note_indicator'].split('_') if part.startswith('T30:')]
        if key == 'monthly-pay' and len(currency_codes) > 1:
            raise ValueError(f'Ambiguous currency: {code} {country} {period}')
        currency_code = (currency_codes[0] if currency_codes else 'unspecified') if key == 'monthly-pay' else ''
        source_key = (row['source'], currency_code)
        observations = sources.setdefault(source_key, {})
        if period in observations:
            raise ValueError(f'Duplicate source and period: {code} {country} {period}')
        observations[period] = {'period': period, 'value': value, 'status': status, 'notes': notes}
    indicators = []
    for sex, sex_label in SEXES:
        data = {}
        for country, sources in grouped[sex].items():
            data[country] = []
            for (source_code, currency_code), observations in sorted(sources.items()):
                available = [int(period) for period, row in observations.items() if row['value'] is not None]
                if not available:
                    raise ValueError(f'No non-null observations: {code} {country} {source_code}')
                latest = max(available)
                first = max(latest - 9, min(map(int, observations)))
                points = [observations.get(str(year), {'period': str(year), 'value': None, 'status': '', 'notes': []}) for year in range(first, latest + 1)]
                currency_label = dictionaries['note_indicator'].get(currency_code, 'Currency: not specified') if currency_code else ''
                source_label = dictionaries['source'][source_code] + (f' · {currency_label}' if currency_label else '')
                warning = 'ILO 將此來源標為東帝汶埃斯庫多，與國際貨幣基金組織記載的貨幣歷史不一致；幣別及可比性須人工核對。' if country == 'TL' and source_code == 'BB:7029' and currency_code == 'T30:349' else ''
                data[country].append({'sourceCode': source_code, 'sourceKey': f'{source_code}|{currency_code}', 'sourceLabel': source_label, 'warning': warning, 'observations': points})
        if not any(data.values()):
            raise ValueError(f'No observations for {code} {sex}')
        indicators.append({'id': f'{key}-{sex.lower()}', 'label': f'{label}（{sex_label}）', 'unit': unit, 'description': description, 'sourceUrl': source_url, 'data': data})
    return indicators


def read_snapshot():
    if not TARGET.exists():
        return {'checkedAt': '', 'indicators': []}
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Invalid ILO labour snapshot')
    data = json.loads(raw[len(PREFIX):-1])
    if not isinstance(data.get('indicators'), list):
        raise ValueError('Invalid ILO labour indicators')
    return data


def protects_previous(old, new):
    for country in COUNTRIES:
        old_sources = {item['sourceKey']: item for item in old['data'][country]}
        new_sources = {item['sourceKey']: item for item in new['data'][country]}
        for code, before in old_sources.items():
            if code not in new_sources:
                return False
            after = new_sources[code]['observations']
            if not after or after[-1]['period'] < before['observations'][-1]['period']:
                return False
            current = {row['period']: row for row in after}
            if any(row['value'] is not None and row['period'] in current and current[row['period']]['value'] is None for row in before['observations']):
                return False
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = read_snapshot()
    previous = {item['id']: item for item in old['indicators']}
    dictionaries = {name: dictionary(name) for name in ('source', 'note_indicator', 'note_source')}
    items, errors = [], []
    for spec in SPECS:
        try:
            new_items = fetch(spec, dictionaries)
            for item in new_items:
                before = previous.get(item['id'])
                if before and not protects_previous(before, item):
                    errors.append(item['id'])
                    print(f"{item['id']}: ILO data disappeared or regressed; retaining old series", file=sys.stderr)
                    item = before
                items.append(item)
        except Exception as error:
            errors.append(spec[0])
            print(f'{spec[0]}: {error}', file=sys.stderr)
            items.extend(previous[f'{spec[0]}-{sex.lower()}'] for sex, _ in SEXES if f'{spec[0]}-{sex.lower()}' in previous)
    if len(items) != len(SPECS) * len(SEXES):
        raise ValueError('Missing ILO indicators; no complete snapshot can be written')
    changed = items != old['indicators']
    if args.write and changed:
        TARGET.write_text(PREFIX + json.dumps({'checkedAt': date.today().isoformat(), 'indicators': items}, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'ILO labour refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
