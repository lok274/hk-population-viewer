"""Refresh WITS merchandise trade breakdowns for Southeast Asia."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/southeast-asia-trade-snapshot.js'
PREFIX = 'export const southeastAsiaTrade = '
COUNTRIES = {'BN':'BRN','KH':'KHM','ID':'IDN','LA':'LAO','MY':'MYS','MM':'MMR','PH':'PHL','SG':'SGP','TH':'THA','TL':'TMP','VN':'VNM'}
UNIDENTIFIED_PARTNERS = {'BUN', 'OAS', 'UNS'}  # Bunkers, Other Asia (nes), Unspecified.
PRODUCTS = {
    '01-05_Animal':'動物及動物產品', '06-15_Vegetable':'植物產品', '16-24_FoodProd':'加工食品、飲品及煙草',
    '25-26_Minerals':'礦物', '27-27_Fuels':'燃料', '28-38_Chemicals':'化學品',
    '39-40_PlastiRub':'塑料及橡膠', '41-43_HidesSkin':'皮革及毛皮', '44-49_Wood':'木材及紙製品',
    '50-63_TextCloth':'紡織品及服裝', '64-67_Footwear':'鞋類', '68-71_StoneGlas':'石料、玻璃及珠寶',
    '72-83_Metals':'金屬', '84-85_MachElec':'機械及電子產品', '86-89_Transport':'運輸設備', '90-99_Miscellan':'其他製成品',
}
META = 'https://wits.worldbank.org/API/V1/wits/datasource/tradestats-trade/'
API = 'https://wits.worldbank.org/API/V1/SDMX/V21/datasource/tradestats-trade/'


def read_url(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0', 'Accept':'application/xml'}), timeout=90) as response:
                return response.read()
        except HTTPError as error:
            if error.code == 404 or attempt == 2:
                raise
            time.sleep(2 ** attempt)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def local(tag):
    return tag.rsplit('}', 1)[-1]


def metadata():
    root = ET.fromstring(read_url(META + 'country/ALL'))
    countries = {}
    reporters = set()
    for element in root.iter():
        if local(element.tag) != 'country' or element.get('isgroup') != 'No':
            continue
        child = {local(c.tag): c.text for c in element}
        if child.get('iso3Code') and element.get('isreporter') == '1':
            reporters.add(child['iso3Code'])
        if child.get('iso3Code') and child.get('name') and element.get('ispartner') == '1':
            countries[child['iso3Code']] = child['name']
    if len(countries) < 180 or not set(COUNTRIES.values()).issubset(reporters):
        raise ValueError('WITS partner metadata or reporter identity incomplete')
    root = ET.fromstring(read_url(META + 'product/all'))
    products = {e.get('productcode') for e in root.iter() if local(e.tag) == 'product' and e.get('nomenclaturecode') == 'H0' and e.get('grouptype') == 'Sector'}
    if not set(PRODUCTS).issubset(products):
        raise ValueError('WITS product classification changed')
    return countries


def share(numerator, total):
    if total is None or total <= 0:
        return None
    if numerator > total and not math.isclose(numerator, total, rel_tol=1e-9, abs_tol=1e-6):
        return None
    return min(100, numerator / total * 100)


def regional_exports(reporter, items, world_totals):
    regional_partners = set(COUNTRIES.values()) - {reporter}
    excluded_partners = UNIDENTIFIED_PARTNERS | {reporter}
    observations = []
    for index, world in enumerate(world_totals):
        reported = [(item['code'], item['values'][index]['value']) for item in items if item['code'] not in excluded_partners]
        reported = [(code, value) for code, value in reported if value is not None]
        regional_values = [value for code, value in reported if code in regional_partners]
        top_three = sorted(reported, key=lambda item: item[1], reverse=True)[:3]
        total = world['value']
        regional_share = share(math.fsum(regional_values), total) if regional_values else None
        top_three_share = share(math.fsum(value for _, value in top_three), total) if len(top_three) == 3 else None
        observations.append({
            'period': world['period'],
            'worldTotal': total,
            'regionalShare': regional_share if len(regional_values) == len(regional_partners) else None,
            'reportedRegionalShare': regional_share,
            'regionalPartnerCount': len(regional_values),
            'top3Share': top_three_share,
            'top3PartnerCodes': [code for code, _ in top_three] if top_three_share is not None else [],
        })
    return observations


def fetch(country, reporter, flow, category, country_names):
    indicator = 'XPRT-TRD-VL' if flow == 'exports' else 'MPRT-TRD-VL'
    selection = 'partner/wld/product/all' if category == 'products' else 'partner/all/product/Total'
    url = f'{API}reporter/{reporter.lower()}/year/all/{selection}/indicator/{indicator}'
    root = ET.fromstring(read_url(url))
    if local(root.tag) != 'StructureSpecificData' or not any(local(e.tag) == 'DataSet' for e in root.iter()):
        raise ValueError(f'Unexpected WITS response: {country} {flow} {category}')
    points = {}
    for series in root.iter():
        if local(series.tag) != 'Series':
            continue
        a = series.attrib
        if a.get('FREQ') != 'A' or a.get('REPORTER') != reporter or a.get('INDICATOR') != indicator:
            raise ValueError('Unexpected WITS series dimensions')
        if category == 'products':
            if a.get('PARTNER') != 'WLD':
                raise ValueError('Unexpected WITS product partner')
            code = a.get('PRODUCTCODE')
            if code not in PRODUCTS:
                continue
            label = PRODUCTS[code]
        else:
            if a.get('PRODUCTCODE', '').lower() != 'total':
                raise ValueError('Unexpected WITS partner product')
            code = a.get('PARTNER')
            if flow == 'exports' and code == 'WLD':
                label = 'World'
            elif code in country_names:
                label = country_names[code]
            else:
                continue
        group = points.setdefault(code, {'code':code, 'label':label, 'values':{}})
        for obs in series:
            if local(obs.tag) != 'Obs':
                continue
            period = obs.get('TIME_PERIOD', '')
            if not re.fullmatch(r'\d{4}', period) or int(period) > date.today().year:
                raise ValueError(f'Unexpected WITS period: {period}')
            raw = obs.get('OBS_VALUE', '')
            value = float(raw) if raw else None
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError('Invalid WITS merchandise value')
            if period in group['values']:
                raise ValueError(f'Duplicate WITS year {period}')
            if obs.get('DATASOURCE') != 'WITS-CMT':
                raise ValueError('Unexpected WITS data source')
            notes = {k:v for k,v in obs.attrib.items() if k not in {'TIME_PERIOD','OBS_VALUE','DATASOURCE','OBS_STATUS'}}
            group['values'][period] = {'period':period, 'value':value, 'status':obs.get('OBS_STATUS',''), 'notes':notes}
    world = points.pop('WLD', None)
    years = [int(year) for group in points.values() for year, row in group['values'].items() if row['value'] is not None]
    if not years:
        raise ValueError('No verifiable WITS observations for this request')
    latest = max(years)
    periods = [str(year) for year in range(latest-9, latest+1)]

    def window(values):
        return [values.get(period, {'period':period,'value':None,'status':'','notes':{}}) for period in periods]

    result = []
    for code, group in sorted(points.items()):
        values = window(group['values'])
        if any(row['value'] is not None for row in values):
            result.append({'code':code, 'label':group['label'], 'values':values})
    if not result:
        raise ValueError('No WITS observations in the retained window')
    snapshot = {'status':'available', 'sourceUrl':url, 'items':result}
    if category == 'partners' and flow == 'exports':
        world_totals = window(world['values'] if world else {})
        if not any(row['value'] is not None for row in world_totals):
            raise ValueError('No WITS world export totals in the retained window')
        snapshot['worldTotals'] = world_totals
        snapshot['regional'] = regional_exports(reporter, result, world_totals)
    return snapshot


def read_snapshot():
    if not TARGET.exists():
        return {'checkedAt':'', 'data':{}}
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Invalid WITS snapshot format')
    data = json.loads(raw[len(PREFIX):-1])
    if not isinstance(data.get('data'), dict):
        raise ValueError('Invalid WITS snapshot')
    return data


def safe_replace(old, new):
    if not old or not old.get('items'):
        return True
    current = {item['code']: item for item in new['items']}
    if not current:
        return False
    first_period = min(row['period'] for item in new['items'] for row in item['values'])
    old_world = old.get('worldTotals', [])
    if old_world and not values_survive(old_world, new.get('worldTotals', [])):
        return False
    for item in old['items']:
        newer = current.get(item['code'])
        last_value = max((row['period'] for row in item['values'] if row['value'] is not None), default='')
        if not newer and last_value and last_value < first_period:
            continue
        if not newer or not values_survive(item['values'], newer['values']):
            return False
    return True


def values_survive(old, new):
    if not new or new[-1]['period'] < old[-1]['period']:
        return False
    values = {row['period']: row['value'] for row in new}
    return all(row['value'] is None or row['period'] not in values or values[row['period']] is not None for row in old)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = read_snapshot()
    previous = old['data']
    names = metadata()
    jobs = [(country, reporter, flow, category) for country, reporter in COUNTRIES.items() for flow in ('exports','imports') for category in ('products','partners')]
    def run(job):
        try:
            return job, fetch(*job, names), None
        except Exception as error:
            return job, None, str(error)
    result = {country:{flow:{} for flow in ('exports','imports')} for country in COUNTRIES}
    errors = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        for (country, reporter, flow, category), item, error in executor.map(run, jobs):
            before = previous.get(country, {}).get(flow, {}).get(category)
            if error or (before and not safe_replace(before, item)):
                errors.append(f'{country}:{flow}:{category}')
                print(f'{errors[-1]}: {error or "data disappeared; retaining prior series"}', file=sys.stderr)
                if before is None:
                    indicator = 'XPRT-TRD-VL' if flow == 'exports' else 'MPRT-TRD-VL'
                    selection = 'partner/wld/product/all' if category == 'products' else 'partner/all/product/Total'
                    url = f'{API}reporter/{reporter.lower()}/year/all/{selection}/indicator/{indicator}'
                    item = {'status':'source-unverified', 'sourceUrl':url, 'items':[]}
                else:
                    item = before
            result[country][flow][category] = item
            print(f'{country} {flow} {category}: {len(item["items"])} categories')
    changed = result != previous
    if args.write and changed:
        TARGET.write_text(PREFIX + json.dumps({'checkedAt':date.today().isoformat(), 'data':result},ensure_ascii=False,separators=(',',':')) + ';\n',encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'WITS refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
