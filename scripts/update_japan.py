"""Read selected Japanese official statistics into a reviewable static snapshot."""
import argparse
from datetime import date
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist/japan-snapshot.js'
API = 'https://dashboard.e-stat.go.jp/api/1.0/Json/getData'
PREFIX = 'export const japanSnapshot = '

# id, topic, label, indicator, cycle, adjustment, unit in API, unit displayed,
# source, description. Dates and values always come from the API response.
SERIES = [
 ('population','population','總人口','0201010000000010000','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','每月人口估計，包括居住日本的外國人；普查後會回溯修訂。'),
 ('population-young','population','0 至 14 歲人口','0201010010000010010','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','人口估計，按月首估計；不以普查數字替代。'),
 ('population-working','population','15 至 64 歲人口','0201010010000010020','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','人口估計；此年齡組不是實際勞動人口。'),
 ('population-elderly','population','65 歲或以上人口','0201010010000010030','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','人口估計；與其他年齡組的計算口徑一致。'),
 ('population-male','population','男性人口','0201010100000010000','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','月初估計；來源可能修訂。'),
 ('population-female','population','女性人口','0201010200000010000','1','1','person','人','https://www.stat.go.jp/english/data/jinsui/1.html','月初估計；來源可能修訂。'),
 ('gdp-growth','economy','實質 GDP 按季年率化增長','0705020501000060000','2','2','%','%','https://www.esri.cao.go.jp/en/sna/menu.html','季節調整後按季變化的年率化數字；並非與去年同期相比。GDP 初估及歷史數字會修訂，2020 年基期。'),
 ('gdp-nominal','economy','名義 GDP','0705010501000010000','3','1','billion yen','十億日圓','https://www.esri.cao.go.jp/en/sna/menu.html','曆年現價 GDP；金額沒有扣除物價變動，2020 年基期。'),
 ('cpi','economy','整體消費物價按年變動','0703010601010030000','1','1','%','%','https://www.stat.go.jp/english/data/cpi/','未季調；使用官方公布的上年同月比較，2025 年基期。'),
 ('cpi-fresh','economy','不含生鮮食品消費物價按年變動','0703010601010030010','1','1','%','%','https://www.stat.go.jp/english/data/cpi/','未季調，日本常用核心 CPI；仍包括能源，2025 年基期。'),
 ('cpi-energy','economy','不含食品（酒類除外）及能源物價按年變動','0703010601010030020','1','1','%','%','https://www.stat.go.jp/english/data/cpi/','未季調；食品扣除範圍與不含生鮮食品指標不同，2025 年基期。'),
 ('unemployment','economy','失業率','0301010000020020010','1','2','%','%','https://www.stat.go.jp/english/data/roudou/','季節調整；失業人口佔勞動人口的比例。'),
 ('unemployment-male','economy','男性失業率','0301010001020020010','1','2','%','%','https://www.stat.go.jp/english/data/roudou/','季節調整，分母為男性勞動人口。'),
 ('unemployment-female','economy','女性失業率','0301010002020020010','1','2','%','%','https://www.stat.go.jp/english/data/roudou/','季節調整，分母為女性勞動人口。'),
 ('employed','economy','就業人數','0301010000010010010','1','2','10 thousand persons','萬人','https://www.stat.go.jp/english/data/roudou/','季節調整的全國就業人數；不是職位數。'),
 ('earnings','living','僱員現金工資總額','0302020000000010000','1','1','yen','日圓','https://www.mhlw.go.jp/toukei/list/30-1.html','月度勞動調查的每名僱員平均現金工資，包括特別支付；名義數字，未扣除物價。'),
 ('consumption','living','兩人或以上住戶消費支出','0704010101000010000','1','1','yen','日圓','https://www.stat.go.jp/english/data/kakei/','每戶月平均名義消費支出，不包括單人住戶，不等同所有住戶支出。'),
 ('universities','education','大學數目','1201010800000010000','3','1','number of schools','所','https://www.mext.go.jp/b_menu/toukei/chousa01/kihon/1267995.htm','學校基本調查；學校數不是學生人數。'),
 ('fertility','health','總和生育率','0203010010000020010','3','1','','每名女性','https://www.mhlw.go.jp/toukei/list/81-1.html','按當年各年齡生育率推算的指標，不是某一代女性實際生育數。'),
 ('physicians','health','醫生人數','1505040000000010000','3','1','person','人','https://www.mhlw.go.jp/toukei/list/33-20.html','醫師、牙醫師及藥劑師統計中的醫師人數；並非每年調查。'),
 ('emissions','environment','報告制度涵蓋機構溫室氣體排放','1405100300000010000','4','1','tCO2','噸二氧化碳當量','https://policies.env.go.jp/earth/ghg-santeikohyo/result.html','資料為報告制度所涵蓋的排放，並非日本所有排放的全國清單；按財政年度計。'),
 ('researchers','technology','研究人員','1102020102000010010','3','1','person','人','https://www.stat.go.jp/english/data/kagaku/','研發調查的研究人員人頭數，不是全職當量。'),
 ('libraries','culture','圖書館數目','1202010400000010010','3','1','number of libraries','所','https://www.stat.go.jp/data/ssds/index.html','依官方社會及人口統計資料所涵蓋的圖書館；不是借閱次數。'),
 ('rail','culture','JR 鐵路乘客人次','1001010101010010010','4','1','1,000 persons','千人次','https://www.stat.go.jp/data/ssds/index.html','JR 鐵路公司乘客人次；不包括其他鐵路公司的服務，按財政年度計。'),
 ('accidents','safety','道路交通意外','1404020100000010010','3','1','number of cases','宗','https://www.stat.go.jp/data/ssds/index.html','官方道路交通意外案件數；不等於傷亡人數。'),
 ('exports','economy','商品出口','1601020101000110000','3','1','million yen','百萬日圓','https://www.customs.go.jp/toukei/suii/html/nenbet.htm','曆年貨物出口確定值；不包括服務貿易。官方原表以千日圓為單位，除以 1,000 顯示百萬日圓。'),
 ('imports','economy','商品進口','1601020201000110000','3','1','million yen','百萬日圓','https://www.customs.go.jp/toukei/suii/html/nenbet.htm','曆年貨物進口確定值；不包括服務貿易。官方原表以千日圓為單位，除以 1,000 顯示百萬日圓。'),
 ('overnight-rate','economy','無抵押隔夜拆息','0702020300000010010','1','1','% per annum','%（年率）','https://www.boj.or.jp/en/statistics/market/short/mutan/index.htm','月度市場隔夜拆息，並非央行政策目標；按年率表示。'),
 ('budget-revenue','economy','中央政府一般會計收入決算','1302010103000010000','4','1','billion yen','十億日圓','https://www.mof.go.jp/english/policy/budget/budget/index.html','政府一般會計的實際收入，依日本財政年度計；不包括所有其他會計。'),
 ('budget-spending','economy','中央政府一般會計支出初始預算','1302010201000010000','4','1','billion yen','十億日圓','https://www.mof.go.jp/english/policy/budget/budget/index.html','初始預算不是實際支出或決算，不與收入決算相減計算赤字。'),
 ('dwellings','living','住宅總數','0801010100000010000','3','1','number of dwelling units','個住宅單位','https://www.stat.go.jp/english/data/jyutaku/','住宅及土地統計調查，約五年一次；包括有人及無人居住的住宅。'),
 ('dwellings-unoccupied','living','無居住住戶住宅','0801010101000010020','3','1','number of dwelling units','個住宅單位','https://www.stat.go.jp/english/data/jyutaku/','包括臨時使用及空置等沒有居住住戶的住宅，不等同全部為待售空置住宅。'),
 ('power-thermal','environment','電力事業者火力發電量','0901020000000010010','4','1','million kWh','百萬千瓦時','https://www.stat.go.jp/data/nenkan/76nenkan/11.html','電力事業者的發電量，按財政年度計；不包括所有自家用發電，不等於日本發電總量或裝機容量。'),
 ('power-nuclear','environment','電力事業者核能發電量','0901020000000010020','4','1','million kWh','百萬千瓦時','https://www.stat.go.jp/data/nenkan/76nenkan/11.html','電力事業者的發電量，按財政年度計；不等於日本發電總量或裝機容量。'),
 ('power-hydro','environment','電力事業者水力發電量','0901020000000010040','4','1','million kWh','百萬千瓦時','https://www.stat.go.jp/data/nenkan/76nenkan/11.html','電力事業者的發電量，按財政年度計；不等於日本發電總量或裝機容量。'),
 ('power-solar','environment','電力事業者太陽光發電量','0901020000000010050','4','1','million kWh','百萬千瓦時','https://www.stat.go.jp/data/nenkan/76nenkan/11.html','電力事業者的發電量，按財政年度計；可能不包括自家用太陽光發電。'),
 ('power-wind','environment','電力事業者風力發電量','0901020000000010060','4','1','million kWh','百萬千瓦時','https://www.stat.go.jp/data/nenkan/76nenkan/11.html','電力事業者的發電量，按財政年度計；不等於日本發電總量或裝機容量。'),
]
TOPICS = [('population','人口'),('economy','經濟與工作'),('living','收入與生活'),('education','教育'),('health','健康'),('environment','環境與能源'),('technology','科技與研究'),('culture','文化與出行'),('safety','公共安全')]
TRADE_ROWS = None


def objects(value):
    return value if isinstance(value, list) else [value]


class TradeTable(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_row = False
        self.in_cell = False
        self.row = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.in_row, self.row = True, []
        elif self.in_row and tag in ('td', 'th'):
            self.in_cell = True
            self.row.append('')

    def handle_data(self, data):
        if self.in_cell:
            self.row[-1] += data

    def handle_endtag(self, tag):
        if tag in ('td', 'th'):
            self.in_cell = False
        elif tag == 'tr' and self.in_row:
            self.rows.append([x.strip() for x in self.row])
            self.in_row = False


def fetch_trade(series):
    global TRADE_ROWS
    item_id, _, label, _, _, _, _, unit, source, description = series
    if TRADE_ROWS is None:
        with urlopen(Request(source, headers={'User-Agent':'Mozilla/5.0 Japan-statistics-viewer/1.0'}), timeout=60) as response:
            if response.geturl() != source:
                raise ValueError('Unexpected customs redirect')
            html = response.read().decode('shift_jis')
        if '確定値' not in html or '千円' not in html:
            raise ValueError('Unexpected customs release status or unit')
        table = TradeTable()
        table.feed(html)
        entries = {}
        for row in table.rows:
            if len(row) != 3 or not re.fullmatch(r'\d{4}', row[0]):
                continue
            if row[0] in entries or not all(re.fullmatch(r'[\d,]+', x) for x in row[1:]):
                raise ValueError('Duplicate or invalid customs observation')
            entries[row[0]] = [int(x.replace(',', '')) / 1000 for x in row[1:]]
        if len(entries) < 10:
            raise ValueError('Insufficient customs observations')
        TRADE_ROWS = entries
    latest = max(TRADE_ROWS)
    column = 0 if item_id == 'exports' else 1
    rows = [{'period':year,'value':values[column],'status':'確定值（可修訂）','note':''} for year,values in sorted(TRADE_ROWS.items()) if int(year) >= int(latest)-9]
    return {'id':item_id,'label':label,'value':rows[-1]['value'],'unit':unit,'period':latest,'status':rows[-1]['status'],'sourceUrl':source,'dataUrl':source,'description':description,'officialName':'Value of exports (total)' if column == 0 else 'Value of imports (total)','statCode':'customs-year','statName':'Trade Statistics of Japan','observations':rows}


def read_snapshot():
    if not OUTPUT.exists():
        return {'checkedAt': None, 'topics': [{'id': k, 'label': label, 'items': []} for k, label in TOPICS]}
    text = OUTPUT.read_text(encoding='utf-8')
    if not text.startswith(PREFIX) or not text.rstrip().endswith(';'):
        raise ValueError('Invalid Japan snapshot wrapper')
    return json.loads(text[len(PREFIX):].rstrip()[:-1])


def fetch(series):
    item_id, topic, label, code, cycle, adjustment, unit_en, unit, source, description = series
    year = date.today().year
    start = { '1': f'{year-5}0100', '2': f'{year-10}1Q00', '3': f'{year-10}CY00', '4': f'{year-10}FY00' }[cycle]
    params = {'Lang':'EN','IndicatorCode':code,'RegionCode':'00000','Cycle':cycle,'RegionalRank':'2','IsSeasonalAdjustment':adjustment,'TimeFrom':start,'MetaGetFlg':'Y'}
    url = API + '?' + urlencode(params)
    req = Request(url, headers={'User-Agent':'Mozilla/5.0 Japan-statistics-viewer/1.0', 'Accept':'application/json'})
    with urlopen(req, timeout=60) as response:
        if not response.geturl().startswith(API + '?'):
            raise ValueError('Unexpected redirect')
        data = json.load(response)['GET_STATS']
    if data['RESULT']['status'] != '0':
        raise ValueError('Official API rejected request')
    table = data['STATISTICAL_DATA']
    classes = {x['@id']: objects(x['CLASS']) for x in table['CLASS_INF']['CLASS_OBJ']}
    units = {x['@code']: x['$'] for x in classes['unit']}
    indicators = {x['@code']: x['@name'] for x in classes['indicator']}
    stats = {x['@code']: x['$'] for x in objects(table['TABLE_INF']['STAT_NAME'])}
    if set(indicators) != {code}:
        raise ValueError('Unexpected indicator')
    rows = []
    seen = set()
    stat_codes = set()
    for obj in objects(table['DATA_INF']['DATA_OBJ']):
        value = obj['VALUE']
        if any(value.get(k) != v for k,v in {'@indicator':code,'@regionCode':'00000','@cycle':cycle,'@regionRank':'2','@isSeasonal':adjustment}.items()):
            raise ValueError('Unexpected scope or frequency')
        if units.get(value['@unit']) != unit_en:
            raise ValueError(f'Unexpected unit {units.get(value["@unit"])} (expected {unit_en})')
        stat_codes.add(value['@stat'])
        raw = value['@time']
        patterns = {'1':r'(\d{4})(\d{2})00','2':r'(\d{4})([1-4])Q00','3':r'(\d{4})CY00','4':r'(\d{4})FY00'}
        match = re.fullmatch(patterns[cycle], raw)
        if not match or raw in seen:
            raise ValueError('Invalid or duplicate period')
        seen.add(raw)
        period = f'{match[1]}-{match[2]}' if cycle == '1' else f'{match[1]}-Q{match[2]}' if cycle == '2' else match[1] + ('-FY' if cycle == '4' else '')
        raw_value = value['$']
        try:
            numeric = float(raw_value)
            if not math.isfinite(numeric):
                raise ValueError('Non-finite value')
        except (ValueError, TypeError):
            if raw_value not in ('-', '...', '***', 'x', 'X', ''):
                raise ValueError(f'Unexpected value: {raw_value}')
            numeric = None
        flag = value.get('@isProvisional')
        if flag not in ('0', '1'):
            raise ValueError('Unknown release flag')
        note = obj.get('CELL_ANNOTATIONS', {}).get('$', '')
        status = '人口估計（基期及發布狀態見原報）' if topic == 'population' else '速報' if flag == '1' else '官方未標速報（可能修訂）'
        rows.append({'period':period,'value':numeric,'status':status,'note':note})
    rows.sort(key=lambda x:x['period'])
    if not rows or not any(x['value'] is not None for x in rows):
        raise ValueError('No observations')
    if len(stat_codes) != 1 or not stat_codes.issubset(stats):
        raise ValueError('Unexpected or mixed source survey')
    latest = rows[-1]['period']
    if cycle == '1':
        end = int(latest[:4]) * 12 + int(latest[5:7]) - 1
        rows = [x for x in rows if int(x['period'][:4]) * 12 + int(x['period'][5:7]) - 1 >= end - 59]
    elif cycle == '2':
        end = int(latest[:4]) * 4 + int(latest[-1]) - 1
        rows = [x for x in rows if int(x['period'][:4]) * 4 + int(x['period'][-1]) - 1 >= end - 39]
    else:
        rows = [x for x in rows if int(x['period'][:4]) >= int(latest[:4]) - 9]
    stat_code = next(iter(stat_codes))
    last = rows[-1]
    return {'id':item_id,'label':label,'value':last['value'],'unit':unit,'period':last['period'],'status':last['status'],'sourceUrl':source,'dataUrl':url,'description':description,'officialName':indicators[code],'statCode':stat_code,'statName':stats[stat_code],'observations':rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    snapshot = read_snapshot()
    old = {item['id']:item for topic in snapshot['topics'] for item in topic['items']}
    new = dict(old)
    failures = []
    for series in SERIES:
        try:
            result = fetch_trade(series) if series[0] in ('exports', 'imports') else fetch(series)
            previous = old.get(series[0])
            if previous and result['period'] < previous['period']:
                raise ValueError('Latest period moved backwards')
            if previous and (result['statCode'] != previous['statCode'] or result['officialName'] != previous['officialName']):
                if series[0] not in ('exports','imports') or previous['statCode'] != '20160102' or result['statCode'] != 'customs-year':
                    raise ValueError('Source survey or series definition changed; review manually')
                prior = {row['period']:row['value'] for row in previous['observations'] if row['value'] is not None}
                overlap = [row for row in result['observations'] if row['period'] in prior]
                if not overlap or any(abs(prior[row['period']] - row['value']) > .5 for row in overlap):
                    raise ValueError('Customs annual series does not match prior dashboard values')
            new[series[0]] = result
            print(f'{series[0]}: {result["period"]} {result["value"]} {result["unit"]}')
        except Exception as error:
            failures.append(series[0])
            print(f'{series[0]}: {error}', file=sys.stderr)
        time.sleep(0.25)
    topics = [{'id': key, 'label':label, 'items':[new[s[0]] for s in SERIES if s[1] == key and s[0] in new]} for key,label in TOPICS]
    if topics != snapshot['topics']:
        snapshot = {'checkedAt':date.today().isoformat(), 'topics':topics}
        if args.write:
            OUTPUT.write_text(PREFIX + json.dumps(snapshot, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
        print('Validated snapshot changed; ' + ('written' if args.write else 'dry run only'))
    else:
        print('No changes')
    if failures:
        print('Failed sources; previous values retained: ' + ', '.join(failures), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
