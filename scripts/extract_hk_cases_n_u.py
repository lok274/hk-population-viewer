#!/usr/bin/env python3
"""Extract selected official case-report figures for review; never edit the site."""
import argparse
from html.parser import HTMLParser
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from pypdf import PdfReader
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'scripts' / 'hk_financial_candidates'

# These are the original labels; omitted or unidentifiable rows are not invented.
SPECS = {
    'manpower': ('n', 'ManpowerGroup Greater China Limited', 'RMB thousand', '31 December', {
        'costOfServices': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Cost of services'),
        'grossProfit': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Gross profit'),
        'sellingExpenses': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Selling expenses'),
        'administrativeExpenses': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Administrative expenses'),
        'cash': ('Consolidated Statement of Financial Position', 'Bank balances and cash'),
        'operatingCashFlow': ('Consolidated Statement of Cash Flows', 'NET CASH FROM OPERATING ACTIVITIES'),
    }),
    'hksar-government': ('o', 'Accrual-based consolidated financial statements of the Government', 'HK$ million', '31 March', {
        'operating-income': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Total operating revenue'),
        'taxes': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Taxes, rates and duties'),
        'operating-expenditure': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Total operating expenses'),
        'staff-costs': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Salaries, allowances and other employee benefits'),
        'recurrent-subventions': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Recurrent subventions'),
        'operating-balance': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Deficit from operating activities'),
        'annual-balance': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Net deficit for the year'),
        'operating-cash-flow': ('CONSOLIDATED CASH FLOW STATEMENT', 'Net cash outflow from operating activities'),
        'cash': ('CONSOLIDATED STATEMENT OF FINANCIAL POSITION', 'Cash and cash equivalents'),
        'net-assets': ('CONSOLIDATED STATEMENT OF FINANCIAL POSITION', 'Net assets'),
    }),
    'polyu': ('p', 'PolyU Financial Report', 'HK$ thousand', '30 June', {
        'government-funding': ('INCOME AND EXPENDITURE STATEMENTS', 'Government Subventions'),
        'tuition-fees': ('INCOME AND EXPENDITURE STATEMENTS', 'Tuition and Other Fees'),
        'investment-income': ('INCOME AND EXPENDITURE STATEMENTS', 'Interest and Investment Gain'),
        'teaching-research-costs': ('INCOME AND EXPENDITURE STATEMENTS', 'Teaching and Research'),
        'operating-surplus': ('INCOME AND EXPENDITURE STATEMENTS', 'Surplus from Operations'),
        'surplus': ('INCOME AND EXPENDITURE STATEMENTS', 'Surplus for the Year'),
        'cash': ('STATEMENTS OF FINANCIAL POSITION', 'Cash and Deposits with Banks'),
    }),
    'hospital-authority': ('q', 'HOSPITAL AUTHORITY', 'HK$ thousand', '31 March', {
        'government-funding': ('CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', 'Recurrent Government subvention'),
        'service-fees': ('CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', 'Hospital / clinic fees and charges'),
        'staff-costs': ('CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', 'Staff costs'),
        'drugs': ('CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', 'Drugs'),
        'surplus': ('CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', 'Surplus for the year'),
        'cash': ('CONSOLIDATED BAL ANCE SHEET', 'Cash and bank balances'),
        'operating-cash-flow': ('CONSOLIDATED STATEMENT OF CASH FLOWS', 'Net cash generated from operating activities'),
        'cash-equivalents': ('CONSOLIDATED STATEMENT OF CASH FLOWS', 'Cash and cash equivalents at the end of the year'),
    }),
    'ocean-park': ('r', 'Ocean Park Corporation', 'HK$ million', '30 June', {
        'income': ('INCOME AND EXPENDITURE ACCOUNT', 'Revenue'),
        'operating-costs-after-funding': ('INCOME AND EXPENDITURE ACCOUNT', 'Operating costs'),
        'cash': ('BAL ANCE SHEET', 'Bank balances and cash'),
        'borrowings': ('BAL ANCE SHEET', 'Government loans'),
        'loan-interest-payable': ('BAL ANCE SHEET', 'Interest payable on Government loans'),
    }),
    'sausantong': ('s', 'SAU SAN TONG HOLDINGS LIMITED', 'HK$ thousand', '31 March', {
        'costOfServices': ('CONSOLIDATED STATEMENT OF PROFIT OR LOSS', 'Cost of sales and services provided'),
        'grossProfit': ('CONSOLIDATED STATEMENT OF PROFIT OR LOSS', 'Gross profit'),
        'sellingExpenses': ('CONSOLIDATED STATEMENT OF PROFIT OR LOSS', 'Selling and distribution costs'),
        'administrativeExpenses': ('CONSOLIDATED STATEMENT OF PROFIT OR LOSS', 'General and administrative expenses'),
        'cash': ('CONSOLIDATED STATEMENT OF FINANCIAL POSITION', 'Cash and cash equivalents'),
    }),
    'bis': ('u', 'Bank for International Settlements', 'SDR million', '31 March', {
        'income': ('Profit and loss account', 'Total income'),
        'net-interest-valuation-income': ('Profit and loss account', 'Net interest and valuation income'),
        'net-fee-income': ('Profit and loss account', 'Net fee income'),
        'expenditure': ('Profit and loss account', 'Operating expense'),
        'annual-result': ('Profit and loss account', 'Net profit'),
        'cash': ('Balance sheet', 'Cash and cash equivalents'),
        'currency-deposits': ('Balance sheet', 'Currency deposits'),
        'gold-deposits': ('Balance sheet', 'Gold deposits'),
        'repo-financing': ('Balance sheet', 'Securities sold under repurchase agreements'),
        'operating-cash-flow': ('Statement of cash flows', 'Net cash flow from / (used in) operating activities'),
    }),
}

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.urls.append(dict(attrs).get('href', ''))


def report_pdf(case_id, url, year):
    parsed = urlsplit(url)
    allowed = {
        'manpower': {'www1.hkexnews.hk'}, 'sausantong': {'www1.hkexnews.hk'},
        'hksar-government': {'www.try.gov.hk'}, 'polyu': {'www.polyu.edu.hk'},
        'hospital-authority': {'www.ha.org.hk', 'www3.ha.org.hk'},
        'ocean-park': {'api.oceanpark.com.hk'}, 'bis': {'www.bis.org'},
    }
    if parsed.scheme != 'https' or parsed.hostname not in allowed[case_id] or parsed.username or parsed.password:
        raise ValueError('Unapproved official source URL')
    if parsed.path.lower().endswith('.pdf'):
        return url
    if case_id == 'bis' and parsed.path == f'/publications/annual-report-{year}':
        return url + '.pdf'
    if case_id not in ('hksar-government', 'hospital-authority'):
        raise ValueError('Expected an official PDF')
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Referer': url})
    with urlopen(request, timeout=45) as response:
        final_url = response.geturl()
        final = urlsplit(final_url)
        if final.scheme != 'https' or final.hostname not in allowed[case_id] or final.username or final.password:
            raise ValueError('Report entry redirected to an unapproved domain')
        if case_id == 'hospital-authority' and final.path.lower().endswith('.pdf'):
            if not re.search(rf'(?i)HA_Annual_Report_{year-1}[-_](?:{year}|{str(year)[-2:]})[^/]*\.pdf$', final.path):
                raise ValueError('Redirected Hospital Authority report does not match the fiscal year')
            return final_url
        content = response.read(5_000_001)
        if len(content) > 5_000_000:
            raise ValueError('Official report index exceeds size limit')
    links = Links()
    links.feed(content.decode('utf-8', errors='strict'))
    if case_id == 'hksar-government':
        expected = f'pde_abac{str(year-1)[-2:]}{str(year)[-2:]}_fullset.pdf'
        found = [urljoin(url, item) for item in links.urls if item.lower().endswith('/' + expected) or item.lower() == expected]
    else:
        # Only a PDF explicitly linked by the official report page may be used.
        pattern = re.compile(rf'(?i)HA_Annual_Report_{year-1}[-_](?:{year}|{str(year)[-2:]})[^/]*\.pdf(?:\?.*)?$')
        found = [urljoin(url, item) for item in links.urls if pattern.search(item)]
    found = sorted(set(found))
    if len(found) != 1 or urlsplit(found[0]).scheme != 'https' or urlsplit(found[0]).hostname not in allowed[case_id]:
        raise ValueError('Could not identify one official full annual financial report')
    return found[0]


def old_case(case_id):
    section = SPECS[case_id][0]
    raw = (ROOT / 'dist' / 'industry' / f'section-{section}.js').read_text(encoding='utf-8').strip()
    if not raw.startswith('export default ') or not raw.endswith(';'):
        raise ValueError('Unexpected case module')
    candidates = [c for c in json.loads(raw[len('export default '):-1])['cases'] if c['id'] == case_id]
    if len(candidates) != 1:
        raise ValueError('Case identity is ambiguous')
    return candidates[0]


def extract_report(case_id, url, year):
    section, issuer, unit, end_day, specs = SPECS[case_id]
    pdf_url = report_pdf(case_id, url, year)
    reader = PdfReader(BytesIO(download(pdf_url)), strict=True)
    if reader.is_encrypted or not 10 <= len(reader.pages) <= 1000:
        raise ValueError('Unexpected report size or encryption')
    pages = [p.extract_text(extraction_mode='layout') or '' for p in reader.pages]
    opening = ' '.join(' '.join(p.split()) for p in pages[:10]).lower()
    year_in_cover = str(year) in opening or re.search(rf'\b{year-1}\s*[/–-]\s*{str(year)[-2:]}\b', opening)
    if issuer.lower() not in opening or not year_in_cover:
        raise ValueError('Report issuer or year is not identifiable in opening pages')
    old = old_case(case_id)
    old_metrics = {m['key']: m for m in old['metrics']}
    titles = set(title for title, _ in specs.values())
    index = {}
    for title in titles:
        matches = []
        for i, page in enumerate(pages):
            lines = [' '.join(line.split()) for line in page.splitlines()]
            if not any(line.lower() == title.lower() or (case_id == 'ocean-park' and title.lower() in line.lower()) for line in lines):
                continue
            text = ' '.join(lines)
            if not re.search(rf'\b{year}\s+(?:(?:at\s+)?{end_day}\s+)?{year - 1}\b', text, re.I):
                continue
            if not re.search(rf'{end_day}' + (rf'\s+{year}\b' if case_id != 'bis' else r'\b'), text, re.I):
                continue
            balance_titles = {'Consolidated Statement of Financial Position', 'CONSOLIDATED STATEMENT OF FINANCIAL POSITION',
                              'STATEMENTS OF FINANCIAL POSITION', 'CONSOLIDATED BAL ANCE SHEET', 'BAL ANCE SHEET', 'Balance sheet'}
            if title not in balance_titles:
                if case_id == 'bis':
                    # BIS prints the date and the two years in adjacent header lines.
                    period = rf'for the financial year ended\s+{end_day}\b.{{0,120}}SDR millions\s+Note\s+{year}\s+{year-1}\b'
                else:
                    period = rf'for the year ended\s+(?:for the year ended\s+)?{end_day}\s+{year}\b'
                if not re.search(period, text, re.I):
                    continue
            checks = {'manpower': r'RMB\s*[’\']\s*000', 'sausantong': r'HK\$\s*[’\']\s*000',
                      'hksar-government': r'\$\s*million', 'polyu': r'thousands of Hong Kong dollars',
                      'hospital-authority': r'HK\$\s*[’\']\s*000', 'ocean-park': r'HK\$\s*million',
                      'bis': r'SDR\s+millions'}
            if not re.search(checks[case_id], text, re.I):
                continue
            if case_id == 'polyu' and (not re.search(r'\bConsolidated\b.{0,40}\bUniversity\b', text, re.I)
                    or not re.search(rf'\b{year}\s+{year-1}\s+{year}\s+{year-1}\b', text)):
                continue
            matches.append(i)
        if not matches:
            raise ValueError(f'{case_id}: no validated {title} statement page')
        index[title] = matches
    metrics = []
    unsigned = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
    number = rf'(?:\({unsigned}\)|-?{unsigned})'
    for key, (title, label) in specs.items():
        # The two-column values must appear at the end; PolyU lists consolidated first,
        # followed by university-only values and needs exactly four trailing columns.
        cols = 4 if case_id == 'polyu' else 2
        tail = re.compile(r'(?<!\S)(' + number + r')' + (r'\s+(' + number + r')') * (cols - 1) + r'\s*$')
        matches = []
        for page_index in index[title]:
            lines = [' '.join(line.split()) for line in pages[page_index].splitlines() if line.strip()]
            for line in lines:
                prefix = r'(?i)(?<![A-Za-z0-9_])' if case_id == 'ocean-park' and title == 'INCOME AND EXPENDITURE ACCOUNT' else r'(?i)^'
                label_match = re.search(prefix + re.escape(label) + r'(?![A-Za-z0-9_])', line)
                if not label_match:
                    continue
                if case_id != 'ocean-park' and re.match(r'(?i)^' + re.escape(label) + r'\s+[A-Za-z]', line):
                    continue
                if case_id == 'ocean-park':
                    # The report displays balance sheet and income statement side by side.
                    # Reject rows containing another English label or extra numeric columns
                    # after the requested label, rather than attributing right-hand values
                    # to the left-hand statement.
                    remainder = line[label_match.end():]
                    if re.search(r'[A-Za-z]{2,}', remainder) or len(re.findall(number, remainder)) not in (2, 3):
                        continue
                match = tail.search(line)
                if match:
                    matches.append((page_index, line, match))
        if len(matches) != 1:
            continue
        page_index, line, match = matches[0]
        values = []
        prior = {o['year']: o['value'] for o in old_metrics[key]['observations']}
        for offset, raw in enumerate(match.groups()[:2]):
            value = float(raw.strip('()').replace(',', '')) * (-1 if raw.startswith('(') else 1)
            if value.is_integer():
                value = int(value)
            fiscal_label = str(year - offset) if '/' not in old['fiscalYears'][-1]['label'] else f'{year-offset-1}/{str(year-offset)[-2:]}'
            previous = prior.get(fiscal_label)
            values.append({'year': fiscal_label, 'value': value, 'previousValue': previous,
                           'comparison': 'no previous snapshot' if previous is None else ('matches snapshot' if previous == value else 'differs from snapshot; check restatement or scope')})
        metrics.append({'key': key, 'originalLabel': label, 'statement': title, 'unit': unit,
                        'pdfPage': page_index + 1, 'observations': values})
    if not metrics:
        raise ValueError(f'{case_id}: no uniquely identifiable financial rows')
    month_day = {'31 December': '12-31', '31 March': '03-31', '30 June': '06-30'}[end_day]
    start = {'31 December': f'{year}-01-01', '31 March': f'{year-1}-04-01', '30 June': f'{year-1}-07-01'}[end_day]
    return {'caseId': case_id, 'fiscalEndYear': year, 'periodEnd': f'{year}-{month_day}',
            'periodStart': start, 'sourceUrl': pdf_url, 'sourceIndex': url, 'status': 'review candidate; not published',
            'metrics': metrics, 'notExtracted': [key for key in old_metrics if key not in {m['key'] for m in metrics}],
            'reviewNote': '須人工核對財政年度、範圍、審計、單位、原表頁碼、修訂及年度解說；此候選不會更新網站。'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', action='store_true')
    parser.add_argument('--case', choices=SPECS)
    parser.add_argument('--url')
    parser.add_argument('--year', type=int)
    args = parser.parse_args()
    if not args.candidate:
        if not args.case or not args.url or not args.year:
            parser.error('provide --candidate or --case, --url and --year')
        print(json.dumps(extract_report(args.case, args.url, args.year), ensure_ascii=False, indent=2))
        return
    if args.case or args.url or args.year:
        parser.error('--candidate cannot be combined with individual report options')
    listed = json.loads((ROOT / 'scripts/hk_listed_case_reports.json').read_text(encoding='utf-8'))['candidates']
    institutions = json.loads((ROOT / 'scripts/hk_case_reports_candidates.json').read_text(encoding='utf-8'))
    candidate_map = {c['caseId']: (c['url'], c['reportFiscalEndYear']) for c in listed}
    candidate_map.update({key: (item['report_url'], item['end_year']) for key, item in institutions.items() if key in SPECS})
    errors = []
    for case_id in SPECS:
        if case_id not in candidate_map:
            continue
        url, year = candidate_map[case_id]
        latest = int(old_case(case_id)['fiscalYears'][-1]['end'][:4])
        if not isinstance(year, int) or isinstance(year, bool) or not 2000 <= year <= 2100:
            errors.append(case_id)
            print(f'::error::{case_id}: invalid candidate year')
            continue
        if year <= latest:
            continue
        try:
            result = extract_report(case_id, url, year)
            TARGET.mkdir(exist_ok=True)
            path = TARGET / f'{case_id}.json'
            content = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
            if path.exists() and path.read_text(encoding='utf-8') == content:
                continue
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET, delete=False) as out:
                out.write(content)
                name = out.name
            try:
                os.replace(name, path)
            finally:
                if os.path.exists(name):
                    os.unlink(name)
            print(f'{case_id}: financial review candidate saved ({len(result["metrics"])} rows)')
        except Exception as exc:
            errors.append(case_id)
            print(f'::error::{case_id}: candidate extraction failed: {exc}')
    if errors:
        raise SystemExit(1)
    print('N–U report candidates checked; website unchanged.')


if __name__ == '__main__':
    main()
