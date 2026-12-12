"""Refresh four Brazil-wide series directly from IBGE SIDRA public tables.

This is a local-source supplement. It never replaces WDI comparison values.
"""

import argparse
from datetime import datetime
import json
import math
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist/world-national-core-bra.js'
PREFIX = 'export const nationalCoreSnapshot = '
API_HOST = 'apisidra.ibge.gov.br'

SPECS = (
    {
        'topic': 'population', 'id': 'ibge-resident-population',
        'labelZh': '估計常住人口', 'frequency': 'annual', 'unit': '人',
        'seasonalAdjustment': 'not-seasonally-adjusted', 'priceBasis': 'not-applicable',
        'annualization': 'not-annualized', 'table': '6579', 'variable': '9324',
        'url': 'https://sidra.ibge.gov.br/tabela/6579',
        'dataUrl': 'https://apisidra.ibge.gov.br/values/t/6579/n1/1/v/9324/p/last%2012',
        'definition': 'IBGE 對巴西全國常住人口的年度估計；屬估計值，並非逐年人口普查。',
        'count': 8, 'floor': 100_000_000, 'ceiling': 400_000_000, 'unitCode': '45',
    },
    {
        'topic': 'economy', 'id': 'ibge-gdp-volume-index-sa',
        'labelZh': '實質 GDP 季度量指數', 'frequency': 'quarterly', 'unit': '1995 年平均＝100',
        'seasonalAdjustment': 'seasonally-adjusted', 'priceBasis': 'volume-index-1995',
        'annualization': 'not-annualized', 'table': '1621', 'variable': '584',
        'url': 'https://sidra.ibge.gov.br/tabela/1621',
        'dataUrl': 'https://apisidra.ibge.gov.br/values/t/1621/n1/1/v/584/p/last%2040/c11255/90707',
        'definition': '市場價格 GDP 的經季節調整季度鏈量指數，1995 年平均為 100；是產出量指數，不是 GDP 金額或增長率。',
        'count': 32, 'floor': 50, 'ceiling': 1000, 'unitCode': '30', 'categoryCode': '90707',
    },
    {
        'topic': 'prices', 'id': 'ibge-ipca-12-month',
        'labelZh': 'IPCA 消費物價十二個月變動', 'frequency': 'monthly', 'unit': '%',
        'seasonalAdjustment': 'not-seasonally-adjusted', 'priceBasis': '12-month-change',
        'annualization': 'not-annualized', 'table': '1737', 'variable': '2265',
        'url': 'https://sidra.ibge.gov.br/tabela/1737',
        'dataUrl': 'https://apisidra.ibge.gov.br/values/t/1737/n1/1/v/2265/p/last%2060',
        'definition': '巴西廣義全國消費物價指數 IPCA 的過去十二個月累積變動；不是當月變動。',
        'count': 48, 'floor': -50, 'ceiling': 100, 'unitCode': '2',
    },
    {
        'topic': 'labour', 'id': 'ibge-pnad-unemployment',
        'labelZh': '14 歲或以上失業率', 'frequency': 'quarterly', 'unit': '%',
        'seasonalAdjustment': 'not-seasonally-adjusted', 'priceBasis': 'not-applicable',
        'annualization': 'not-annualized', 'table': '4099', 'variable': '4099',
        'url': 'https://sidra.ibge.gov.br/tabela/4099',
        'dataUrl': 'https://apisidra.ibge.gov.br/values/t/4099/n1/1/v/4099/p/last%2040',
        'definition': 'PNAD Contínua 固定季度、參考週的 14 歲或以上失業人口佔勞動人口比率；與重疊三個月移動期間不同。',
        'count': 32, 'floor': 0, 'ceiling': 100, 'unitCode': '2',
    },
)


def read_sidra(url):
    if urlsplit(url).hostname != API_HOST or not url.startswith(f'https://{API_HOST}/values/'):
        raise ValueError('IBGE SIDRA URL is outside the reviewed public API')
    request = Request(url, headers={
        'Accept': 'application/json',
        'User-Agent': 'Global-Economy-Statistics-Viewer/1.0 (GitHub lok274/hk-population-viewer)',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if urlsplit(response.url).hostname != API_HOST:
                    raise ValueError('IBGE SIDRA redirected to an unexpected host')
                payload = response.read(1_000_001)
            if len(payload) >= 1_000_001:
                raise ValueError('IBGE SIDRA response exceeds expected size')
            return json.loads(payload)
        except (OSError, json.JSONDecodeError) as error:
            if attempt == 2:
                raise ValueError(f'IBGE SIDRA request failed: {url}: {error}') from error
            time.sleep(2 ** attempt)
    raise AssertionError('unreachable')


def period_code(raw, frequency):
    if frequency == 'annual':
        if not re.fullmatch(r'20\d{2}', raw):
            raise ValueError(f'Unexpected IBGE annual period: {raw}')
        return raw
    if frequency == 'quarterly':
        if not re.fullmatch(r'20\d{2}0[1-4]', raw):
            raise ValueError(f'Unexpected IBGE quarterly period: {raw}')
        return f'{raw[:4]}-Q{raw[-1]}'
    if not re.fullmatch(r'20\d{2}(0[1-9]|1[0-2])', raw):
        raise ValueError(f'Unexpected IBGE monthly period: {raw}')
    return f'{raw[:4]}-{raw[4:]}'


def period_index(period, frequency):
    year = int(period[:4])
    if frequency == 'annual':
        return year
    if frequency == 'quarterly':
        return year * 4 + int(period[-1]) - 1
    return year * 12 + int(period[-2:]) - 1


def period_from_index(index, frequency):
    if frequency == 'annual':
        return str(index)
    if frequency == 'quarterly':
        return f'{index // 4}-Q{index % 4 + 1}'
    return f'{index // 12}-{index % 12 + 1:02d}'


def require_recent(observations, frequency, table):
    latest = next((row['period'] for row in reversed(observations) if row['value'] is not None), None)
    if latest is None:
        raise ValueError(f'IBGE {table} has no published values')
    today = datetime.now(ZoneInfo('Asia/Hong_Kong')).date()
    month = (12 if frequency == 'annual' else
             int(latest[-1]) * 3 if frequency == 'quarterly' else int(latest[-2:]))
    age = (today.year - int(latest[:4])) * 12 + today.month - month
    max_age = {'annual': 18, 'quarterly': 12, 'monthly': 8}[frequency]
    if age > max_age or age < -12:
        raise ValueError(f'IBGE {table} latest period {latest} is outside reviewed freshness window')


def parse_series(spec, rows):
    if not isinstance(rows, list) or len(rows) < spec['count'] + 1 or not isinstance(rows[0], dict):
        raise ValueError(f'Incomplete IBGE table {spec["table"]}')
    required = {'NC', 'MC', 'V', 'D1C', 'D2C', 'D3C'}
    if not required.issubset(rows[0]) or any(not isinstance(row, dict) or not required.issubset(row) for row in rows[1:]):
        raise ValueError(f'IBGE table {spec["table"]} changed columns')
    observations = []
    seen = set()
    for row in rows[1:]:
        if (row['NC'] != '1' or row['D1C'] != '1' or row['D2C'] != spec['variable']
                or row['MC'] != spec['unitCode']
                or ('categoryCode' in spec and row.get('D4C') != spec['categoryCode'])):
            raise ValueError(f'IBGE table {spec["table"]} changed geography, variable, unit or GDP category')
        period = period_code(row['D3C'], spec['frequency'])
        if period in seen:
            raise ValueError(f'Duplicate IBGE period: {spec["table"]}/{period}')
        seen.add(period)
        raw = row['V']
        value = None if raw in ('..', '-', '', None) else float(raw)
        if value is not None and (not math.isfinite(value) or not spec['floor'] <= value <= spec['ceiling']):
            raise ValueError(f'IBGE value outside reviewed range: {spec["table"]}/{period}')
        if value is not None and spec['topic'] == 'population':
            if not value.is_integer():
                raise ValueError(f'IBGE population is not an integer: {period}')
            value = int(value)
        observations.append({
            'period': period, 'value': value, 'status': 'unspecified',
            'releaseDate': None, 'missingReason': '官方原表缺數' if value is None else None,
        })
    observations.sort(key=lambda row: row['period'])
    by_period = {row['period']: row for row in observations}
    start = period_index(observations[0]['period'], spec['frequency'])
    end = period_index(observations[-1]['period'], spec['frequency'])
    observations = [by_period.get(period_from_index(index, spec['frequency']), {
        'period': period_from_index(index, spec['frequency']), 'value': None,
        'status': 'unspecified', 'releaseDate': None,
        'missingReason': '官方原表未列載此期間',
    }) for index in range(start, end + 1)]
    if len(observations) < spec['count'] or sum(row['value'] is not None for row in observations) < spec['count'] - 2:
        raise ValueError(f'IBGE table {spec["table"]} has too few usable observations')
    require_recent(observations, spec['frequency'], spec['table'])
    def sidra_period(period):
        return period.replace('-Q', '0').replace('-', '')

    fixed_window = f'/p/{sidra_period(observations[0]["period"])}-{sidra_period(observations[-1]["period"])}'
    data_url, replaced = re.subn(r'/p/last%20\d+', fixed_window, spec['dataUrl'])
    if replaced != 1:
        raise ValueError(f'IBGE data URL no longer has one reviewed rolling window: {spec["table"]}')
    return {
        'id': spec['id'], 'labelZh': spec['labelZh'], 'geography': '巴西全國',
        'frequency': spec['frequency'], 'unit': spec['unit'],
        'seasonalAdjustment': spec['seasonalAdjustment'], 'priceBasis': spec['priceBasis'],
        'annualization': spec['annualization'], 'definition': spec['definition'],
        'source': {'agency': 'IBGE', 'url': spec['url'], 'dataUrl': data_url,
                   'code': f'{spec["table"]}/{spec["variable"]}' +
                           (f'/c11255/{spec["categoryCode"]}' if 'categoryCode' in spec else '')},
        'observations': observations,
    }


def previous_snapshot():
    if not OUTPUT.exists():
        return None
    content = OUTPUT.read_text(encoding='utf-8')
    if not content.startswith(PREFIX) or not content.rstrip().endswith(';'):
        raise ValueError('Existing Brazil snapshot has unexpected format')
    return json.loads(content[len(PREFIX):].rstrip().removesuffix(';'))


def compare(previous, candidate):
    if previous is None:
        return True, [], []
    if previous.get('economyCode') != 'BRA' or set(previous.get('topics', {})) != set(candidate['topics']):
        raise ValueError('Existing Brazil snapshot identity changed')
    revisions = []
    withdrawals = []
    for topic, new_series in candidate['topics'].items():
        old_series = previous['topics'][topic]
        if len(old_series) != 1 or old_series[0]['id'] != new_series[0]['id']:
            raise ValueError(f'Existing Brazil {topic} series identity changed')
        old = old_series[0]
        new = new_series[0]
        if old.get('source', {}).get('code') != new['source']['code']:
            raise ValueError(f'Existing Brazil {topic} source code changed')
        old_rows = {row['period']: row['value'] for row in old['observations']}
        new_rows = {row['period']: row['value'] for row in new['observations']}
        earliest = min(new_rows)
        for period, value in old_rows.items():
            if period < earliest:
                continue
            if period not in new_rows:
                if value is not None:
                    withdrawals.append({'topic': topic, 'period': period, 'oldValue': value,
                                        'newValue': None, 'kind': 'suspected_withdrawal'})
                continue
            if value is not None and new_rows[period] is None:
                withdrawals.append({'topic': topic, 'period': period, 'oldValue': value,
                                    'newValue': None, 'kind': 'suspected_withdrawal'})
                continue
            if value != new_rows[period]:
                revisions.append({'topic': topic, 'period': period, 'oldValue': value,
                                  'newValue': new_rows[period], 'kind': 'revision'})
    old_content = {key: value for key, value in previous.items() if key != 'checkedAt'}
    new_content = {key: value for key, value in candidate.items() if key != 'checkedAt'}
    return old_content != new_content, revisions, withdrawals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--review-file', type=Path, help='Write same-period revisions and suspected withdrawals for review')
    args = parser.parse_args()
    topics = {spec['topic']: [parse_series(spec, read_sidra(spec['dataUrl']))] for spec in SPECS}
    candidate = {
        'economyCode': 'BRA',
        'checkedAt': datetime.now(ZoneInfo('Asia/Hong_Kong')).date().isoformat(),
        'topics': topics,
    }
    changed, revisions, withdrawals = compare(previous_snapshot(), candidate)
    if args.review_file and (revisions or withdrawals):
        args.review_file.parent.mkdir(parents=True, exist_ok=True)
        args.review_file.write_text(json.dumps({
            'economyCode': 'BRA', 'checkedAt': candidate['checkedAt'],
            'source': 'https://sidra.ibge.gov.br/',
            'changes': revisions + withdrawals,
        }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if withdrawals:
        print(f'review: IBGE suspected withdrawal in {len(withdrawals)} observation(s); prior Brazil snapshot retained')
        for item in withdrawals:
            print(f'{item["topic"]}/{item["period"]}: {item["oldValue"]} -> {item["newValue"]}')
        raise ValueError('IBGE previously published values disappeared; review before changing snapshot')
    if changed and args.write:
        OUTPUT.write_text(PREFIX + json.dumps(candidate, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8')
    for topic, series in topics.items():
        rows = series[0]['observations']
        print(f'IBGE {topic}: {rows[0]["period"]}..{rows[-1]["period"]} ({len(rows)} points)')
    print(f'IBGE Brazil official core changed={changed}')
    if revisions:
        print('review: IBGE same-period revisions detected; check source before merging candidate PR')
        for item in revisions:
            print(f'{item["topic"]}/{item["period"]}: {item["oldValue"]} -> {item["newValue"]}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as error:
        sys.exit(f'IBGE Brazil refresh failed, preserving snapshot: {error}')
