#!/usr/bin/env python3
"""Find official case-report corrections for human review, without changing website data."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlencode

import update_hk_listed_case_reports as listed
from extract_hk_cases_n_u import report_pdf
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'scripts' / 'hk_case_disclosures.json'
INSTITUTIONS = ROOT / 'scripts' / 'hk_case_reports_candidates.json'
QUERIES = ('',)
CHANGE = re.compile(r'\b(?:supplement(?:al|ary)?|clarif(?:ication|y)|correct(?:ion|ed)?|corrigendum|revis(?:ed|ion)|restat(?:ed|ement)|amend(?:ed|ment)|addendum|errat(?:a|um))\b', re.I)
FINANCIAL = re.compile(r'\b(?:annual\s+report|annual\s+results|final\s+results|financial\s+report|financial\s+statements?)\b', re.I)
ANNOUNCEMENT = re.compile(r'^Announcements and Notices\s*-', re.I)
ANNUAL = re.compile(r'^Financial Statements/ESG Information\s*-\s*\[Annual Report', re.I)


def search(stock_id, year, query):
    today = date.today()
    def window(start, end):
        params = {'sortDir': '0', 'sortByOptions': 'DateTime', 'category': '0', 'market': 'SEHK',
                  'stockId': str(stock_id), 'documentType': '-1', 'fromDate': start.strftime('%Y%m%d'),
                  'toDate': end.strftime('%Y%m%d'), 'title': query, 'searchType': '0',
                  't1code': '-2', 't2Gcode': '-2', 't2code': '-2', 'rowRange': '1000', 'lang': 'E'}
        data = listed.fetch_json(listed.SEARCH + '?' + urlencode(params))
        if data.get('lang') != 'E' or data.get('hasNextRow') not in (True, False):
            raise ValueError('HKEX search result language or pagination changed')
        if data['hasNextRow']:
            if start >= end:
                raise ValueError('HKEX search remains truncated for a single day')
            middle = start + timedelta(days=(end - start).days // 2)
            return window(start, middle) + window(middle + timedelta(days=1), end)
        rows = json.loads(data['result'])
        if not isinstance(rows, list):
            raise ValueError('HKEX search result format changed')
        return rows
    return window(date(year - 1, 1, 1), today)


def checked_row(row, stock_code):
    codes = re.split(r'<br\s*/?>', row.get('STOCK_CODE', ''), flags=re.I)
    if stock_code not in codes or any(not re.fullmatch(r'\d{5}', code) for code in codes):
        raise ValueError('HKEX stock code mismatch')
    path = row.get('FILE_LINK', '')
    if not re.fullmatch(r'/listedco/listconews/(?:sehk|gem)/\d{4}/\d{4}/\d+\.pdf', path, re.I):
        raise ValueError('HKEX disclosure URL format changed')
    published = datetime.strptime(row.get('DATE_TIME', ''), '%d/%m/%Y %H:%M').date()
    if published > date.today():
        raise ValueError('HKEX disclosure has a future publication date')
    return 'https://www1.hkexnews.hk' + path, published.isoformat()


def inspect_listed(case, stock_id, previous, pending):
    entity, year, label = listed.baseline(case)
    pending_year = pending.get(case['id'])
    if pending_year is not None and (not isinstance(pending_year, int) or isinstance(pending_year, bool) or pending_year < year):
        raise ValueError('Invalid pending annual-report year')
    relevant_years = {year, year - 1}
    if pending_year is not None:
        relevant_years.update((pending_year, pending_year - 1))
    rows = {}
    for query in QUERIES:
        for row in search(stock_id, year, query):
            rows[row.get('FILE_LINK', '')] = row
    reports, events = {}, []
    for row in rows.values():
        title = html.unescape(row.get('TITLE', '')).strip()
        category = html.unescape(row.get('LONG_TEXT', '')).strip()
        report_year = listed.annual_title_year(title) if ANNUAL.match(category) else None
        relevant_announcement = ANNOUNCEMENT.match(category) and CHANGE.search(title)
        relevant_revision = ANNUAL.match(category) and CHANGE.search(title)
        is_matching_report = report_year is not None and report_year in {year, pending_year}
        if not is_matching_report and not relevant_announcement and not relevant_revision:
            continue
        url, published = checked_row(row, case['stockCode'])
        if is_matching_report:
            reports[url] = report_year
        if relevant_announcement or relevant_revision:
            years = {int(value) for value in re.findall(r'\b20\d{2}\b', title)}
            if years and not years.intersection(relevant_years):
                continue
            kind = 'annual_report_correction_or_supplement' if relevant_revision or FINANCIAL.search(title) else 'unclassified_company_disclosure'
            events.append({'caseId': case['id'], 'entity': entity, 'stockCode': case['stockCode'],
                           'type': kind, 'title': title,
                           'published': published, 'url': url, 'websiteFiscalYear': label,
                           'note': '僅按標題辨識；公告可能與年報及財務無關，須查閱官方原文和核對涉及年度。'})
    if year not in reports.values():
        raise ValueError('No annual report matching the website fiscal year')
    documents = {}
    for url, report_year in sorted(reports.items()):
        content = download(url)
        if not content.startswith(b'%PDF-'):
            raise ValueError('HKEX annual report was not a PDF')
        documents[url] = {'year': report_year, 'sha256': hashlib.sha256(content).hexdigest()}
    old = previous.get(case['id'])
    if old:
        missing = {url for url, item in old['documents'].items() if item['year'] in {year, pending_year}} - set(documents)
        if missing:
            raise ValueError('Previously observed annual-report links disappeared from HKEX search')
        for url in sorted(set(documents) - set(old['documents'])):
            report_year = documents[url]['year']
            if report_year in {item['year'] for item in old['documents'].values()}:
                events.append({'caseId': case['id'], 'entity': entity, 'stockCode': case['stockCode'],
                               'type': 'same_year_annual_report_added', 'title': f'{report_year} 年報新版本或新增文件',
                               'url': url, 'sha256': documents[url]['sha256'], 'websiteFiscalYear': label,
                               'note': '同一財政年度出現新的完整年報連結，須核對是否修訂或重複發布。'})
        for url in sorted(set(documents) & set(old['documents'])):
            if documents[url]['sha256'] != old['documents'][url]['sha256']:
                events.append({'caseId': case['id'], 'entity': entity, 'stockCode': case['stockCode'],
                               'type': 'same_year_annual_report_changed', 'title': f"{documents[url]['year']} 年報檔案內容變更",
                               'url': url, 'sha256': documents[url]['sha256'], 'previousSha256': old['documents'][url]['sha256'],
                               'websiteFiscalYear': label,
                               'note': '同一官方網址的檔案內容有變；須確認是否財務修訂，亦可能只屬格式變更。'})
    return {'year': year, 'documents': documents}, events


def inspect_institution(case_id, candidate, previous):
    year = candidate['end_year']
    _, website_year, _ = listed.baseline({'id': case_id, 'section': candidate['section'].lower()})
    if year < website_year:
        raise ValueError('Official report is older than the website case')
    if case_id == 'kfbg':
        url = candidate['report_url']
        if not re.fullmatch(r'https://www\.kfbg\.org/images/ar/report/[^/?]+\.pdf', url, re.I):
            raise ValueError('Unexpected KFBG official PDF URL')
    else:
        url = report_pdf(case_id, candidate['report_url'], year)
    content = download(url)
    if not content.startswith(b'%PDF-'):
        raise ValueError('Official financial report was not a PDF')
    fingerprint = hashlib.sha256(content).hexdigest()
    current = {'year': year, 'url': url, 'sha256': fingerprint}
    old = previous.get(case_id)
    events = []
    if old and old['year'] == year and (old['url'] != url or old['sha256'] != fingerprint):
        events.append({'caseId': case_id, 'entity': candidate['name'], 'type': 'same_year_official_report_changed',
                       'websiteFiscalYear': str(year), 'url': url, 'previousUrl': old['url'],
                       'sha256': fingerprint, 'previousSha256': old['sha256'],
                       'note': '同年度官方報告檔案或連結有變；須核對是否涉及財務修訂，檔案雜湊變化亦可能只屬格式變更。'})
    history = list(old.get('previousReports', [])) if old else []
    if old and old['year'] == website_year and old['year'] != year:
        history.append({key: old[key] for key in ('year', 'url', 'sha256')})
    history = [item for item in history if item['year'] == website_year and item['year'] != year]
    if len(history) > 1:
        raise ValueError('Multiple historical official report baselines need review')
    for item in history:
        prior_content = download(item['url'])
        if not prior_content.startswith(b'%PDF-'):
            raise ValueError('Previous official financial report was not a PDF')
        prior_hash = hashlib.sha256(prior_content).hexdigest()
        if prior_hash != item['sha256']:
            events.append({'caseId': case_id, 'entity': candidate['name'], 'type': 'same_year_official_report_changed',
                           'websiteFiscalYear': str(item['year']), 'url': item['url'],
                           'sha256': prior_hash, 'previousSha256': item['sha256'],
                           'note': '網站仍使用的舊年度官方報告檔案有變；須核對是否涉及財務修訂。'})
        item['sha256'] = prior_hash
    if history:
        current['previousReports'] = history
    return current, events


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--initialize', action='store_true', help='Record current official report fingerprints, without acknowledging correction notices')
    args = parser.parse_args()
    if args.initialize and (not args.write or TARGET.exists()):
        parser.error('--initialize requires --write and no existing snapshot')
    if not args.initialize and not TARGET.exists():
        raise ValueError('Missing baseline; initialize after reviewing the official sources')
    old = json.loads(TARGET.read_text(encoding='utf-8')) if TARGET.exists() else {'listed': {}, 'institutions': {}, 'review': []}
    result = {'listed': dict(old['listed']), 'institutions': dict(old['institutions']), 'review': list(old['review'])}
    listed_config = json.loads(listed.CONFIG.read_text(encoding='utf-8'))
    config = listed_config['cases']
    pending = {item['caseId']: item['year'] for item in listed_config['candidates']}
    institutions = json.loads(INSTITUTIONS.read_text(encoding='utf-8'))
    errors = []
    expected_institutions = {item['id'] for item in json.loads((ROOT / 'scripts/hk_case_reports.json').read_text(encoding='utf-8'))['cases']}
    if set(institutions) != expected_institutions:
        errors.append('institution-coverage')
        print('::error::Institution report candidates do not match the configured coverage', file=sys.stderr)
    try:
        stock_rows = listed.fetch_json(listed.STOCKS)
        if not isinstance(stock_rows, list):
            raise ValueError('Official stock list format changed')
    except Exception as exc:
        stock_rows = []
        print(f'::error::Official stock list: {exc}', file=sys.stderr)

    def check(case):
        try:
            matches = [row for row in stock_rows if row.get('c') == case['stockCode']]
            if len(matches) != 1 or matches[0].get('n') != case['stockName'] or not isinstance(matches[0].get('i'), int):
                raise ValueError('Official stock identification changed')
            return case['id'], inspect_listed(case, matches[0]['i'], old['listed'], pending), None
        except Exception as exc:
            return case['id'], None, str(exc)

    with ThreadPoolExecutor(max_workers=5) as pool:
        for case_id, value, error in pool.map(check, config):
            if error:
                errors.append(case_id)
                print(f'::error::{case_id}: {error}', file=sys.stderr)
            else:
                result['listed'][case_id] = value[0]
                if not args.initialize:
                    result['review'].extend(value[1])
    for case_id, candidate in institutions.items():
        try:
            current, events = inspect_institution(case_id, candidate, old['institutions'])
            result['institutions'][case_id] = current
            if not args.initialize:
                result['review'].extend(events)
        except Exception as exc:
            errors.append(case_id)
            print(f'::error::{case_id}: {exc}', file=sys.stderr)
    # A correction for the same document or content is recorded once, including across runs.
    unique = {}
    for item in result['review']:
        key = (item['caseId'], item['type'], item['url'], item.get('sha256', ''))
        unique[key] = item
    result['review'] = [unique[key] for key in sorted(unique)]
    if args.initialize and errors:
        print('::warning::Some source baselines are missing; they must be established before changes can be compared.', file=sys.stderr)
    print(f"Checked {len(config) + len(institutions) - len(errors)}/{len(config) + len(institutions)} cases; {len(result['review'])} disclosures for review; {len(errors)} source errors.")
    if result != old and args.write:
        rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET.parent, delete=False) as out:
            temporary = out.name
            out.write(rendered)
        try:
            os.replace(temporary, TARGET)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
