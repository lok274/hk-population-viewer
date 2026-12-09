"""Refresh OECD–WTO BaTiS balanced services by sector and partner."""

import argparse
import csv
from datetime import date
import io
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from update_world_trade_partners import read_catalog


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/world-trade-services'
PREFIX = 'export const worldTradeServices = '
API = 'https://sdmx.oecd.org/public/rest/v1/data/OECD.SDD.TPS,DSD_BATIS@DF_BATIS,1.0/'
SOURCE = 'https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD.TPS&df%5Bid%5D=DSD_BATIS%40DF_BATIS&df%5Bvs%5D=1.0'
CONTINENTS = ('africa', 'asia', 'europe', 'north-america', 'south-america', 'oceania')
PRIORITY = ('HKG', 'USA', 'CHN', 'JPN', 'DEU', 'GBR', 'FRA', 'IND', 'KOR', 'SGP',
            'BRA', 'CAN', 'MEX', 'AUS', 'ZAF')
MAIN_SECTORS = tuple('S' + letter for letter in 'ABCDEFGHIJKL')
FLOW_NAMES = {'X': 'exports', 'M': 'imports'}
MAX_BYTES = 3_000_000
REQUEST_INTERVAL = 3.0
last_request = 0.0


class NoData(Exception):
    """OECD has no observations for this reporter."""


def fetch_csv(url):
    global last_request
    for attempt in range(5):
        wait = REQUEST_INTERVAL - (time.monotonic() - last_request)
        if wait > 0:
            time.sleep(wait)
        last_request = time.monotonic()
        try:
            with urlopen(Request(url, headers={
                    'Accept': 'text/csv',
                    'User-Agent': 'hk-population-viewer/1.0 (official BaTiS snapshot)',
            }), timeout=90) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError('OECD BaTiS response exceeded size limit')
            rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
            if not rows or not {'REF_AREA', 'COUNTERPART_AREA', 'OBS_VALUE', 'TIME_PERIOD',
                                'UNIT_MULT', 'OBS_STATUS', 'Service'}.issubset(rows[0]):
                raise ValueError('OECD BaTiS CSV structure changed or is empty')
            return rows
        except HTTPError as error:
            if error.code == 404:
                raise NoData from error
            if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise ValueError(f'OECD BaTiS HTTP {error.code}') from error
            backoff = min(80, (10 if error.code == 429 else 3) * 2 ** attempt)
            retry_after = error.headers.get('Retry-After', '')
            if retry_after.isdigit():
                backoff = max(backoff, min(120, int(retry_after)))
            time.sleep(backoff)
        except (URLError, TimeoutError) as error:
            if attempt == 4:
                raise ValueError('OECD BaTiS network unavailable') from error
            time.sleep(min(30, 3 * 2 ** attempt))
    raise AssertionError('Unreachable')


def read_existing(continent):
    path = OUT / f'{continent}.js'
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError(f'Invalid BaTiS snapshot: {path}')
    return json.loads(raw[len(PREFIX):-1])['countries']


def url_for(code, kind):
    key = f'{code}.W.X+M.S..A.USD_EXC.B' if kind == 'sectors' else f'{code}..X+M.S.S.A.USD_EXC.B'
    return API + quote(key, safe='.+') + f'?startPeriod={date.today().year - 3}&format=csvfilewithlabels'


def observation(row, reporter, kind):
    if (row['REF_AREA'] != reporter or row['TRADE_FLOW'] not in FLOW_NAMES
            or row['PRODUCT_TYPE'] != 'S' or row['FREQ'] != 'A'
            or row['UNIT_MEASURE'] != 'USD_EXC' or row['ADJUSTMENT'] != 'B'
            or row['UNIT_MULT'] != '6' or row['CURRENCY'] != 'USD'
            or row['STRUCTURE_ID'] != 'OECD.SDD.TPS:DSD_BATIS@DF_BATIS(1.0)'):
        raise ValueError(f'Unexpected BaTiS dimensions for {reporter}')
    if kind == 'sectors' and row['COUNTERPART_AREA'] != 'W':
        raise ValueError('BaTiS sector query returned a non-world partner')
    if kind == 'partners' and row['SERVICE'] != 'S':
        raise ValueError('BaTiS partner query returned a subcategory')
    year = row['TIME_PERIOD']
    if not re.fullmatch(r'20\d{2}', year) or int(year) > date.today().year:
        raise ValueError('Invalid BaTiS year')
    try:
        value = float(row['OBS_VALUE']) if row['OBS_VALUE'] else None
    except ValueError as error:
        raise ValueError('Invalid BaTiS trade value') from error
    if value is not None and (not math.isfinite(value) or value < 0):
        raise ValueError('Invalid BaTiS trade value')
    return year, FLOW_NAMES[row['TRADE_FLOW']], value


def build_profile(economy, names):
    code = economy['code']
    sector_url, partner_url = url_for(code, 'sectors'), url_for(code, 'partners')
    try:
        sectors = fetch_csv(sector_url)
    except NoData:
        return {'status': 'no-data', 'source': SOURCE,
                'checkedAt': date.today().isoformat()}
    partners = fetch_csv(partner_url)
    by_year = {}
    seen = set()
    for row in sectors:
        year, flow, value = observation(row, code, 'sectors')
        key = year, flow, row['SERVICE']
        if key in seen:
            raise ValueError(f'Duplicate BaTiS sector: {code}/{key}')
        seen.add(key)
        entry = by_year.setdefault(year, {}).setdefault(flow, {'sectors': {}})
        if row['SERVICE'] == 'S':
            entry['worldTotalMillionUsd'] = value
            entry['worldStatus'] = row['OBS_STATUS']
        else:
            entry['sectors'][row['SERVICE']] = {
                'code': row['SERVICE'], 'label': row['Service'],
                'millionUsd': value, 'status': row['OBS_STATUS'],
            }
    years = sorted(year for year, flows in by_year.items()
                   if all(flows.get(flow, {}).get('worldTotalMillionUsd', 0) > 0
                          for flow in FLOW_NAMES.values()))
    if not years:
        raise ValueError(f'BaTiS has no balanced services total for {code}')
    latest = years[-1]
    for flow in FLOW_NAMES.values():
        main = [by_year[latest][flow]['sectors'].get(item) for item in MAIN_SECTORS]
        if sum(item is not None and item['millionUsd'] is not None for item in main) < 8:
            raise ValueError(f'BaTiS services detail incomplete for {code}/{flow}/{latest}')
    by_partner = {'exports': [], 'imports': []}
    partner_seen = set()
    for row in partners:
        year, flow, value = observation(row, code, 'partners')
        if year != latest or value is None:
            continue
        counterpart = row['COUNTERPART_AREA']
        if counterpart in ('W', 'WXD') or counterpart == code or counterpart not in names:
            continue
        key = flow, counterpart
        if key in partner_seen:
            raise ValueError(f'Duplicate BaTiS partner: {code}/{key}')
        partner_seen.add(key)
        by_partner[flow].append({
            'code': counterpart, 'label': row['Counterpart area'],
            'millionUsd': value, 'status': row['OBS_STATUS'],
        })
    for flow, items in by_partner.items():
        items.sort(key=lambda item: (-item['millionUsd'], item['code']))
        if len(items) < 5:
            raise ValueError(f'BaTiS partner coverage incomplete for {code}/{flow}')
        by_partner[flow] = items[:10]
    return {
        'status': 'available', 'latestPeriod': latest, 'years': years[-3:],
        'byYear': {year: by_year[year] for year in years[-3:]},
        'partners': by_partner, 'source': SOURCE,
        'sectorQuery': sector_url, 'partnerQuery': partner_url,
        'checkedAt': date.today().isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--max-reporters', type=int, default=40)
    parser.add_argument('--reporter', help='Check one ISO3 reporter')
    args = parser.parse_args()
    if not 1 <= args.max_reporters <= 100:
        parser.error('--max-reporters must be 1–100')
    if args.reporter and not re.fullmatch(r'[A-Za-z]{3}', args.reporter):
        parser.error('--reporter must be ISO3')
    economies = read_catalog()
    names = {item['code'] for item in economies}
    old = {continent: read_existing(continent) for continent in CONTINENTS}
    current = {continent: dict(old[continent]) for continent in CONTINENTS}
    work = [item for item in economies if item['continent'] in current and
            (not args.reporter or item['code'] == args.reporter.upper())]
    if not args.reporter:
        missing = [item for item in work if item['code'] not in old[item['continent']]]
        if missing:
            missing.sort(key=lambda item: (0, PRIORITY.index(item['code']))
                         if item['code'] in PRIORITY else (1, item['code']))
            work = missing[:args.max_reporters]
        else:
            work.sort(key=lambda item: item['code'])
            start = ((date.today().toordinal() - 1) * args.max_reporters) % len(work)
            work = (work + work)[start:start + args.max_reporters]
    errors = []
    changed = set()
    for economy in work:
        code, continent = economy['code'], economy['continent']
        try:
            profile = build_profile(economy, names)
            prior = old[continent].get(code)
            if (prior and prior.get('status') == 'available'
                    and profile['status'] != 'available'):
                raise ValueError('Previously available BaTiS reporter disappeared')
            if prior and prior.get('latestPeriod', '0') > profile.get('latestPeriod', '0'):
                raise ValueError('BaTiS latest year regressed')
            if prior and {key: value for key, value in prior.items() if key != 'checkedAt'} == {
                    key: value for key, value in profile.items() if key != 'checkedAt'}:
                continue
            current[continent][code] = profile
            changed.add(continent)
            print(f'{code}: BaTiS {profile.get("latestPeriod", "no data")} verified', flush=True)
        except Exception as error:
            errors.append(f'{code}: {error}')
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for continent in changed:
            (OUT / f'{continent}.js').write_text(PREFIX + json.dumps({
                'checkedAt': date.today().isoformat(), 'countries': current[continent],
            }, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n', encoding='utf-8')
    print(f'checked={len(work)}; changed={len(changed)}; failed={len(errors)}')
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'BaTiS refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
