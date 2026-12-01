"""Refresh EU social and environmental statistics from Eurostat."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist' / 'eu-society-snapshot.js'
PREFIX = 'export const euSociety = '
API = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'

# id, topic, label, dataset, dimensions, unit, description
SERIES = [
 ('income','living','等價可支配收入中位數','ilc_di03',{'freq':'A','age':'TOTAL','sex':'T','statinfo':'MED_EI','unit':'PPS'},'購買力標準／人／年','按住戶規模調整的收入中位數；購買力標準是用以消除各地價格差異的共同單位，不是實際領取歐元。'),
 ('gini','living','收入堅尼系數','ilc_di12',{'freq':'A','age':'TOTAL','statinfo':'GINI_HND'},'0–100','等價可支配收入分布；0 表示完全平均，100 表示最不平均。'),
 ('poverty','living','貧窮或社會排斥風險','ilc_peps01n',{'freq':'A','unit':'PC','age':'TOTAL','sex':'T'},'%','包括處於貧窮風險、嚴重物質及社會匱乏或低工作強度住戶的人；重疊者只計一次，並非單純貧窮率。'),
 ('overcrowding','living','擠迫居住人口比例','ilc_lvho05a',{'freq':'A','unit':'PC','rskpovth':'TOTAL','age':'TOTAL','sex':'T'},'%','按房間數及住戶組成計算的擠迫比例，反映居住人口而非住宅數量。'),
 ('housing-cost','living','住屋成本過重人口比例','ilc_lvho07c',{'freq':'A','unit':'PC','tenure':'TOTAL'},'%','住屋成本超過可支配收入 40% 的人口比例；成本及收入均扣除住屋津貼，不是租金中位數。'),
 ('primary','education','小學在學人數','educ_uoe_enra01',{'freq':'A','unit':'NR','worktime':'TOTAL','isced11':'ED1','sector':'TOT_SEC','sex':'T'},'人','按 ISCED 2011 第 1 級統計，涵蓋公立及私立、全日制及兼讀學生。'),
 ('secondary-lower','education','初中在學人數','educ_uoe_enra01',{'freq':'A','unit':'NR','worktime':'TOTAL','isced11':'ED2','sector':'TOT_SEC','sex':'T'},'人','按 ISCED 2011 第 2 級統計，不等於各國本地學制名稱。'),
 ('secondary-upper','education','高中在學人數','educ_uoe_enra01',{'freq':'A','unit':'NR','worktime':'TOTAL','isced11':'ED3','sector':'TOT_SEC','sex':'T'},'人','按 ISCED 2011 第 3 級統計，包含普通及職業教育。'),
 ('tertiary-attain','education','25–64 歲高等教育程度比例','edat_lfse_03',{'freq':'A','sex':'T','age':'Y25-64','unit':'PC','isced11':'ED5-8'},'%','勞動力調查中 25–64 歲人口達高等教育程度的比例，並非在學率。'),
 ('life','health','出生時預期壽命','demo_mlexpec',{'freq':'A','unit':'YR','sex':'T','age':'Y_LT1'},'歲','按該年死亡率推算的平均壽命，並非對個人壽命的預測。'),
 ('life-female','health','女性出生時預期壽命','demo_mlexpec',{'freq':'A','unit':'YR','sex':'F','age':'Y_LT1'},'歲','按該年女性死亡率推算的出生時預期壽命。'),
 ('life-male','health','男性出生時預期壽命','demo_mlexpec',{'freq':'A','unit':'YR','sex':'M','age':'Y_LT1'},'歲','按該年男性死亡率推算的出生時預期壽命。'),
 ('unmet-medical','health','因費用、距離或輪候未獲醫療檢查','hlth_silc_08',{'freq':'A','unit':'PC','quant_inc':'TOTAL','reason':'TXP_TFAR_WLIST','age':'Y_GE16','sex':'T'},'%','16 歲或以上人士自報因費用、路程或輪候而有未獲滿足的醫療檢查需要；不代表全部醫療需要。'),
 ('benefits','security','社會保障福利支出','spr_exp_func',{'freq':'A','spdeps':'SPR','spfunc':'TOTAL','unit':'PC_GDP'},'佔 GDP %','ESSPROS 社會保障福利支出佔 GDP，並非政府總開支；包括公共與私人機構。'),
 ('old-benefits','security','老年福利支出','spr_exp_func',{'freq':'A','spdeps':'SPR','spfunc':'OLD','unit':'PC_GDP'},'佔 GDP %','按社會保障功能分類的老年福利支出，不能直接當成某一種退休金。'),
 ('family-benefits','security','家庭及子女福利支出','spr_exp_func',{'freq':'A','spdeps':'SPR','spfunc':'FAM','unit':'PC_GDP'},'佔 GDP %','按社會保障功能分類的家庭及子女福利支出。'),
 ('ghg','environment','溫室氣體排放','env_air_gge',{'freq':'A','unit':'MIO_T','airpol':'GHG','src_crf':'TOTX4_MEMO'},'百萬噸二氧化碳當量','排放不含土地使用、土地使用變化及林業（LULUCF）和備忘項目；不同氣體按二氧化碳當量計。'),
 ('renewables','energy','可再生能源佔最終能源消耗','nrg_ind_ren',{'freq':'A','nrg_bal':'REN','unit':'PC'},'%','可再生能源佔最終能源總消耗的比例，不等同發電比例。'),
 ('renewables-electricity','energy','可再生能源佔電力消耗','nrg_ind_ren',{'freq':'A','nrg_bal':'REN_ELC','unit':'PC'},'%','可再生能源在電力消耗的比例，口徑與全部最終能源不同。'),
 ('rd','technology','研發支出佔 GDP','rd_e_gerdtot',{'freq':'A','sectperf':'TOTAL','unit':'PC_GDP'},'%','全社會內部研發支出佔 GDP，包含企業、政府、大學及非營利機構。'),
 ('rd-business','technology','企業研發支出','rd_e_gerdtot',{'freq':'A','sectperf':'BES','unit':'MIO_EUR'},'百萬歐元','企業部門內部研發支出，名義金額，未扣除物價。'),
 ('rd-higher','technology','高等教育研發支出','rd_e_gerdtot',{'freq':'A','sectperf':'HES','unit':'MIO_EUR'},'百萬歐元','高等教育部門內部研發支出，名義金額。'),
 ('internet','technology','住戶家中可上網比例','isoc_ci_in_h',{'freq':'A','unit':'PC_HH','hhtyp':'TOTAL'},'%','至少有一名 16–74 歲成員的受訪住戶中，家中可上網的比例；不代表網速或所有住戶。'),
 ('aviation','transport','航空乘客人次','avia_paoc',{'freq':'A','unit':'PAS','tra_meas':'PAS_CRD','tra_cov':'TOTAL','schedule':'TOTAL'},'人次','Eurostat 對歐盟內及國內航線盡量排除重複計算；同一人搭乘不同航班可多次計，並非獨立旅客人數。'),
 ('road-deaths','safety','道路意外死亡率','tran_sf_roadus',{'freq':'A','sex':'T','age':'TOTAL','unit':'P_MHAB','pers_cat':'TOTAL'},'每百萬居民','道路交通意外死亡人數按居民人口計算；並非所有意外或傷者數。'),
 ('culture-employment','culture','文化就業人數','cult_emp_sex',{'freq':'A','sex':'T','unit':'THS_PER'},'千人','文化就業包含文化行業及文化職業的就業人士，依歐盟勞動力調查統計；不是文化參與人次。'),
]
TOPICS = [('living','生活負擔'),('education','教育'),('health','醫療與健康'),('security','社會保障'),('environment','環境'),('energy','能源'),('technology','科研與數碼'),('transport','交通'),('safety','公共安全'),('culture','文化')]


def fetch(spec):
    ident, topic, label, dataset, filters, unit, description = spec
    query = {'lang':'EN', 'geo':'EU27_2020', 'sinceTimePeriod':'2015', **filters}
    url = API + dataset + '?' + urlencode(query)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent':'EU official statistics viewer/1.0'}), timeout=90) as response:
                if urlparse(response.geturl()).hostname != 'ec.europa.eu':
                    raise ValueError('Unexpected redirect')
                data = json.load(response)
            break
        except (OSError, ValueError) as error:
            if attempt == 2:
                raise ValueError(f'{ident}: {error}') from error
            time.sleep(2 ** attempt)
    ids = data['id']
    if set(ids) != set(filters) | {'geo','time'} or data['size'] != [len(data['dimension'][name]['category']['index']) for name in ids]:
        raise ValueError(f'{ident}: unexpected dimensions')
    for name, code in {**filters, 'geo':'EU27_2020'}.items():
        if data['dimension'][name]['category']['index'] != {code:0}:
            raise ValueError(f'{ident}: unexpected {name} selection')
    time_index = data['dimension']['time']['category']['index']
    periods = [key for key, index in sorted(time_index.items(), key=lambda item:item[1])]
    if not periods or any(not re.fullmatch(r'\d{4}', period) for period in periods) or periods != sorted(set(periods)):
        raise ValueError(f'{ident}: invalid annual periods')
    values, flags = data.get('value',{}), data.get('status',{})
    if not isinstance(values,dict) or not isinstance(flags,dict):
        raise ValueError(f'{ident}: unsupported JSON-stat values')
    for key, value in values.items():
        if not str(key).isdigit() or int(key) >= len(periods) or isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f'{ident}: invalid observation')
    if any(not str(key).isdigit() or int(key) >= len(periods) or not isinstance(value,str) for key,value in flags.items()):
        raise ValueError(f'{ident}: invalid status')
    entries = {period: {'period':period,'value':values.get(str(index)), 'flag':flags.get(str(index),'')} for index,period in enumerate(periods)}
    rows = [entries.get(str(year), {'period':str(year), 'value':None, 'flag':''})
            for year in range(max(int(periods[0]), int(periods[-1])-9), int(periods[-1])+1)]
    available = [row for row in rows if row['value'] is not None]
    if not available:
        raise ValueError(f'{ident}: no values in latest ten years')
    latest = available[-1]
    return {'id':ident,'label':label,'unit':unit,'description':description,'dataset':dataset,'sourceUrl':f'https://ec.europa.eu/eurostat/databrowser/view/{dataset}/default/table?lang=en','dataUrl':url,'observations':rows,'value':latest['value'],'period':latest['period'],'flag':latest['flag']}


def usable_prior(spec, item):
    if not isinstance(item, dict) or item.get('id') != spec[0] or item.get('dataset') != spec[3] or item.get('unit') != spec[5]:
        return False
    if any(urlparse(item.get(key, '')).hostname != 'ec.europa.eu' for key in ('sourceUrl', 'dataUrl')):
        return False
    rows = item.get('observations')
    if not isinstance(rows, list) or not rows:
        return False
    previous_period = ''
    available = []
    for row in rows:
        if not isinstance(row, dict):
            return False
        period, value, flag = row.get('period'), row.get('value'), row.get('flag')
        if not isinstance(period, str) or not re.fullmatch(r'\d{4}', period) or period <= previous_period or not isinstance(flag, str):
            return False
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
            return False
        if value is not None:
            available.append(row)
        previous_period = period
    return bool(available) and all(item.get(key) == available[-1][key] for key in ('period', 'value', 'flag'))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    if TARGET.exists():
        text=TARGET.read_text(encoding='utf-8').strip()
        if not text.startswith(PREFIX) or not text.endswith(';'):
            raise ValueError('Invalid existing snapshot')
        previous=json.loads(text[len(PREFIX):-1])
    else:
        previous={'checkedAt':'','topics':[]}
    old={item['id']:item for topic in previous['topics'] for item in topic['items']}
    items=dict(old); failures=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks={spec[0]:pool.submit(fetch,spec) for spec in SERIES}
        for spec in SERIES:
            try:
                item=tasks[spec[0]].result()
                prior=old.get(spec[0])
                if prior and (item['period'] < prior['period'] or item['dataset'] != prior['dataset']):
                    raise ValueError('Latest period or source regressed')
                items[spec[0]]=item
                print(f"{item['id']}: {item['period']} {item['value']} [{item['flag']}]")
            except Exception as error:
                failures.append(spec[0]);print(f'{spec[0]}: {error}',file=sys.stderr)
                if not usable_prior(spec, old.get(spec[0])):
                    items.pop(spec[0], None)
    missing = [spec[0] for spec in SERIES if spec[0] not in items]
    if missing:
        print(f'Incomplete snapshot; nothing written: {", ".join(missing)}',file=sys.stderr);return 1
    topics=[{'id':ident,'label':label,'items':[items[spec[0]] for spec in SERIES if spec[1]==ident and spec[0] in items]} for ident,label in TOPICS]
    changed=topics!=previous['topics']
    if changed and args.write:
        TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed}, failures={len(failures)}')
    return int(bool(failures))


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print(f'EU society update failed: {error}',file=sys.stderr);sys.exit(1)
