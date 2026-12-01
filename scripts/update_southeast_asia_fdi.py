"""Refresh the ASEANstats inward FDI by host country and activity snapshot."""

import argparse
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from html import unescape
import json
import math
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen


TARGET = Path(__file__).resolve().parents[1] / 'dist/southeast-asia-fdi-snapshot.js'
PREFIX = 'export const southeastAsiaFdi = '
SOURCE = 'https://data.aseanstats.org/fdi-by-ams-economic-sectors-inward'
QUERY = 'https://data.aseanstats.org/api/trade'
COUNTRIES = ('BN', 'KH', 'ID', 'LA', 'MY', 'MM', 'PH', 'SG', 'TH', 'TL', 'VN')
SECTORS = {
    'A': '農林漁業', 'B': '採礦及採石', 'C': '製造業',
    'D': '電力、燃氣、蒸汽及空調供應', 'E': '供水、污水、廢物及修復服務',
    'F': '建造業', 'G': '批發、零售及機動車輛維修',
    'H': '運輸及倉儲', 'I': '住宿及餐飲', 'J': '資訊及通訊',
    'K': '金融及保險', 'L': '地產', 'M': '專業、科學及技術活動',
    'N': '行政及支援服務', 'O': '公共行政、國防及強制社會保障',
    'P': '教育', 'Q': '醫療及社會工作', 'R': '藝術、娛樂及康樂',
    'S': '其他服務', 'Z': '未分類活動',
}
COUNTRY_NOTES = {
    'PH': '菲律賓的行業細分只包括股權資本淨額；債務工具淨投資及再投資收益包括在未分類活動。',
    'SG': '新加坡在專業、科學及技術活動（M）一併公布行政及支援服務（N），兩類不可重複計算。',
    'TL': '東帝汶的行業細分只在部分年份及行業有可用數值。',
    'VN': '越南在此官方表的所有行業及年份均標為 n.a.，官方沒有提供可用數值。',
}
MISSING = 'n.a'


def request(url, form=None):
    headers = {'User-Agent': 'Mozilla/5.0'}
    if form:
        headers.update({
            'Accept': 'application/json, text/plain, */*',
            'Referer': SOURCE,
            'X-Requested-With': 'XMLHttpRequest',
        })
    for attempt in range(3):
        try:
            query = Request(url, data=urlencode(form).encode() if form else None, headers=headers)
            with urlopen(query, timeout=30) as response:
                data = response.read(5_000_001)
            if len(data) > 5_000_000:
                raise ValueError('ASEANstats response exceeds expected size')
            return data.decode('utf-8')
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def portal_metadata():
    page = request(SOURCE)
    update = re.search(
        r'Last Data Update\s*</td>\s*<td[^>]*>\s*:\s*</td>\s*<td[^>]*>\s*(\d{2}-[A-Za-z]{3}-\d{4})',
        page,
    )
    select = re.search(r'<select\b[^>]*\bid="Year"[^>]*>(.*?)</select>', page, re.S)
    if 'FDI.HOS.X.SECT' not in page or not update or not select:
        raise ValueError('ASEANstats FDI indicator, update date or periods not found')
    years = sorted(set(re.findall(r'<option\b[^>]*\bvalue="(\d{4})"', select[1])))[-10:]
    if not years or int(years[-1]) > date.today().year:
        raise ValueError('Unexpected ASEANstats FDI periods')
    if not all(phrase in page for phrase in ('n.a (not available)', 'net equity capital component',
                                             'administrative and support service')):
        raise ValueError('ASEANstats FDI coverage notes changed')
    published = datetime.strptime(update[1], '%d-%b-%Y').date().isoformat()
    preliminary = re.search(r'data is preliminary as of\s+([^<]+)', page, re.I)
    notice = f'來源標示資料屬暫定（截至 {unescape(preliminary[1]).strip()}）。' if preliminary else '來源未逐筆標明發布狀態。'
    return years, published, notice, '暫定' if preliminary else '官方公布'


def read_portal_rows(years):
    form = {
        'Reporter': ','.join(COUNTRIES), 'Partner': ','.join(SECTORS), 'Year': ','.join(years),
        'Frequency': 'A', 'Period': '00', 'Flow': 'F', 'Commodity': '1', 'Unit': '114',
    }
    rows = json.loads(request(QUERY, form))['Trade']
    if not isinstance(rows, list):
        raise ValueError('ASEANstats FDI response has no list of observations')
    values = defaultdict(set)
    for row in rows:
        country, code, year = row['Reporter_Code'], row['Code'], str(row['Year'])
        if country not in COUNTRIES or code not in SECTORS or year not in years:
            raise ValueError(f'Unexpected observation dimensions: {country}, {code}, {year}')
        if not row['ActivityLong'].startswith(f'[{code}] '):
            raise ValueError(f'Unexpected sector label: {row["ActivityLong"]}')
        raw = row['Value'].strip()
        if raw.casefold() in ('n.a', 'n.a.'):
            values[country, code, year].add(MISSING)
        else:
            try:
                number = Decimal(raw)
                if not number.is_finite() or not math.isfinite(float(number)):
                    raise ValueError(f'Invalid FDI value: {raw}')
            except InvalidOperation as error:
                raise ValueError(f'Unexpected FDI value: {raw}') from error
            values[country, code, year].add(number)
    expected = {(country, code, year) for country in COUNTRIES for code in SECTORS for year in years}
    if values.keys() != expected:
        raise ValueError(f'Incomplete ASEANstats response: {len(values)} of {len(expected)} observations')
    print(f'ASEANstats rows={len(rows)}; country/sector/year combinations={len(values)}')
    return values


def observation(year, records, status):
    numbers = sorted(value for value in records if value != MISSING)
    point = {'year': year, 'value': None, 'status': '缺數（n.a.）'}
    if len(numbers) > 1:
        original = '、'.join(str(value) for value in numbers)
        point.update(status='待核對', note=f'原表同一欄有不同數值（{original}）。')
    elif numbers:
        point.update(value=float(numbers[0]), status=status)
        if MISSING in records:
            point['note'] = '原表另有一列 n.a.，這裏保留同欄唯一公布的數值。'
    return point


def fetch_snapshot():
    years, publication, notice, status = portal_metadata()
    data = {}
    values = read_portal_rows(years)
    for country in COUNTRIES:
        data[country] = []
        for code, label in SECTORS.items():
            if country == 'SG' and code == 'M':
                label += '（含行政及支援服務）'
            data[country].append({
                'id': f'fdi-{code.lower()}', 'kind': 'unallocated' if code == 'Z' else 'sector',
                'label': label, 'unit': '現價百萬美元', 'source': SOURCE,
                'description': '期間內外國直接投資流入淨額，負值代表該項目減少的投資多於增加的投資。',
                'observations': [observation(year, values[country, code, year], status) for year in years],
            })
    notes = dict(COUNTRY_NOTES)
    if any(point['value'] is not None for item in data['VN'] for point in item['observations']):
        del notes['VN']
    return {
        'sourceUpdatedAt': publication, 'sourceNote': notice, 'countryNotes': notes, 'data': data,
    }


def check_history(previous, candidate):
    if candidate['sourceUpdatedAt'] < previous['sourceUpdatedAt']:
        raise ValueError('ASEANstats metadata date moved backwards')
    for country, series in previous['data'].items():
        replacements = {item['id']: item for item in candidate['data'][country]}
        for item in series:
            rows = {row['year']: row for row in replacements[item['id']]['observations']}
            if max(rows) < item['observations'][-1]['year']:
                raise ValueError(f'FDI periods moved backwards: {country} {item["id"]}')
            for row in item['observations']:
                if row['year'] < min(rows) or row['value'] is None:
                    continue
                if rows.get(row['year'], {}).get('value') is None:
                    raise ValueError(f'Published FDI value disappeared: {country} {item["id"]} {row["year"]}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    try:
        previous = {}
        if TARGET.exists():
            content = TARGET.read_text(encoding='utf-8').strip()
            if not content.startswith(PREFIX) or not content.endswith(';'):
                raise ValueError('Invalid FDI snapshot envelope')
            previous = json.loads(content[len(PREFIX):-1])
            del previous['checkedAt']
        result = fetch_snapshot()
        if previous:
            check_history(previous, result)
        changed = previous != result
        if changed and args.write:
            snapshot = {'checkedAt': date.today().isoformat(), **result}
            TARGET.write_text(PREFIX + json.dumps(snapshot, indent=2, ensure_ascii=False) + ';\n', encoding='utf-8')
        print(f'changed={changed}; written={changed and args.write}; failed=0')
        return 0
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as error:
        print(f'ASEANstats FDI refresh failed; keeping previous snapshot: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
