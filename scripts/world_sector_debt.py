"""Refresh year-end BIS sector debt and debt service snapshots independently."""

import argparse
import csv
from datetime import date
import io
import json
import math
import re
import sys
import time
from urllib.request import Request, urlopen
from zipfile import ZipFile

from world_snapshot import DATA_DIR, _write_js, annual_window, read_catalog, read_topic, write_topic


BASE_URL = 'https://data.bis.org/'
DOCUMENTATION = 'https://www.bis.org/pages/statistics/'
CATALOG_PATH = DATA_DIR / 'development-sector-debt-catalog.js'
CATALOG_PREFIX = 'export const sectorDebtIndicators = '
TRANSLATION = '中文標籤及說明由本站翻譯，並非 BIS 官方譯本。'
PERIOD_LABEL = '第四季年份'
TOPIC = 'development'
COMPARISON_GROUP = '各部門債務壓力'
STOCK_UNIT = '佔 GDP %'
SERVICE_UNIT = '佔部門收入 %'
STOCK_DESCRIPTION = '未經季節調整。分子為第四季末未償還債務，分母為最近四季名義 GDP。'
SERVICE_DESCRIPTION = '用利率、債務及還款年期估算本息支出佔該部門可用收入的比例。未經季節調整；BIS 對還款年期作簡化假設，宜跟同一經濟體的歷史水平比較。'
UPDATE_LABEL = '來源核對日'
BORROWERS = {
    'G': 'G: General government',
    'H': 'H: Households & NPISHs',
    'N': 'N: Non-financial corporations',
}
VALUATIONS = {'G': 'N: Nominal value', 'H': 'M: Market value', 'N': 'M: Market value'}
GOVERNMENT_SCOPE_NOTES = {
    'ARG': 'BIS 只涵蓋中央政府及公營企業。',
    'AUS': 'BIS 的名義估值原始資料按截至 6 月的財政年度編製；最新原值未公布時，BIS 以 IMF 預測推算。',
    'CAN': 'BIS 用市值資料的合併比例估算合併後的名義債務。',
    'CHN': 'BIS 引用 IMF《世界經濟展望》，涵蓋其他債務工具，未扣除政府單位間的債務；季度值由 BIS 按年度資料推算。',
    'HKG': 'BIS 口徑包括外匯基金及香港特區政府的應計制綜合財務報表。',
    'IDN': 'BIS 只涵蓋中央政府。',
    'IND': 'BIS 涵蓋中央及邦政府的其他負債，季度值由 BIS 按年度資料推算，最新數字參考 IMF《世界經濟展望》。',
    'JPN': 'BIS 利用資金流量數據估算名義債務，部分扣除政府單位間的債務。',
    'MEX': 'BIS 只涵蓋中央政府。',
    'MYS': 'BIS 只涵蓋中央政府。',
    'NZL': 'BIS 合計中央及地方政府債務，未扣除兩者間的債務；季度值按政府債券餘額推算。',
    'RUS': 'BIS 未扣除政府單位間的債務；最新數字參考 IMF《世界經濟展望》推算。',
    'SAU': 'BIS 涵蓋中央政府及自治政府機構，季度值按年度資料推算，最新數字參考 IMF《世界經濟展望》。',
    'SGP': '新加坡沒有地方政府，BIS 數字涵蓋中央政府。',
    'THA': 'BIS 只涵蓋中央政府，未扣除政府單位間的債務。',
    'USA': 'BIS 根據資金流量數據估算，部分扣除政府單位間的債務。',
    'ZAF': 'BIS 未扣除政府單位間的債務。',
}
PROVIDERS = {
    'credit': {
        'dataset': 'WS_TC',
        'structure': 'BIS:WS_TC(2.0): Total credit',
        'snapshot': 'development-sector-debt',
        'page': 'TOTAL_CREDIT',
        'sector_column': 'TC_BORROWERS',
        'minimum_economies': 40,
        'indicators': {
            'G': ('bis-government-core-debt-gdp', '一般政府核心債務（名義值）',
                  '以面值計算一般政府的貸款、債務證券、貨幣及存款負債。BIS 各地的政府範圍及估算例外見方法說明。'
                  'BIS 沒有發布同口徑的政府還本付息比率。', 'credit-government-documentation.pdf'),
            'H': ('bis-household-core-debt-gdp', '住戶核心債務（市值口徑）',
                  '包括住戶及服務住戶的非牟利機構。BIS 採各類境內外貸款人信貸，主要涵蓋貸款及債務證券。',
                  'credit-private-documentation.pdf'),
            'N': ('bis-corporate-core-debt-gdp', '非金融企業核心債務（市值口徑）',
                  '包括非金融企業向各類境內外貸款人取得的信貸，主要涵蓋貸款及債務證券。',
                  'credit-private-documentation.pdf'),
        },
    },
    'service': {
        'dataset': 'WS_DSR',
        'structure': 'BIS:WS_DSR(1.0): Debt service ratios',
        'snapshot': 'development-sector-debt-service',
        'page': 'DSR',
        'sector_column': 'DSR_BORROWERS',
        'minimum_economies': 15,
        'indicators': {
            'H': ('bis-household-debt-service-ratio', '住戶還本付息比率',
                  '包括住戶及服務住戶的非牟利機構。', 'dsr-documentation.pdf'),
            'N': ('bis-corporate-debt-service-ratio', '非金融企業還本付息比率',
                  '', 'dsr-documentation.pdf'),
        },
    },
}


def download_url(config):
    return BASE_URL + 'static/bulk/' + config['dataset'] + '_csv_flat.zip'


def download(config):
    url = download_url(config)
    request = Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'})
    max_download = 8_000_000
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                if response.geturl() != url:
                    raise ValueError('Unexpected BIS bulk download redirect')
                data = response.read(max_download + 1)
            if not data.startswith(b'PK\x03\x04') or len(data) > max_download:
                raise ValueError('Unexpected BIS bulk download format or size')
            return data
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def read_observations(provider, config, today, economy_codes):
    by_sector = {sector: {} for sector in config['indicators']}
    country_field = 'BORROWERS_CTY'
    sector_field = config['sector_column']
    credit = provider == 'credit'
    expected_values = {
        'STRUCTURE': 'dataflow',
        'STRUCTURE_ID': config['structure'],
        'ACTION': 'I',
        'FREQ': 'Q: Quarterly',
        'COLLECTION': 'E: End of period' if credit else '',
        'UNIT_MEASURE': '367: Per cent',
        'UNIT_MULT': '0: Units',
        'OBS_CONF': 'F: Free',
        'OBS_PRE_BREAK': '',
        'OBS_STATUS': 'A: Normal value',
    }
    required_fields = set(expected_values) | {country_field, sector_field, 'TIME_PERIOD', 'OBS_VALUE'}
    if credit:
        required_fields |= {'TC_LENDERS', 'VALUATION', 'UNIT_TYPE', 'TC_ADJUST'}
    with ZipFile(io.BytesIO(download(config))) as archive:
        member = config['dataset'] + '_csv_flat.csv'
        if archive.namelist() != [member] or not 0 < archive.getinfo(member).file_size < 150_000_000:
            raise ValueError(f'{config["dataset"]}: unexpected BIS archive contents')
        with io.TextIOWrapper(archive.open(member), encoding='utf-8-sig', newline='') as file:
            reader = csv.reader(file, strict=True)
            header = [title.split(':', 1)[0] for title in next(reader)]
            if not required_fields <= set(header) or len(header) != len(set(header)):
                raise ValueError(f'{config["dataset"]}: invalid BIS CSV header')
            index = {key: header.index(key) for key in required_fields}
            for row in reader:
                if len(row) != len(header):
                    raise ValueError(f'{config["dataset"]}: invalid BIS CSV row')
                period = row[index['TIME_PERIOD']]
                raw_value = row[index['OBS_VALUE']]
                if not period and not raw_value:
                    continue  # Flat archives include series metadata rows.
                geo = row[index[country_field]].partition(':')[0]
                code = economy_codes.get(geo)
                sector = row[index[sector_field]].partition(':')[0]
                if code is None or sector not in by_sector:
                    continue
                if credit and (
                    row[index['TC_LENDERS']] != 'A: All sectors'
                    or row[index['VALUATION']] != VALUATIONS[sector]
                    or row[index['UNIT_TYPE']] != '770: Percentage of GDP'
                    or row[index['TC_ADJUST']] != 'A: Adjusted for breaks'
                ):
                    continue
                if not re.fullmatch(r'(?:19|20)\d{2}-Q[1-4]', period) or int(period[:4]) > today.year:
                    raise ValueError(f'{config["dataset"]}: invalid period for {code}: {period}')
                if not period.endswith('-Q4') or not raw_value or int(period[:4]) < today.year - 12:
                    continue
                if int(period[:4]) >= today.year:
                    raise ValueError(f'{config["dataset"]}: future year-end period for {code}: {period}')
                if row[index[sector_field]] != BORROWERS[sector]:
                    raise ValueError(f'{config["dataset"]}: unexpected borrower definition for {code}')
                for field, expected in expected_values.items():
                    if row[index[field]] != expected:
                        raise ValueError(f'{config["dataset"]}: unexpected {field} for {code}/{period}: {row[index[field]]}')
                value = float(raw_value)
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f'{config["dataset"]}: invalid value for {code}/{period}: {value}')
                year = period[:4]
                key = (code, year)
                points = by_sector[sector]
                if key in points:
                    raise ValueError(f'{config["dataset"]}: duplicate {sector}/{code}/{period}')
                status = '已發布' if credit else '模型估算'
                note = GOVERNMENT_SCOPE_NOTES.get(code, '') if sector == 'G' else ''
                points[key] = [year, value, status, note]
    return by_sector


def prepare_series(provider, config, sector, points, past, today):
    key, label, description, documentation = config['indicators'][sector]
    credit = provider == 'credit'
    if not points:
        raise ValueError(f'{key}: no fourth-quarter observations')
    latest = max(year for _, year in points)
    if int(latest) < today.year - 2:
        raise ValueError(f'{key}: latest fourth-quarter period is stale: {latest}')
    periods = [str(year) for year in annual_window(int(latest))]
    latest_count = sum(year == latest for _, year in points)
    if latest_count < config['minimum_economies']:
        raise ValueError(f'{key}: only {latest_count} economies in latest fourth quarter')
    recent = {pair: point for pair, point in points.items() if pair[1] >= periods[0]}
    previous = {
        (code, point[0]): point
        for code, rows in past.get('data', {}).items()
        for point in rows if point[1] is not None and point[0] >= periods[0]
    }
    lost = previous.keys() - recent.keys()
    if lost:
        code, year = min(lost)
        raise ValueError(f'{key}: published observation disappeared for {code}/{year}')
    codes = sorted({code for code, _ in recent})
    revised = sum(previous[pair] != recent[pair] for pair in previous.keys() & recent.keys())
    added = len(recent.keys() - previous.keys())
    print(f'review: - BIS {label}（{periods[0]}–{latest} 年第四季）：'
          f'{len(codes)} 個經濟體，最新一期 {latest_count} 個，新增 {added} 筆，變動 {revised} 筆。')
    return {
        'id': key,
        'topic': TOPIC,
        'provider': 'BIS',
        'label': label,
        'unit': STOCK_UNIT if credit else SERVICE_UNIT,
        'description': (description + (STOCK_DESCRIPTION if credit else SERVICE_DESCRIPTION) + TRANSLATION),
        'indicator': ('BIS WS_TC 2.0 Q.*.' + sector + '.A.' + VALUATIONS[sector][0] + '.770.A'
                      if credit else 'BIS WS_DSR 1.0 Q.*.' + sector),
        'frequency': 'Q',
        'periodLabel': PERIOD_LABEL,
        'source': BASE_URL + 'topics/' + config['page'],
        'sourceDownload': download_url(config),
        'methodology': DOCUMENTATION + documentation,
        'sourceOrganization': ('國際結算銀行（BIS total credit statistics）'
                               if credit else '國際結算銀行（BIS debt service ratios）'),
        'sourceNote': ('Outstanding sector credit as a percentage of the last four quarters of GDP.'
                       if credit else 'Estimated debt service costs as a share of the borrowing sector’s available income.'),
        'sourceVersionLabel': UPDATE_LABEL,
        'databaseUpdatedAt': past.get('databaseUpdatedAt', ''),
        'data': {
            code: [recent.get((code, year), [year, None, '', '']) for year in periods]
            for code in codes
        },
    }


def render_catalog():
    indicators = [
        {
            'id': key, 'label': label, 'unit': STOCK_UNIT if provider == 'credit' else SERVICE_UNIT,
            'topic': TOPIC, 'snapshot': config['snapshot'], 'provider': 'BIS',
            'comparisonGroup': COMPARISON_GROUP, 'periodLabel': PERIOD_LABEL,
            **({'comparable': False} if provider == 'service' else {}),
        }
        for provider, config in PROVIDERS.items()
        for key, label, *_ in config['indicators'].values()
    ]
    return CATALOG_PREFIX + json.dumps(indicators, ensure_ascii=False, indent=2) + ';\n', indicators


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--provider', choices=PROVIDERS, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    config = PROVIDERS[args.provider]
    topic = config['snapshot']
    today = date.today()
    economies = read_catalog()['economies']
    economy_codes = {row['iso2']: row['code'] for row in economies}
    if len(economy_codes) != len(economies):
        raise ValueError('Ambiguous economy codes in World Bank catalogue')

    old = read_topic(topic)
    observations = read_observations(args.provider, config, today, economy_codes)
    old_entries = old.get('series', {})
    version = today.isoformat()
    entries = {}
    for sector, points in observations.items():
        key = config['indicators'][sector][0]
        past = old_entries.get(key, {})
        entry = prepare_series(args.provider, config, sector, points, past, today)
        if entry != past:
            entry['databaseUpdatedAt'] = version
        entries[key] = entry
    changed = entries != old_entries
    catalogue_text, indicators = render_catalog()
    catalogue_changed = not CATALOG_PATH.exists() or CATALOG_PATH.read_text(encoding='utf-8') != catalogue_text
    if args.write:
        if changed:
            write_topic(topic, {'checkedAt': version, 'databaseUpdatedAt': version, 'series': entries})
        if catalogue_changed:
            _write_js(CATALOG_PATH, CATALOG_PREFIX, indicators, indent=2)
    print(f'BIS {args.provider}: changed={changed or catalogue_changed}; write={args.write}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError) as error:
        print(f'BIS refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
