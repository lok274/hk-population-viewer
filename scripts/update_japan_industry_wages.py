"""Refresh official Japan industry wages from the MHLW annual final reports."""
import argparse
from datetime import date
from html.parser import HTMLParser
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

import openpyxl
import xlrd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist/japan-industry-wages-snapshot.js'
PREFIX = 'window.JAPAN_INDUSTRY_WAGES = '
INDEX = 'https://www.mhlw.go.jp/toukei/list/30-1a.html'
INDUSTRIES = {
 '鉱業,採石業等':'採礦及採石', '建設業':'建造業', '製造業':'製造業', '電気・ガス業':'電力及燃氣',
 '情報通信業':'資訊及通訊', '運輸業,郵便業':'運輸及郵政', '卸売業,小売業':'批發及零售', '金融業,保険業':'金融及保險',
 '不動産・物品賃貸業':'房地產及物品租賃', '学術研究等':'學術研究等', '飲食サービス業等':'飲食服務等',
 '生活関連サービス等':'生活相關服務等', '教育,学習支援業':'教育及學習支援', '医療,福祉':'醫療及福利',
 '複合サービス事業':'綜合服務', 'その他のサービス業':'其他服務',
}

def norm(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value))).replace('，', ',').replace('、', ',')

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.current = None; self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a': self.current = [dict(attrs).get('href', ''), '']
    def handle_data(self, data):
        if self.current is not None: self.current[1] += data
    def handle_endtag(self, tag):
        if tag == 'a' and self.current is not None:
            self.links.append(self.current); self.current = None

def fetch(url):
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'www.mhlw.go.jp':
        raise ValueError('Unexpected source URL')
    with urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0 Japan official statistics'}), timeout=60) as response:
        if urlparse(response.url).hostname != 'www.mhlw.go.jp': raise ValueError('Unexpected redirect')
        data = response.read(8_000_001)
    if not data or len(data) > 8_000_000: raise ValueError('Empty or oversized download')
    return data

def page_links(url):
    raw=fetch(url)
    try: html=raw.decode('utf-8')
    except UnicodeDecodeError: html=raw.decode('cp932')
    parser=Links(); parser.feed(html)
    return [(urljoin(url,href),norm(label)) for href,label in parser.links]

def year_in(text):
    normalized=norm(text)
    western=re.search(r'(20\d{2})', normalized)
    if western: return int(western.group(1))
    era=re.search(r'(令和|平成)(元|\d+)年', normalized)
    if not era: raise ValueError(f'No year in {text}')
    return (2018 if era.group(1)=='令和' else 1988) + (1 if era.group(2)=='元' else int(era.group(2)))

def reports():
    found={}
    for url, label in page_links(INDEX):
        if '年分結果確報' not in label: continue
        year=year_in(label)
        if year in found and found[year] != url: raise ValueError('Duplicate annual report')
        found[year]=url
    if len(found)<10: raise ValueError('Expected at least ten annual reports')
    latest=max(found)
    wanted=list(range(latest-9,latest+1))
    if not all(y in found for y in wanted): raise ValueError('Missing annual report')
    return [(y,found[y]) for y in wanted]

def parse_report(year, report):
    tables=[url for url,label in page_links(report) if '第1表' in label and '月間現金給与額' in label and url.lower().endswith(('.xls','.xlsx'))]
    if len(tables)!=1: raise ValueError(f'{year}: expected exactly one annual wage table')
    url=tables[0]; raw=fetch(url)
    if url.lower().endswith('.xlsx'):
        book=openpyxl.load_workbook(BytesIO(raw),read_only=True,data_only=True)
        sheet=book['給与額']; rows=list(sheet.iter_rows(values_only=True))
    else:
        sheet=xlrd.open_workbook(file_contents=raw).sheet_by_name('給与額')
        rows=[sheet.row_values(i) for i in range(sheet.nrows)]
    header=' '.join(str(v) for row in rows[:7] for v in row if v is not None)
    h=norm(header)
    if year_in(h)!=year or '事業所規模5人以上' not in h or '月間現金給与額' not in h or '現金給与総額' not in h:
        raise ValueError(f'{year}: unexpected table header')
    expected_columns = {
        2: '現金給与総額', 4: 'きまって支給する給与', 6: '所定内給与',
        8: '所定外給与', 10: '特別に支払われた給与',
    }
    for index, expected in expected_columns.items():
        heading = norm(''.join(str(row[index] or '') for row in rows[2:6]))
        if expected not in heading or norm(rows[6][index] or '') != '円':
            raise ValueError(f'{year}: unexpected heading or unit in column {index + 1}')
    values={}
    for row in rows[7:]:
        label=norm(row[0] or '')
        if label in ('一般労働者','パートタイム労働者','事業所規模30人以上'): break
        if label in INDUSTRIES:
            amounts=[row[index] for index in (2,4,6,8,10)]
            if label in values or any(isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0 or not float(value).is_integer() for value in amounts):
                raise ValueError(f'{year}: invalid or duplicate industry {label}')
            values[label]=[int(value) for value in amounts]
    if set(values)!=set(INDUSTRIES): raise ValueError(f'{year}: missing industries {set(INDUSTRIES)-set(values)}')
    return {'year':year,'reportUrl':report,'sourceUrl':url,'values':[values[label] for label in INDUSTRIES]}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    old=None
    if OUTPUT.exists():
        text=OUTPUT.read_text(encoding='utf-8').strip()
        if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Unexpected existing snapshot')
        old=json.loads(text[len(PREFIX):-1])
    observations=[parse_report(year,url) for year,url in reports()]
    if old and observations[-1]['year'] < old['observations'][-1]['year']: raise ValueError('Latest year moved backwards')
    payload={'labels':list(INDUSTRIES.values()),'observations':observations}
    changed=not old or any(old.get(k)!=v for k,v in payload.items())
    payload['checkedAt']=date.today().isoformat() if changed else old['checkedAt']
    if args.write and changed: OUTPUT.write_text(PREFIX+json.dumps(payload,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
    print(f'{observations[0]["year"]}–{observations[-1]["year"]}; {len(INDUSTRIES)} industries; changed={changed}; written={args.write and changed}')

if __name__=='__main__':
    try: main()
    except Exception as error:
        print(f'Japan wage update failed; existing snapshot retained: {error}',file=sys.stderr);sys.exit(1)
