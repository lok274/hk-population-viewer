"""Refresh EU27 annual industry accounts from Eurostat."""
import argparse
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/eu-industry-snapshot.js'
PREFIX = 'export const euIndustry = '
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
INDUSTRIES = {'A':'農業、林業及漁業','B-E':'工業（不含建造）','C':'其中：製造業','F':'建造業','G-I':'貿易、運輸、住宿及餐飲','J':'資訊及通訊','K':'金融及保險','L':'房地產','M_N':'專業及行政支援服務','O-Q':'公共行政、教育及醫療社會服務','R-U':'藝術、娛樂及其他服務'}
METRICS = {
    'output': ('nama_10_a10', 'B1G', 'CP_MEUR', '現價增加值', '百萬歐元'),
    'growth': ('nama_10_a10', 'B1G', 'CLV_PCH_PRE', '實質增加值按年變化', '%'),
    'employment': ('nama_10_a10_e', 'EMP_DC', 'THS_PER', '就業人數', '千人'),
    'wages': ('nama_10_a10', 'D11', 'CP_MEUR', '僱員工資及薪金總額', '百萬歐元'),
}


def fetch(metric, spec):
    dataset, item, unit, label, display_unit = spec
    params = {'lang':'EN','geo':'EU27_2020','freq':'A','na_item':item,'unit':unit,'sinceTimePeriod':str(date.today().year - 12)}
    url = API + dataset + '?' + urlencode(params)
    with urlopen(Request(url, headers={'User-Agent':'EU-industry-viewer/1.0'}), timeout=120) as response:
        if response.geturl().split('/')[2] != 'ec.europa.eu':
            raise ValueError('Unexpected redirect')
        result = json.load(response)
    ids, sizes, dims = result['id'], result['size'], result['dimension']
    if set(ids) != {'freq','unit','nace_r2','na_item','geo','time'} or len(ids) != len(sizes):
        raise ValueError('Unexpected data dimensions')
    indices = {k:dims[k]['category']['index'] for k in ids}
    for key, expected in [('freq','A'),('unit',unit),('na_item',item),('geo','EU27_2020')]:
        if set(indices[key]) != {expected}:
            raise ValueError(f'Unexpected {key}')
    if not set(INDUSTRIES).issubset(indices['nace_r2']):
        raise ValueError('Industry classification changed')
    periods = sorted(y for y in indices['time'] if re.fullmatch(r'\d{4}',y) and int(y) <= date.today().year)
    values = result.get('value', {})
    statuses = result.get('status', {})
    def cell(code, period):
        if period not in indices['time']:
            return {'value':None,'status':''}
        offset = 0
        for dim, size in zip(ids, sizes):
            category = {'freq':'A','unit':unit,'nace_r2':code,'na_item':item,'geo':'EU27_2020','time':period}[dim]
            offset = offset * size + indices[dim][category]
        key = str(offset)
        value = values.get(key) if isinstance(values,dict) else values[offset]
        flag = statuses.get(key, '') if isinstance(statuses,dict) else (statuses[offset] or '')
        if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value)):
            raise ValueError('Invalid number')
        if value is not None and metric != 'growth' and value < 0:
            raise ValueError('Unexpected negative value')
        if not isinstance(flag,str):
            raise ValueError('Unexpected status')
        return {'value':value,'status':flag}
    # Retain only published periods; a missing observation within a period remains null.
    published = [p for p in periods if any(cell(code,p)['value'] is not None for code in INDUSTRIES)]
    if not published:
        raise ValueError('No published observations')
    latest = int(published[-1])
    periods = [str(year) for year in range(latest - 9, latest + 1)]
    rows = [{'year':p, 'values':{code:cell(code,p) for code in INDUSTRIES}} for p in periods]
    return {'id':metric,'label':label,'unit':display_unit,'dataset':dataset,'sourceUpdated':result.get('updated',''),'source':f'https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table?lang=en','rows':rows}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args = parser.parse_args()
    if TARGET.exists():
        text = TARGET.read_text(encoding='utf-8').strip()
        if not text.startswith(PREFIX) or not text.endswith(';'):
            raise ValueError('Unexpected snapshot wrapper')
        old = json.loads(text[len(PREFIX):-1])
    else:
        old = {'checkedAt':'','metrics':[]}
    metrics = {m['id']:m for m in old['metrics']}; failures = []
    for metric, spec in METRICS.items():
        try:
            value = fetch(metric,spec)
            if metric in metrics and value['rows'][-1]['year'] < metrics[metric]['rows'][-1]['year']:
                raise ValueError('Latest period moved backwards')
            if metric in metrics:
                for code in INDUSTRIES:
                    old_years = [r['year'] for r in metrics[metric]['rows'] if r['values'][code]['value'] is not None]
                    new_years = [r['year'] for r in value['rows'] if r['values'][code]['value'] is not None]
                    if old_years and (not new_years or new_years[-1] < old_years[-1]):
                        latest_row = next((r for r in value['rows'] if r['year'] == old_years[-1]), None)
                        flag = latest_row['values'][code]['status'] if latest_row else ''
                        if 'c' not in flag:
                            raise ValueError(f'Latest period moved backwards without an official confidentiality flag for {code}')
                if value['rows'] == metrics[metric]['rows'] and 'sourceUpdated' in metrics[metric]:
                    value['sourceUpdated'] = metrics[metric]['sourceUpdated']
            metrics[metric] = value
            print(metric, value['rows'][0]['year'], value['rows'][-1]['year'])
        except Exception as error:
            failures.append(metric); print(metric, str(error), file=sys.stderr)
    if any(metric not in metrics for metric in METRICS):
        raise ValueError('Snapshot requires every configured metric')
    ordered = [metrics[k] for k in METRICS if k in metrics]
    if ordered != old['metrics'] and args.write:
        data = {'checkedAt':date.today().isoformat(),'industries':INDUSTRIES,'metrics':ordered}
        TARGET.write_text(PREFIX + json.dumps(data,ensure_ascii=False,indent=2) + ';\n',encoding='utf-8')
    print(f'changed={ordered != old["metrics"]}; failures={len(failures)}')
    return int(bool(failures))


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as error:
        print('EU industry update failed:',error,file=sys.stderr); sys.exit(1)
