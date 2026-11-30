#!/usr/bin/env python3
"""Refresh Hong Kong GDP and economic indicators from official C&SD tables."""
import argparse
import datetime
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
GDP = ROOT / 'dist/economic-data.js'
INDICATORS = ROOT / 'dist/indicator-data.js'
TABLES = {
    'growth': ('310-30001', 'Percentage change of Gross Domestic Product (GDP) and selected major expenditure components in real terms'),
    'levels': ('310-31001', 'Gross Domestic Product (GDP), implicit price deflator of GDP and per capita GDP'),
    'inflation': ('510-60001', 'Consumer Price Indices'),
    'unemployment': ('210-06101', 'Statistics on labour force, employment, unemployment and underemployment'),
    'earnings': ('210-06319', 'Median monthly employment earnings (excluding Chinese New Year bonus/double pay) of employed persons by sex'),
    'trade': ('410-50001', 'External merchandise trade aggregate figures'),
}


def download(key):
    table, title = TABLES[key]
    url = f'https://www.censtatd.gov.hk/api/get.php?id={table}&lang=en&full_series=1'
    request = urllib.request.Request(url, headers={'User-Agent': 'Python Request', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.load(response)
    if data.get('header', {}).get('status', {}).get('code') != 0 or not data['header'].get('title', '').startswith(title) or 'Census and Statistics Department' not in data['header'].get('source', '') or not isinstance(data.get('dataSet'), list):
        raise ValueError(f'Unexpected C&SD response: {table}')
    return data['dataSet']


def select(rows, **criteria):
    matched = [r for r in rows if all(r.get(k, '') == v for k, v in criteria.items())]
    numeric = [r for r in matched if isinstance(r.get('figure'), (int, float)) and not isinstance(r['figure'], bool) and math.isfinite(r['figure'])]
    if numeric:
        latest = max(r['period'] for r in numeric)
        for row in matched:
            period = row['period']
            # Incomplete current-year annual totals are normally listed as N.A.
            eligible = criteria.get('freq') != 'Y' or (re.fullmatch(r'\d{4}', period) and int(period) < datetime.date.today().year)
            if eligible and period > latest and row not in numeric:
                raise ValueError(f'Latest C&SD observation is unavailable: {criteria} {period} {row.get("sd_value")}')
    return numeric


def by_period(rows):
    result = {}
    for row in rows:
        period = row['period']
        if period in result:
            raise ValueError(f'Duplicate period {period}')
        result[period] = row
    return result


def value(row):
    symbol = row.get('sd_value', '')
    statuses = {'': '表列數字', 'r': '修訂數字', 'p': '臨時數字', '[φ3]': '小於0.05%的變動'}
    if symbol not in statuses:
        raise ValueError(f'Unrecognised C&SD status: {symbol!r}')
    return row['figure'], statuses[symbol]


def source(key):
    table = TABLES[key][0]
    return {'title': f'政府統計處：表 {table}', 'url': f'https://www.censtatd.gov.hk/tc/web_table.html?id={table}'}


def observation(period, row, unit, basis, key):
    n, status = value(row)
    return dict(period=period, value=n, unit=unit, status=status, basis=basis, source=source(key))


def last_matching(*groups, count=1):
    maps = [by_period(g) for g in groups]
    if any(not m for m in maps) or len({max(m) for m in maps}) != 1:
        raise ValueError('C&SD series latest periods do not match')
    periods = sorted(set.intersection(*(set(m) for m in maps)))
    if len(periods) < count:
        raise ValueError('Insufficient matching C&SD periods')
    return periods[-count:], maps


def build(data):
    growth, levels = data['growth'], data['levels']
    annual = select(growth, freq='Y', GDP_COMPONENT='', sv='CON', svDesc='Year-on-year % change')
    periods, (annual_map,) = last_matching(annual, count=6)
    if any(not re.fullmatch(r'\d{4}', p) for p in periods) or any(int(b) != int(a) + 1 for a, b in zip(periods, periods[1:])):
        raise ValueError('GDP annual periods are not consecutive')
    annual_growth = [dict(year=int(p), percent=value(annual_map[p])[0], unit='%', status=value(annual_map[p])[1], source=source('growth')) for p in periods]
    current = select(levels, freq='Y', sv='CUR', svDesc='HK$ million')
    capita = select(levels, freq='Y', sv='CURPGDP', svDesc='HK$')
    periods, maps = last_matching(current, capita)
    year = periods[-1]
    if not re.fullmatch(r'\d{4}', year): raise ValueError('Invalid GDP year')
    level_values = [value(m[year]) for m in maps]
    if any(v <= 0 for v, _ in level_values): raise ValueError('Non-positive GDP')
    annual_snapshot = dict(year=int(year), currentPriceGdp=dict(value=level_values[0][0], unit='百萬港元', status=level_values[0][1], source=source('levels')), perCapitaGdp=dict(value=level_values[1][0], unit='港元', status=level_values[1][1], source=source('levels')))
    yoy = select(growth, freq='Q', GDP_COMPONENT='', sv='CON', svDesc='Year-on-year % change')
    qoq = select(growth, freq='Q', sv='SA1', svDesc='Quarter-to-quarter % change')
    periods, maps = last_matching(yoy, qoq)
    q = periods[-1]
    if not re.fullmatch(r'\d{4}(03|06|09|12)', q): raise ValueError('Invalid GDP quarter')
    quarter_values = [value(m[q]) for m in maps]
    quarter = dict(year=int(q[:4]), quarter=int(q[4:]) // 3, yearOnYear=dict(percent=quarter_values[0][0], unit='%', status=quarter_values[0][1], source=source('growth')), seasonallyAdjustedQuarterOnQuarter=dict(percent=quarter_values[1][0], unit='%', status=quarter_values[1][1], source=source('growth')))
    economy = dict(annualRealGrowth=annual_growth, annualSnapshot=annual_snapshot, latestQuarter=quarter)

    cpi = data['inflation']
    periods, (a,) = last_matching(select(cpi, freq='Y', sv='CC_CM_1920', svDesc='Year-on-year % change'), count=6)
    if any(not re.fullmatch(r'\d{4}', p) for p in periods) or any(int(b) != int(a) + 1 for a,b in zip(periods, periods[1:])): raise ValueError('Invalid CPI years')
    annual_cpi = [observation({'year': int(p)}, a[p], '%', '全年平均綜合消費物價指數較上年', 'inflation') for p in periods]
    periods, maps = last_matching(select(cpi, freq='M', sv='CC_CM_1920', svDesc='Year-on-year % change'), select(cpi, freq='M', sv='CC_CM_1920', svDesc='Index'))
    p = periods[-1]; year, month = month_period(p)
    inflation = dict(annual=annual_cpi, latestYoY=observation(dict(year=year,month=month), maps[0][p], '%', f'綜合消費物價指數較{year-1}年{month}月', 'inflation'), latestIndex=observation(dict(year=year,month=month), maps[1][p], '指數（2019年10月至2020年9月=100）', f'{year}年{month}月綜合消費物價指數水平', 'inflation'))

    periods, (u,) = last_matching(select(data['unemployment'], freq='M3M', SEX='', sv='SAUR', svDesc='(%)'), count=6)
    if any(month_index(b) != month_index(a)+1 for a,b in zip(periods,periods[1:])): raise ValueError('Missing unemployment periods')
    rolling = []
    for p in periods:
        year,month=month_period(p); start = month_index(p)-2; sy,sm = divmod(start,12)
        rolling.append(observation(dict(year=year,startYear=sy,startMonth=sm+1,endMonth=month),u[p],'%','經季節性調整；該三個月期間的失業人口佔勞動人口比例','unemployment'))
    unemployment = dict(rolling=rolling)

    earnings_rows=data['earnings']; filt=dict(freq='Q',sv='MDNMEEEM_XBONUS',svDesc='HK$')
    groups=[select(earnings_rows, SEX=s, **filt) for s in ('','F','M')]
    groups=[[r for r in g if r['period'].endswith('03')] for g in groups]
    periods,maps=last_matching(*groups,count=6)
    if any(int(b[:4]) != int(a[:4])+1 for a,b in zip(periods,periods[1:])): raise ValueError('Missing first-quarter earnings')
    basis='第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）'
    total=[observation(dict(year=int(p[:4]),quarter=1),maps[0][p],'港元／月',basis+'：合計','earnings') for p in periods]
    p=periods[-1]; per=dict(year=int(p[:4]),quarter=1)
    earnings=dict(total=total,female=observation(per,maps[1][p],'港元／月',basis+'：女性','earnings'),male=observation(per,maps[2][p],'港元／月',basis+'：男性','earnings'))

    trade_rows=data['trade']; im=select(trade_rows,freq='M',sv='VAL_IM',svDesc='HK$ million'); ex=select(trade_rows,freq='M',sv='VAL_TX',svDesc='HK$ million')
    iy=select(trade_rows,freq='M',sv='VAL_IM',svDesc='Year-on-year % change'); ey=select(trade_rows,freq='M',sv='VAL_TX',svDesc='Year-on-year % change'); bal=select(trade_rows,freq='M',sv='BAL',svDesc='HK$ million')
    periods,maps=last_matching(im,ex,iy,ey,bal,count=8)
    if any(month_index(b) != month_index(a)+1 for a,b in zip(periods,periods[1:])): raise ValueError('Missing monthly trade periods')
    monthly=[]
    for p in periods:
        year,month=month_period(p); per=dict(year=year,month=month)
        monthly.append(dict(imports=observation(per,maps[0][p],'百萬港元','當月商品進口貨值（到岸價）','trade'),exports=observation(per,maps[1][p],'百萬港元','當月商品整體出口貨值（離岸價）','trade')))
    p=periods[-1]; year,month=month_period(p); per=dict(year=year,month=month)
    trade=dict(monthly=monthly,importYoY=observation(per,maps[2][p],'%',f'與{year-1}年{month}月比較','trade'),exportYoY=observation(per,maps[3][p],'%',f'與{year-1}年{month}月比較','trade'),balance=observation(per,maps[4][p],'百萬港元',f'{year}年{month}月商品整體出口貨值減商品進口貨值（官方表列；分項四捨五入後相減可能不同）','trade'))
    return economy, dict(inflation=inflation,unemployment=unemployment,earnings=earnings,trade=trade)


def month_period(p):
    if not re.fullmatch(r'\d{4}(0[1-9]|1[0-2])', p): raise ValueError(f'Invalid month {p}')
    return int(p[:4]), int(p[4:])


def month_index(p):
    y,m=month_period(p); return y*12+m-1


def read_old():
    script = "const a=await import('./dist/economic-data.js');const b=await import('./dist/indicator-data.js');console.log(JSON.stringify({economy:a.economy,indicators:Object.fromEntries(['inflation','unemployment','earnings','trade'].map(k=>[k,b.getIndicator(k)]))}));"
    return json.loads(subprocess.check_output(['node','--input-type=module','-e',script],cwd=ROOT,text=True,encoding='utf-8'))


def newest(d):
    return [d['economy']['annualRealGrowth'][-1]['year']*100, d['economy']['annualSnapshot']['year']*100, d['economy']['latestQuarter']['year']*100+d['economy']['latestQuarter']['quarter']*3, d['indicators']['inflation']['annual'][-1]['period']['year']*100, d['indicators']['inflation']['latestYoY']['period']['year']*100+d['indicators']['inflation']['latestYoY']['period']['month'], d['indicators']['unemployment']['rolling'][-1]['period']['year']*100+d['indicators']['unemployment']['rolling'][-1]['period']['endMonth'], d['indicators']['earnings']['total'][-1]['period']['year']*100+3, d['indicators']['trade']['monthly'][-1]['imports']['period']['year']*100+d['indicators']['trade']['monthly'][-1]['imports']['period']['month']]


def write_candidates(candidates):
    staged, backups, replaced = {}, {}, []
    try:
        for path, text in candidates:
            for collection, content in ((staged, text.encode('utf-8')), (backups, path.read_bytes())):
                with tempfile.NamedTemporaryFile('wb', dir=path.parent, delete=False) as f:
                    collection[path] = f.name
                    f.write(content)
        for path, _ in candidates:
            os.replace(staged[path], path)
            replaced.append(path)
    except Exception:
        for path in reversed(replaced):
            os.replace(backups[path], path)
        raise
    finally:
        for temporary in (*staged.values(), *backups.values()):
            if os.path.exists(temporary): os.unlink(temporary)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--write',action='store_true'); parser.add_argument('--dry-run',action='store_true'); args=parser.parse_args()
    old=read_old(); economy, indicators=build({k:download(k) for k in TABLES})
    for item in old['indicators'].values(): item.pop('checkedOn',None)
    candidate=dict(economy=economy,indicators=indicators)
    if any(a<b for a,b in zip(newest(candidate),newest(old))): raise ValueError('Source periods are older than existing data')
    if candidate==old: print('No observations changed'); return
    gdp_text=GDP.read_text(encoding='utf-8'); prefix=gdp_text.split('export const economy = validateEconomy(',1)[0]
    gdp_text=prefix+'export const economy = validateEconomy('+json.dumps(economy,ensure_ascii=False,indent=2)+');\n'
    indicator_text=INDICATORS.read_text(encoding='utf-8'); before=indicator_text.split('const checkedOn = ',1)[0]; after='const domains = '+indicator_text.split('const domains = ',1)[1]
    checked=datetime.date.today().isoformat(); block=f"const checkedOn = '{checked}';\n"
    for key, item in indicators.items(): block+=f"const {key} = "+json.dumps(dict(checkedOn=checked,**item),ensure_ascii=False,indent=2)+';\n'
    indicator_text=before+block+'\n'+after
    print('Validated C&SD GDP, CPI, unemployment, earnings and trade; candidate differs')
    if args.write:
        write_candidates([(GDP,gdp_text),(INDICATORS,indicator_text)])
        print('Wrote validated observations')


if __name__ == '__main__': main()
