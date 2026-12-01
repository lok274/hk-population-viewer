"""Refresh selected official Eurostat indicators for every EU member state."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import math
from pathlib import Path
import re
import sys

from update_eu_members import COUNTRIES, api_data, last_valid

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/eu-country-detail-snapshot.js'
PREFIX = 'export const euCountryDetailSnapshot = '

# id, topic, label, Eurostat table, filters, unit, definition, frequency
SPECS = [
 ('male','population','男性人口','demo_pjan',{'unit':'NR','age':'TOTAL','sex':'M'},'人','每年 1 月 1 日常住男性人口。','A'),
 ('female','population','女性人口','demo_pjan',{'unit':'NR','age':'TOTAL','sex':'F'},'人','每年 1 月 1 日常住女性人口。','A'),
 ('young','population','0 至 14 歲人口','demo_pjanbroad',{'unit':'NR','age':'Y_LT15','sex':'T'},'人','每年 1 月 1 日常住人口。','A'),
 ('working','population','15 至 64 歲人口','demo_pjanbroad',{'unit':'NR','age':'Y15-64','sex':'T'},'人','人口年齡組，不等同勞動人口。','A'),
 ('elderly','population','65 歲或以上人口','demo_pjanbroad',{'unit':'NR','age':'Y_GE65','sex':'T'},'人','每年 1 月 1 日常住人口。','A'),
 ('births','population','活產嬰兒數','demo_gind',{'indic_de':'LBIRTH'},'人','年度活產嬰兒數；資料可能為暫定或修訂數字。','A'),
 ('deaths','population','死亡人數','demo_gind',{'indic_de':'DEATH'},'人','年度死亡人數；資料可能為暫定或修訂數字。','A'),
 ('fertility','population','總和生育率','demo_find',{'indic_de':'TOTFERRT'},'每名女性子女數','依該年各年齡生育率估算的每名女性平均活產子女數，並非個人預測。','A'),
 ('marriages','population','婚姻登記數','demo_nind',{'indic_de':'MARRIAGE'},'宗','年度婚姻登記宗數；各國法律及統計範圍可能不同。','A'),
 ('consumption','economy','住戶及非牟利機構消費','nama_10_gdp',{'unit':'CP_MEUR','na_item':'P31_S14_S15'},'百萬歐元','現價最終消費，包括住戶及服務住戶的非牟利機構；不是收入。','A'),
 ('exports','economy','商品及服務出口','nama_10_gdp',{'unit':'CP_MEUR','na_item':'P6'},'百萬歐元','年度現價國民帳戶商品及服務對世界出口，與只計非歐盟商品的統計口徑不同。','A'),
 ('imports','economy','商品及服務進口','nama_10_gdp',{'unit':'CP_MEUR','na_item':'P7'},'百萬歐元','年度現價國民帳戶商品及服務從世界進口，與只計非歐盟商品的統計口徑不同。','A'),
 ('price-food','prices','食品及非酒精飲品物價按年變動','prc_hicp_minr',{'unit':'RCH_A','coicop18':'CP01'},'%','調和消費物價指數相對上年同月的官方變動率；ECOICOP 第 2 版。','M'),
 ('price-housing','prices','住房、水電及燃料物價按年變動','prc_hicp_minr',{'unit':'RCH_A','coicop18':'CP04'},'%','調和消費物價指數相對上年同月的官方變動率；與能源分項可能重疊。','M'),
 ('price-transport','prices','交通物價按年變動','prc_hicp_minr',{'unit':'RCH_A','coicop18':'CP07'},'%','調和消費物價指數相對上年同月的官方變動率。','M'),
 ('unemployment-male','labour','男性失業率','une_rt_m',{'unit':'PC_ACT','age':'TOTAL','sex':'M','s_adj':'SA'},'%','季節調整，失業人口佔男性勞動人口的比例。','M'),
 ('unemployment-female','labour','女性失業率','une_rt_m',{'unit':'PC_ACT','age':'TOTAL','sex':'F','s_adj':'SA'},'%','季節調整，失業人口佔女性勞動人口的比例。','M'),
 ('unemployment-youth','labour','25 歲以下失業率','une_rt_m',{'unit':'PC_ACT','age':'Y_LT25','sex':'T','s_adj':'SA'},'%','季節調整，分母是同年齡勞動人口，不是全部青年。','M'),
 ('average-wage','labour','平均工資情境的年度總薪酬','earn_nt_net',{'currency':'EUR','estruct':'GRS','ecase':'P1_NCH_AW100'},'歐元／年','無子女單身人士、收入為平均工資 100% 的官方標準情境；名義稅前工資，非工資中位數。','A'),
 ('gini','living','收入堅尼系數','ilc_di12',{'age':'TOTAL','statinfo':'GINI_HND'},'0–100','等價可支配收入分布；數值越高表示分布越不平均。','A'),
 ('overcrowding','living','擠迫居住人口比例','ilc_lvho05a',{'unit':'PC','rskpovth':'TOTAL','age':'TOTAL','sex':'T'},'%','按房間數及住戶組成計算，反映居住人口而非住宅數量。','A'),
 ('housing-cost','living','住屋成本過重人口比例','ilc_lvho07a',{'unit':'PC','rskpovth':'TOTAL','age':'TOTAL','sex':'T'},'%','住屋成本超過可支配收入 40% 的人口比例；成本及收入均扣除住屋津貼。','A'),
 ('primary','education','小學在學人數','educ_uoe_enra01',{'unit':'NR','worktime':'TOTAL','isced11':'ED1','sector':'TOT_SEC','sex':'T'},'人','ISCED 2011 第 1 級，涵蓋公私營及全日兼讀學生。','A'),
 ('secondary-lower','education','初中在學人數','educ_uoe_enra01',{'unit':'NR','worktime':'TOTAL','isced11':'ED2','sector':'TOT_SEC','sex':'T'},'人','ISCED 第 2 級，與各國本地學制名稱可能不同。','A'),
 ('secondary-upper','education','高中在學人數','educ_uoe_enra01',{'unit':'NR','worktime':'TOTAL','isced11':'ED3','sector':'TOT_SEC','sex':'T'},'人','ISCED 第 3 級，包括普通及職業教育。','A'),
 ('life-female','health','女性出生時預期壽命','demo_mlexpec',{'unit':'YR','sex':'F','age':'Y_LT1'},'歲','按該年女性死亡率估算，並非對個人壽命的預測。','A'),
 ('life-male','health','男性出生時預期壽命','demo_mlexpec',{'unit':'YR','sex':'M','age':'Y_LT1'},'歲','按該年男性死亡率估算，並非對個人壽命的預測。','A'),
 ('unmet-medical','health','因費用、距離或輪候未獲醫療檢查','hlth_silc_08',{'unit':'PC','quant_inc':'TOTAL','reason':'TXP_TFAR_WLIST','age':'Y_GE16','sex':'T'},'%','16 歲或以上人士自報因費用、距離或輪候未獲滿足的醫療檢查需要。','A'),
 ('fiscal-balance','fiscal','一般政府盈餘或赤字','gov_10dd_edpt1',{'unit':'PC_GDP','sector':'S13','na_item':'B9'},'佔 GDP %','一般政府淨借出／借入；負數表示赤字。','A'),
 ('fiscal-debt','fiscal','一般政府總債務','gov_10dd_edpt1',{'unit':'PC_GDP','sector':'S13','na_item':'GD'},'佔 GDP %','依馬斯特里赫特定義的合併一般政府總債務，並非淨債務。','A'),
 ('benefits','society','社會保障福利支出','spr_exp_func',{'spdeps':'SPR','spfunc':'TOTAL','unit':'PC_GDP'},'佔 GDP %','ESSPROS 社會保障福利支出，包括公共與私人機構，並非政府總支出。','A'),
 ('old-benefits','society','老年福利支出','spr_exp_func',{'spdeps':'SPR','spfunc':'OLD','unit':'PC_GDP'},'佔 GDP %','按社會保障功能分類，不等同單一退休金。','A'),
 ('family-benefits','society','家庭及子女福利支出','spr_exp_func',{'spdeps':'SPR','spfunc':'FAM','unit':'PC_GDP'},'佔 GDP %','按社會保障功能分類，與總福利支出有重疊。','A'),
 ('ghg','environment','溫室氣體排放','env_air_gge',{'unit':'MIO_T','airpol':'GHG','src_crf':'TOTX4_MEMO'},'百萬噸二氧化碳當量','不含土地使用、土地使用變化及林業和備忘項目。','A'),
 ('renewables-electricity','energy','可再生能源佔電力消耗','nrg_ind_ren',{'nrg_bal':'REN_ELC','unit':'PC'},'%','電力消耗中的可再生能源比例，與全部最終能源比例分母不同。','A'),
 ('rd','technology','研發支出佔 GDP','rd_e_gerdtot',{'sectperf':'TOTAL','unit':'PC_GDP'},'%','全社會內部研發支出佔 GDP，包括企業、政府、大學及非營利機構。','A'),
 ('rd-business','technology','企業研發支出','rd_e_gerdtot',{'sectperf':'BES','unit':'MIO_EUR'},'百萬歐元','企業部門內部研發支出，名義金額。','A'),
 ('internet','technology','住戶家中可上網比例','isoc_ci_in_h',{'unit':'PC_HH','hhtyp':'TOTAL'},'%','至少一名 16–74 歲成員的受訪住戶中家中可上網的比例。','A'),
 ('road-deaths','society','道路意外死亡率','tran_sf_roadus',{'sex':'T','age':'TOTAL','unit':'P_MHAB','pers_cat':'TOTAL'},'每百萬居民','道路意外死亡人數按居民人口計算，並非所有意外或傷者數。','A'),
 ('culture-employment','society','文化就業人數','cult_emp_sex',{'sex':'T','unit':'THS_PER'},'千人','文化行業及文化職業的就業人士，不等同文化參與人數。','A'),
 ('industry-manufacturing','industry','製造業現價增加值','nama_10_a10',{'unit':'CP_MEUR','na_item':'B1G','nace_r2':'C'},'百萬歐元','現價增加值，並非營業額或盈利；製造業屬工業子項。','A'),
 ('industry-construction','industry','建造業現價增加值','nama_10_a10',{'unit':'CP_MEUR','na_item':'B1G','nace_r2':'F'},'百萬歐元','國民帳戶現價增加值，不是企業營業額。','A'),
 ('industry-info','industry','資訊及通訊業現價增加值','nama_10_a10',{'unit':'CP_MEUR','na_item':'B1G','nace_r2':'J'},'百萬歐元','國民帳戶現價增加值，並非科技行業全部活動。','A'),
 ('industry-finance','industry','金融及保險業現價增加值','nama_10_a10',{'unit':'CP_MEUR','na_item':'B1G','nace_r2':'K'},'百萬歐元','國民帳戶現價增加值，並非利潤或企業營業額。','A'),
]

INDUSTRIES = [
 ('agriculture','農業、林業及漁業','A'), ('industry','工業（不含建造）','B-E'),
 ('manufacturing','其中：製造業','C'), ('construction','建造業','F'),
 ('trade','貿易、運輸、住宿及餐飲','G-I'), ('info','資訊及通訊業','J'),
 ('finance','金融及保險業','K'), ('realestate','房地產業','L'),
 ('professional','專業及行政支援服務','M_N'), ('public','公共行政、教育及醫療社會服務','O-Q'),
 ('arts','藝術、娛樂及其他服務','R-U'),
]
for name,label,nace in INDUSTRIES:
    if name not in ('manufacturing','construction','info','finance'):
        SPECS.append((f'industry-{name}','industry',f'{label}現價增加值','nama_10_a10',{'unit':'CP_MEUR','na_item':'B1G','nace_r2':nace},'百萬歐元','年度現價增加值；製造業是工業子項，不能與工業合計相加。','A'))
    SPECS.append((f'industry-growth-{name}','industry',f'{label}實質增加值增長','nama_10_a10',{'unit':'CLV_PCH_PRE','na_item':'B1G','nace_r2':nace},'%','官方鏈式數量相對上一年度的變動；製造業是工業子項。','A'))
    SPECS.append((f'industry-employment-{name}','industry',f'{label}就業人數','nama_10_a10_e',{'unit':'THS_PER','na_item':'EMP_DC','nace_r2':nace},'千人','國內就業概念，包括僱員及自僱者；製造業是工業子項。','A'))
    SPECS.append((f'industry-wages-{name}','industry',f'{label}僱員工資及薪金總額','nama_10_a10',{'unit':'CP_MEUR','na_item':'D11','nace_r2':nace},'百萬歐元','僱員工資及薪金總額，並非每名僱員的平均或中位工資；製造業是工業子項。','A'))


def read_snapshot():
    if not TARGET.exists():
        return {'checkedAt':'', 'series':{}}
    text = TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError('Unexpected snapshot format')
    return json.loads(text[len(PREFIX):-1])


def fetch(spec):
    key, topic, label, code, filters, unit, description, frequency = spec
    obj = api_data(code, filters, frequency)
    ids, sizes, dims = obj['id'], obj['size'], obj['dimension']
    metadata = obj.get('extension', {})
    version = metadata.get('datastructure', {}).get('version', '')
    updated = obj.get('updated', '')
    if metadata.get('agencyId') != 'ESTAT' or metadata.get('id','').lower() != code or not re.fullmatch(r'\d+(?:\.\d+)*', version) or not re.match(r'^\d{4}-\d{2}-\d{2}T', updated):
        raise ValueError(f'{key}: invalid official metadata')
    if len(ids) != len(sizes) or len(set(ids)) != len(ids) or set(ids) != set(dims) or set(ids) != set(filters) | {'freq','geo','time'}:
        raise ValueError(f'{key}: invalid dimensions')
    indexes = {name:dims[name]['category']['index'] for name in ids}
    if not set(indexes['geo']).issubset(COUNTRIES) or not indexes['geo']:
        raise ValueError(f'{key}: unexpected geography')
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
    first, last = periods[0], periods[-1]
    periods = []
    current = first
    while current <= last:
        periods.append(current)
        if frequency == 'M':
            year, month = map(int, current.split('-'))
            current = f'{year + (month == 12):04d}-{month % 12 + 1:02d}'
        else:
            current = str(int(current) + 1)
    periods = periods[-(60 if frequency == 'M' else 10):]
    size = math.prod(sizes)
    raw, flags = obj.get('value', {}), obj.get('status', {})
    if not isinstance(raw,dict) or not isinstance(flags,dict): raise ValueError(f'{key}: invalid sparse values')
    if any(not idx.isdigit() or not 0 <= int(idx) < size for idx in list(raw)+list(flags)):
        raise ValueError(f'{key}: invalid cell index')
    rows = {}
    for country in COUNTRIES:
        result=[]
        for period in periods:
            if country not in indexes['geo'] or period not in indexes['time']:
                result.append([period,None,''])
                continue
            offset=0
            for dim,width in zip(ids,sizes):
                pos=indexes[dim][country] if dim=='geo' else indexes[dim][period] if dim=='time' else 0
                offset=offset*width+pos
            value=raw.get(str(offset)); flag=flags.get(str(offset),'')
            if value is not None and (isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value)):
                raise ValueError(f'{key}: invalid number')
            if value is not None and value < 0 and key not in ('fiscal-balance','price-food','price-housing','price-transport') and not key.startswith('industry-growth-'):
                raise ValueError(f'{key}: unexpected negative number')
            if not isinstance(flag,str) or len(flag)>20: raise ValueError(f'{key}: invalid status')
            result.append([period,value,flag])
        rows[country]=result
    if not any(row[1] is not None or 'c' in row[2] for values in rows.values() for row in values):
        raise ValueError(f'{key}: no values or confidentiality flags for any country')
    return {'id':key,'topic':topic,'label':label,'dataset':code,'datasetUpdated':updated,'structureVersion':version,'filters':filters,'unit':unit,'description':description,'frequency':frequency,'source':f'https://ec.europa.eu/eurostat/databrowser/product/view/{code}?lang=en','data':rows}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
    old=read_snapshot(); previous=old['series']; result=dict(previous); errors=[]
    def attempt(spec):
        try: return spec,fetch(spec),None
        except Exception as error: return spec,None,str(error)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for spec,item,error in pool.map(attempt,SPECS):
            key=spec[0]; before=previous.get(key)
            if error:
                errors.append(key); print(f'{key}: {error}',file=sys.stderr); continue
            if before:
                if before['dataset'] != item['dataset'] or before['filters'] != item['filters']:
                    errors.append(key); print(f'{key}: source definition changed',file=sys.stderr); continue
                for country in COUNTRIES:
                    if last_valid(item['data'][country]) < last_valid(before['data'][country]):
                        prev_period=last_valid(before['data'][country])
                        observation=next((row for row in item['data'][country] if row[0]==prev_period),None)
                        if not observation or observation[1] is not None or 'c' not in observation[2]:
                            errors.append(f'{key}:{country}')
                            print(f'{key}: {country} latest period regressed; retaining prior values',file=sys.stderr)
                            confidential={row[0]:row for row in item['data'][country] if row[1] is None and 'c' in row[2]}
                            item['data'][country]=[confidential.get(row[0],row) for row in before['data'][country]]
                if all(before.get(k)==v for k,v in item.items() if k!='datasetUpdated'):
                    item=before
            result[key]=item
            count=sum(any(row[1] is not None for row in item['data'][country]) for country in COUNTRIES)
            print(f'{key}: {count}/27 countries')
    missing=[spec[0] for spec in SPECS if spec[0] not in result]
    if missing: raise ValueError('Missing configured series: '+', '.join(missing))
    result={spec[0]:result[spec[0]] for spec in SPECS}
    changed=result!=previous
    if changed and args.write:
        TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'series':result},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed}; written={changed and args.write}; failed={len(errors)}')
    return int(bool(errors))


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print(f'EU country detail refresh failed: {error}',file=sys.stderr); sys.exit(1)
