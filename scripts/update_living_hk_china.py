#!/usr/bin/env python3
"""Refresh separate HK and mainland living snapshots from government sources."""
import argparse
import datetime as dt
import json
import os
import re
import tempfile
import urllib.request
from pathlib import Path

from update_china_economy import document, documents
from update_china_population_detail import discover_annual

ROOT = Path(__file__).resolve().parent.parent


def hk_table(table, title):
    request = urllib.request.Request(
        f'https://www.censtatd.gov.hk/api/get.php?id={table}&lang=en&full_series=1',
        headers={'User-Agent': 'Python Request', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=90) as response:
        data = json.load(response)
    header = data['header']
    if header['status']['code'] != 0 or not header['title'].startswith(title) or 'Census and Statistics Department' not in header['source']:
        raise ValueError(f'Unexpected HK table: {table}')
    return data['dataSet']


def row_value(rows, **wanted):
    found = [row for row in rows if all(row.get(k) == v for k, v in wanted.items())]
    if len(found) != 1 or type(found[0].get('figure')) not in (int, float) or found[0].get('sd_value') not in ('', 'r', 'p'):
        raise ValueError(f'Missing, duplicate or unexpected observation: {wanted}')
    value = found[0]['figure']
    if not 0 <= value < 10_000_000:
        raise ValueError('Unexpected value')
    return value, {'': '表列數字', 'r': '修訂數字', 'p': '臨時數字'}[found[0]['sd_value']]


def hk():
    income = hk_table('130-06610', 'Median monthly household income by type of housing')
    periods = sorted({r['period'] for r in income if r.get('freq') == 'Y' and r.get('sv') == 'MED_DH_INC' and re.fullmatch(r'\d{4}', str(r.get('period', ''))) and isinstance(r.get('figure'), (int, float))})
    if not periods or int(periods[-1]) < 2025:
        raise ValueError('Missing recent HK annual income')
    year = periods[-1]
    categories = [('', '全部家庭住戶', 'Total'), (1, '公營租住房屋', 'Public rental housing'), (2, '資助自置居所', 'Subsidised home ownership housing'), (3, '私人永久性房屋', 'Private permanent housing')]
    values = []
    for code, label, description in categories:
        value, status = row_value(income, freq='Y', period=year, sv='MED_DH_INC', svDesc='HK$', LQTYPE=code, LQTYPEDesc=description)
        values.append({'label': label, 'value': value, 'status': status})
    expenditure = hk_table('140-09006', '2024/25 Household Expenditure Survey - Average monthly household expenditure')
    expense = []
    for code, label, desc in [('', '全部住戶', 'Total'), (1, '公營房屋', 'Public housing'), (2, '資助房屋', 'Subsidised housing'), ('3_temp', '私人房屋', 'Private housing')]:
        amount, status = row_value(expenditure, GROUP='S2', GROUPDesc='Housing', LQTYPE=code, LQTYPEDesc=desc, freq='Y', period='2024', sv='AVG_HOUSE_EXPD', svDesc='HK$')
        expense.append({'label': label, 'value': amount, 'status': status})
    return {'income': {'period': year, 'unit': '港元／家庭住戶／月', 'source': 'https://www.censtatd.gov.hk/tc/web_table.html?id=130-06610', 'rows': values}, 'housing': {'period': '2024/25', 'unit': '港元／住戶／月', 'source': 'https://www.censtatd.gov.hk/tc/web_table.html?id=140-09006', 'rows': expense}}


def china():
    year, url = discover_annual()
    _, text = document(url)
    if f'中华人民共和国{year}年国民经济和社会发展统计公报' not in text:
        raise ValueError('Annual bulletin title mismatch')
    pattern = r'低收入组人均可支配收入(\d+)元，中间偏下收入组人均可支配收入(\d+)元，中间收入组人均可支配收入(\d+)元，中间偏上收入组人均可支配收入(\d+)元，高收入组人均可支配收入(\d+)元'
    matches = set(re.findall(pattern, text))
    if len(matches) != 1:
        raise ValueError('Income quintiles missing or ambiguous')
    values = list(map(int, next(iter(matches))))
    if not all(0 < n < 1_000_000 for n in values) or values != sorted(values):
        raise ValueError('Unexpected income quintiles')
    title, groups, expense_url = documents(r'(\d{4})年居民收入和消费支出情况')
    expense_year = groups[0]
    _, expense_text = document(expense_url)
    if title not in expense_text:
        raise ValueError('Expenditure source title mismatch')
    found = set(re.findall(r'人均居住消费支出(\d+)元', expense_text))
    if len(found) != 1 or not 0 < int(next(iter(found))) < 100_000:
        raise ValueError('Housing consumption missing or ambiguous')
    def annual_amount(pattern, name):
        candidates = {int(value) for value in re.findall(pattern, expense_text)}
        if len(candidates) != 1 or not 0 <= next(iter(candidates)) < 1_000_000:
            raise ValueError(f'{name}: missing or ambiguous official value')
        return candidates.pop()

    def series(items):
        return {'period': expense_year, 'unit': '人民幣元／人／年', 'source': expense_url,
                'rows': [{'label': label, 'value': annual_amount(pattern, label), 'status': '已公布'}
                         for label, pattern in items]}

    incomes = [
        ('工資性收入', r'全国居民人均工资性收入(\d+)元'),
        ('經營淨收入', r'人均经营净收入(\d+)元'),
        ('財產淨收入', r'人均财产净收入(\d+)元'),
        ('轉移淨收入', r'人均转移净收入(\d+)元'),
    ]
    consumption = [(label, rf'人均{original}消费支出(\d+)元') for label, original in (
        ('食品煙酒', '食品烟酒'), ('衣着', '衣着'), ('居住', '居住'), ('生活用品及服務', '生活用品及服务'),
        ('交通通信', '交通通信'), ('教育文化娛樂', '教育文化娱乐'), ('醫療保健', '医疗保健'), ('其他用品及服務', '其他用品及服务'))]
    regional_income = [
        ('全國平均', r'全国居民人均可支配收入(\d+)元'),
        ('城鎮平均', r'城镇居民人均可支配收入(\d+)元'),
        ('農村平均', r'农村居民人均可支配收入(\d+)元'),
        ('全國中位數', r'全国居民人均可支配收入中位数(\d+)元'),
        ('城鎮中位數', r'城镇居民人均可支配收入中位数(\d+)元'),
        ('農村中位數', r'农村居民人均可支配收入中位数(\d+)元'),
    ]
    regional_spending = [
        ('全國平均', r'全国居民人均消费支出(\d+)元'),
        ('城鎮平均', r'城镇居民人均消费支出(\d+)元'),
        ('農村平均', r'农村居民人均消费支出(\d+)元'),
    ]
    result = {'income': {'period': str(year), 'unit': '人民幣元／人／年', 'source': url, 'rows': [{'label': name, 'value': value, 'status': '已公布'} for name, value in zip(['低收入組', '中間偏下收入組', '中間收入組', '中間偏上收入組', '高收入組'], values)]}, 'housing': {'period': expense_year, 'unit': '人民幣元／人／年', 'source': expense_url, 'rows': [{'label': '人均居住消費支出', 'value': int(next(iter(found))), 'status': '已公布'}]},
              'income-sources': series(incomes), 'consumption': series(consumption),
              'regional-income': series(regional_income), 'regional-spending': series(regional_spending)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', choices=['hk', 'china'], required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = hk() if args.region == 'hk' else china()
    path = ROOT / 'dist' / f'{args.region}-living-snapshot.js'
    prefix = 'window.LIVING_SNAPSHOT = '
    previous = json.loads(path.read_text(encoding='utf-8')[len(prefix):-2]) if path.exists() else None
    if previous and any(data[k]['period'] < previous[k]['period'] for k in data if k in previous):
        raise ValueError('Source period went backwards')
    if previous and {k: v for k, v in previous.items() if k != 'checkedAt'} == data:
        print('No changes')
        return
    data['checkedAt'] = dt.date.today().isoformat()
    output = prefix + json.dumps(data, ensure_ascii=False, indent=2) + ';\n'
    if args.write:
        name = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=path.parent, delete=False) as file:
                name = file.name
                file.write(output)
            os.replace(name, path)
        finally:
            if name and os.path.exists(name):
                os.unlink(name)
    print(f'Candidate {args.region} snapshot: income {data["income"]["period"]}, housing {data["housing"]["period"]}')


if __name__ == '__main__':
    main()
