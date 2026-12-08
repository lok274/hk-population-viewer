"""Refresh WITS H0 merchandise sectors for global economies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from update_southeast_asia_trade import META, PRODUCTS, local, read_url
from update_world_trade_partners import ALIASES, API, FLOWS, read_catalog, source_metadata

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/world-trade-products'
PREFIX = 'export const worldTradeProducts = '


def read_existing(continent):
    path = OUT / f'{continent}.js'
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError(f'Invalid product snapshot: {path.name}')
    countries = json.loads(raw[len(PREFIX):-1]).get('countries')
    if not isinstance(countries, dict):
        raise ValueError(f'Invalid product countries: {path.name}')
    return countries


def check_product_metadata():
    root = ET.fromstring(read_url(META + 'product/all'))
    codes = {node.get('productcode') for node in root.iter()
             if local(node.tag) == 'product' and node.get('nomenclaturecode') == 'H0'
             and node.get('grouptype') == 'Sector'}
    if not set(PRODUCTS).issubset(codes):
        raise ValueError('WITS H0 sector classification changed')


def parse_observation(series, reporter, indicator, year):
    observations = [node for node in series if local(node.tag) == 'Obs']
    if len(observations) != 1:
        raise ValueError(f'Expected one WITS observation: {reporter} {year}')
    obs = observations[0]
    if obs.get('TIME_PERIOD') != str(year) or obs.get('DATASOURCE') != 'WITS-CMT':
        raise ValueError('Unexpected WITS period or source')
    raw = obs.get('OBS_VALUE', '')
    value = float(raw) if raw else None
    if value is not None and (not math.isfinite(value) or value < 0):
        raise ValueError('Invalid WITS merchandise value')
    notes = {key: text for key, text in obs.attrib.items()
             if key not in {'TIME_PERIOD', 'OBS_VALUE', 'DATASOURCE', 'OBS_STATUS'}}
    return {'value': value, 'status': obs.get('OBS_STATUS', ''), 'notes': notes}


def fetch_products(reporter, flow, year):
    indicator = FLOWS[flow]
    url = (f'{API}reporter/{reporter.lower()}/year/{year}/partner/wld/'
           f'product/all/indicator/{indicator}')
    root = ET.fromstring(read_url(url))
    if local(root.tag) != 'StructureSpecificData':
        raise ValueError('Unexpected WITS response type')
    found = {}
    for series in root.iter():
        if local(series.tag) != 'Series':
            continue
        dims = series.attrib
        if (dims.get('FREQ') != 'A' or dims.get('REPORTER') != reporter
                or dims.get('INDICATOR') != indicator or dims.get('PARTNER') != 'WLD'):
            raise ValueError('Unexpected WITS product dimensions')
        code = dims.get('PRODUCTCODE')
        if code not in PRODUCTS and code != 'Total':
            continue
        if code in found:
            raise ValueError(f'Duplicate WITS product {code}')
        found[code] = parse_observation(series, reporter, indicator, year)
    world = found.get('Total')
    if not world or world['value'] is None or world['value'] <= 0:
        raise ValueError('Missing WITS official merchandise total')
    values = [found.get(code, {}).get('value') for code in PRODUCTS]
    reported = [value for value in values if value is not None]
    if not reported:
        raise ValueError('No WITS sectors reported')
    # Sixteen independently rounded sector values can differ by up to 0.01 thousand USD.
    if math.fsum(reported) > world['value'] + max(0.01, world['value'] * 1e-8):
        raise ValueError('WITS sectors exceed official merchandise total')
    items = [dict(code=code, labelZh=label, **found.get(code, {
        'value': None, 'status': '', 'notes': {}})) for code, label in PRODUCTS.items()]
    return {'status': 'available', 'period': str(year), 'worldTotal': world['value'],
            'worldStatus': world['status'], 'worldNotes': world['notes'],
            'reportedCategoryCount': len(reported), 'items': items,
            'sourceUrl': url, 'checkedAt': date.today().isoformat()}


def merge_prior(prior, current):
    if prior and prior.get('status') == 'available':
        if current['period'] < prior['period']:
            raise ValueError('WITS product latest year regressed')
        if current['period'] == prior['period']:
            present = {item['code'] for item in current['items'] if item['value'] is not None}
            if any(item['value'] is not None and item['code'] not in present
                   for item in prior['items']):
                raise ValueError('Previously published WITS sector disappeared')
        if {key: value for key, value in current.items() if key != 'checkedAt'} == {
                key: value for key, value in prior.items() if key != 'checkedAt'}:
            return prior
    return current


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.workers <= 6:
        parser.error('--workers must be between 1 and 6')
    economies = read_catalog()
    _, reporters, availability = source_metadata()
    check_product_metadata()
    continents = {item['continent'] for item in economies}
    old = {continent: read_existing(continent) for continent in continents}
    current = {continent: {} for continent in continents}
    jobs = []
    errors = []
    for economy in economies:
        code, continent = economy['code'], economy['continent']
        reporter = ALIASES.get(code, code)
        profile = {'reporter': reporter, 'exports': None, 'imports': None}
        current[continent][code] = profile
        for flow in FLOWS:
            prior = old[continent].get(code, {}).get(flow)
            if reporter not in reporters or reporter not in availability[flow]:
                if prior and prior.get('status') == 'available':
                    profile[flow] = prior
                    errors.append(f'{code}:{flow}: WITS reporter or availability disappeared')
                else:
                    profile[flow] = {'status': 'not-reporter' if reporter not in reporters else 'no-data'}
            else:
                jobs.append((code, continent, reporter, flow, availability[flow][reporter], prior))

    def run(job):
        _, _, reporter, flow, year, prior = job
        try:
            return job, merge_prior(prior, fetch_products(reporter, flow, year)), None
        except Exception as error:
            return job, prior or {'status': 'source-unverified'}, str(error)

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for job, snapshot, error in executor.map(run, jobs):
            code, continent, _, flow, _, _ = job
            current[continent][code][flow] = snapshot
            if error:
                errors.append(f'{code}:{flow}: {error}')
            else:
                print(f'{code} {flow}: {snapshot["period"]} '
                      f'{snapshot["reportedCategoryCount"]} sectors', flush=True)

    changed = []
    for continent in sorted(continents):
        countries = current[continent]
        if countries == old[continent]:
            continue
        changed.append(continent)
        if args.write:
            OUT.mkdir(parents=True, exist_ok=True)
            payload = {'checkedAt': date.today().isoformat(), 'countries': countries}
            (OUT / f'{continent}.js').write_text(
                PREFIX + json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + ';\n',
                encoding='utf-8')
    print(f'countries={len(economies)}; queried={len(jobs)}; changed={len(changed)}; '
          f'written={bool(changed) and args.write}; failed={len(errors)}')
    for error in errors:
        print(error, file=sys.stderr)
    return int(bool(errors))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'WITS global product refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
