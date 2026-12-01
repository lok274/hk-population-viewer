"""Refresh fixed-composition EA21 indicators from the official Eurostat API."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from update_eu_core import category_ids, cell, next_period, WINDOWS, FLAGS, SPECS as EU_CORE
from update_eu_society import SERIES as EU_SOCIETY
from update_eu_industry import INDUSTRIES

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/euro-area-snapshot.js'
PREFIX = 'export const euroArea = '
BASE = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
CORE_IDS = {'population','male','female','young','working','elderly','gdp','growth','quarter-growth','consumption','hicp','core','food','housing','medical','transport','energy','unemployment','unemployment-male','unemployment-female','unemployment-youth','earnings','income','housing-burden','balance','debt'}
SOCIAL_IDS = {'gini','poverty','overcrowding','tertiary-attain','life','life-female','life-male','unmet-medical','benefits','old-benefits','family-benefits','rd','rd-business','rd-higher'}
TOPICS = [('population','人口'),('output','經濟產出與消費'),('prices','物價'),('labour','就業及工資'),('living','收入及住屋'),('fiscal','政府財政'),('education','教育'),('health','健康'),('security','社會保障'),('technology','科研'),('industry','行業')]
SPECS = [{**s, 'description':s['description'].replace('歐盟固定 27 國範圍','固定 21 國範圍')} for s in EU_CORE if s['id'] in CORE_IDS]
for ident, topic, label, dataset, filters, unit, description in EU_SOCIETY:
    if ident in SOCIAL_IDS:
        if topic == 'living': topic = 'living'
        dims=dict(filters); frequency=dims.pop('freq')
        SPECS.append(dict(id=ident,topic=topic,label=label,dataset=dataset,frequency=frequency,unit=unit,description=description,filters=dims))
if {s['id'] for s in SPECS} != CORE_IDS | SOCIAL_IDS:
    raise ValueError('Configured Eurostat series are missing from the maintained EU definitions')
for code,label in INDUSTRIES.items():
    for kind,dataset,item,unit,display,description in [
        ('output','nama_10_a10','B1G','CP_MEUR','百萬歐元','現價行業增加值；製造業屬工業子項，不應重複相加。'),
        ('growth','nama_10_a10','B1G','CLV_PCH_PRE','%','官方鏈式數量按年變動；並非名義產值或營業額。'),
        ('employment','nama_10_a10_e','EMP_DC','THS_PER','千人','國內就業人數，包括僱員和自僱；製造業是工業子項。')]:
        SPECS.append(dict(id=f'industry-{kind}-{code}',topic='industry',label=f'{label}：{dict(output="現價增加值",growth="實質增長",employment="就業人數")[kind]}',dataset=dataset,frequency='A',unit=display,description=description,filters={'unit':unit,'na_item':item,'nace_r2':code}))

def fetch(spec):
    request_window, keep = WINDOWS[spec['frequency']]
    params = {'lang':'EN','geo':'EA21','freq':spec['frequency'],**spec['filters'],'lastTimePeriod':request_window}
    url = BASE + spec['dataset'] + '?' + urlencode(params)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent':'EU-statistics-viewer/1.0'}),timeout=90) as response:
                if not response.geturl().startswith(BASE): raise ValueError('Unexpected redirect')
                data=json.load(response)
            break
        except (OSError, ValueError) as error:
            if attempt == 2: raise ValueError(f'{spec["id"]}: {error}') from error
            time.sleep(2 ** attempt)
    metadata = data.get('extension', {})
    if metadata.get('agencyId') != 'ESTAT' or metadata.get('id','').lower() != spec['dataset']:
        raise ValueError('Unexpected official source identity')
    dims, sizes = data['id'], data['size']
    if len(dims)!=len(sizes) or 'time' not in dims or len(set(dims))!=len(dims): raise ValueError('Invalid dimensions')
    if set(dims) != (set(params)-{'lang','lastTimePeriod'}) | {'time'}: raise ValueError('Unexpected filter dimensions')
    time_pos=dims.index('time')
    for dimension,size in zip(dims,sizes):
        category=data['dimension'][dimension]['category']
        ids=category_ids(category)
        if len(ids)!=size: raise ValueError('Dimension size mismatch')
        if dimension!='time' and (size!=1 or dimension in params and ids[0]!=params[dimension]):
            raise ValueError(f'Unexpected dimension {dimension}')
    periods=category_ids(data['dimension']['time']['category'])
    pattern={'M':r'\d{4}-(0[1-9]|1[0-2])','Q':r'\d{4}-Q[1-4]','A':r'\d{4}'}[spec['frequency']]
    if not periods or any(not re.fullmatch(pattern,x) for x in periods) or periods!=sorted(set(periods)):
        raise ValueError('Unexpected or unordered periods')
    value_store=data.get('value',{}); status_store=data.get('status',{})
    stride=math.prod(sizes[time_pos+1:])
    rows=[]
    for i,period in enumerate(periods):
        index=i*stride
        value=cell(value_store,index); flag=cell(status_store,index) or ''
        if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value)):
            raise ValueError('Invalid numeric value')
        if not isinstance(flag,str): raise ValueError('Invalid official status')
        flag_text='、'.join(FLAGS.get(x,x) for x in flag) + f'（{flag}）' if flag else ''
        status=('缺數' + ('：'+flag_text if flag_text else '')) if value is None else (flag_text or '官方數據')
        rows.append({'period':period,'value':value,'status':status,'flag':flag})
    by_period={row['period']:row for row in rows}
    period=periods[0]; rows=[]
    while period <= periods[-1]:
        rows.append(by_period.get(period, {'period':period,'value':None,'status':'缺數','flag':''}))
        period=next_period(period,spec['frequency'])
    rows=rows[-keep:]
    valid=[row for row in rows if row['value'] is not None]
    if not valid:
        confidential=[row for row in rows if 'c' in row['flag']]
        if not confidential: raise ValueError('No published values in retained window')
        latest=confidential[-1]
    else:
        latest=valid[-1]
    return {**{k:spec[k] for k in ('id','label','unit','description','dataset','frequency')},
            'geography':'EA21','statName':f'Eurostat {spec["dataset"]}','period':latest['period'],'value':latest['value'],'status':latest['status'],
            'sourceUrl':f'https://ec.europa.eu/eurostat/databrowser/product/view/{spec["dataset"]}',
            'dataUrl':url,'observations':rows}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
    if TARGET.exists():
        text=TARGET.read_text(encoding='utf-8').strip()
        if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Invalid snapshot wrapper')
        old=json.loads(text[len(PREFIX):-1])
    else:
        old={'checkedAt':'','topics':[]}
    previous={item['id']:item for topic in old['topics'] for item in topic['items']}
    items=dict(previous); errors=[]
    def safely(spec):
        try: return spec, fetch(spec), None
        except Exception as error: return spec, None, str(error)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for spec,item,error in pool.map(safely,SPECS):
            prior=previous.get(spec['id'])
            if not error and prior and item['dataset']!=prior['dataset']:
                error='Source changed'
            if not error and prior and item['period']<prior['period']:
                old_latest=next((row for row in item['observations'] if row['period']==prior['period']),None)
                if not old_latest or old_latest['value'] is not None or 'c' not in old_latest['flag']:
                    confidential={row['period']:row for row in item['observations'] if row['value'] is None and 'c' in row['flag']}
                    retained={**prior,'observations':[confidential.get(row['period'],row) for row in prior['observations']]}
                    valid=[row for row in retained['observations'] if row['value'] is not None]
                    if valid:
                        retained.update({key:valid[-1][key] for key in ('period','value','status')})
                    else:
                        retained.update({key:retained['observations'][-1][key] for key in ('period','value','status')})
                    items[spec['id']]=retained
                    error='Latest period regressed without an official confidentiality flag'
            if error:
                errors.append(spec['id']); print(spec['id'],error,file=sys.stderr)
            else:
                items[spec['id']]=item; print(spec['id'],item['period'],item['value'])
    if any(spec['id'] not in items for spec in SPECS): raise ValueError('Snapshot requires every configured series')
    topics=[{'id':key,'label':label,'items':[items[s['id']] for s in SPECS if s['topic']==key]} for key,label in TOPICS]
    changed=topics!=old['topics']
    if changed and args.write:
        TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; errors={len(errors)}')
    return int(bool(errors))

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print('Euro area update failed:',error,file=sys.stderr); sys.exit(1)
