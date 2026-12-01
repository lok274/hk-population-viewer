"""Refresh WHO/World Bank health coverage indicators through the UN SDG API."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from update_southeast_asia import COUNTRIES

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/southeast-asia-health-snapshot.js'
PREFIX = 'export const southeastAsiaHealthSnapshot = '
AREAS = {'BN': '96', 'KH': '116', 'ID': '360', 'LA': '418', 'MY': '458', 'MM': '104', 'PH': '608', 'SG': '702', 'TH': '764', 'TL': '626', 'VN': '704'}
API = 'https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?'
METHODS = 'https://www.who.int/data/gho/data/themes/universal-health-coverage'
SPECS = [
    {'id':'uhc-service', 'releaseCode':'SH_ACS_UNHC_25', 'indicator':'3.8.1', 'label':'基本醫療服務覆蓋指數', 'unit':'0–100 指數', 'units':'INDEX',
     'dimensions':{'Reporting Type':'G'}, 'description':'世界衛生組織按 2025 年方法估計的基本醫療服務覆蓋指數；0 至 100，指數不是受保險保障的人口比例。'},
    {'id':'uhc-financial-hardship', 'releaseCode':'SH_OOP_XPD_EARNNET40', 'indicator':'3.8.2', 'label':'自付醫療開支超過可支配預算 40% 的人口', 'unit':'%', 'units':'PERCENT',
     'dimensions':{'Age':'ALLAGE', 'Location':'ALLAREA', 'Sex':'BOTHSEX', 'Reporting Type':'G', 'Quantile':'_T', 'Type_of_household':'_T'},
     'description':'2025 年方法：住戶有自付醫療費且費用超過住戶可支配預算 40% 的人口比例；可支配預算按住戶收入或消費扣除社會貧窮線估算，並非總收入或總支出的 40%。'}
]


def request(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent':'regional-statistics-dashboard/1.0','Accept':'application/json'}), timeout=60) as response:
                return json.load(response)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def fetch(spec):
    records = []
    page = 1
    total = pages = None
    code = spec['releaseCode']
    while True:
        query = [('seriesCode', code)] + [('areaCode', area) for area in AREAS.values()] + [('pageSize','1000'), ('page',str(page))]
        obj = request(API + urlencode(query))
        if not isinstance(obj,dict) or not isinstance(obj.get('data'),list) or obj.get('pageNumber') != page or obj.get('size') != 1000:
            raise ValueError('Unexpected SDG pagination')
        if not isinstance(obj.get('totalElements'),int) or not isinstance(obj.get('totalPages'),int) or obj['totalElements'] <= 0 or obj['totalPages'] <= 0:
            raise ValueError('Invalid SDG total')
        if total is None:
            total, pages = obj['totalElements'], obj['totalPages']
        elif (obj['totalElements'], obj['totalPages']) != (total, pages):
            raise ValueError('SDG data changed during pagination')
        dimensions = obj.get('dimensions')
        attributes = obj.get('attributes')
        if not isinstance(dimensions,list) or {x.get('id') for x in dimensions if isinstance(x,dict)} != set(spec['dimensions']):
            raise ValueError('Unexpected SDG dimensions')
        if not isinstance(attributes,list) or not {'Nature','Units'}.issubset({x.get('id') for x in attributes if isinstance(x,dict)}):
            raise ValueError('Missing SDG attributes')
        records.extend(obj['data'])
        if page == pages:
            break
        if page > pages or page > 100:
            raise ValueError('Invalid SDG page count')
        page += 1
    if len(records) != total:
        raise ValueError('Incomplete SDG data')
    points = {country:{} for country in COUNTRIES}
    area_to_country = {area:country for country,area in AREAS.items()}
    for row in records:
        if not isinstance(row,dict) or row.get('series') != code or row.get('geoAreaCode') not in area_to_country:
            raise ValueError('Unexpected SDG series or area')
        if row.get('indicator') != [spec['indicator']] or not isinstance(row.get('dimensions'),dict) or set(row['dimensions']) != set(spec['dimensions']):
            raise ValueError('Unexpected SDG indicator or dimensions')
        if row['dimensions'] != spec['dimensions']:
            continue
        attr = row.get('attributes')
        if not isinstance(attr,dict) or attr.get('Units') != spec['units'] or attr.get('Nature') not in ('C','CA','E','G','M','N','NA'):
            raise ValueError('Unexpected SDG unit or nature')
        year = row.get('timePeriodStart')
        if isinstance(year,bool) or not isinstance(year,(float,int)) or not float(year).is_integer() or not 1900 <= year <= date.today().year:
            raise ValueError('Unexpected SDG year')
        period = str(int(year))
        try:
            value = float(row['value'])
        except (KeyError, ValueError, TypeError):
            raise ValueError('Invalid SDG value')
        if not math.isfinite(value) or not 0 <= value <= 100 or row.get('valueType') != 'Float':
            raise ValueError('Unexpected SDG value or range')
        source, footnotes = row.get('source'), row.get('footnotes')
        if not isinstance(source,str) or not source.strip() or not isinstance(footnotes,list) or any(not isinstance(note,str) for note in footnotes):
            raise ValueError('Missing SDG observation source or notes')
        country = area_to_country[row['geoAreaCode']]
        if period in points[country]:
            raise ValueError('Duplicate SDG country/year')
        note = '來源：' + source + ('；' + '；'.join(filter(None, footnotes)) if any(footnotes) else '')
        points[country][period] = [period, value, attr['Nature'], note]
    years = [int(year) for observations in points.values() for year in observations]
    if not years:
        raise ValueError('No matching SDG observations')
    latest = max(years)
    periods = [str(year) for year in range(latest-9, latest+1)]
    values = {country:[rows.get(year,[year,None,'','']) for year in periods] for country,rows in points.items()}
    return {'id':spec['id'], 'topic':'health', 'provider':'UNSD', 'seriesCode':code, 'label':spec['label'], 'unit':spec['unit'], 'description':spec['description'],
            'frequency':'A', 'source':METHODS, 'sourceOrganization':'世界衛生組織及世界銀行；聯合國 SDG 資料庫',
            'sourceNote':'UN SDG ' + spec['indicator'] + '，採 2025 年修訂方法；每筆數據原始來源及註記列於數據表。', 'data':values}


def read_snapshot():
    if not TARGET.exists():
        return {'checkedAt':'','countries':COUNTRIES,'series':{}}
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Invalid health snapshot')
    obj = json.loads(raw[len(PREFIX):-1])
    if obj.get('countries') != COUNTRIES or not isinstance(obj.get('series'),dict):
        raise ValueError('Invalid health snapshot geography')
    return obj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    old = read_snapshot()['series']
    result = dict(old)
    errors = []
    for spec in SPECS:
        key = spec['id']
        try:
            item = fetch(spec)
            before = old.get(key)
            if before:
                if before.get('seriesCode', before.get('releaseCode')) != item['seriesCode']:
                    raise ValueError('Indicator series changed')
                if max(row[0] for rows in item['data'].values() for row in rows) < max(row[0] for rows in before['data'].values() for row in rows):
                    raise ValueError('Observation window regressed')
                for country in COUNTRIES:
                    new = {row[0]:row for row in item['data'][country]}
                    if any(row[1] is not None and row[0] in new and new[row[0]][1] is None for row in before['data'][country]):
                        raise ValueError(country + ' previously published value disappeared')
            result[key] = item
            print(f"{key}: {sum(any(row[1] is not None for row in rows) for rows in item['data'].values())}/11 countries")
        except Exception as error:
            errors.append(key)
            print(f'{key}: {error}', file=sys.stderr)
    missing = [spec['id'] for spec in SPECS if spec['id'] not in result]
    if missing:
        raise ValueError('Missing configured SDG indicators: ' + ', '.join(missing))
    result = {spec['id']:result[spec['id']] for spec in SPECS}
    changed = result != old
    if changed and args.write:
        TARGET.write_text(PREFIX + json.dumps({'checkedAt':date.today().isoformat(), 'countries':COUNTRIES, 'series':result}, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'Southeast Asia health refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
