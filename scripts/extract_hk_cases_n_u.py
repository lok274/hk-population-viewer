#!/usr/bin/env python3
"""Extract selected official case-report figures for review; never edit the site."""
import argparse
from decimal import Decimal
from html.parser import HTMLParser
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from pypdf import PdfReader
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'scripts' / 'hk_financial_candidates'

# These are the original labels; omitted or unidentifiable rows are not invented.
SPECS = {
    'manpower': ('n', 'ManpowerGroup Greater China Limited', 'RMB thousand', '31 December', {
        'revenue': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Revenue'),
        'attributableProfit': ('Consolidated Statement of Profit or Loss and Other Comprehensive Income', 'Owners of the Company'),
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
        'exchange-fund-result': ('CONSOLIDATED STATEMENT OF FINANCIAL PERFORMANCE', 'Surplus of the Exchange Fund'),
        'borrowings': ('CONSOLIDATED STATEMENT OF FINANCIAL POSITION', 'Bonds issued'),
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
        'operating-cash-flow': ('STATEMENTS OF CASH FLOWS', 'Net Cash Generated from'),
        'staff-onlending-bank-loans': ('STATEMENTS OF FINANCIAL POSITION', 'Bank Loans for On-lending'),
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
    if case_id == 'sausantong':
        titles.add('CONSOLIDATED STATEMENT OF CASH FLOWS')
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
            page_text = pages[page_index]
            # The PDF's layout text joins the revenue row's note and values.
            # For these two rows use reading-order text of the same validated page.
            if case_id == 'manpower' and key in ('revenue', 'attributableProfit'):
                page_text = reader.pages[page_index].extract_text() or ''
                if not re.search(rf'For the year ended\s+31 December\s+{year}', page_text, re.I) or not re.search(rf'\b{year}\s+{year-1}\b', page_text) or len(re.findall(r'RMB\s*[’\x27]\s*000', page_text)) < 2:
                    continue
                if key == 'attributableProfit':
                    section = re.search(r'Profit for the year attributable to:(.*?)Total comprehensive income attributable to:', page_text, re.I | re.S)
                    if not section:
                        continue
                    page_text = section.group(1)
            lines = [' '.join(line.split()) for line in page_text.splitlines() if line.strip()]
            for line_index, line in enumerate(lines):
                prefix = r'(?i)(?<![A-Za-z0-9_])' if case_id == 'ocean-park' and title == 'INCOME AND EXPENDITURE ACCOUNT' else r'(?i)^'
                label_match = re.search(prefix + re.escape(label) + r'(?![A-Za-z0-9_])', line)
                if not label_match:
                    continue
                if case_id == 'polyu' and key in ('operating-cash-flow', 'staff-onlending-bank-loans'):
                    continuation = 'Operating Activities' if key == 'operating-cash-flow' else 'to Staff'
                    if line_index + 1 >= len(lines) or not lines[line_index + 1].startswith(continuation):
                        continue
                    line += ' ' + lines[line_index + 1]
                if case_id != 'ocean-park' and re.match(r'(?i)^' + re.escape(label) + r'\s+[A-Za-z]', line):
                    if not (case_id == 'polyu' and key in ('operating-cash-flow', 'staff-onlending-bank-loans')):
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
            original_value = value
            if case_id == 'hksar-government' and key == 'borrowings':
                # The official balance sheet presents liabilities in parentheses.
                if value > 0:
                    raise ValueError('government bonds liability is not presented as a negative amount')
                value = abs(value)
            fiscal_label = str(year - offset) if '/' not in old['fiscalYears'][-1]['label'] else f'{year-offset-1}/{str(year-offset)[-2:]}'
            previous = prior.get(fiscal_label)
            observation = {'year': fiscal_label, 'value': value, 'previousValue': previous,
                           'comparison': 'no previous snapshot' if previous is None else ('matches snapshot' if previous == value else 'differs from snapshot; check restatement or scope')}
            if case_id == 'hksar-government' and key == 'borrowings':
                observation.update({'rawValue': original_value, 'transformation': '官方負債列為負數；此項以正數顯示負債金額。'})
            values.append(observation)
        metrics.append({'key': key, 'originalLabel': label, 'statement': title, 'unit': unit,
                        'pdfPage': page_index + 1, 'observations': values})
    def append_extra(key, label, statement, page_index, raw_values, method, observation_pages=None):
        if key not in old_metrics or any(m['key'] == key for m in metrics):
            raise ValueError(f'{case_id}: duplicated or unknown candidate {key}')
        if len(raw_values) != 2 or any(not re.fullmatch(number, raw) for raw in raw_values):
            raise ValueError(f'{case_id}/{key}: invalid source values')
        prior = {o['year']: o['value'] for o in old_metrics[key]['observations']}
        observations = []
        for offset, raw in enumerate(raw_values):
            val = float(raw.strip('()').replace(',', '')) * (-1 if raw.startswith('(') else 1)
            if val.is_integer():
                val = int(val)
            fiscal = str(year - offset) if '/' not in old['fiscalYears'][-1]['label'] else f'{year-offset-1}/{str(year-offset)[-2:]}'
            previous = prior.get(fiscal)
            observation = {'year': fiscal, 'value': val, 'previousValue': previous,
                           'comparison': 'no previous snapshot' if previous is None else ('matches snapshot' if previous == val else 'differs from snapshot; check restatement or scope')}
            if observation_pages:
                observation['pdfPage'] = observation_pages[offset] + 1
            observations.append(observation)
        metrics.append({'key': key, 'originalLabel': label, 'statement': statement, 'unit': unit,
                        'pdfPage': page_index + 1, 'observations': observations, 'extractionNote': method})

    if case_id == 'hospital-authority':
        for page_index in index['CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE']:
            text = reader.pages[page_index].extract_text() or ''
            header = ' '.join(text.split())
            if (not re.search(rf'For the year ended\s+31 March\s+{year}\b', header, re.I)
                    or not re.search(rf'For the year ended\s+31 March\s+{year - 1}\b', header, re.I)
                    or len(re.findall(r'HK\$\s*[’\x27]\s*000', header)) < 2):
                continue
            income = re.search(r'(?im)^Income\b[^\n]*\n(.*?)^Expenditure\b', text, re.S)
            expense = re.search(r'(?im)^Expenditure\b[^\n]*\n(.*?)^Surplus for the year\b', text, re.S)
            row = re.compile(r'^[ \t]*(' + number + r')[ \t]+(' + number + r')[ \t]*$', re.M)
            if income and expense:
                income_rows, expense_rows = row.findall(income.group(1)), row.findall(expense.group(1))
                if len(income_rows) == 1 and len(expense_rows) == 1:
                    append_extra('income', 'Total income', 'CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', page_index, income_rows[0], '收入項目後、支出標題前的未標名稱合計行。')
                    append_extra('expenditure', 'Total expenditure', 'CONSOLIDATED STATEMENT OF INCOME AND EXPENDITURE', page_index, expense_rows[0], '支出項目後、年度盈餘前的未標名稱合計行。')
        totals = {item['key']: item for item in metrics if item['key'] in ('income', 'expenditure', 'surplus')}
        if (set(totals) != {'income', 'expenditure', 'surplus'}
                or any(a['value'] + b['value'] != c['value'] for a, b, c in zip(
                    totals['income']['observations'], totals['expenditure']['observations'], totals['surplus']['observations']))):
            metrics[:] = [item for item in metrics if item['key'] not in ('income', 'expenditure')]
        for page_index in index['CONSOLIDATED BAL ANCE SHEET']:
            lines = [' '.join(line.split()) for line in pages[page_index].splitlines() if line.strip()]
            current = [i for i, line in enumerate(lines) if re.match(r'^Current Liabilities(?=[^A-Za-z]|$)', line, re.I)]
            noncurrent = [i for i, line in enumerate(lines) if re.match(r'^Non-Current Liabilities(?=[^A-Za-z]|$)', line, re.I)]
            end = [i for i, line in enumerate(lines) if re.match(r'^Total Liabilities(?=[^A-Za-z]|$)', line, re.I)]
            if len(current) != 1 or len(noncurrent) != 1 or len(end) != 1 or not current[0] < noncurrent[0] < end[0]:
                continue
            tails = re.compile(r'(?<!\S)(' + number + r')\s+(' + number + r')\s*$')
            groups = []
            for part in (lines[current[0] + 1:noncurrent[0]], lines[noncurrent[0] + 1:end[0]]):
                found = [tails.search(line) for line in part if re.match(r'^Lease liabilities\b', line, re.I)]
                if len(found) != 1 or not found[0]:
                    break
                groups.append(found[0].groups())
            if len(groups) == 2:
                if any(raw.startswith(('(', '-')) for group in groups for raw in group):
                    raise ValueError('Hospital Authority lease liabilities must be non-negative')
                amounts = [str(int(groups[0][i].replace(',', '')) + int(groups[1][i].replace(',', ''))) for i in range(2)]
                append_extra('lease-liabilities', 'Current and non-current lease liabilities', 'CONSOLIDATED BALANCE SHEET', page_index, amounts, '流動及非流動租賃負債相加；銀行借款不作推定。')
                for i, observation in enumerate(metrics[-1]['observations']):
                    observation['components'] = {'current': int(groups[0][i].replace(',', '')), 'nonCurrent': int(groups[1][i].replace(',', ''))}

    if case_id == 'ocean-park':
        def plain(indexes, label_pattern, statement, key, note):
            if any(item['key'] == key for item in metrics):
                return
            found = []
            pair = re.compile(r'(?<!\S)(' + number + r')\s+(' + number + r')\s*$')
            for page_index in indexes:
                source = unicodedata.normalize('NFKC', reader.pages[page_index].extract_text() or '')
                for line in source.splitlines():
                    line = ' '.join(line.split())
                    if re.match(label_pattern, line, re.I):
                        matched = pair.search(line)
                        if matched:
                            found.append((page_index, matched.groups()))
            if len(found) == 1:
                page_index, values = found[0]
                append_extra(key, old_metrics[key]['originalLabel'], statement, page_index, values, note)

        income_pages = index['INCOME AND EXPENDITURE ACCOUNT']
        plain(income_pages, r'^Operating costs(?=[^A-Za-z]|$)', 'INCOME AND EXPENDITURE ACCOUNT', 'operating-costs-after-funding', '已扣除政府資助的營運成本，負數列示。')
        plain(income_pages, r'^Surplus/\(deficit\) from operations(?=[^A-Za-z]|$)', 'INCOME AND EXPENDITURE ACCOUNT', 'operating-balance', '扣除營運成本後、財務費用及折舊等之前的盈餘或赤字。')
        plain(income_pages, r'^(?:Deficit|Surplus) for the year(?=[^A-Za-z]|$)', 'INCOME AND EXPENDITURE ACCOUNT', 'annual-balance', '本年度盈餘或赤字，非營運盈餘。')
        balances = {item['key']: item for item in metrics if item['key'] in ('income', 'operating-costs-after-funding', 'operating-balance')}
        if (set(balances) != {'income', 'operating-costs-after-funding', 'operating-balance'}
                or any(Decimal(str(a['value'])) + Decimal(str(b['value'])) != Decimal(str(c['value'])) for a, b, c in zip(
                    balances['income']['observations'], balances['operating-costs-after-funding']['observations'], balances['operating-balance']['observations']))):
            metrics[:] = [item for item in metrics if item['key'] != 'operating-balance']

        note_pages = []
        cash_pages = []
        grant_pages = []
        for page_index, page in enumerate(reader.pages):
            source = ' '.join(unicodedata.normalize('NFKC', page.extract_text() or '').split())
            header = (re.search(rf'FOR THE YEAR ENDED\s+30 JUNE\s+{year}\b', source, re.I)
                      and re.search(rf'\b{year}\s+{year - 1}\b', source)
                      and len(re.findall(r'HK\$\s+million', source, re.I)) >= 2)
            if not header:
                continue
            if re.search(r'\b17\.\s+Expenses by nature\b', source, re.I):
                note_pages.append(page_index)
            if re.search(r'\bSTATEMENT OF CASH FLOWS\b', source, re.I):
                cash_pages.append(page_index)
            if (re.search(r'\b22\.\s+Government grants(?=[^A-Za-z]|$)', source, re.I)
                    and re.search(r'amounts recognised in income and expenditure account in relation to government grants', source, re.I)):
                grant_pages.append(page_index)
        plain(note_pages, r'^Employee costs\b', 'NOTE 17: EXPENSES BY NATURE', 'staff-costs', '員工成本已包含在營運成本內。')
        plain(grant_pages, r'^Conservation and Education Subvention(?=[^A-Za-z]|$)', 'NOTE 22: GOVERNMENT GRANTS', 'government-funding', '保育及教育資助抵減營運成本。')
        for page_index in note_pages:
            source = unicodedata.normalize('NFKC', reader.pages[page_index].extract_text() or '')
            section = re.search(r'(?is)\b17\.\s+Expenses by nature\b(.*?)Add/\(less\):', source)
            if section and re.search(r'Expenses included in operating costs are analysed as follows', section.group(1), re.I):
                row = re.compile(r'^[ \t]*(' + number + r')[ \t]+(' + number + r')[ \t]*$', re.M)
                totals = [values for values in row.findall(section.group(1)) if values != (str(year), str(year - 1))]
                if len(totals) == 1:
                    append_extra('operating-costs-before-funding', 'Expenses included in operating costs', 'NOTE 17: EXPENSES BY NATURE', page_index, totals[0], '各項營運開支總額，未扣政府資助且不包括另列折舊。')
        for page_index in cash_pages:
            source = unicodedata.normalize('NFKC', reader.pages[page_index].extract_text() or '')
            section = re.search(r'(?is)Net cash flows from/\(used in\)\s+operating activities(.*?)Cash flows from investing activities', source)
            if section:
                row = re.compile(r'^[ \t]*(' + number + r')[ \t]+(' + number + r')[ \t]*$', re.M)
                totals = row.findall(section.group(1))
                if len(totals) == 1:
                    append_extra('operating-cash-flow', 'Net cash flows from/(used in) operating activities', 'STATEMENT OF CASH FLOWS', page_index, totals[0], '營運活動現金淨額，不是會計盈餘。')

    if case_id == 'polyu':
        # These two subtotals have no printed English label. Restrict each to
        # its verified section and require exactly one four-column numeric row.
        for key, start_label, end_label in (('income', 'Income', 'Expenditure'),
                                             ('expenditure', 'Finance Costs', 'Surplus from Operations')):
            found = []
            for page_index in index['INCOME AND EXPENDITURE STATEMENTS']:
                lines = [' '.join(line.split()) for line in pages[page_index].splitlines() if line.strip()]
                starts = [i for i, line in enumerate(lines) if re.match(r'^' + re.escape(start_label) + r'(?:\s|$)', line)
                          and not (start_label == 'Income' and line.startswith('Income Tax'))]
                ends = [i for i, line in enumerate(lines) if re.match(r'^' + re.escape(end_label) + r'(?:\s|$)', line)]
                if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
                    continue
                row = re.compile(r'^(' + number + r')\s+(' + number + r')\s+(' + number + r')\s+(' + number + r')$')
                for line in lines[starts[0] + 1:ends[0]]:
                    match = row.fullmatch(line)
                    if match:
                        found.append((page_index, match.groups()[:2]))
            if len(found) == 1:
                page_index, values = found[0]
                append_extra(key, old_metrics[key]['originalLabel'], 'INCOME AND EXPENDITURE STATEMENTS', page_index, values,
                             '表內未標名稱的合計行；按收益／支出與財務費用相鄰位置辨識，採合併欄。')
        # An unlabeled row is only a plausible total when the statement's own
        # income less expenditure reconciles to its published operating surplus.
        totals = {item['key']: item for item in metrics if item['key'] in ('income', 'expenditure', 'operating-surplus')}
        if (set(totals) != {'income', 'expenditure', 'operating-surplus'}
                or any(a['value'] - b['value'] != c['value'] for a, b, c in zip(
                    totals['income']['observations'], totals['expenditure']['observations'],
                    totals['operating-surplus']['observations']))):
            metrics[:] = [item for item in metrics if item['key'] not in ('income', 'expenditure')]
        note_matches = []
        for page_index, page in enumerate(pages):
            text = ' '.join(' '.join(line.split()) for line in page.splitlines())
            if not re.search(r'\b25\.\s+Loans and Borrowings\b', text, re.I) or not re.search(rf'\b{year}\s+{year-1}\b', text) or not re.search(r'thousands of Hong Kong dollars', text, re.I):
                continue
            for line in page.splitlines():
                line = ' '.join(line.split())
                if re.match(r'^Government Loans\b', line, re.I):
                    m = re.search(r'(?<!\S)(' + number + r')\s+(' + number + r')\s*$', line)
                    if m:
                        note_matches.append((page_index, m.groups()))
        if len(note_matches) == 1:
            page_index, values = note_matches[0]
            append_extra('borrowings', 'Government Loans', 'Loans and Borrowings note', page_index, values,
                         '採附註所列政府貸款總額，不包含轉貸教職員的銀行貸款。')

    if case_id == 'manpower':
        found = []
        for page_index, page in enumerate(pages):
            text = ' '.join(' '.join(line.split()) for line in page.splitlines())
            if not re.search(r'breakdown of the Group.s revenue by geographic location', text, re.I) or not re.search(rf'For the year ended\s+31 December.{{0,40}}\b{year}\b.{{0,60}}{year-1}\s*percentage', text, re.I):
                continue
            if len(re.findall(r'RMB\s*[’\x27]\s*000', text, re.I)) < 2:
                continue
            for line in page.splitlines():
                line = ' '.join(line.split())
                match = re.fullmatch(r'Hong Kong and Macau\s+(' + number + r')\s+(' + number + r')\s+' + number, line, re.I)
                if match:
                    found.append((page_index, match.groups()))
        if len(found) == 1:
            page_index, values = found[0]
            append_extra('hkMacauRevenue', 'Hong Kong and Macau', 'Revenue by geographic location', page_index, values,
                         '管理層報告的香港及澳門地區收益；不是純香港收益。')

    if case_id == 'sausantong':
        income_title = 'CONSOLIDATED STATEMENT OF PROFIT OR LOSS'
        for page_index in index[income_title]:
            lines = [' '.join(line.split()) for line in pages[page_index].splitlines() if line.strip()]
            revenue_start = [i for i, line in enumerate(lines) if re.match(r'^Revenue\b', line)]
            revenue_end = [i for i, line in enumerate(lines) if re.match(r'^Cost of sales and services provided\b', line)]
            totals = []
            if len(revenue_start) == len(revenue_end) == 1 and revenue_start[0] < revenue_end[0]:
                numeric_row = re.compile(r'^(' + number + r')\s+(' + number + r')$')
                totals = [numeric_row.fullmatch(line) for line in lines[revenue_start[0] + 1:revenue_end[0]]]
                totals = [match for match in totals if match]
            if len(totals) == 1:
                append_extra('revenue', 'Revenue', income_title, page_index, totals[0].groups(),
                             '採收益分項之後、銷售成本之前的原表合計行。')
            owners = []
            sections = [i for i, line in enumerate(lines) if re.match(r'^Attributable to:', line, re.I)]
            if len(sections) == 1:
                for line in lines[sections[0] + 1:]:
                    if re.match(r'^(?:–|-)\s*Non-controlling interests\b', line, re.I):
                        break
                    if re.match(r'^(?:–|-)\s*Owners of the Company\b', line, re.I):
                        m = re.search(r'(?<!\S)(' + number + r')\s+(' + number + r')\s*$', line)
                        if m:
                            owners.append(m.groups())
            if len(owners) == 1:
                append_extra('attributableProfit', 'Profit/(loss) attributable to owners of the Company', income_title, page_index, owners[0],
                             '只採母公司股東應佔損益，不用集團總損益。')
        # The unlabeled revenue total must reconcile to the published gross profit.
        totals = {item['key']: item for item in metrics if item['key'] in ('revenue', 'costOfServices', 'grossProfit')}
        if (set(totals) != {'revenue', 'costOfServices', 'grossProfit'}
                or any(a['value'] + b['value'] != c['value'] for a, b, c in zip(
                    totals['revenue']['observations'], totals['costOfServices']['observations'],
                    totals['grossProfit']['observations']))):
            metrics[:] = [item for item in metrics if item['key'] != 'revenue']
        cash_title = 'CONSOLIDATED STATEMENT OF CASH FLOWS'
        for page_index in index[cash_title]:
            lines = [' '.join(line.split()) for line in pages[page_index].splitlines() if line.strip()]
            found = []
            for i, line in enumerate(lines[:-1]):
                if line.startswith('Net cash generated from/(used in)') and lines[i + 1].startswith('operating activities'):
                    m = re.search(r'(?<!\S)(' + number + r')\s+(' + number + r')\s*$', lines[i + 1])
                    if m:
                        found.append(m.groups())
            if len(found) == 1:
                append_extra('operatingCashFlow', 'Net cash generated from/(used in) operating activities', cash_title, page_index, found[0],
                             '表列經營活動現金淨額，跨行名稱合併辨識。')
        # Segment disclosures put each fiscal year on a separate page. Validate
        # the full seven-column header before selecting the second column.
        segment_years = {}
        for page_index, page in enumerate(pages):
            text = ' '.join(' '.join(line.split()) for line in page.splitlines())
            if not re.search(r'10\s+Segment reporting', text, re.I) or not re.search(r'Segment results, assets and liabilities', text, re.I):
                continue
            if not re.search(r'Provision.{0,100}of beauty.{0,100}and slimming\s+Franchise', text, re.I) or len(re.findall(r'HK\$\s*[’\x27]\s*000', text)) < 7:
                continue
            date = re.search(r'Segment results, assets and liabilities\s*(?:\(Continued\))?.{0,60}\b(20\d{2})\b', text, re.I)
            if not date or int(date.group(1)) not in (year, year - 1):
                continue
            found = {}
            for line in page.splitlines():
                line = ' '.join(line.split())
                for key, label in (('beautyRevenue', 'Reportable segment revenue'), ('beautyResult', 'Reportable segment results')):
                    if not re.match(r'^' + re.escape(label) + r'\b', line, re.I):
                        continue
                    # Preserve dash as missing; never transform it to zero.
                    token = rf'(?:{number}|[–—-])'
                    m = re.search(r'(?<!\S)(' + token + r')\s+(' + token + r')\s+(' + token + r')\s+(' + token + r')\s+(' + token + r')\s+(' + token + r')\s+(' + token + r')\s*$', line)
                    if m and re.fullmatch(number, m.group(2)):
                        if key in found:
                            raise ValueError('Duplicate reportable segment row on one fiscal-year page')
                        found[key] = m.group(2)
            if found:
                if int(date.group(1)) in segment_years:
                    raise ValueError('Ambiguous segment revenue or result disclosure for one fiscal year')
                segment_years[int(date.group(1))] = (page_index, found)
        if all(y in segment_years for y in (year, year - 1)):
            for key, label in (('beautyRevenue', 'Reportable segment revenue'), ('beautyResult', 'Reportable segment results')):
                if all(key in segment_years[y][1] for y in (year, year - 1)):
                    refs = [segment_years[y][0] for y in (year, year - 1)]
                    values = [segment_years[y][1][key] for y in (year, year - 1)]
                    append_extra(key, label, 'Segment reporting: provision of beauty and slimming services', refs[0], values,
                                 '美容及纖體服務分部是七欄中第二欄；本年及比較年各自標記來源頁。', refs)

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
