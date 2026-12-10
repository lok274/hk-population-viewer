"""Refresh the Southeast Asia Global Findex survey snapshot."""

import argparse
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from io import StringIO
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen


TARGET = Path(__file__).resolve().parents[1] / 'dist/southeast-asia-findex-snapshot.js'
PREFIX = 'export const southeastAsiaFindexSnapshot = '
LANDING = 'https://www.worldbank.org/en/publication/globalfindex/download-data'
COUNTRIES = {
    'BN': 'BRN', 'KH': 'KHM', 'ID': 'IDN', 'LA': 'LAO', 'MY': 'MYS', 'MM': 'MMR',
    'PH': 'PHL', 'SG': 'SGP', 'TH': 'THA', 'TL': 'TLS', 'VN': 'VNM',
}
GROUPS = {
    ('all', 'all'): ('all', '整體', '15 歲或以上受訪者'),
    ('gender', 'women'): ('women', '女性', '15 歲或以上女性受訪者'),
    ('gender', 'men'): ('men', '男性', '15 歲或以上男性受訪者'),
    ('income', 'poorest 40%'): ('lower-income', '較低收入組', '居於本國收入最低四成住戶的 15 歲或以上受訪者'),
    ('income', 'richest 60%'): ('higher-income', '較高收入組', '居於本國收入最高六成住戶的 15 歲或以上受訪者'),
}
METRICS = {
    'account_t_d': ('account', '持有金融帳戶', '持有銀行或同類金融機構帳戶，或過去 12 個月曾親自使用流動貨幣服務。2011 年只計金融機構帳戶，當時未問流動貨幣帳戶。'),
    'g20_any': ('digital-payment', '使用數碼付款或收款', '過去 12 個月曾以數碼方式付款或收款，包括透過帳戶或流動貨幣服務支付帳單、匯款或接收工資等。'),
    'fin24aSD_ND': ('emergency-funds', '30 日內應付緊急開支', '自報可在 30 日內籌到相當於本國人均國民總收入 5% 的資金，而且沒有困難或有些困難。這是受訪者對自身能力的估計。'),
}


def world_bank_url(url):
    parsed = urlsplit(url)
    return parsed.scheme == 'https' and (parsed.hostname or '').endswith('.worldbank.org')


class DownloadLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        if tag != 'a':
            return
        url = urljoin(LANDING, dict(attrs).get('href') or '')
        year = re.search(r'/GlobalFindexDatabase(\d{4})\.csv$', urlsplit(url).path, re.I)
        if year and world_bank_url(url):
            self.links.add((int(year[1]), url))


def download(url, limit):
    request = Request(url, headers={
        'User-Agent': 'Mozilla/5.0', 'Referer': LANDING, 'Accept': '*/*',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                if not world_bank_url(response.url):
                    raise ValueError('Unexpected World Bank download redirect')
                data = response.read(limit + 1)
            if not data or len(data) > limit:
                raise ValueError('Empty or oversized World Bank download')
            return data.decode('utf-8-sig')
        except HTTPError as error:
            if attempt == 2 or (error.code != 429 and error.code < 500):
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def latest_file():
    parser = DownloadLinks()
    parser.feed(download(LANDING, 2 * 1024 * 1024))
    latest_edition = max((year for year, _ in parser.links), default=0)
    latest_urls = [url for year, url in parser.links if year == latest_edition]
    if len(latest_urls) != 1 or not 2025 <= latest_edition <= date.today().year:
        raise ValueError('Could not identify one official Global Findex country CSV')
    return latest_edition, latest_urls[0]


def to_percent(raw):
    raw = raw.strip()
    if raw in ('', 'NA'):
        return None
    amount = Decimal(raw)
    if not amount.is_finite() or not 0 <= amount <= 1:
        raise ValueError(f'Invalid Global Findex survey proportion: {raw}')
    return float(amount * 100)


def read_survey(csv_data, country_codes=None):
    rows = csv.DictReader(StringIO(csv_data), strict=True)
    codes = set(country_codes if country_codes is not None else COUNTRIES.values())
    required = {'codewb', 'year', 'group', 'group2', *METRICS}
    if not rows.fieldnames or not required.issubset(rows.fieldnames) or len(set(rows.fieldnames)) != len(rows.fieldnames):
        raise ValueError('Unexpected Global Findex CSV columns')
    survey = {}
    years = set()
    for row in rows:
        if None in row or any(row[field] is None for field in required):
            raise ValueError('Malformed Global Findex CSV row')
        code = row['codewb']
        group = (row['group'], row['group2'])
        if code not in codes or group not in GROUPS:
            continue
        year = row['year']
        if not re.fullmatch(r'\d{4}', year) or not 2011 <= int(year) < date.today().year + 1:
            raise ValueError(f'Unexpected survey year: {year}')
        key = (code, group, year)
        if key in survey:
            raise ValueError(f'Duplicate country/group/year row: {key}')
        survey[key] = {metric: to_percent(row[metric]) for metric in METRICS}
        years.add(year)
    if not {'2011', '2014', '2017', '2021', '2022', '2024'}.issubset(years):
        raise ValueError('Global Findex country download omitted known regional survey years')
    return survey, sorted(years)


def build_series(survey, years):
    series = {}
    for metric, (name, label, definition) in METRICS.items():
        for group, (group_id, group_label, population) in GROUPS.items():
            series_id = f'findex-{name}-{group_id}'
            data = {}
            for iso2, iso3 in COUNTRIES.items():
                data[iso2] = []
                for year in years:
                    values = survey.get((iso3, group, year))
                    value = values[metric] if values else None
                    if value is None:
                        note = '此調查未公布該項估計。' if values else '此國及組別未列於該調查年度。'
                    elif metric == 'account_t_d' and year == '2011':
                        note = '只計金融機構帳戶。2011 年未有流動貨幣帳戶的調查問題。'
                    elif iso3 == 'VNM' and year == '2022':
                        note = '屬 Global Findex 2021 調查輪次，越南實際於 2022 年訪問。'
                    elif iso3 == 'SGP' and year == '2024':
                        note = '2024 年採電話訪問，與 2021 年面談方式不同。'
                    else:
                        note = ''
                    data[iso2].append([year, value, '調查估計' if value is not None else '缺數', note])
            if not any(row[1] is not None for rows in data.values() for row in rows):
                raise ValueError(f'No country observations for {series_id}')
            series[series_id] = {
                'id': series_id, 'label': f'{label}（{group_label}）', 'topic': 'finance',
                'provider': 'FINDEX', 'unit': '%', 'description': definition,
                'source': LANDING, 'sourceOrganization': '世界銀行 Global Findex',
                'sourceNote': f'分母是{population}。數值為調查估計，只呈列實際調查年份，缺數留空。',
                'data': data,
            }
    return series


def read_previous():
    if not TARGET.exists():
        return {}
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Invalid existing Findex snapshot')
    return json.loads(raw[len(PREFIX):-1])


def preserve_history(previous, candidate):
    if not previous:
        return
    if candidate['edition'] < previous['edition']:
        raise ValueError('The Global Findex edition regressed')
    for key, old in previous['series'].items():
        for country, rows in old['data'].items():
            new = {row[0]: row[1] for row in candidate['series'][key]['data'][country]}
            if any(row[1] is not None and new.get(row[0]) is None for row in rows):
                raise ValueError(f'Published observations disappeared for {key}/{country}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    previous = read_previous()
    edition, url = latest_file()
    survey, years = read_survey(download(url, 48 * 1024 * 1024))
    series = build_series(survey, years)
    candidate = {'edition': edition, 'downloadUrl': url, 'series': series}
    preserve_history(previous, candidate)
    changed = any(previous.get(key) != value for key, value in candidate.items())
    if changed and args.write:
        snapshot = {'checkedAt': date.today().isoformat(), **candidate}
        TARGET.write_text(PREFIX + json.dumps(snapshot, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    count = sum(row[1] is not None for item in series.values() for rows in item['data'].values() for row in rows)
    print(f'Global Findex {edition}: {len(series)} series, {count} published estimates, survey years {", ".join(years)}')
    print(f'changed={changed}; written={changed and args.write}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation, csv.Error) as error:
        sys.exit(f'Global Findex refresh failed, preserving current snapshot: {error}')
