#!/usr/bin/env python3
"""Find official annual reports for review; never edit website case values."""

import argparse
from datetime import datetime, timedelta, timezone
import html
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from update_hk_listed_case_reports import SEARCH, STOCKS, annual_title_year, fetch_json

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'scripts' / 'china_industry_case_reports.json'
CNINFO = 'https://www.cninfo.com.cn/new/hisAnnouncement/query'
HEADERS = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www.cninfo.com.cn/'}
NOTE = '候選年報僅供審核；須人工核對期間、來源、報表範圍、財務數值及修訂，再另外更新網站案例。'
EXTRACTION_ISSUERS = {'agriculture': '牧原食品股份有限公司', 'other': '爱尔眼科医院集团股份有限公司'}
CHINA_TIME = timezone(timedelta(hours=8))
CNINFO_ORG_IDS = {
    '002714': '9900022995', '601857': '9900003825', '600519': 'gssh0600519',
    '601390': '9900003904', '601933': '9900016367', '601919': '9900003201',
    '601988': 'jjxt0000028', '600048': '9900000161', '600941': 'gshk0000941',
    '300015': '9900008390',
}


def cninfo_once(case):
    today = datetime.now(CHINA_TIME).date()
    org_id = CNINFO_ORG_IDS[case['code']]
    payload = urlencode({'pageNum': 1, 'pageSize': 100, 'column': case['column'], 'tabName': 'fulltext',
                         'stock': f"{case['code']},{org_id}", 'searchkey': '', 'category': 'category_ndbg_szsh',
                         'seDate': f"{case['year'] - 1}-01-01~{today.isoformat()}"}).encode('utf-8')
    request = Request(CNINFO, data=payload, headers=HEADERS)
    with urlopen(request, timeout=20) as response:
        if response.status != 200 or response.geturl() != CNINFO:
            raise ValueError('官方搜尋回應或網址異常')
        data = json.load(response)
    if not isinstance(data, dict) or data.get('hasMore') is not False or not isinstance(data.get('announcements'), list):
        raise ValueError('年報搜尋結果缺失或不完整')
    reports = []
    for row in data['announcements']:
        if row.get('secCode') != case['code'] or row.get('secName') != case['name'] or row.get('orgId') != org_id:
            continue
        title = html.unescape(re.sub(r'<[^>]+>', '', row.get('announcementTitle', ''))).strip()
        if title.startswith('H股公告') or any(word in title for word in ('摘要', '英文', '取消', '更正')):
            continue
        match = re.search(r'(20\d{2})(?:年年度报告|年度报告|年年报|年报)(?:全文)?$', title)
        if not match:
            continue
        year = int(match.group(1))
        path = row.get('adjunctUrl', '')
        if not re.fullmatch(r'finalpage/20\d{2}-\d{2}-\d{2}/\d+\.PDF', path, re.I):
            raise ValueError('年報附件路徑異常')
        timestamp = row.get('announcementTime')
        if type(timestamp) is not int:
            raise ValueError('年報發布時間缺失')
        published = datetime.fromtimestamp(timestamp / 1000, CHINA_TIME).date()
        if year > published.year or published > today:
            raise ValueError('年報年度或發布日期異常')
        reports.append({'year': year, 'title': title, 'published': published.isoformat(),
                        'url': 'https://static.cninfo.com.cn/' + path})
    return newest(case, reports)


def cninfo(case):
    for attempt in range(3):
        try:
            return cninfo_once(case)
        except (OSError, ValueError) as error:
            if attempt == 2:
                raise
            print(f"::warning::{case['id']} 巨潮搜尋未能確認，重試 {attempt + 1}/2：{error}", file=sys.stderr)


def hkex(case, stocks):
    matches = [row for row in stocks if row.get('c') == case['code']]
    if len(matches) != 1 or matches[0].get('n') != case['name'] or type(matches[0].get('i')) is not int:
        raise ValueError('披露易股份代號或名稱不符')
    today = datetime.now(CHINA_TIME).date()
    params = {'sortDir': '0', 'sortByOptions': 'DateTime', 'category': '0', 'market': 'SEHK',
              'stockId': str(matches[0]['i']), 'documentType': '-1', 'fromDate': f"{case['year'] - 1}0101",
              'toDate': today.strftime('%Y%m%d'), 'title': 'annual report', 'searchType': '0',
              't1code': '-2', 't2Gcode': '-2', 't2code': '-2', 'rowRange': '100', 'lang': 'E'}
    result = fetch_json(SEARCH + '?' + urlencode(params))
    if result.get('hasNextRow') is not False or result.get('lang') != 'E':
        raise ValueError('披露易搜尋結果不完整')
    rows = json.loads(result['result'])
    if not isinstance(rows, list):
        raise ValueError('披露易搜尋格式異常')
    reports = []
    for row in rows:
        if not html.unescape(row.get('LONG_TEXT', '')).startswith('Financial Statements/ESG Information - [Annual Report'):
            continue
        title = html.unescape(row.get('TITLE', '')).strip()
        year = annual_title_year(title)
        if year is None:
            raise ValueError('年報標題年份不明，須人工核對')
        codes = re.split(r'<br\s*/?>', row.get('STOCK_CODE', ''), flags=re.I)
        path = row.get('FILE_LINK', '')
        if case['code'] not in codes or not re.fullmatch(r'/listedco/listconews/(?:sehk|gem)/\d{4}/\d{4}/\d+\.pdf', path, re.I):
            raise ValueError('年報股份代號或網址異常')
        published = datetime.strptime(row.get('DATE_TIME', ''), '%d/%m/%Y %H:%M').date()
        if year > published.year or published > today:
            raise ValueError('年報年度或發布日期異常')
        reports.append({'year': year, 'title': title, 'published': published.isoformat(),
                        'url': 'https://www1.hkexnews.hk' + path})
    return newest(case, reports)


def newest(case, reports):
    if not reports or max(item['year'] for item in reports) < case['year']:
        raise ValueError('未找到目前已核對年度的完整年報')
    later = [item for item in reports if item['year'] > case['year']]
    if not later:
        return None
    year = max(item['year'] for item in later)
    chosen = [item for item in later if item['year'] == year]
    if len(chosen) != 1:
        raise ValueError('同年度存在多份完整年報，須人工核對')
    return {'caseId': case['id'], 'entity': case['name'], 'stockCode': case['code'],
            'provider': case['provider'], **chosen[0], 'note': NOTE}


def extract_financial(case, report):
    """Read only the explicitly mapped annual-report revenue table for review."""
    from pypdf import PdfReader

    request = Request(report['url'], headers=HEADERS)
    with urlopen(request, timeout=90) as response:
        if response.status != 200 or not response.geturl().startswith('https://static.cninfo.com.cn/finalpage/'):
            raise ValueError('官方年報回應異常')
        data = response.read(80_000_001)
    if len(data) > 80_000_000 or not data.startswith(b'%PDF-'):
        raise ValueError('年報 PDF 格式或大小異常')
    pdf = PdfReader(BytesIO(data))
    if not 1 <= len(pdf.pages) <= 1000:
        raise ValueError('年報 PDF 頁數異常')
    cover = re.sub(r'\s+', '', ''.join((page.extract_text() or '') for page in pdf.pages[:3]))
    if EXTRACTION_ISSUERS[case['id']] not in cover or f"{report['year']}年" not in cover:
        raise ValueError('年報公司或年度無法核實')
    values = []
    for index, page in enumerate(pdf.pages[:30]):
        text = re.sub(r'\s+', '', page.extract_text() or '')
        if '主要会计数据和财务指标' not in text:
            continue
        # Only extract the known unadjusted three-year layout. A restatement or
        # layout change requires a human to determine the comparable columns.
        if not re.search(r'公司是否需追溯调整或重述以前年度会计数据□是[√☑]否', text):
            continue
        year = report['year']
        sequence = rf"{year}年{year - 1}年本年比上年增减{year - 2}年"
        amount = r'(\d{1,3}(?:,\d{3})+\.\d{2})'
        match = re.search(sequence + r'营业收入[（(]元[）)]' + amount + amount + r'-?\d+(?:\.\d+)?%' + amount, text)
        if match:
            values.append((index + 1, match.groups(), text))
    if len(values) != 1:
        raise ValueError('三年營業收入或重列狀態未能唯一核實，須人手檢查')
    page, amounts, table = values[0]
    observations = [{'period': str(report['year'] - index), 'value': amount} for index, amount in enumerate(amounts)]
    # The two supported issuers share this signed three-year summary layout.
    # If a row or percentage is ambiguous, keep the revenue candidate but ask
    # a reviewer to inspect the affected metric rather than guessing a value.
    amount = r'(-?\d{1,3}(?:,\d{3})+\.\d{2})'
    metric_candidates = []
    for label, pattern in (
        ('股東應佔淨利潤', r'归属于上市公司股东的净利润[（(]元[）)]'),
        ('經營活動現金淨額', r'经营活动产生的现金流量净额[（(]元[）)]'),
    ):
        rows = list(re.finditer(pattern + amount + amount + r'-?\d+(?:\.\d+)?%' + amount, table))
        if len(rows) != 1:
            metric_candidates.append({'metric': label, 'status': '擷取失敗，須人工核對'})
            continue
        metric_candidates.append({'metric': label, 'status': '待審候選', 'unit': '人民幣元',
                                  'observations': [{'period': str(report['year'] - i), 'value': value}
                                                   for i, value in enumerate(rows[0].groups())]})
    return {'status': '待審候選', 'metric': '營業收入', 'value': amounts[0], 'unit': '人民幣元',
            'observations': observations, 'scope': '集團合併報表，仍須人工核對',
            'pdfPage': page, 'sha256': hashlib.sha256(data).hexdigest(), 'additionalMetrics': metric_candidates}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    cases, candidates = config['cases'], config['candidates']
    if len(cases) != 12 or len({c['id'] for c in cases}) != 12 or len({c['code'] for c in cases}) != 12:
        raise ValueError('案例清單無效')
    previous = {item['caseId']: item for item in candidates}
    if len(previous) != len(candidates) or set(previous) - {c['id'] for c in cases}:
        raise ValueError('候選清單無效')
    try:
        stocks = fetch_json(STOCKS)
        if not isinstance(stocks, list):
            raise ValueError('披露易股份清單格式異常')
        stock_error = None
    except Exception as error:
        stocks, stock_error = [], str(error)

    def check(case):
        try:
            if case['provider'] == 'cninfo':
                candidate = cninfo(case)
            elif case['provider'] == 'hkex':
                if stock_error:
                    raise ValueError(stock_error)
                candidate = hkex(case, stocks)
            else:
                raise ValueError('未知官方來源')
            old = previous.get(case['id'])
            if old and old['year'] > case['year'] and (not candidate or candidate['year'] < old['year']):
                raise ValueError('已找到的候選年報消失或倒退')
            if candidate and case['id'] in EXTRACTION_ISSUERS:
                try:
                    candidate['financialCandidate'] = extract_financial(case, candidate)
                except Exception as error:
                    candidate['financialCandidate'] = (old.get('financialCandidate')
                        if old and old.get('year') == candidate['year'] and old.get('url') == candidate['url']
                        and old.get('financialCandidate') else {'status': '擷取失敗，須人工核對'})
                    return case['id'], candidate, str(error)
            elif candidate:
                candidate['financialCandidate'] = {'status': '未支援自動擷取，須人工核對'}
            return case['id'], candidate, None
        except Exception as error:
            return case['id'], previous.get(case['id']), str(error)

    results = [check(case) for case in cases]
    failures = [(case_id, error) for case_id, _, error in results if error]
    for case_id, error in failures:
        print(f'::warning::{case_id} 年報來源未完成檢查：{error}', file=sys.stderr)
    updated = [candidate for _, candidate, _ in results if candidate]
    print(f'已檢查 {len(cases)-len(failures)}/{len(cases)} 個案例；{len(updated)} 個待審候選。')
    if args.write and updated != candidates:
        config['candidates'] = updated
        temp = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=CONFIG.parent, delete=False) as out:
                temp = out.name
                json.dump(config, out, ensure_ascii=False, indent=2)
                out.write('\n')
            os.replace(temp, CONFIG)
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    main()
