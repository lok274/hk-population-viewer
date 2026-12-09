"""Refresh historical HS6 MFN tariff examples from WITS/UNCTAD TRAINS."""

import argparse
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from update_world_trade_partners import ALIASES, read_catalog


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist/world-trade-tariffs'
PREFIX = 'export const worldTradeTariffs = '
AVAILABILITY = 'https://wits.worldbank.org/API/V1/wits/datasource/trn/dataavailability/'
API = 'https://wits.worldbank.org/API/V1/SDMX/V21/datasource/TRN/'
CONTINENTS = ('africa', 'asia', 'europe', 'north-america', 'south-america', 'oceania')
PRIORITY = ('HKG', 'USA', 'CHN', 'JPN', 'DEU', 'GBR', 'FRA', 'IND', 'KOR', 'SGP',
            'BRA', 'CAN', 'MEX', 'AUS', 'ZAF')
EU_MEMBERS = frozenset('AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA '
                       'LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE'.split())
PRODUCTS = {
    '090111': '未烘焙咖啡', '100630': '精米及半精米', '180100': '可可豆',
    '270900': '原油', '300490': '零售包裝藥物', '740311': '精煉銅陰極',
    '847130': '手提電腦', '854231': '處理器及控制器晶片',
    '854232': '記憶體晶片', '870323': '1.5 至 3 公升汽油私家車',
}


def local(tag):
    return tag.rsplit('}', 1)[-1]


def fetch_xml(url):
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={
                    'User-Agent': 'Mozilla/5.0 (official tariff snapshot)',
                    'Accept': 'application/xml',
            }), timeout=90) as response:
                raw = response.read(8_000_001)
            if len(raw) > 8_000_000:
                raise ValueError('WITS TRAINS response exceeded size limit')
            root = ET.fromstring(raw)
            if local(root.tag) == 'error':
                raise ValueError('WITS TRAINS returned an error document')
            return root
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise ValueError(f'WITS TRAINS HTTP {error.code}') from error
        except (URLError, ET.ParseError) as error:
            if attempt == 3:
                raise ValueError('WITS TRAINS unavailable or invalid XML') from error
        time.sleep(min(30, 3 * 2 ** attempt))
    raise AssertionError('Unreachable')


def availability():
    root = fetch_xml(AVAILABILITY)
    if local(root.tag) != 'datasource':
        raise ValueError('Unexpected WITS TRAINS availability document')
    latest = {}
    for row in root.iter():
        if local(row.tag) != 'reporter' or row.get('isgroup') != 'No':
            continue
        code = row.get('iso3Code')
        fields = {local(child.tag): child for child in row}
        year = fields.get('year')
        nomenclature = fields.get('reporternernomenclature')
        if (not code or year is None or nomenclature is None
                or not (year.text or '').isdigit() or int(year.text) > date.today().year):
            continue
        version = nomenclature.get('reporternernomenclaturecode', '')
        if not re.fullmatch(r'H[0-6]', version):
            continue
        item = {
            'reporterCode': row.get('countrycode'), 'year': int(year.text),
            'classification': version,
            'sourceUpdated': (fields.get('lastupdateddate').text or '')
                             if fields.get('lastupdateddate') is not None else '',
        }
        if not (item['reporterCode'] or '').isdigit():
            raise ValueError('Invalid WITS TRAINS reporter code')
        if code not in latest or item['year'] > latest[code]['year']:
            latest[code] = item
        elif item['year'] == latest[code]['year'] and item != latest[code]:
            raise ValueError(f'Conflicting WITS TRAINS availability: {code}/{year.text}')
    if len(latest) < 170:
        raise ValueError('WITS TRAINS availability unexpectedly sparse')
    return latest


def read_existing(continent):
    path = OUT / f'{continent}.js'
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError(f'Invalid WITS tariff snapshot: {path}')
    return json.loads(raw[len(PREFIX):-1])['countries']


def finite_number(raw):
    if raw in (None, ''):
        return None
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        raise ValueError('Invalid WITS TRAINS rate')
    return value


def fetch_profile(economy, info):
    reporter = info['reporterCode']
    year = info['year']
    url = (f'{API}reporter/{reporter}/partner/000/product/ALL/'
           f'year/{year}/datatype/reported')
    root = fetch_xml(url)
    if local(root.tag) != 'StructureSpecificData':
        raise ValueError('Unexpected WITS TRAINS data document')
    examples = {}
    count = 0
    for series in root.iter():
        if local(series.tag) != 'Series':
            continue
        count += 1
        dimensions = series.attrib
        if (dimensions.get('FREQ') != 'A' or dimensions.get('DATATYPE') != 'Reported'
                or dimensions.get('REPORTER') != reporter
                or dimensions.get('PARTNER') != '000'
                or not re.fullmatch(r'\d{6}', dimensions.get('PRODUCTCODE', ''))):
            raise ValueError('Unexpected WITS TRAINS series dimensions')
        code = dimensions['PRODUCTCODE']
        observations = [child for child in series if local(child.tag) == 'Obs']
        if len(observations) != 1:
            raise ValueError(f'Expected one WITS TRAINS observation for {code}')
        obs = observations[0]
        if (obs.get('TIME_PERIOD') != str(year) or obs.get('TARIFFTYPE') != 'MFN'
                or obs.get('OBS_VALUE_MEASURE') != 'SimpleAverage'
                or obs.get('NOMENCODE') != info['classification']):
            raise ValueError(f'Unexpected WITS TRAINS observation for {code}')
        if code not in PRODUCTS:
            continue
        if code in examples:
            raise ValueError(f'Duplicate WITS TRAINS product: {code}')
        rate = finite_number(obs.get('OBS_VALUE'))
        lines = obs.get('NBR_MFN_LINES', '')
        non_ad_valorem = obs.get('NBR_NA_LINES', '')
        if not lines.isdigit() or not non_ad_valorem.isdigit():
            raise ValueError(f'Invalid WITS TRAINS tariff lines for {code}')
        if int(lines) == 0:
            rate = None
        examples[code] = {
            'code': code, 'labelZh': PRODUCTS[code], 'ratePercent': rate,
            'minPercent': finite_number(obs.get('MIN_RATE')) if int(lines) else None,
            'maxPercent': finite_number(obs.get('MAX_RATE')) if int(lines) else None,
            'adValoremLines': int(lines), 'nonAdValoremLines': int(non_ad_valorem),
        }
    if count < 1000 or not examples:
        raise ValueError(f'Incomplete WITS TRAINS product rates: {economy["code"]}')
    return {
        'status': 'available', 'period': str(year),
        'classification': info['classification'],
        'fingerprint': [year, info['classification'], info['sourceUpdated']],
        'examples': [examples.get(code, {
            'code': code, 'labelZh': label, 'ratePercent': None,
            'minPercent': None, 'maxPercent': None,
            'adValoremLines': 0, 'nonAdValoremLines': 0,
        }) for code, label in PRODUCTS.items()],
        'sourceUrl': url, 'checkedAt': date.today().isoformat(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--max-reporters', type=int, default=20)
    parser.add_argument('--reporter', help='Check one or more comma-separated ISO3 economies')
    args = parser.parse_args()
    if not 1 <= args.max_reporters <= 100:
        parser.error('--max-reporters must be 1–100')
    if args.reporter and not re.fullmatch(r'[A-Za-z]{3}(,[A-Za-z]{3})*', args.reporter):
        parser.error('--reporter must be comma-separated ISO3 codes')
    requested = set(args.reporter.upper().split(',')) if args.reporter else None
    economies = read_catalog()
    source = availability()
    old = {continent: read_existing(continent) for continent in CONTINENTS}
    current = {continent: dict(old[continent]) for continent in CONTINENTS}
    eligible = []
    for economy in economies:
        code, continent = economy['code'], economy['continent']
        if continent not in current:
            continue
        if requested and code not in requested:
            continue
        info = source.get('EUN') if code in EU_MEMBERS else (
            source.get(code) or source.get(ALIASES.get(code, '')))
        if code in EU_MEMBERS and not info:
            raise ValueError('WITS TRAINS European Union customs territory disappeared')
        if info:
            eligible.append((economy, info))
        elif old[continent].get(code, {}).get('status') == 'available':
            raise ValueError(f'Previously available WITS TRAINS reporter disappeared: {code}')
    if len(eligible) < 170 and not args.reporter:
        raise ValueError('Too few WITS TRAINS reporters match the world catalog')
    if not args.reporter:
        changed_or_missing = [pair for pair in eligible if
            old[pair[0]['continent']].get(pair[0]['code'], {}).get('fingerprint') != [
                pair[1]['year'], pair[1]['classification'], pair[1]['sourceUpdated']]]
        if changed_or_missing:
            changed_or_missing.sort(key=lambda pair: (0, PRIORITY.index(pair[0]['code']))
                                    if pair[0]['code'] in PRIORITY else (1, pair[0]['code']))
            eligible = changed_or_missing[:args.max_reporters]
        else:
            eligible.sort(key=lambda pair: pair[0]['code'])
            start = ((date.today().toordinal() - 1) * args.max_reporters) % len(eligible)
            eligible = (eligible + eligible)[start:start + args.max_reporters]
    changed, errors = set(), []
    territory_cache = {}
    for economy, info in eligible:
        code, continent = economy['code'], economy['continent']
        try:
            territory_key = tuple(info[key] for key in ('reporterCode', 'year', 'classification', 'sourceUpdated'))
            if territory_key not in territory_cache:
                territory_cache[territory_key] = fetch_profile(economy, info)
            profile = dict(territory_cache[territory_key])
            profile['customsTerritory'] = 'EUN' if code in EU_MEMBERS else code
            prior = old[continent].get(code)
            if prior and prior.get('period', '0') > profile['period']:
                raise ValueError('WITS TRAINS year regressed')
            prior_data = {key: value for key, value in prior.items() if key != 'checkedAt'} if prior else None
            if prior_data is not None and code not in EU_MEMBERS:
                prior_data.setdefault('customsTerritory', code)
            if prior_data == {
                    key: value for key, value in profile.items() if key != 'checkedAt'}:
                continue
            current[continent][code] = profile
            changed.add(continent)
            print(f'{code}: WITS TRAINS {profile["period"]} MFN examples verified', flush=True)
        except Exception as error:
            errors.append(f'{code}: {error}')
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for continent in changed:
            (OUT / f'{continent}.js').write_text(PREFIX + json.dumps({
                'checkedAt': date.today().isoformat(), 'countries': current[continent],
            }, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n', encoding='utf-8')
    print(f'eligible={len(source)}; checked={len(eligible)}; changed={len(changed)}; failed={len(errors)}')
    for error in errors:
        print(error, file=sys.stderr)
    return bool(errors)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'WITS tariff refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
