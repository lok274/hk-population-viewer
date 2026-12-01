"""Refresh selected Japanese household and housing statistics for review."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys
import time
from update_japan import fetch

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/japan-living-snapshot.js'
PREFIX = 'export const japanLiving = '
FIES = 'https://www.stat.go.jp/english/data/kakei/'
HOUSING = 'https://www.stat.go.jp/english/data/jyutaku/'
WEALTH = 'https://www.stat.go.jp/english/data/zenkokukakei/'
# Values are calendar-year averages per month except the five-year surveys.
SPECS = [
 ('income','income','勤勞者住戶收入','0704010201000010000','3','1','yen','日圓／戶／月',FIES,'兩人或以上勤勞者住戶的全年平均月收入，名義金額；不代表全部住戶或個人收入。'),
 ('disposable','income','勤勞者住戶可支配收入','0704010203000010010','3','1','yen','日圓／戶／月',FIES,'兩人或以上勤勞者住戶收入減稅款、社會保險等非消費支出，全年平均每月名義金額。'),
 ('head','income','戶主收入','0704010201000010030','3','1','yen','日圓／戶／月',FIES,'兩人或以上勤勞者住戶戶主全年平均每月收入；不代表所有家庭戶主或所有僱員。'),
 ('spouse','income','戶主配偶收入','0704010201000010040','3','1','yen','日圓／戶／月',FIES,'兩人或以上勤勞者住戶戶主配偶全年平均每月收入；包含沒有相關收入的住戶，並非有收入配偶個人平均工資。'),
 ('consumption','spending','消費支出','0704010101000010000','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月消費支出；不包括單人住戶。'),
 ('food','spending','食物支出','0704010101000010010','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月名義支出。'),
 ('housingcost','spending','住屋支出','0704010101000010020','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月住屋支出，混合不同居住形式；不是租戶平均租金，亦不是按揭供款。'),
 ('utilities','spending','水電燃料支出','0704010101000010030','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月名義支出。'),
 ('medical','spending','醫療支出','0704010101000010060','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月名義支出，不代表醫療服務總成本。'),
 ('transport','spending','交通及通訊支出','0704010101000010070','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月名義支出。'),
 ('education','spending','教育支出','0704010101000010080','3','1','yen','日圓／戶／月',FIES,'兩人或以上住戶全年平均每月名義支出；包括沒有教育支出的住戶。'),
 ('owned','housing','自置住宅數目','0801010102010010000','3','1','number of dwelling units','個住宅',HOUSING,'住宅及土地統計調查，通常每五年一次；只計有住戶居住且住戶自有全部或部分的住宅。'),
 ('rented','housing','出租住宅數目','0801010102020010000','3','1','number of dwelling units','個住宅',HOUSING,'住宅及土地統計調查，通常每五年一次；只計有住戶居住的租住住宅，包括公營、民營、UR／公社及僱主提供住房，不包括空置待租住宅。'),
 ('owned-area','housing','自置住宅平均面積','0801010401000010010','3','1','㎡','平方米／住宅',HOUSING,'住宅及土地統計調查；有住戶居住的自置住宅平均建築樓面面積，並非人均面積。'),
 ('rented-area','housing','出租住宅平均面積','0801010401000010030','3','1','㎡','平方米／住宅',HOUSING,'住宅及土地統計調查；有住戶居住的租住住宅平均建築樓面面積，並非人均面積。'),
 ('gini','distribution','等價可支配收入堅尼系數','0704130003000010010','3','1','','系數',WEALTH,'全國家庭收支及財富調查採 OECD 新基準：住戶全年可支配收入除以住戶人數平方根後計算；舊基準數值不同，不能直接混用。數值越接近 1 表示分配越不均，通常每五年調查。'),
]
TOPICS = [('income','住戶收入'),('spending','生活支出'),('housing','住屋'),('distribution','收入分配')]

def read():
    if not TARGET.exists(): return {'checkedAt':None,'topics':[]}
    text=TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Invalid snapshot wrapper')
    return json.loads(text[len(PREFIX):-1])

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
    old=read(); old_items={x['id']:x for topic in old['topics'] for x in topic['items']}; items=dict(old_items); failures=[]
    for spec in SPECS:
        try:
            result=fetch(spec); previous=old_items.get(spec[0])
            if previous and (result['period'] < previous['period'] or result['statCode'] != previous['statCode'] or result['officialName'] != previous['officialName']):
                raise ValueError('Series source, name or latest period changed unexpectedly')
            if spec[0]=='gini' and any(x['value'] is not None and not 0 <= x['value'] <= 1 for x in result['observations']): raise ValueError('Invalid Gini coefficient')
            items[spec[0]]=result
            print(f'{spec[0]}: {result["period"]} {result["value"]}')
        except Exception as error:
            failures.append(spec[0]); print(f'{spec[0]}: {error}',file=sys.stderr)
        time.sleep(.25)
    topics=[{'id':ident,'label':label,'items':[items[x[0]] for x in SPECS if x[1]==ident and x[0] in items]} for ident,label in TOPICS]
    if not old['topics'] and failures: raise ValueError('Initial snapshot requires every source')
    changed=topics != old['topics']
    if changed and args.write: TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'changed={changed} written={changed and args.write}; failures={len(failures)}')
    return bool(failures)
if __name__=='__main__':
    try: sys.exit(main())
    except Exception as error: print(f'Japan living update failed: {error}',file=sys.stderr); sys.exit(1)
