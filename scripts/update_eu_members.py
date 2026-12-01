"""Refresh the 27 EU member states' official Eurostat series."""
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

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'eu-members-snapshot.js'
PREFIX = 'export const euMembersSnapshot = '
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
COUNTRIES = {'AT':'奧地利','BE':'比利時','BG':'保加利亞','HR':'克羅地亞','CY':'塞浦路斯','CZ':'捷克','DK':'丹麥','EE':'愛沙尼亞','FI':'芬蘭','FR':'法國','DE':'德國','EL':'希臘','HU':'匈牙利','IE':'愛爾蘭','IT':'意大利','LV':'拉脫維亞','LT':'立陶宛','LU':'盧森堡','MT':'馬耳他','NL':'荷蘭','PL':'波蘭','PT':'葡萄牙','RO':'羅馬尼亞','SK':'斯洛伐克','SI':'斯洛文尼亞','ES':'西班牙','SE':'瑞典'}
# Each request selects one official series, with geography and time as the only axes.
SPECS = [
 ('population','人口','demo_pjan',{'unit':'NR','age':'TOTAL','sex':'T'},'人','每年 1 月 1 日居住人口，按各國統計方法及官方旗標標示。','A'),
 ('gdp','名義 GDP','nama_10_gdp',{'unit':'CP_MEUR','na_item':'B1GQ'},'百萬歐元','曆年現價 GDP；不是實質增長或住戶收入。','A'),
 ('gdp_growth','實質 GDP 按年增長','nama_10_gdp',{'unit':'CLV_PCH_PRE','na_item':'B1GQ'},'%','鏈量實質 GDP 相對上一年的官方變動率。','A'),
 ('unemployment','季調失業率','une_rt_m',{'unit':'PC_ACT','age':'TOTAL','sex':'T','s_adj':'SA'},'%','季節調整；按失業者佔勞動人口的比例計算。','M'),
 ('inflation','消費物價按年變動','prc_hicp_minr',{'unit':'RCH_A','coicop18':'TOTAL'},'%','官方 HICP 相對上年同月的變動率；2025 基期及 ECOICOP v2。','M'),
 ('income','等價可支配收入中位數','ilc_di03',{'unit':'PPS','age':'TOTAL','sex':'T','statinfo':'MED_EI'},'購買力標準／年','EU-SILC 所得按住戶規模及各國物價水平調整；不是名義歐元工資或每戶收入。','A'),
 ('poverty','貧窮或社會排斥風險','ilc_peps01n',{'unit':'PC','age':'TOTAL','sex':'T'},'%','三類風險中至少符合一項的人口比例；不能把互相重疊的分類直接相加。','A'),
 ('education','高等教育程度比例','edat_lfse_03',{'unit':'PC','age':'Y25-64','sex':'T','isced11':'ED5-8'},'%','25 至 64 歲人口達 ISCED 5–8 高等教育程度的比例。','A'),
 ('life','出生時預期壽命','demo_mlexpec',{'unit':'YR','age':'Y_LT1','sex':'T'},'歲','按當年死亡率估算出生時預期壽命，並非個別人士的保證壽命。','A'),
 ('renewable','再生能源佔最終消耗比重','nrg_ind_ren',{'unit':'PC','nrg_bal':'REN'},'%','再生能源佔最終能源消耗總額的比例，不等同再生能源發電比例。','A'),
]


def read_snapshot():
    if not TARGET.exists():
        return {'checkedAt':'', 'series':{}}
    text = TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError('Unexpected snapshot format')
    return json.loads(text[len(PREFIX):-1])


def api_data(code, filters, frequency):
    params = [('lang','EN')] + [('geo',x) for x in COUNTRIES] + list(filters.items()) + [('sinceTimePeriod', str(date.today().year - (6 if frequency == 'M' else 11)))]
    req = Request(API + code + '?' + urlencode(params), headers={'User-Agent':'EU-statistics-viewer/1.0','Accept':'application/json'})
    for attempt in range(3):
        try:
            with urlopen(req, timeout=100) as response:
                if not response.geturl().startswith('https://ec.europa.eu/eurostat/api/'):
                    raise ValueError('Unexpected source redirect')
                return json.load(response)
        except (OSError, ValueError) as error:
            if attempt == 2: raise ValueError(f'{code}: {error}') from error
            time.sleep(2 ** attempt)


def fetch(spec):
    key,label,code,filters,unit,description,frequency = spec
    obj = api_data(code, filters, frequency)
    ids, sizes, dimensions = obj['id'], obj['size'], obj['dimension']
    metadata = obj.get('extension', {})
    structure = metadata.get('datastructure', {})
    updated = obj.get('updated', '')
    version = structure.get('version', '')
    if metadata.get('agencyId') != 'ESTAT' or metadata.get('id','').lower() != code or not re.fullmatch(r'\d+(?:\.\d+)*', version) or not re.match(r'^\d{4}-\d{2}-\d{2}T', updated):
        raise ValueError(f'{key}: invalid source metadata')
    if len(ids) != len(sizes) or set(ids) != set(dimensions) or 'geo' not in ids or 'time' not in ids:
        raise ValueError(f'{key}: invalid dimensions')
    indexes = {name: dimensions[name]['category']['index'] for name in ids}
    if set(indexes['geo']) != set(COUNTRIES):
        raise ValueError(f'{key}: missing or unexpected member codes')
    for dim, expected in {**filters,'freq':frequency}.items():
        if dim not in indexes or set(indexes[dim]) != {expected}:
            raise ValueError(f'{key}: unexpected {dim} dimension')
    for dim in ids:
        if dim not in ('geo','time') and sizes[ids.index(dim)] != 1:
            raise ValueError(f'{key}: multiple series returned')
        if len(indexes[dim]) != sizes[ids.index(dim)] or sorted(indexes[dim].values()) != list(range(sizes[ids.index(dim)])):
            raise ValueError(f'{key}: invalid dimension index')
    periods = sorted(indexes['time'], key=indexes['time'].get)
    pattern = r'\d{4}-(?:0[1-9]|1[0-2])' if frequency == 'M' else r'\d{4}'
    if not periods or any(not re.fullmatch(pattern,p) for p in periods) or periods != sorted(set(periods)):
        raise ValueError(f'{key}: invalid time axis')
    periods = periods[-(60 if frequency == 'M' else 10):]
    size = math.prod(sizes)
    raw = obj.get('value', {})
    flags = obj.get('status', {})
    if not isinstance(raw,dict) or not isinstance(flags,dict): raise ValueError(f'{key}: invalid sparse values or status')
    for index in list(raw) + list(flags):
        if not index.isdigit() or not 0 <= int(index) < size: raise ValueError(f'{key}: invalid cell index')
    rows = {}
    for country in COUNTRIES:
        result=[]
        for period in periods:
            offset=0
            for dim, width in zip(ids,sizes):
                pos=indexes[dim][country] if dim=='geo' else indexes[dim][period] if dim=='time' else 0
                offset=offset*width+pos
            value=raw.get(str(offset))
            if value is not None and (isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value)):
                raise ValueError(f'{key}: invalid value')
            if value is not None and key not in ('inflation','gdp_growth') and value < 0:
                raise ValueError(f'{key}: negative value')
            if value is not None and key in ('unemployment','poverty','education','renewable') and value > 100:
                raise ValueError(f'{key}: invalid percentage')
            flag=flags.get(str(offset),'')
            if not isinstance(flag,str) or len(flag)>20: raise ValueError(f'{key}: invalid status')
            result.append([period,value,flag])
        rows[country]=result
    if not any(row[1] is not None for entries in rows.values() for row in entries):
        raise ValueError(f'{key}: empty dataset')
    return {'id':key,'label':label,'dataset':code,'datasetUpdated':updated,'structureVersion':version,'filters':filters,'unit':unit,'description':description,
            'frequency':frequency,'source':f'https://ec.europa.eu/eurostat/databrowser/product/view/{code}?lang=en',
            'data':rows}


def last_valid(rows):
    return next((row[0] for row in reversed(rows) if row[1] is not None), '')


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
    snapshot=read_snapshot(); old=snapshot['series']; result=dict(old); errors=[]
    for spec in SPECS:
        key=spec[0]
        try:
            item=fetch(spec); previous=old.get(key)
            if previous:
                if previous['dataset'] != item['dataset'] or previous['filters'] != item['filters']:
                    raise ValueError(f'{key}: source definition changed')
                for country in COUNTRIES:
                    if last_valid(item['data'][country]) < last_valid(previous['data'][country]):
                        previous_period=last_valid(previous['data'][country])
                        observation=next((row for row in item['data'][country] if row[0]==previous_period),None)
                        if not observation or observation[1] is not None or 'c' not in observation[2]:
                            errors.append(f'{key}:{country}')
                            print(f'{key}: latest period regressed without confidentiality flag for {country}; retaining previous country data',file=sys.stderr)
                            confidential={row[0]:row for row in item['data'][country] if row[1] is None and 'c' in row[2]}
                            item['data'][country]=[confidential.get(row[0],row) for row in previous['data'][country]]
                if all(previous.get(k) == v for k,v in item.items() if k != 'datasetUpdated'):
                    item = previous
            result[key]=item
            print(f'{key}: {item["data"]["DE"][-1][0]}')
        except Exception as error:
            errors.append(key); print(f'{key}: {error}',file=sys.stderr)
    missing = [spec[0] for spec in SPECS if spec[0] not in result]
    if missing:
        raise ValueError(f'Snapshot requires all configured datasets; missing: {", ".join(missing)}')
    changed = result != old
    if changed and args.write:
        TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'series':result},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as error: print(f'EU member refresh failed: {error}',file=sys.stderr);sys.exit(1)
