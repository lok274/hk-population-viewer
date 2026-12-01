"""Refresh Japan fiscal and monetary data into a reviewable static snapshot."""
import argparse
from datetime import date
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from update_japan import fetch as dashboard_fetch

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/japan-fiscal-snapshot.js'
PREFIX = 'export const japanFiscal = '
DEBT_INDEX = 'https://www.mof.go.jp/jgbs/reference/gbb/data.htm'
BOJ = 'https://www.boj.or.jp/en/index.htm'
DEBT_LABELS = {'内国債':('bonds','國內發行國債'), '借入金':('borrowings','中央政府借款'), '政府短期証券':('bills','政府短期證券'), '合計':('debt-total','國債及借款合計'), '政府保証債務':('guarantees','政府擔保債務')}
ECON = [
 ('budget-revenue','budget','一般會計收入決算','1302010103000010000','4','1','billion yen','十億日圓','https://www.mof.go.jp/english/policy/budget/budget/index.html','決算為政府一般會計收入；包含借款收入，不是全部一般政府收入。'),
 ('budget-spending','budget','一般會計支出初始預算','1302010201000010000','4','1','billion yen','十億日圓','https://www.mof.go.jp/english/policy/budget/budget/index.html','初始預算不包括其後補充預算；不是實際決算，不能用它減收入決算計算赤字。'),
 ('overnight-rate','rates','市場無抵押隔夜拆息','0702020300000010010','1','1','% per annum','%（年率）','https://www.boj.or.jp/en/statistics/market/short/mutan/index.htm','市場利率按月顯示，與日本銀行政策指引目標不同。'),
]

class HTML(HTMLParser):
 def __init__(self):
  super().__init__(); self.links=[]; self.link=None; self.rows=[]; self.row=None; self.cell=None; self.text=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a': self.link=dict(attrs).get('href','')
  if tag=='tr': self.row=[]
  if tag in ('td','th') and self.row is not None: self.cell=''
 def handle_data(self,data):
  self.text.append(data)
  if self.cell is not None: self.cell+=data
 def handle_endtag(self,tag):
  if tag=='a' and self.link is not None: self.links.append(self.link); self.link=None
  if tag in ('td','th') and self.cell is not None: self.row.append(' '.join(self.cell.split())); self.cell=None
  if tag=='tr' and self.row is not None: self.rows.append(self.row); self.row=None

def page(url,host):
 parsed=urlparse(url)
 if parsed.scheme!='https' or parsed.hostname!=host: raise ValueError('Unexpected official URL')
 with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 Japan fiscal viewer'}),timeout=45) as response:
  final=urlparse(response.geturl())
  if final.scheme!='https' or final.hostname!=host: raise ValueError('Unexpected redirect')
  raw=response.read(4_000_001)
 if not raw or len(raw)>4_000_000: raise ValueError('Invalid response size')
 parser=HTML(); parser.feed(raw.decode('utf-8')); return parser

def debt_series():
 index=page(DEBT_INDEX,'www.mof.go.jp')
 urls={}
 for href in index.links:
  url=urljoin(DEBT_INDEX,href)
  match=re.fullmatch(r'https://www\.mof\.go\.jp/jgbs/reference/gbb/(\d{4})(03|06|09|12)\.html',url)
  if match: urls[match.group(1)+match.group(2)]=url
 months=sorted(urls)[-8:]
 if len(months)!=8: raise ValueError('Need eight official debt periods')
 ordinals=[int(x[:4])*4+int(x[4:])//3 for x in months]
 if any(b-a!=1 for a,b in zip(ordinals,ordinals[1:])): raise ValueError('Missing debt quarter')
 values={key:[] for key in DEBT_LABELS}
 for period in months:
  source=urls[period]; p=page(source,'www.mof.go.jp'); text=' '.join(p.text)
  expected=f'国債及び借入金並びに政府保証債務現在高（令和{int(period[:4])-2018}年{int(period[4:])}月末現在）'
  if expected not in text or '億円' not in text: raise ValueError('Unexpected debt report date, title or unit')
  found={}
  for row in p.rows:
   if row and row[0] in DEBT_LABELS:
    if row[0] in found or len(row)<2 or not re.fullmatch(r'[\d,]+',row[1]): raise ValueError('Invalid debt category')
    found[row[0]]=int(row[1].replace(',',''))
  if set(found)!=set(DEBT_LABELS): raise ValueError('Missing official debt category')
  if abs(found['内国債']+found['借入金']+found['政府短期証券']-found['合計'])>3: raise ValueError('Debt components do not match total')
  for key in values:
   values[key].append({'period':period[:4]+'-'+period[4:], 'value':found[key], 'status':'季度末公布值', 'note':source})
 items=[]
 for key,(ident,label) in DEBT_LABELS.items():
  rows=values[key]; latest=rows[-1]
  desc='日本中央政府籌資餘額，包含政府內部持有；不是合併後政府債務或淨債務。'
  if ident=='guarantees': desc='政府擔保的其他債務，與中央政府國債及借款合計分開列示，不能當作同一合計的分項。'
  items.append({'id':ident,'label':label,'unit':'億日圓','value':latest['value'],'period':latest['period'],'status':latest['status'],'observations':rows,'sourceUrl':latest['note'],'dataUrl':DEBT_INDEX,'description':desc,'statName':'財務省國債及借入金現在高'})
 return items

def policy(old):
 p=page(BOJ,'www.boj.or.jp'); text=' '.join(' '.join(p.text).split())
 pattern=r'The Bank will encourage the uncollateralized overnight call rate to remain at around ([0-9]+(?:\.[0-9]+)?) percent\.'
 matches=re.findall(pattern,text)
 if len(matches)!=1: raise ValueError('Policy guidance format not recognized; manual review needed')
 value=float(matches[0])
 if not math.isfinite(value) or value<0 or value>20: raise ValueError('Invalid policy guideline')
 previous=old.get('policy-rate')
 if previous and previous['value']!=value: raise ValueError('Policy guideline changed; verify dated BOJ statement and update manually')
 period=previous['period'] if previous else date.today().isoformat()
 row={'period':period,'value':value,'status':'截至核對日的政策指引','note':'日期為首次核對到此數值的日期，並非政策生效日期。'}
 return {'id':'policy-rate','label':'無抵押隔夜利率政策指引','unit':'%（年率）','value':value,'period':period,'status':row['status'],'observations':[row],'sourceUrl':BOJ,'dataUrl':BOJ,'description':'日本銀行鼓勵市場利率維持於約此水平；不是市場實際拆息。顯示日期為本快照首次核對該數值，不是生效日。程式只監測數值變化，更新政策需人工核對正式聲明。','statName':'日本銀行金融市場操作指引'}

def main():
 parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); args=parser.parse_args()
 if TARGET.exists():
  text=TARGET.read_text(encoding='utf-8').strip()
  if not text.startswith(PREFIX) or not text.endswith(';'): raise ValueError('Invalid snapshot')
  before=json.loads(text[len(PREFIX):-1])
 else: before={'checkedAt':'','topics':[]}
 old={x['id']:x for t in before['topics'] for x in t['items']}; items=dict(old); failures=[]
 for name,fn in [('debt',debt_series),('policy',lambda:[policy(old)])]:
  try:
   results=fn()
   for item in results:
    if item['id'] in old and item['id']!='policy-rate' and item['period']<old[item['id']]['period']: raise ValueError('Latest period moved backwards')
   items.update({x['id']:x for x in results}); print(name,'OK')
  except Exception as error: failures.append(name); print(name,error,file=sys.stderr)
 for spec in ECON:
  try:
   item=dashboard_fetch(spec); previous=old.get(item['id'])
   if previous and (item['period']<previous['period'] or item['statCode']!=previous['statCode'] or item['officialName']!=previous['officialName']): raise ValueError('Source or period changed unexpectedly')
   if any(row['value'] is not None and (not math.isfinite(row['value']) or (item['id']!='overnight-rate' and row['value']<0)) for row in item['observations']): raise ValueError('Invalid numeric observation')
   items[item['id']]=item; print(item['id'],item['period'],item['value'])
  except Exception as error: failures.append(spec[0]); print(spec[0],error,file=sys.stderr)
 if not old and failures: raise ValueError('Initial snapshot requires all sources')
 topics=[{'id':'rates','label':'金融及利率','items':[items[k] for k in ('policy-rate','overnight-rate') if k in items]}, {'id':'budget','label':'中央政府一般會計','items':[items[k] for k in ('budget-revenue','budget-spending') if k in items]}, {'id':'debt','label':'中央政府債務','items':[items[v[0]] for v in DEBT_LABELS.values() if v[0] in items]}]
 changed=topics!=before['topics']
 if changed and args.write: TARGET.write_text(PREFIX+json.dumps({'checkedAt':date.today().isoformat(),'topics':topics},ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
 print('changed=',changed,'failures=',len(failures))
 return int(bool(failures))
if __name__=='__main__':
 try: sys.exit(main())
 except Exception as error: print('Japan fiscal refresh failed:',error,file=sys.stderr); sys.exit(1)
