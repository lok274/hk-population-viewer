"""Update Japan's economic detail from official statistics only."""
import argparse
import csv
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from io import StringIO
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

from update_japan import fetch

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/japan-economy-detail-snapshot.js'
PREFIX = 'export const japanEconomyDetail = '
CSV_URL = 'https://www.stat.go.jp/data/cpi/{}/csv/zmi{}aa.csv'
CPI = [
 ('food','食物','0002','Food'), ('housing','住屋','0045','Housing'),
 ('utilities','水電燃料','0054','Fuel, light & water charges'),
 ('household','家具及家居用品','0060','Furniture & household utensils'),
 ('clothing','衣服及鞋履','0082','Clothes & footwear'),
 ('health','醫療保健','0107','Medical care'), ('transport','交通及通訊','0111','Transportation & communication'),
 ('education','教育','0118','Education'), ('recreation','文化及娛樂','0122','Culture & recreation'),
 ('other','其他雜項','0145','Miscellaneous'), ('energy','能源','0167','Energy'),
 ('food-no-fresh','不含生鮮食品的食物','0172','Food, less fresh food'),
]
MHLW = 'https://www.mhlw.go.jp/toukei/list/30-1.html'
SNA = 'https://www.esri.cao.go.jp/en/sna/menu.html'
ECON = [
 ('fulltime-pay','wages','一般僱員現金工資總額','0302020000000110010','1','1','yen','日圓',MHLW,'月度勞動調查每名一般僱員平均現金工資，名義金額，包括特別支付；不等於工資中位數。'),
 ('parttime-pay','wages','短時間僱員現金工資總額','0302020000000110020','1','1','yen','日圓',MHLW,'月度勞動調查每名短時間僱員平均現金工資，名義金額；工時與一般僱員不同，不能直接解作同工差距。'),
 ('scheduled','wages','所定內現金工資','0302020002000010000','1','1','yen','日圓',MHLW,'每名僱員平均名義經常性所定內工資，不包括加班工資和特別支付。'),
 ('overtime','wages','所定外現金工資','0302020003000010010','1','1','yen','日圓',MHLW,'每名僱員平均所定外現金工資，包括加班等；名義日圓。'),
 ('special','wages','特別支付工資','0302020004000010010','1','1','yen','日圓',MHLW,'每名僱員平均特別支付，含獎金等；月度金額可能因發放時間波動。'),
 ('real-wage','wages','實質工資指數按年變動','0302030201010030010','1','1','%','%',MHLW,'實質現金工資總額指數與上年同月比較；價格調整後並非個別僱員加薪。'),
 ('nominal-wage','wages','名義工資指數按年變動','0302030202010030010','1','1','%','%',MHLW,'名義現金工資總額指數與上年同月比較，未扣除物價。'),
 ('retail','retail','零售銷售額','0601010201010010000','1','1','billion yen','十億日圓','https://www.meti.go.jp/english/statistics/tyo/syoudou/index.html','每月商業動態統計的名義零售銷售額，未季調，可能修訂。'),
 ('domestic','output','實質國內需求增長貢獻','0705020502000020010','2','2','%','百分點',SNA,'季調後相對上一季的 GDP 增長貢獻，不是年率化；基期 2020。'),
 ('netexports','output','實質商品及服務淨出口增長貢獻','0705020501000020050','2','2','%','百分點',SNA,'季調後相對上一季的 GDP 增長貢獻，不是出口額或年率化；基期 2020。'),
 ('industrial-production','production','工業生產指數','0502070301000090010','1','2','','2020 年＝100','https://www.meti.go.jp/statistics/tyo/iip/','經季節調整，按增加值權重計算的工業生產指數；2020 年平均為 100，不等於工業增加值金額。'),
]

def cpi_file(base):
    url = CSV_URL.format(base, base)
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0 Japan statistics viewer'}), timeout=90) as response:
        if not response.geturl().startswith('https://www.stat.go.jp/'):
            raise ValueError('CPI redirect left the official source')
        raw = response.read(2_000_001)
    if not raw or len(raw) > 2_000_000:
        raise ValueError('CPI file empty or oversized')
    rows = list(csv.reader(StringIO(raw.decode('cp932'))))
    if len(rows) < 8 or rows[0][0] != '類・品目' or rows[2][0] != '類・品目符号(Group/Item code)':
        raise ValueError('Unexpected official CPI table')
    cols = {}
    for ident, label, code, english in CPI:
        found = [i for i, value in enumerate(rows[2]) if value == code and rows[1][i] == english]
        if len(found) != 1:
            raise ValueError(f'Unexpected CPI group {ident}')
        cols[ident] = found[0]
    observations = {}
    for row in rows[6:]:
        if not re.fullmatch(r'\d{6}', row[0]):
            raise ValueError('Unexpected CPI period')
        month = int(row[0][4:]); year = int(row[0][:4])
        if not 1 <= month <= 12 or row[0] in observations:
            raise ValueError('Duplicate or invalid CPI month')
        values = {}
        for key, col in cols.items():
            value = row[col]
            if value in ('', '-', '...', '***', 'x', 'X'):
                values[key] = None
            else:
                number = Decimal(value)
                if not number.is_finite() or number <= 0:
                    raise ValueError('Invalid CPI index')
                values[key] = number
        observations[row[0]] = values
    return observations

def cpi_series():
    previous, current = cpi_file(2020), cpi_file(2025)
    # Each change uses the same reference base at both ends; old and new weights differ.
    last = max(current)
    end = int(last[:4]) * 12 + int(last[4:])
    months = []
    for serial in range(end - 59, end + 1):
        year, month = divmod(serial - 1, 12)
        months.append(f'{year:04}{month + 1:02}')
    output = []
    for ident, label, _, _ in CPI:
        observations = []
        for token in months:
            year, month = int(token[:4]), int(token[4:])
            series, base = (current, 2025) if year >= 2026 else (previous, 2020)
            prior = f'{year - 1:04}{month:02}'
            a, b = series.get(token, {}).get(ident), series.get(prior, {}).get(ident)
            val = None if a is None or b is None else float(((a / b - 1) * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
            observations.append({'period': f'{year:04}-{month:02}', 'value': val, 'status': f'{base} 基期參考指數推算', 'note': f'當月指數 {a if a is not None else "缺數"}；上年同月指數 {b if b is not None else "缺數"}'})
        if not observations or observations[-1]['period'] != f'{last[:4]}-{last[4:]}':
            raise ValueError('CPI current month unavailable')
        latest = observations[-1]
        output.append({'id': ident, 'label': label, 'unit':'%', 'observations':observations,
                       'value':latest['value'], 'period':latest['period'], 'status':latest['status'],
                       'sourceUrl':'https://www.stat.go.jp/data/cpi/1.htm', 'dataUrl':'https://www.stat.go.jp/data/cpi/1.htm',
                       'statName':'Consumer Price Index', 'description':'根據全國未季調三位小數參考指數計算，結果未必與官方公布的變動率完全一致。2021–2025 用 2020 基期；2026 起用 2025 基期。'})
    return output

def read():
    if not TARGET.exists():
        return {'checkedAt': None, 'topics': []}
    text = TARGET.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError('Invalid snapshot wrapper')
    return json.loads(text[len(PREFIX):-1])

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--write', action='store_true'); args = parser.parse_args()
    old = read(); old_items = {x['id']:x for t in old['topics'] for x in t['items']}; items = dict(old_items); failures = []
    try:
        values = cpi_series()
        for value in values:
            if value['id'] in old_items and value['observations'][-1]['period'] < old_items[value['id']]['observations'][-1]['period']:
                raise ValueError('CPI latest month moved backwards')
        for value in values:
            items[value['id']] = value
        print('CPI groups: OK')
    except Exception as error:
        failures.append('CPI'); print(f'CPI: {error}', file=sys.stderr)
    for spec in ECON:
        try:
            value = fetch(spec)
            before = old_items.get(spec[0])
            if before and (value['period'] < before['period'] or value['statCode'] != before['statCode'] or value['officialName'] != before['officialName']):
                raise ValueError('Series source, name or latest period changed unexpectedly')
            items[spec[0]] = value
            print(f'{spec[0]}: {value["period"]} {value["value"]}')
        except Exception as error:
            failures.append(spec[0]); print(f'{spec[0]}: {error}', file=sys.stderr)
        time.sleep(.25)
    topics = [{'id':'prices','label':'消費物價分項','items':[items[x[0]] for x in CPI if x[0] in items]}]
    for ident, label in [('wages','就業工資'),('retail','零售'),('output','國內需求及淨出口'),('production','工業生產')]:
        topics.append({'id':ident,'label':label,'items':[items[x[0]] for x in ECON if x[1] == ident and x[0] in items]})
    if not old['topics'] and failures:
        raise ValueError('Initial snapshot requires every source')
    changed = topics != old['topics']
    if changed and args.write:
        TARGET.write_text(PREFIX + json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2) + ';\n',encoding='utf-8')
    print(f'changed={changed} written={changed and args.write}; failures={len(failures)}')
    return bool(failures)

if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print(f'Japan economy update failed: {error}', file=sys.stderr); sys.exit(1)
