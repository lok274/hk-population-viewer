#!/usr/bin/env python3
"""Find newer annual-report candidates; never change case values or explanations."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'scripts' / 'hk_listed_case_reports.json'
STOCKS = 'https://www1.hkexnews.hk/ncms/script/eds/activestock_sehk_e.json'
SEARCH = 'https://www1.hkexnews.hk/search/titleSearchServlet.do'
HEADERS = {'User-Agent': 'Mozilla/5.0', 'Referer': 'https://www1.hkexnews.hk/search/titlesearch.xhtml'}


def fetch_json(url):
    with urlopen(Request(url, headers=HEADERS), timeout=45) as response:
        return json.load(response)


def fiscal_end_year(label):
    match = re.fullmatch(r'(20\d{2})(?:\s*[/–-]\s*(\d{2}|20\d{2}))?', label.strip())
    if not match:
        raise ValueError(f'無法判斷財政年度：{label}')
    start = int(match.group(1))
    if not match.group(2):
        return start
    end = int(match.group(2))
    if end < 100:
        end += (start // 100) * 100
        if end < start:
            end += 100
    if end != start + 1:
        raise ValueError(f'非相鄰財政年度：{label}')
    return end


def annual_title_year(title):
    # The year comes from the report title, never the announcement date.
    pattern = (r'(?i)^\s*(?:\(revised\)\s*)?(?:(?P<before>20\d{2}(?:\s*/\s*(?:\d{2}|20\d{2}))?)\s+)?'
               r'annual\s+report(?:\s+and\s+accounts)?'
               r'(?:\s+(?P<after>20\d{2}(?:\s*/\s*(?:\d{2}|20\d{2}))?))?'
               r'(?:\s*\([^\n]*\))?\s*$')
    match = re.fullmatch(pattern, title)
    if not match or bool(match.group('before')) == bool(match.group('after')):
        return None
    return fiscal_end_year(match.group('before') or match.group('after'))


def baseline(case):
    text = (ROOT / 'dist' / 'industry' / f"section-{case['section']}.js").read_text(encoding='utf-8').strip()
    if not text.startswith('export default ') or not text.endswith(';'):
        raise ValueError('行業資料格式改變')
    section = json.loads(text[len('export default '):-1])
    found = [item for item in section['cases'] if item['id'] == case['id']]
    if len(found) != 1:
        raise ValueError('案例識別不唯一')
    item = found[0]
    years = item['fiscalYears']
    end = date.fromisoformat(years[-1]['end'])
    if end.year != fiscal_end_year(years[-1]['label']):
        raise ValueError('案例標籤與財政年度結束日期不符')
    return item['entity'], end.year, years[-1]['label']


def inspect(case, stock_id):
    entity, last_year, last_label = baseline(case)
    today = date.today()
    params = {'sortDir': '0', 'sortByOptions': 'DateTime', 'category': '0', 'market': 'SEHK',
              'stockId': str(stock_id), 'documentType': '-1', 'fromDate': f'{last_year - 1}0101',
              'toDate': today.strftime('%Y%m%d'), 'title': 'annual report', 'searchType': '0',
              't1code': '-2', 't2Gcode': '-2', 't2code': '-2', 'rowRange': '100', 'lang': 'E'}
    response = fetch_json(SEARCH + '?' + urlencode(params))
    if response.get('hasNextRow') is not False or response.get('lang') != 'E':
        raise ValueError('搜索結果不完整或語言異常')
    rows = json.loads(response['result'])
    if not isinstance(rows, list):
        raise ValueError('搜索結果格式異常')
    reports = []
    for row in rows:
        category = html.unescape(row.get('LONG_TEXT', ''))
        if not category.startswith('Financial Statements/ESG Information - [Annual Report'):
            continue
        title = html.unescape(row.get('TITLE', '')).strip()
        year = annual_title_year(title)
        if year is None:
            raise ValueError(f'年報標題格式須人手核對：{title}')
        codes = re.split(r'<br\s*/?>', row.get('STOCK_CODE', ''), flags=re.I)
        if case['stockCode'] not in codes or any(not re.fullmatch(r'\d{5}', code) for code in codes):
            raise ValueError('年報股票代號不符')
        path = row.get('FILE_LINK', '')
        if not re.fullmatch(r'/listedco/listconews/(?:sehk|gem)/\d{4}/\d{4}/\d+\.pdf', path, flags=re.I):
            raise ValueError('年報 PDF 路徑異常')
        published = datetime.strptime(row.get('DATE_TIME', ''), '%d/%m/%Y %H:%M').date()
        if year > published.year or published > today:
            raise ValueError('年報年度或發布日期異常')
        reports.append({'year': year, 'title': title, 'published': published.isoformat(),
                        'url': 'https://www1.hkexnews.hk' + path})
    if not reports:
        raise ValueError('沒有找到可核對的完整年度報告')
    if max(report['year'] for report in reports) < last_year:
        raise ValueError('官方搜索結果早於網站已核對的財政年度')
    new = [report for report in reports if report['year'] > last_year]
    if not new:
        return None
    newest_year = max(report['year'] for report in new)
    newest = [report for report in new if report['year'] == newest_year]
    if len(newest) != 1:
        raise ValueError('同一年度有多份報告，須人手核對')
    return {'caseId': case['id'], 'entity': entity, 'stockCode': case['stockCode'],
            'currentFiscalYear': last_label, 'reportFiscalEndYear': newest_year,
            **newest[0],
            'note': '候選年報；須人手核對財政期間、財務數值、審計、頁碼及說明後才可更新網站。'}


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    cases = config['cases']
    if len(cases) != 15 or len({case['id'] for case in cases}) != len(cases) or len({case['stockCode'] for case in cases}) != len(cases):
        raise ValueError('上市案例清單無效')
    for case in cases:
        if not re.fullmatch(r'\d{5}', case['stockCode']) or not re.fullmatch(r'[a-u]', case['section']):
            raise ValueError('案例代號無效')
    stocks = fetch_json(STOCKS)
    if not isinstance(stocks, list):
        raise ValueError('股票清單格式異常')
    previous = {candidate['caseId']: candidate for candidate in config['candidates']}
    if len(previous) != len(config['candidates']) or set(previous) - {case['id'] for case in cases}:
        raise ValueError('候選清單無效')
    for candidate in previous.values():
        year = candidate.get('year')
        if not isinstance(year, int) or isinstance(year, bool) or candidate.get('reportFiscalEndYear') != year or annual_title_year(candidate.get('title', '')) != year:
            raise ValueError('候選標題、年度及財政年度結束年不一致')

    def check(case):
        try:
            matches = [row for row in stocks if row.get('c') == case['stockCode']]
            if len(matches) != 1 or matches[0].get('n') != case['stockName'] or not isinstance(matches[0].get('i'), int):
                raise ValueError('官方股票代號或名稱改變')
            candidate = inspect(case, matches[0]['i'])
            old = previous.get(case['id'])
            if old:
                _, baseline_year, _ = baseline(case)
                if baseline_year < old['year'] and (not candidate or candidate['year'] < old['year']):
                    raise ValueError('已發現的較新報告在搜索結果中消失或倒退')
            return case['id'], candidate, None
        except Exception as exc:
            return case['id'], previous.get(case['id']), str(exc)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, cases))
    failures = [(case_id, error) for case_id, _, error in results if error]
    for case_id, error in failures:
        print(f'::warning::{case_id} 未完成檢查：{error}', file=sys.stderr)
    if len(failures) == len(cases):
        raise RuntimeError('所有上市案例檢查失敗，保留現有候選')
    candidates = [candidate for _, candidate, _ in results if candidate]
    changed = candidates != config['candidates']
    print(f'已檢查 {len(cases) - len(failures)}/{len(cases)} 個上市案例；{len(candidates)} 個待核對年報；{len(failures)} 個來源失敗。')
    if changed and args.write:
        config['candidates'] = candidates
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=CONFIG.parent, delete=False) as out:
            temp = out.name
            json.dump(config, out, ensure_ascii=False, indent=2)
            out.write('\n')
        try:
            os.replace(temp, CONFIG)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
    print('候選有變動。' if changed else '候選無變動。')
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
