"""Refresh selected HS6 goods and bilateral flows from UN Comtrade.

The free API is limited to 500 calls/day. Each reporter uses at most seven data
calls; repeated runs fill the catalog in batches and revisit revised datasets.
"""

import argparse
from datetime import date
import gzip
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from update_world_trade_partners import read_catalog


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/world-trade-detail'
PREFIX = 'export const worldTradeDetail = '
API = 'https://comtradeapi.un.org'
AVAILABILITY = API + '/public/v1/getDA/C/A/HS'
DATA = API + '/data/v1/get/C/A/HS'
REFERENCE = API + '/files/v1/app/reference/'
FLOWS = {'exports': 'X', 'imports': 'M'}
CONTINENTS = ('africa', 'asia', 'europe', 'north-america', 'south-america', 'oceania')
PRIORITY = ('HKG', 'USA', 'CHN', 'JPN', 'DEU', 'GBR', 'FRA', 'IND', 'KOR', 'SGP',
            'BRA', 'CAN', 'MEX', 'AUS', 'ZAF')
REQUEST_INTERVAL = 1.1
MAX_ROWS = 100_000
MAX_BYTES = 180_000_000
last_request = 0.0


def fetch_json(url, key=None):
    global last_request
    for attempt in range(4):
        wait = REQUEST_INTERVAL - (time.monotonic() - last_request)
        if wait > 0:
            time.sleep(wait)
        request = Request(url, headers={
            'Accept': 'application/json',
            'Accept-Encoding': 'gzip',
            'User-Agent': 'hk-population-viewer/1.0 (official trade snapshot)',
            **({'Ocp-Apim-Subscription-Key': key} if key else {}),
        })
        last_request = time.monotonic()
        try:
            with urlopen(request, timeout=120) as response:
                if response.status != 200:
                    raise ValueError(f'UN Comtrade HTTP {response.status}')
                encoding = response.headers.get('Content-Encoding', '').lower()
                if encoding == 'gzip':
                    with gzip.GzipFile(fileobj=response) as stream:
                        raw = stream.read(MAX_BYTES + 1)
                elif encoding in ('', 'identity'):
                    raw = response.read(MAX_BYTES + 1)
                else:
                    raise ValueError(f'Unsupported UN Comtrade content encoding: {encoding}')
            if len(raw) > MAX_BYTES:
                raise ValueError('UN Comtrade response exceeded size limit')
            value = json.loads(raw)
            if not isinstance(value, dict):
                raise ValueError('Unexpected UN Comtrade JSON')
            return value
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise ValueError(f'UN Comtrade HTTP {error.code}') from error
            time.sleep(min(30, 2 ** attempt * 3))
        except URLError as error:
            if attempt == 3:
                raise ValueError('UN Comtrade network unavailable') from error
            time.sleep(min(30, 2 ** attempt * 3))
    raise AssertionError('Unreachable')


def dataset(url, key=None):
    payload = fetch_json(url, key)
    rows = payload.get('data')
    if (payload.get('error') or not isinstance(rows, list)
            or payload.get('count') != len(rows) or len(rows) >= MAX_ROWS):
        raise ValueError('UN Comtrade response failed, incomplete or capped')
    return rows


def availability():
    rows = dataset(AVAILABILITY)
    by_iso = {}
    for row in rows:
        iso, year = row.get('reporterISO'), row.get('period')
        if not isinstance(iso, str) or not isinstance(year, int) or year > date.today().year:
            continue
        if (not row.get('isOriginalClassification')
                or not re.fullmatch(r'H[0-6]', row.get('classificationCode', ''))):
            continue
        years = by_iso.setdefault(iso, {})
        if year in years:
            raise ValueError(f'Duplicate UN Comtrade availability: {iso}/{year}')
        years[year] = row
    if len(by_iso) < 170:
        raise ValueError('UN Comtrade annual availability unexpectedly sparse')
    return by_iso


def reference_names(classifications):
    names = {}
    for classification in sorted(classifications):
        response = fetch_json(REFERENCE + classification + '.json')
        rows = response.get('results')
        if not isinstance(rows, list) or len(rows) < 4000:
            raise ValueError(f'Incomplete UN Comtrade {classification} reference')
        names[classification] = {
            row['id']: re.sub(r'^\d{6}\s*[-–]\s*', '', row['text']).strip()
            for row in rows if re.fullmatch(r'\d{6}', str(row.get('id', '')))
            and isinstance(row.get('text'), str)
        }
    return names


def read_existing(continent):
    path = OUT / (continent + '.js')
    if not path.exists():
        return {}
    text = path.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError(f'Invalid existing Comtrade snapshot: {path}')
    return json.loads(text[len(PREFIX):-1])['countries']


def query(reporter, periods, flow, partner=None, command=None, key=None):
    params = {
        'reporterCode': reporter,
        'period': ','.join(map(str, periods)),
        'flowCode': flow,
        'partner2Code': 0,
        'customsCode': 'C00',
        'motCode': '0',
        'maxRecords': MAX_ROWS,
    }
    if partner is not None:
        params['partnerCode'] = ','.join(map(str, partner))
    if command is not None:
        params['cmdCode'] = command
    url = DATA + '?' + urlencode(params)
    return dataset(url, key), url


def check_row(row, reporter, years, flow):
    if (row.get('reporterCode') != reporter or row.get('flowCode') != flow
            or str(row.get('period')) not in years
            or row.get('customsCode') != 'C00' or row.get('motCode') != 0):
        raise ValueError('Unexpected UN Comtrade dimensions')
    value = row.get('primaryValue')
    if value is not None and (not isinstance(value, (int, float))
                              or not math.isfinite(value) or value < 0):
        raise ValueError('Invalid UN Comtrade trade value')


def item(row, classification, names):
    code = row['cmdCode']
    value = row['primaryValue']
    weight = row.get('netWgt')
    if weight is not None and (not isinstance(weight, (int, float))
                               or not math.isfinite(weight) or weight < 0):
        raise ValueError('Invalid UN Comtrade net weight')
    return {
        'code': code,
        'label': names[classification].get(code, code),
        'value': value,
        'netWeightKg': weight,
        'weightEstimated': bool(row.get('isNetWgtEstimated')),
        'isReported': bool(row.get('isReported')),
        'estimationFlag': row.get('legacyEstimationFlag'),
        'classification': classification,
    }


def top_items(rows, reporter, years, flow, info, names, partner, world_totals=None):
    found = {}
    totals = dict(world_totals or {})
    for row in rows:
        check_row(row, reporter, years, flow)
        year = str(row['period'])
        if row.get('partnerCode') != partner or row.get('partner2Code') not in (0, None):
            continue
        classification = info[int(year)]['classificationCode']
        if row.get('classificationCode') != classification:
            raise ValueError('Unexpected UN Comtrade HS classification')
        code = str(row.get('cmdCode', ''))
        if code == 'TOTAL':
            if year in totals and totals[year] != row.get('primaryValue'):
                raise ValueError('Conflicting UN Comtrade total')
            totals[year] = row.get('primaryValue')
        elif re.fullmatch(r'\d{6}', code) and row.get('primaryValue') is not None:
            key = year, code
            if key in found:
                raise ValueError('Duplicate UN Comtrade HS6 commodity')
            found[key] = item(row, classification, names)
    result = {}
    for year in years:
        ranked = sorted((entry for (period, _), entry in found.items() if period == year),
                        key=lambda entry: (-entry['value'], entry['code']))
        if not ranked:
            raise ValueError(f'No HS6 commodities for {reporter}/{year}/{flow}')
        result[year] = {
            'worldTotal': totals.get(year) if partner == 0 else None,
            'items': ranked[:20 if partner == 0 else 10],
            'classification': info[int(year)]['classificationCode'],
        }
        if partner == 0 and (not isinstance(totals.get(year), (int, float))
                             or totals[year] <= 0 or ranked[0]['value'] > totals[year] * 1.000001):
            raise ValueError(f'Invalid UN Comtrade world total for {reporter}/{year}')
    if partner == 0:
        latest = max(years)
        classification = info[int(latest)]['classificationCode']
        result[latest]['trends'] = {
            entry['code']: [
                [year, found.get((year, entry['code']), {}).get('value')
                 if info[int(year)]['classificationCode'] == classification else None]
                for year in sorted(years)
            ]
            for entry in result[latest]['items'][:10]
        }
    return result


def top_partners(rows, reporter, year, flow, references):
    partners = []
    seen = set()
    for row in rows:
        check_row(row, reporter, {year}, flow)
        if row.get('cmdCode') != 'TOTAL' or row.get('partner2Code') not in (0, None):
            continue
        code = row.get('partnerCode')
        if code == 0:
            continue
        partner = references.get(str(code))
        if (not partner or code == reporter or code in seen
                or row.get('primaryValue') is None):
            continue
        seen.add(code)
        partners.append({'code': code, 'iso': partner['iso'], 'name': partner['name'],
                         'value': row['primaryValue']})
    partners.sort(key=lambda entry: (-entry['value'], entry['code']))
    if not partners:
        raise ValueError(f'No identified partners for {reporter}/{year}/{flow}')
    return partners[:10]


def partner_names():
    response = fetch_json(REFERENCE + 'partnerAreas.json')
    rows = response.get('results')
    if not isinstance(rows, list) or len(rows) < 200:
        raise ValueError('Incomplete UN Comtrade partner reference')
    found = {}
    for row in rows:
        code = str(row.get('id', ''))
        iso = row.get('PartnerCodeIsoAlpha3')
        if (code.isdigit() and len(code) <= 3 and not row.get('isGroup')
                and isinstance(iso, str)
                and re.fullmatch(r'[A-Z]{3}', iso)):
            found[code] = {'iso': iso, 'name': row.get('text', iso)}
    if len(found) < 170:
        raise ValueError('UN Comtrade individual partner reference incomplete')
    return found


def fetch_world_totals(reporter, years, source, key):
    rows, _ = query(reporter, years, 'X,M', partner=[0], command='TOTAL', key=key)
    totals = {flow: {} for flow in FLOWS.values()}
    expected_years = {str(year) for year in years}
    for row in rows:
        flow = row.get('flowCode')
        if flow not in totals:
            raise ValueError('Unexpected UN Comtrade total flow')
        check_row(row, reporter, expected_years, flow)
        year = str(row['period'])
        value = row.get('primaryValue')
        if (row.get('cmdCode') != 'TOTAL' or row.get('partnerCode') != 0
                or row.get('partner2Code') not in (0, None)
                or row.get('classificationCode') != source[int(year)]['classificationCode']
                or not isinstance(value, (int, float)) or value <= 0
                or year in totals[flow]):
            raise ValueError('Invalid UN Comtrade world total: '
                             f"period={year}, flow={flow}, "
                             f"class={row.get('classificationCode')}, "
                             f"expected={source[int(year)]['classificationCode']}, "
                             f"partner={row.get('partnerCode')}, "
                             f"partner2={row.get('partner2Code')}, "
                             f"duplicate={year in totals[flow]}")
        totals[flow][year] = value
    if any(set(values) != expected_years for values in totals.values()):
        raise ValueError('Incomplete UN Comtrade world totals')
    return totals


def build_profile(economy, source, key, names, partners):
    reporter = source[max(source)]['reporterCode']
    years = sorted(source)[-5:]
    year = str(years[-1])
    profile = {
        'status': 'available', 'reporterCode': reporter, 'latestPeriod': year,
        'years': [str(value) for value in years],
        'fingerprints': {str(period): [source[period]['datasetChecksum'],
                                       source[period]['lastReleased'],
                                       source[period]['classificationCode']]
                         for period in years},
        'world': {}, 'partners': {}, 'bilateral': {},
        'source': 'https://comtrade.un.org/en/trade-statistics',
        'checkedAt': date.today().isoformat(),
    }
    totals = fetch_world_totals(reporter, years, source, key)
    for label, flow in FLOWS.items():
        world_rows, _ = query(reporter, years, flow, partner=[0], command='AG6', key=key)
        profile['world'][label] = top_items(world_rows, reporter, {str(y) for y in years},
                                             flow, source, names, 0, totals[flow])
        partner_rows, _ = query(reporter, [year], flow, command='TOTAL', key=key)
        ranked = top_partners(partner_rows, reporter, year, flow, partners)
        profile['partners'][label] = ranked
        codes = [entry['code'] for entry in ranked[:5]]
        detail_rows, _ = query(reporter, [year], flow, partner=codes,
                               command='AG6', key=key)
        by_partner = {}
        for code in codes:
            subset = [row for row in detail_rows if row.get('partnerCode') == code]
            by_partner[str(code)] = top_items(subset, reporter, {year}, flow,
                                               source, names, code)[year]['items']
        profile['bilateral'][label] = by_partner
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--max-calls', type=int, default=140)
    parser.add_argument('--reporter', help='Limit to one ISO3 economy for manual review')
    args = parser.parse_args()
    if not 7 <= args.max_calls <= 140:
        parser.error('--max-calls must be 7–140')
    if args.reporter and not re.fullmatch(r'[A-Za-z]{3}', args.reporter):
        parser.error('--reporter must be a three-letter economy code')
    key = os.environ.get('UN_COMTRADE_API_KEY', '').strip()
    if not key:
        raise ValueError('UN_COMTRADE_API_KEY is required for complete Comtrade data')
    economies = read_catalog()
    available = availability()
    old = {name: read_existing(name) for name in CONTINENTS}
    current = {name: dict(old[name]) for name in CONTINENTS}
    work = []
    classifications = set()
    for economy in economies:
        code, continent = economy['code'], economy['continent']
        if continent not in current:
            continue
        source = available.get(code)
        prior = old[continent].get(code)
        if not source:
            if prior and prior.get('status') == 'available':
                raise ValueError(f'Previously available reporter disappeared: {code}')
            continue
        years = sorted(source)[-5:]
        fingerprints = {str(period): [source[period]['datasetChecksum'],
                                       source[period]['lastReleased'],
                                       source[period]['classificationCode']]
                         for period in years}
        if prior and prior.get('fingerprints') == fingerprints:
            continue
        if prior and prior.get('latestPeriod', '0') > str(years[-1]):
            raise ValueError(f'Comtrade latest period regressed for {code}')
        if args.reporter and code != args.reporter.upper():
            continue
        work.append((economy, source))
        classifications.update(source[year]['classificationCode'] for year in years)
    work.sort(key=lambda entry: (0, PRIORITY.index(entry[0]['code']))
              if entry[0]['code'] in PRIORITY else (1, entry[0]['code']))
    names = reference_names(classifications) if work else {}
    partners = partner_names() if work else {}
    done = []
    errors = []
    calls = 0
    for economy, source in work:
        if calls + 7 > args.max_calls:
            break
        code, continent = economy['code'], economy['continent']
        calls += 7
        try:
            current[continent][code] = build_profile(economy, source, key, names, partners)
            done.append(code)
            print(f'{code}: latest {current[continent][code]["latestPeriod"]}; '
                  f'five-year HS6 goods and partner detail verified', flush=True)
        except Exception as error:
            errors.append(f'{code}: {error}')
    changed = []
    for continent in CONTINENTS:
        if current[continent] == old[continent]:
            continue
        changed.append(continent)
        if args.write:
            OUT.mkdir(parents=True, exist_ok=True)
            path = OUT / (continent + '.js')
            path.write_text(PREFIX + json.dumps(
                {'checkedAt': date.today().isoformat(), 'countries': current[continent]},
                ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n',
                encoding='utf-8')
    print(f'available={len(available)}; eligible={len(work)}; checked={len(done)}; '
          f'calls={calls}; changed={len(changed)}; failed={len(errors)}')
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'Comtrade detail refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
