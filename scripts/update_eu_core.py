"""Refresh EU27 population and economic indicators from Eurostat JSON-stat."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date
from io import StringIO
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/eu-core-snapshot.js'
PREFIX = 'export const euCore = '
BASE = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'

# Each series is an explicitly filtered official measure; comparisons use their own period.
SPECS = []
def add(key, topic, label, dataset, frequency, display_unit, description, **filters):
    SPECS.append(dict(id=key, topic=topic, label=label, dataset=dataset, frequency=frequency,
                      unit=display_unit, description=description, filters=filters))

for key, label, sex in [('population','總人口','T'),('male','男性人口','M'),('female','女性人口','F')]:
    add(key,'population',label,'demo_pjan','A','人','每年 1 月 1 日常住人口，歐盟固定 27 國範圍；數據可能為估計或暫定。',unit='NR',age='TOTAL',sex=sex)
for key, label, age in [('young','0 至 14 歲人口','Y_LT15'),('working','15 至 64 歲人口','Y15-64'),('elderly','65 歲或以上人口','Y_GE65')]:
    add(key,'population',label,'demo_pjanbroad','A','人','每年 1 月 1 日的人口年齡組；15 至 64 歲不等同實際勞動人口。',unit='NR',age=age,sex='T')
add('gdp','output','現價 GDP','nama_10_gdp','A','百萬歐元','按市場價格計算，未扣除物價變化。',unit='CP_MEUR',na_item='B1GQ')
add('growth','output','年度實質 GDP 增長','nama_10_gdp','A','%','官方鏈式實質 GDP 與上一年度比較，並非現價金額變動。',unit='CLV_PCH_PRE',na_item='B1GQ')
add('quarter-growth','output','季度實質 GDP 增長','namq_10_gdp','Q','%','季節及日曆調整後與上一季比較，不是按年或年率化增長。',unit='CLV_PCH_PRE',s_adj='SCA',na_item='B1GQ')
add('consumption','output','住戶及非牟利機構最終消費','nama_10_gdp','A','百萬歐元','國民帳戶現價金額，涵蓋住戶及服務住戶的非牟利機構；不是住戶個人收入。',unit='CP_MEUR',na_item='P31_S14_S15')
for key,label,coicop in [('hicp','整體物價','TOTAL'),('core','不含能源、食品、酒精及煙草','TOT_X_NRG_FOOD'),('food','食品及非酒精飲品','CP01'),('housing','住房、水電及燃料','CP04'),('medical','醫療保健','CP06'),('transport','交通','CP07'),('energy','能源','NRG')]:
    add(key,'prices',label,'prc_hicp_minr','M','%','調和消費物價指數官方按年變動，與去年同月相比；採 ECOICOP 第 2 版，分項不能直接相加。',unit='RCH_A',coicop18=coicop)
for key,label,sex,age in [('unemployment','整體失業率','T','TOTAL'),('unemployment-male','男性失業率','M','TOTAL'),('unemployment-female','女性失業率','F','TOTAL'),('unemployment-youth','25 歲以下失業率','T','Y_LT25')]:
    add(key,'labour',label,'une_rt_m','M','%','季節調整；失業人口佔同組勞動人口的比例，青年失業率不是佔全部青年的比例。',s_adj='SA',age=age,unit='PC_ACT',sex=sex)
add('earnings','labour','平均工資情境的年度總薪酬','earn_nt_net','A','歐元／年','以無子女單身人士、收入為平均工資 100% 的官方標準情境計算，名義稅前工資；不是工資中位數。',currency='EUR',estruct='GRS',ecase='P1_NCH_AW100')
add('income','living','等價可支配收入中位數','ilc_di03','A','購買力標準／年','EU-SILC 調查；按住戶規模調整，購買力標準不是實際歐元收入。',unit='PPS',age='TOTAL',sex='T',statinfo='MED_EI')
add('housing-burden','living','住屋成本過重人口比例','ilc_lvho07a','A','%','住在住房成本超過可支配收入 40% 的住戶的人口比例；住房成本和可支配收入均先扣除住屋津貼。',unit='PC',rskpovth='TOTAL',age='TOTAL',sex='T')
for key,label,ind in [('exports','對非歐盟地區商品出口','MIO_EXP_VAL'),('imports','從非歐盟地區商品進口','MIO_IMP_VAL'),('trade-balance','對非歐盟地區商品貿易差額','MIO_BAL_VAL')]:
    add(key,'trade',label,'ext_lt_maineu','A','百萬歐元','商品貿易只涵蓋歐盟與非歐盟地區；不包括成員國之間貿易或服務。',indic_et=ind,sitc06='TOTAL',partner='EXT_EU27_2020')
add('balance','fiscal','一般政府盈餘或赤字','gov_10dd_edpt1','A','佔 GDP %','一般政府淨借出／借入；負數表示赤字，非歐盟機構預算結餘。',unit='PC_GDP',sector='S13',na_item='B9')
add('debt','fiscal','一般政府總債務','gov_10dd_edpt1','A','佔 GDP %','依馬斯特里赫特定義的合併一般政府總債務，並非淨債務或歐盟機構負債。',unit='PC_GDP',sector='S13',na_item='GD')
for key,label,code in [('ecb-deposit','存款便利利率','DFR'),('ecb-refinancing','主要再融資利率','MRR_FR'),('ecb-lending','邊際借貸利率','MLFR')]:
    add(key,'rates',label,'ECB','B','%（年率）','歐洲央行政策利率，適用歐元區，並非所有歐盟成員。表中日期為生效日期；歐元區組成隨時間改變。',code=code)

TOPICS = [('population','人口'),('output','經濟產出與消費'),('prices','物價'),('labour','就業及工資'),('living','收入及住屋'),('trade','對外貿易'),('fiscal','政府財政'),('rates','歐元區政策利率')]
WINDOWS = {'M':(72,60),'Q':(48,40),'A':(12,10)}
FLAGS = {'b':'時間序列中斷','c':'保密','d':'定義有別','e':'估算','f':'預測','p':'暫定','u':'低可靠度','n':'不顯著','z':'不適用','s':'Eurostat 估計'}

def category_ids(category):
    index = category['index']
    if isinstance(index, list): return index
    if not isinstance(index, dict) or sorted(index.values()) != list(range(len(index))):
        raise ValueError('Unexpected category index')
    return sorted(index, key=index.get)

def cell(obj, pos):
    if isinstance(obj, list): return obj[pos] if pos < len(obj) else None
    if isinstance(obj, dict): return obj.get(str(pos))
    raise ValueError('Unexpected JSON-stat cell collection')

def next_period(period, frequency):
    if frequency == 'A': return str(int(period)+1)
    if frequency == 'Q':
        year, quarter = int(period[:4]), int(period[-1])
        return f'{year+1}-Q1' if quarter == 4 else f'{year}-Q{quarter+1}'
    year, month = int(period[:4]), int(period[5:])
    return f'{year+1}-01' if month == 12 else f'{year}-{month+1:02}'

def fetch(spec):
    request_window, keep = WINDOWS[spec['frequency']]
    params = {'lang':'EN','geo':'EU27_2020','freq':spec['frequency'],**spec['filters'],'lastTimePeriod':request_window}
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
    dims, sizes = data['id'], data['size']
    if len(dims)!=len(sizes) or 'time' not in dims or len(set(dims))!=len(dims): raise ValueError('Invalid dimensions')
    if not (set(params)-{'lang','lastTimePeriod'}).issubset(dims): raise ValueError('Required filter dimension missing')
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
    if not valid: raise ValueError('No published values in retained window')
    latest=valid[-1]
    return {**{k:spec[k] for k in ('id','label','unit','description','dataset','frequency')},
            'geography':'EU27_2020','statName':f'Eurostat {spec["dataset"]}','period':latest['period'],'value':latest['value'],'status':latest['status'],
            'sourceUrl':f'https://ec.europa.eu/eurostat/databrowser/product/view/{spec["dataset"]}',
            'dataUrl':url,'observations':rows}

def fetch_ecb(spec, input_dir):
    code=spec['filters']['code']
    key=f'FM.B.U2.EUR.4F.KR.{code}.LEV'
    url=f'https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.{code}.LEV?format=csvdata&lastNObservations=50'
    if input_dir:
        raw=(input_dir / f'{code}.csv').read_text(encoding='utf-8-sig')
    else:
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers={'User-Agent':'EU-statistics-viewer/1.0'}),timeout=90) as response:
                    if not response.geturl().startswith('https://data-api.ecb.europa.eu/'): raise ValueError('ECB redirected outside official domain')
                    raw=response.read(500_001).decode('utf-8-sig')
                break
            except OSError:
                if attempt == 2: raise
                time.sleep(2 ** attempt)
    if len(raw)>500_000: raise ValueError('ECB response too large')
    records=list(csv.DictReader(StringIO(raw))); rows=[]
    for record in records:
        if record.get('KEY')!=key or record.get('UNIT')!='PCPA' or record.get('REF_AREA')!='U2' or record.get('CURRENCY')!='EUR': raise ValueError('ECB series or unit mismatch')
        period=record.get('TIME_PERIOD','')
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',period): raise ValueError('Invalid ECB effective date')
        effective=date.fromisoformat(period)
        if effective>date.today(): continue
        value=float(record['OBS_VALUE']); flag=record.get('OBS_STATUS','')
        if not math.isfinite(value) or not -20 <= value <= 50 or not flag: raise ValueError('Invalid ECB observation')
        rows.append({'period':period,'value':value,'status':'官方數據（A）' if flag=='A' else f'官方狀態（{flag}）','flag':flag})
    if not rows or [x['period'] for x in rows]!=sorted({x['period'] for x in rows}): raise ValueError('ECB dates missing, duplicated or unordered')
    today=date.today()
    try: cutoff=today.replace(year=today.year-5).isoformat()
    except ValueError: cutoff=today.replace(year=today.year-5,day=28).isoformat()
    first=next((i for i,row in enumerate(rows) if row['period']>=cutoff),len(rows))
    rows=rows[max(0,first-1):]; latest=rows[-1]
    return {**{k:spec[k] for k in ('id','label','unit','description','dataset','frequency')},
            'geography':'Euro area (changing composition)','statName':f'歐洲央行 {key}','period':latest['period'],'value':latest['value'],'status':latest['status'],
            'sourceUrl':'https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html',
            'dataUrl':url,'observations':rows}

def read():
    if not TARGET.exists(): return {'checkedAt':'','topics':[]}
    text=TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Invalid snapshot')
    return json.loads(text[len(PREFIX):-1])

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); parser.add_argument('--ecb-directory',type=Path,help='Read previously downloaded ECB CSV files for manual verification'); args=parser.parse_args()
    old=read(); previous={item['id']:item for topic in old['topics'] for item in topic['items']}
    items=dict(previous); errors=[]
    def safely(spec):
        try: return spec, (fetch_ecb(spec,args.ecb_directory) if spec['dataset']=='ECB' else fetch(spec)), None
        except Exception as error: return spec, None, str(error)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for spec,item,error in pool.map(safely,SPECS):
            before=previous.get(spec['id'])
            if not error and before and (item['dataset']!=before['dataset'] or item['period']<before['period']):
                error='Source changed or latest value regressed'
            if error: errors.append(spec['id']); print(spec['id'],error,file=sys.stderr)
            else: items[spec['id']]=item; print(spec['id'],item['period'],item['value'])
    if any(spec['id'] not in items for spec in SPECS): raise ValueError('Snapshot requires every configured series')
    topics=[{'id':key,'label':label,'items':[items[s['id']] for s in SPECS if s['topic']==key and s['id'] in items]} for key,label in TOPICS]
    changed=topics!=old['topics']
    if changed and args.write: TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed} written={changed and args.write} errors={len(errors)}')
    return int(bool(errors))

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print('EU source refresh failed:',error,file=sys.stderr); sys.exit(1)
