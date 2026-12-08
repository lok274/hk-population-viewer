"""Refresh the latest reported WITS merchandise partners for global economies."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from update_southeast_asia_trade import API, META, UNIDENTIFIED_PARTNERS, local, read_url

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/world-trade-data'
CATALOG = ROOT / 'dist/world-economies-catalog.js'
PREFIX = 'export const worldTradePartners = '
# WITS still publishes these territories under historical three-letter codes.
ALIASES = {'COD': 'ZAR', 'MNE': 'MNT', 'ROU': 'ROM', 'TLS': 'TMP'}
FLOWS = {'exports': 'XPRT-TRD-VL', 'imports': 'MPRT-TRD-VL'}


def read_catalog():
    raw = CATALOG.read_text(encoding='utf-8').split('=', 1)[1].strip().removesuffix(';')
    economies = json.loads(raw)['economies']
    if len(economies) < 200 or len({item['code'] for item in economies}) != len(economies):
        raise ValueError('World economy catalog is incomplete')
    return economies


def read_existing(continent):
    path = OUT / f'{continent}.js'
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError(f'Invalid trade snapshot: {path.name}')
    return json.loads(raw[len(PREFIX):-1]).get('countries', {})


def source_metadata():
    root = ET.fromstring(read_url(META + 'country/ALL'))
    names, reporters = {}, set()
    for node in root.iter():
        if local(node.tag) != 'country' or node.get('isgroup') != 'No':
            continue
        fields = {local(child.tag): child.text for child in node}
        code = fields.get('iso3Code')
        if not code:
            continue
        if node.get('ispartner') == '1' and fields.get('name'):
            names[code] = fields['name']
        if node.get('isreporter') == '1':
            reporters.add(code)
    if len(names) < 180 or len(reporters) < 180:
        raise ValueError('WITS reporter or partner metadata incomplete')
    availability = {}
    for flow, indicator in FLOWS.items():
        root = ET.fromstring(read_url(
            META + f'dataavailability/country/all/year/all/indicator/{indicator}'))
        latest = {}
        for node in root.iter():
            if local(node.tag) != 'reporter':
                continue
            code = node.get('iso3Code')
            for child in node:
                if local(child.tag) == 'year' and (child.text or '').isdigit():
                    year = int(child.text)
                    if year <= date.today().year:
                        latest[code] = max(latest.get(code, 0), year)
        if len(latest) < 180:
            raise ValueError(f'WITS {flow} availability incomplete')
        availability[flow] = latest
    return names, reporters, availability


def fetch_partners(reporter, flow, year, names):
    indicator = FLOWS[flow]
    url = (f'{API}reporter/{reporter.lower()}/year/{year}/partner/all/'
           f'product/Total/indicator/{indicator}')
    root = ET.fromstring(read_url(url))
    if local(root.tag) != 'StructureSpecificData':
        raise ValueError('Unexpected WITS response type')
    world_total = None
    world_status = ''
    world_notes = {}
    partners = []
    seen = set()
    for series in root.iter():
        if local(series.tag) != 'Series':
            continue
        dims = series.attrib
        if (dims.get('FREQ') != 'A' or dims.get('REPORTER') != reporter
                or dims.get('INDICATOR') != indicator
                or dims.get('PRODUCTCODE', '').lower() != 'total'):
            raise ValueError('Unexpected WITS series dimensions')
        code = dims.get('PARTNER')
        if code in seen:
            raise ValueError(f'Duplicate partner {code}')
        seen.add(code)
        observations = [item for item in series if local(item.tag) == 'Obs']
        if len(observations) != 1:
            raise ValueError(f'Expected one observation for {reporter} {code} {year}')
        obs = observations[0]
        if obs.get('TIME_PERIOD') != str(year) or obs.get('DATASOURCE') != 'WITS-CMT':
            raise ValueError('Unexpected WITS period or source')
        raw = obs.get('OBS_VALUE', '')
        value = float(raw) if raw else None
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError('Invalid merchandise trade value')
        if code == 'WLD':
            world_total = value
            world_status = obs.get('OBS_STATUS', '')
            world_notes = {key: text for key, text in obs.attrib.items()
                           if key not in {'TIME_PERIOD', 'OBS_VALUE', 'DATASOURCE', 'OBS_STATUS'}}
        elif code in names and code not in UNIDENTIFIED_PARTNERS | {reporter} and value is not None:
            notes = {key: value for key, value in obs.attrib.items()
                     if key not in {'TIME_PERIOD', 'OBS_VALUE', 'DATASOURCE', 'OBS_STATUS'}}
            partners.append({'code': code, 'name': names[code], 'value': value,
                             'status': obs.get('OBS_STATUS', ''), 'notes': notes})
    if world_total is None or world_total <= 0 or len(partners) < 1:
        raise ValueError('Missing WITS world total or identified partners')
    partners.sort(key=lambda row: (-row['value'], row['code']))
    if partners[0]['value'] > world_total * (1 + 1e-8):
        raise ValueError('Partner value exceeds official world total')
    snapshot = {'status': 'available', 'period': str(year), 'worldTotal': world_total,
                'worldStatus': world_status, 'worldNotes': world_notes,
                'reportedPartnerCount': len(partners), 'partners': partners[:10],
                'sourceUrl': url, 'checkedAt': date.today().isoformat()}
    return snapshot, {item['code'] for item in partners}


def merge_prior(prior, current, all_codes):
    if prior and prior.get('status') == 'available':
        if current['period'] < prior['period']:
            raise ValueError('WITS latest year regressed')
        if current['period'] == prior['period'] and any(
                row['code'] not in all_codes for row in prior['partners']):
            raise ValueError('Previously published partner disappeared')
        if {k: v for k, v in current.items() if k != 'checkedAt'} == {
                k: v for k, v in prior.items() if k != 'checkedAt'}:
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
    names, reporters, availability = source_metadata()
    continents = {item['continent'] for item in economies}
    old = {continent: read_existing(continent) for continent in continents}
    current = {continent: {} for continent in continents}
    jobs = []
    for item in economies:
        code, continent = item['code'], item['continent']
        reporter = ALIASES.get(code, code)
        profile = {'reporter': reporter, 'exports': None, 'imports': None}
        current[continent][code] = profile
        for flow in FLOWS:
            prior = old[continent].get(code, {}).get(flow)
            if reporter not in reporters:
                profile[flow] = {'status': 'not-reporter'}
            elif reporter not in availability[flow]:
                profile[flow] = {'status': 'no-data'}
            else:
                jobs.append((code, continent, reporter, flow, availability[flow][reporter], prior))

    def run(job):
        code, continent, reporter, flow, year, prior = job
        try:
            item, all_codes = fetch_partners(reporter, flow, year, names)
            return job, merge_prior(prior, item, all_codes), None
        except Exception as error:
            return job, prior or {'status': 'source-unverified'}, str(error)

    errors = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for job, item, error in executor.map(run, jobs):
            code, continent, _, flow, _, _ = job
            current[continent][code][flow] = item
            if error:
                errors.append(f'{code}:{flow}: {error}')
            else:
                print(f'{code} {flow}: {item["period"]} {len(item["partners"])} top partners', flush=True)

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
        print(f'WITS global trade refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
