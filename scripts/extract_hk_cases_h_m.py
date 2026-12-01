#!/usr/bin/env python3
"""Extract review-only Hong Kong industry financial candidates from official reports."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

from pypdf import PdfReader
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'scripts' / 'hk_financial_candidates'
SPECS = {
    'hsbc': (
        ('revenue', 'Net operating income before change in expected credit losses and other credit impairment charges', 'profit'),
        ('netInterestIncome', 'Net interest income', 'profit'), ('netFeeIncome', 'Net fee income', 'profit'),
        ('interestExpense', '–  interest expense', 'profit'),
        ('creditLossCharge', 'Change in expected credit losses and other credit impairment charges', 'profit'),
        ('operatingExpenses', 'Total operating expenses', 'profit'), ('operatingProfit', 'Operating profit', 'profit'),
        ('attributableProfit', '–  ordinary shareholders of the parent company', 'profit'),
        ('operatingCashFlow', 'Net cash from operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents at 31 Dec', 'cashflow'),
        ('debtSecurities', 'Debt securities in issue', 'summary'), ('customerDeposits', 'Customer accounts', 'summary'),
        ('totalAssets', 'Total assets at 31 Dec', 'summary'), ('totalLiabilities', 'Total liabilities at 31 Dec', 'summary'),
    ),
    'linkreit': (
        ('revenue', 'Revenue', 'profit'), ('netPropertyIncome', 'Net property income', 'profit'),
        ('attributableProfit', '– Unitholders (Note)', 'profit'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents', 'position'), ('borrowings', 'Borrowings', 'position'),
        ('convertibleBonds', 'Convertible bonds', 'position'), ('propertyExpenses', 'Property operating expenses', 'profit'),
        ('fairValueChange', 'Change in fair values of investment properties', 'profit'),
        ('distributableAmount', 'Total distributable amount (Note (i))', 'distributions'),
    ),
    'cafedecoral': (
        ('revenue', 'Revenue', 'profit'), ('grossProfit', 'Gross profit', 'profit'),
        ('operatingProfit', 'Operating profit', 'profit'), ('attributableProfit', 'Equity holders of the Company', 'profit'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('rawMaterials', 'Cost of raw materials and packing', 'expenses'),
        ('employeeBenefits', 'Employee benefit expenses (excluding share-based compensation expenses)', 'expenses'),
        ('leasePayments', 'Payment of lease liabilities', 'cashflow'),
    ),
    'hkt': (
        ('revenue', 'Revenue', 'profit'),
        ('reportedEbitda', 'Total EBITDA1', 'segment'),
        ('attributableProfit', 'Holders of Share Stapled Units/shares of the Company', 'profit'),
        ('operatingCashFlow', 'NET CASH GENERATED FROM OPERATING ACTIVITIES', 'cashflow'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('borrowings', 'Total borrowings', 'borrowings'),
        ('costOfSales', 'Cost of sales', 'profit'),
        ('generalAdmin', 'General and administrative expenses', 'profit'),
        ('revenueExProducts', 'Total revenue (excluding Mobile Product Sales)', 'segment'),
    ),
    'aia': (
        ('revenue', 'Insurance revenue', 'profit'),
        ('insuranceServiceExpenses', 'Insurance service expenses', 'profit'),
        ('insuranceServiceResult', 'Insurance service result', 'profit'),
        ('attributableProfit', 'Shareholders of AIA Group Limited', 'profit'),
        ('operatingCashFlow', 'Net cash provided by operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('borrowings', 'Borrowings', 'position'),
        ('twpi', 'Total', 'twpi'),
        ('hkMacauTwpi', 'Hong Kong', 'twpi'),
        ('vonb', 'Total', 'vonb'),
    ),
    'mtr': (
        ('revenue', 'Total revenue', 'profit'),
        ('operatingProfit', 'Operating profit before depreciation, amortisation and variable annual payment', 'profit'),
        ('attributableProfit', '– Shareholders of the Company', 'profit'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents at 31 December', 'cashflow'),
        ('borrowings', 'Total Loans and Other Obligations', 'summary_position'),
        ('operatingExpenses', 'Operating expenses before depreciation, amortisation and variable annual payment', 'profit'),
        ('hkTransportRevenue', 'Revenue from Hong Kong transport operations', 'profit'),
        ('hkStationRevenue', 'Revenue from Hong Kong station commercial businesses', 'profit'),
        ('hkPropertyRentalRevenue', 'Revenue from Hong Kong property rental and management businesses', 'profit'),
        ('hkPropertyDevelopmentProfit', 'Hong Kong property development profit from share of surplus, income and interest in unsold properties', 'profit'),
        ('capitalExpenditure', 'Capital Expenditure', 'summary_cashflow'),
    ),
    'aec': (
        ('revenue', 'Revenue', 'profit'),
        ('costOfServices', 'Cost of services provided', 'profit'),
        ('grossProfit', 'Gross profit', 'profit'),
        ('administrativeExpenses', 'Administrative expenses', 'profit'),
        ('attributableProfit', 'Owners of the Company', 'profit'),
        ('operatingCashFlow', 'Net cash from/(used in) operating activities', 'cashflow'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('borrowings', 'Bank loans', 'position'),
        ('contractAssets', 'Contract assets', 'position'),
    ),
}
STOCKS = {'aec': '08320', 'mtr': '00066', 'aia': '01299', 'hkt': '06823', 'cafedecoral': '00341', 'linkreit': '00823', 'hsbc': '00005'}
H_M_CASES = {'mtr', 'cafedecoral', 'hkt', 'aia', 'hsbc', 'linkreit', 'aec'}
TITLES = {
    'profit': 'Consolidated Statement of Profit or Loss and',
    'position': 'Consolidated Statement of Financial Position',
    'cashflow': 'Consolidated Statement of Cash Flows',
}


def parse_amount(value):
    if not re.fullmatch(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+|\((?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)\))', value):
        raise ValueError(f'invalid financial amount: {value}')
    return int(value.strip('()').replace(',', '')) * (-1 if value.startswith('(') else 1)


def website_case(case_id):
    section = {'aec': 'm', 'mtr': 'h', 'aia': 'k', 'hkt': 'j', 'cafedecoral': 'i', 'linkreit': 'l', 'hsbc': 'k'}[case_id]
    path = ROOT / 'dist' / 'industry' / f'section-{section}.js'
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith('export default ') or not raw.endswith(';'):
        raise ValueError('unexpected website module format')
    found = [case for case in json.loads(raw[len('export default '):-1])['cases'] if case['id'] == case_id]
    if len(found) != 1:
        raise ValueError('website case is missing or ambiguous')
    return found[0]


def extract_report(case_id, url, year):
    if case_id not in SPECS or not isinstance(year, int) or isinstance(year, bool) or not 2000 <= year <= 2100:
        raise ValueError('unsupported case or reporting year')
    uri = urlsplit(url)
    allowed = (uri.hostname == 'www1.hkexnews.hk' and re.fullmatch(r'/listedco/listconews/(?:gem|sehk)/\d{4}/\d{4}/\d+\.pdf', uri.path, re.I)) or (case_id == 'mtr' and uri.hostname == 'www.mtr.com.hk' and re.fullmatch(r'/archive/corporate/en/investor/annual\d{4}/EMTRAR\d{2}\.pdf', uri.path, re.I)) or (case_id == 'aia' and uri.hostname == 'www.aia.com' and uri.path.lower().endswith('.pdf')) or (case_id == 'hkt' and uri.hostname == 'www.hkt.com' and uri.path.lower().endswith('.pdf')) or (case_id == 'linkreit' and uri.hostname == 'www.linkreit.com' and uri.path.lower().endswith('.pdf')) or (case_id == 'hsbc' and uri.hostname == 'www.hsbc.com' and uri.path.lower().endswith('.pdf'))
    if uri.scheme != 'https' or uri.username or uri.password or not allowed:
        raise ValueError('expected an approved official annual report PDF')
    report = PdfReader(BytesIO(download(url)), strict=True)
    if report.is_encrypted or not 10 <= len(report.pages) <= 1000:
        raise ValueError('unexpected PDF length or encryption')
    pages = [page.extract_text() or '' for page in report.pages]
    if case_id == 'mtr':
        return extract_mtr(pages, url, year)
    if case_id == 'aia':
        return extract_aia(pages, url, year)
    if case_id == 'hkt':
        return extract_hkt(pages, url, year)
    if case_id == 'cafedecoral':
        return extract_cafe(pages, url, year)
    if case_id == 'linkreit':
        return extract_link(pages, url, year)
    if case_id == 'hsbc':
        return extract_hsbc(pages, url, year)
    if not re.search(r'ANNUAL\s+REPORT', pages[0], re.I):
        raise ValueError('annual report cover not recognised')
    if not any('Allied Sustainability and Environmental Consultants' in page and 'Group Limited' in page for page in pages[:10]):
        raise ValueError('issuer identity not recognised')
    locations = {}
    for name, title in TITLES.items():
        found = [i for i, text in enumerate(pages) if text.lstrip().lower().startswith(title.lower())]
        if len(found) != 1:
            raise ValueError(f'{title}: expected a unique statement')
        index = found[0]
        text = pages[index]
        if not re.search(rf'(?:For the year ended|As at)\s+31 March\s+{year}\b', text, re.I):
            raise ValueError(f'{title}: unexpected fiscal date')
        if not re.search(rf'(?m)^\s*{year}\s+{year-1}\s*$', text):
            raise ValueError(f'{title}: unexpected comparison columns')
        if len(re.findall(r'HK\$[’\']000', text)) < 2:
            raise ValueError(f'{title}: units are not HK$ thousand')
        locations[name] = index
    old = website_case(case_id)
    previous = {metric['key']: {o['year']: o['value'] for o in metric['observations']} for metric in old['metrics']}
    result = []
    for key, label, statement in SPECS[case_id]:
        index = locations[statement]
        text = pages[index]
        if key == 'attributableProfit':
            match_heading = re.search(r'(?m)^Profit/\(loss\) for the year attributable to:\s*$', text)
            if not match_heading:
                raise ValueError('attributable profit heading missing')
            next_heading = re.search(r'(?m)^Other comprehensive income\s*$', text[match_heading.end():])
            if not next_heading:
                raise ValueError('attributable profit section boundary missing')
            text = text[match_heading.end():match_heading.end() + next_heading.start()]
        pattern = re.compile(r'^' + re.escape(label) + r'[ \t]+(?:\d+[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]*$', re.M)
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unambiguous row, found {len(matches)}')
        observations = []
        for yr, value in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(value)
            old_value = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old_value,
                                 'comparison': 'no previous snapshot' if old_value is None else ('matches snapshot' if n == old_value else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': TITLES[statement], 'unit': 'HK$ thousand',
                       'pdfPage': index + 1, 'printedPage': None, 'observations': observations})
    return {'caseId': case_id, 'fiscalYear': str(year), 'periodStart': f'{year-1}-04-01', 'periodEnd': f'{year}-03-31',
            'sourceUrl': url, 'status': 'review candidate; not published',
            'reviewNote': '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。', 'metrics': result}


def extract_mtr(pages, url, year):
    if not re.search(rf'Annual Report\s+{year}\b', pages[0], re.I) or not any('MTR Corporation Limited' in p for p in pages[:10]):
        raise ValueError('MTR annual report identity or year missing')
    titles = {'profit': 'CONSOLIDATED STATEMENT OF PROFIT OR LOSS',
              'cashflow': 'CONSOLIDATED STATEMENT OF CASH FLOWS',
              'summary_position': 'CONSOLIDATED FINANCIAL POSITION',
              'summary_cashflow': 'CONSOLIDATED CASH FLOWS'}
    locations = {}
    for name, title in titles.items():
        found = [i for i, page in enumerate(pages) if re.search(r'(?m)^' + re.escape(title) + r'\s*$', page)]
        if len(found) != 1:
            raise ValueError(f'{title}: expected a unique statement')
        index = found[0]
        text = pages[index]
        if 'HK$ million' not in text or not re.search(rf'{year}\s+{year-1}', text):
            raise ValueError(f'{title}: unexpected year columns or currency')
        if name in ('profit', 'cashflow') and not re.search(rf'for the year ended 31 December\s+in HK\$ million\s+Note\s+{year}\s+{year-1}\b', text, re.I):
            raise ValueError(f'{title}: fiscal year end missing')
        if name == 'summary_position' and not re.search(rf'At\s+31 December\s+{year}\s+At\s+31 December\s+{year-1}\b', text, re.I):
            raise ValueError('financial position summary dates do not match')
        locations[name] = index
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('mtr')['metrics']}
    result = []
    for key, label, statement in SPECS['mtr']:
        index = locations[statement]
        text = pages[index]
        if key == 'attributableProfit':
            start = text.find('Attributable to:')
            end = text.find('Profit for the year attributable to shareholders of the Company:')
            if start < 0 or end <= start:
                raise ValueError('attributable profit boundaries missing')
            text = text[start:end]
        words = r'[ \t\r\n]+'.join(map(re.escape, label.split()))
        tail = r'(?:[ \t]+\(?[\d,.]+\)?){0,2}' if statement == 'summary_position' else ''
        row = re.compile(r'(?m)^' + words + r'[ \t]+(?:\d+[A-Z]?[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)' + tail + r'[ \t]*$')
        matches = list(row.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unique row; found {len(matches)}')
        observations = []
        for yr, val in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'HK$ million',
                       'pdfPage': index + 1, 'printedPage': None, 'observations': observations})
    return {'caseId': 'mtr', 'fiscalYear': str(year), 'periodStart': f'{year}-01-01', 'periodEnd': f'{year}-12-31',
            'sourceUrl': url, 'status': 'review candidate; not published',
            'reviewNote': '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。', 'metrics': result}


def extract_aia(pages, url, year):
    if not re.search(rf'ANNUAL REPORT\s+{year}\b', pages[0], re.I) or not any('AIA Group Limited' in p for p in pages[:5]):
        raise ValueError('AIA annual report identity or year missing')
    titles = {'profit': 'CONSOLIDATED INCOME STATEMENT', 'position': 'CONSOLIDATED STATEMENT OF FINANCIAL POSITION',
              'cashflow': 'CONSOLIDATED STATEMENT OF CASH FLOWS', 'twpi': '6. TOTAL WEIGHTED PREMIUM INCOME AND ANNUALISED NEW PREMIUMS',
              'vonb': 'VONB, ANP AND MARGIN BY SEGMENT'}
    locations = {}
    for name, title in titles.items():
        matches = [i for i, page in enumerate(pages) if re.search(r'(?m)^' + re.escape(title) + r'\s*$', page)
                   and (name not in ('profit', 'position', 'cashflow') or re.search(r'(?m)^FINANCIAL STATEMENTS\s*$', page))]
        if len(matches) != 1:
            raise ValueError(f'{title}: expected a unique statement')
        idx = matches[0]
        text = pages[idx]
        if not re.search(rf'\b{year}\b[\s\S]{{0,80}}\b{year-1}\b', text) or ('US$m' not in text and 'US$ millions' not in text):
            raise ValueError(f'{title}: unexpected years or currency')
        if name in ('profit', 'position', 'cashflow', 'twpi') and not re.search(rf'(?:Year ended|As at)\s+31 December\s+{year}\s+(?:Year ended|As at)\s+31 December\s+{year-1}\b', text, re.I):
            raise ValueError(f'{title}: fiscal year ends missing or misaligned')
        locations[name] = idx
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('aia')['metrics']}
    result = []
    for key, label, statement in SPECS['aia']:
        idx = locations[statement]
        text = pages[idx]
        if key == 'attributableProfit':
            start = text.find('Net profit attributable to:')
            end = text.find('Earnings per share', start)
            if start < 0 or end <= start:
                raise ValueError('attributable profit boundaries missing')
            text = text[start:end]
        if statement == 'twpi':
            start = text.find('TWPI by geography')
            end = text.find('First year premiums by geography', start)
            if start < 0 or end <= start:
                raise ValueError('TWPI boundaries missing')
            text = text[start:end]
        if statement == 'vonb':
            start = text.find(titles['vonb'])
            end = text.find('Our focus on high-quality', start)
            if start < 0 or end <= start:
                raise ValueError('VONB table boundary missing')
            text = text[start:end]
            pattern = re.compile(r'(?m)^Total[ \t]+([\d,]+)[ \t]+[^\s]+%[ \t]+[\d,]+[ \t]+([\d,]+)[ \t]+[^\s]+%[ \t]+[\d,]+[ \t]+[^\n]+$')
        else:
            pattern = re.compile(r'(?m)^\s*' + re.escape(label) + r'[ \t]+(?:\d+(?:,[ \t]*\d+)*[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]*$')
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}/{statement}: expected one unique row; found {len(matches)}')
        observations = []
        for yr, val in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'US$ million',
                       'pdfPage': idx + 1, 'printedPage': None, 'observations': observations})
    return {'caseId': 'aia', 'fiscalYear': str(year), 'periodStart': f'{year}-01-01', 'periodEnd': f'{year}-12-31',
            'sourceUrl': url, 'status': 'review candidate; not published',
            'reviewNote': '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。', 'metrics': result}


def extract_hkt(pages, url, year):
    if not re.search(rf'ANNUAL REPORT\s+{year}\b', pages[0], re.I) or not all(x in pages[0] for x in ('HKT Trust', 'HKT Limited')):
        raise ValueError('HKT annual report identity or year missing')
    titles = {'profit': 'CONSOLIDATED INCOME STATEMENT OF HKT TRUST AND OF HKT LIMITED',
              'position': 'CONSOLIDATED STATEMENT OF FINANCIAL POSITION OF HKT TRUST AND OF HKT LIMITED',
              'cashflow': 'CONSOLIDATED STATEMENT OF CASH FLOWS OF HKT TRUST AND OF HKT LIMITED',
              'segment': 'FINANCIAL REVIEW BY SEGMENT', 'borrowings': '36 FINANCIAL INSTRUMENTS'}
    locations = {}
    for name, title in titles.items():
        matches = [i for i, page in enumerate(pages) if re.search(r'(?m)^' + re.escape(title) + (r'.*$' if name == 'borrowings' else r'\s*$'), page)
                   and (name != 'borrowings' or re.search(r'(?m)^Total borrowings\s', page))]
        if len(matches) != 1:
            raise ValueError(f'{title}: expected a unique statement')
        idx = matches[0]
        text = pages[idx]
        if 'HK$ million' not in text or not re.search(rf'\b{year-1}\s+{year}\b', text):
            raise ValueError(f'{title}: unexpected years or currency')
        if name in ('profit', 'position', 'cashflow') and not re.search(rf'(?:For the year ended|As at) 31 December {year}\b', text, re.I):
            raise ValueError(f'{title}: fiscal year end missing')
        if name == 'segment' and not re.search(r'H1 H2 Full Year H1 H2 Full Year', text):
            raise ValueError('segment table columns changed')
        locations[name] = idx
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('hkt')['metrics']}
    result = []
    for key, label, statement in SPECS['hkt']:
        idx = locations[statement]
        text = pages[idx]
        if statement == 'segment':
            pattern = re.compile(r'(?m)^' + re.escape(label) + r'[ \t]+([\d,]+)[ \t]+([\d,]+)[ \t]+([\d,]+)[ \t]+([\d,]+)[ \t]+([\d,]+)[ \t]+([\d,]+)[ \t]+[^\n]+$')
        else:
            pattern = re.compile(r'(?m)^' + re.escape(label) + r'[ \t]+(?:\d+(?:\([a-z]\))?(?:,[ \t]*\d+)?[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]*$')
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unique row; found {len(matches)}')
        groups = matches[0].groups()
        values = (groups[2], groups[5]) if statement == 'segment' else groups
        observations = []
        for yr, val in zip((year - 1, year), values):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'HK$ million',
                       'pdfPage': idx + 1, 'printedPage': None, 'observations': observations})
    # Only use an explicitly named subtotal, never the separately reported EBITDA.
    operating_page = pages[locations['profit']]
    operating_rows = list(re.finditer(r'(?mi)^Operating profit[ \t]+(?:\d+[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]*$', operating_page))
    if len(operating_rows) > 1:
        raise ValueError('Operating profit: multiple named subtotals')
    omitted = []
    if operating_rows:
        observations = []
        for yr, raw in zip((year - 1, year), operating_rows[0].groups()):
            value = parse_amount(raw)
            old = previous.get('operatingProfit', {}).get(str(yr))
            observations.append({'year': str(yr), 'value': value, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if value == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': 'operatingProfit', 'originalLabel': 'Operating profit', 'statement': titles['profit'],
                       'unit': 'HK$ million', 'pdfPage': locations['profit'] + 1, 'printedPage': None, 'observations': observations})
    else:
        omitted = ['operatingProfit']
    return {'caseId': 'hkt', 'fiscalYear': str(year), 'periodStart': f'{year}-01-01', 'periodEnd': f'{year}-12-31',
            'sourceUrl': url, 'status': 'review candidate; not published', 'omittedMetrics': omitted,
            'reviewNote': '只擷取損益表明列的營運溢利，不以 EBITDA 代替；須審核財政期間、審計、修訂、來源和頁碼。', 'metrics': result}


def cafe_borrowings(pages, year, previous):
    """Verify the total in the borrowings note against both balance-sheet portions."""
    note_pages = [i for i, page in enumerate(pages) if re.search(r'(?mi)^\d+[ \t]+Bank Borrowings[ \t]*$', page)
                  and re.search(r'(?mi)^Long-term bank borrowings\b', page)]
    balance_pages = [i for i, page in enumerate(pages) if 'Consolidated Statement of Financial Position' in page
                     and re.search(r'(?m)^LIABILITIES\b', page) and re.search(r'(?m)^\s*Long-term borrowings\b', page)]
    if len(note_pages) != 1 or len(balance_pages) != 1:
        raise ValueError('Bank borrowings: note or liabilities statement is not unique')
    note = pages[note_pages[0]]
    balance = pages[balance_pages[0]]
    for text in (note, balance):
        if not re.search(rf'31 March {year}[ \t]+31 March {year - 1}\b', text) or len(re.findall(r'HK\$[’\']000', text)) < 2:
            raise ValueError('Bank borrowings: dates or currency changed')
    for line in balance.splitlines():
        if re.search(r'(?i)\b(?:borrowings|bank loans|bank overdrafts)\b', line) and not re.match(r'(?i)^\s*(?:Long-term borrowings|Current portion of long-term borrowings)\b', line):
            raise ValueError('Bank borrowings: other borrowing categories need review')
    if re.search(r'(?mi)^\s*(?:short-term|other|current)\s+bank\s+(?:borrowings|loans)\b', note):
        raise ValueError('Bank borrowings: note contains additional borrowing categories')
    amount = r'(?:\(?[\d,]+\)?|[–—-])'
    def row(text, name):
        matches = list(re.finditer(r'(?mi)^\s*' + name + r'[^\n]*?[ \t]+(' + amount + r')[ \t]+(' + amount + r')[ \t]*$', text))
        if len(matches) != 1:
            raise ValueError('Bank borrowings: expected unique row ' + name)
        return matches[0].groups()
    total = row(note, 'Long-term bank borrowings')
    note_current = row(note, 'in current liabilities')
    note_noncurrent = row(note, 'Non-current portion')
    position_current = row(balance, 'Current portion of long-term borrowings')
    position_noncurrent = row(balance, 'Long-term borrowings')
    def portion(raw):
        return 0 if raw in ('–', '—', '-') else abs(parse_amount(raw))
    observations = []
    for yr, raw_total, raw_current, raw_noncurrent, balance_current, balance_noncurrent in zip(
            (year, year - 1), total, note_current, note_noncurrent, position_current, position_noncurrent):
        value = parse_amount(raw_total)
        current, noncurrent = portion(raw_current), portion(raw_noncurrent)
        if value < 0 or value != current + noncurrent or current != portion(balance_current) or noncurrent != portion(balance_noncurrent):
            raise ValueError(f'Bank borrowings: portions do not match note and balance sheet for {yr}')
        old = previous.get('borrowings', {}).get(str(yr))
        observations.append({'year': str(yr), 'value': value, 'previousValue': old,
                             'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if value == old else 'differs from snapshot; review possible restatement')})
    return {'key': 'borrowings', 'originalLabel': 'Long-term bank borrowings, including current portion',
            'statement': 'Bank Borrowings note, cross-checked against consolidated statement of financial position',
            'unit': 'HK$ thousand', 'pdfPage': note_pages[0] + 1, 'balanceSheetPdfPage': balance_pages[0] + 1,
            'printedPage': None, 'observations': observations}


def extract_cafe(pages, url, year):
    if not re.search(rf'{year-1}\s*/\s*{str(year)[2:]}', pages[0]) or not re.search(r'ANNUAL REPORT', pages[0], re.I) or not any('Café de Coral Holdings Limited' in p for p in pages[:5]):
        raise ValueError('Cafe de Coral annual report identity or year missing')
    titles = {'profit': 'Consolidated Income Statement – By Function of Expense', 'position': 'Consolidated Statement of Financial Position',
              'cashflow': 'Consolidated Statement of Cash Flows', 'expenses': '24 Expenses by Nature'}
    locations = {}
    for name, title in titles.items():
        matches = [i for i, page in enumerate(pages) if re.search(r'(?m)^' + re.escape(title) + r'\s*$', page)
                   and re.search(rf'\b{year}\b[^\n]*\b{year-1}\b', page)
                   and (name != 'position' or re.search(r'(?m)^\s*Cash and cash equivalents\b', page))]
        if len(matches) != 1:
            raise ValueError(f'{title}: expected one statement with comparison years')
        idx = matches[0]
        text = pages[idx]
        if len(re.findall(r'HK\$[’\']000', text)) < 2:
            raise ValueError(f'{title}: unexpected currency or units')
        if name in ('profit', 'position', 'cashflow') and not re.search(rf'(?:For the year ended|As at) 31 March {year}\b', text):
            raise ValueError(f'{title}: fiscal end missing')
        locations[name] = idx
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('cafedecoral')['metrics']}
    result = []
    for key, label, statement in SPECS['cafedecoral']:
        idx = locations[statement]
        text = pages[idx]
        if key == 'operatingCashFlow':
            prefix = r'Net cash generated from operating[^0-9\n]*\n[ \t]*activities'
        elif key == 'employeeBenefits':
            prefix = r'Employee benefit expenses \(excluding[^0-9\n]*\n\s*share-based compensation expenses\)'
        else:
            prefix = re.escape(label)
        pattern = re.compile(r'(?m)^\s*' + prefix + r'[^0-9\n]*(?:[0-9]+(?:\([a-z]\))?[ \t]+)?(\(?[0-9,]+\)?)[ \t]+(\(?[0-9,]+\)?)[ \t]*$')
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unique row; found {len(matches)}')
        observations = []
        for yr, val in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'HK$ thousand',
                       'pdfPage': idx + 1, 'printedPage': None, 'observations': observations})
    result.append(cafe_borrowings(pages, year, previous))
    return {'caseId': 'cafedecoral', 'fiscalYear': str(year), 'periodStart': f'{year-1}-04-01', 'periodEnd': f'{year}-03-31',
            'sourceUrl': url, 'status': 'review candidate; not published', 'omittedMetrics': [],
            'reviewNote': '銀行借款總額經附註與財務狀況表的流動及非流動部分交叉核對，不包括租賃；另須核對財政期間、審計、修訂、來源及頁碼。', 'metrics': result}


def extract_link(pages, url, year):
    if not any('Link Real Estate Investment Trust' in p for p in pages[:10]):
        raise ValueError('Link REIT report identity missing')
    titles = {'profit': 'Consolidated Income Statement', 'position': 'Consolidated Statement of Financial Position',
              'cashflow': 'Consolidated Statement of Cash Flows', 'distributions': 'Consolidated Statement of Distributions'}
    locations = {}
    for name, title in titles.items():
        matches = [i for i, p in enumerate(pages) if re.search(r'(?m)^\s*' + re.escape(title) + r'\s*$', p)
                   and re.search(rf'(?:For the year ended|As at) 31 March {year}\b', p)
                   and re.search(rf'(?m)^\s*{year}\s+{year-1}\s*$', p)]
        if len(matches) != 1:
            raise ValueError(f'{title}: expected one statement with fiscal year')
        idx = matches[0]
        if len(re.findall(r'HK\$[’\']M', pages[idx])) < 2:
            raise ValueError(f'{title}: unexpected currency or units')
        locations[name] = idx
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('linkreit')['metrics']}
    result = []
    for key, label, statement in SPECS['linkreit']:
        idx = locations[statement]
        text = pages[idx]
        if key == 'attributableProfit':
            start = text.find('Loss for the year, before transactions with Unitholders attributable to')
            end = text.find('The notes on pages', start)
            if start < 0 or end <= start:
                raise ValueError('unitholders profit section changed')
            text = text[start:end]
        pattern = re.compile(r'(?m)^' + re.escape(label) + r'[ \t]+(?:\d+(?:\([a-z]\))?[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]*$')
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unique row; found {len(matches)}')
        observations = []
        for yr, val in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'HK$ million',
                       'pdfPage': idx + 1, 'printedPage': None, 'observations': observations})
    return {'caseId': 'linkreit', 'fiscalYear': str(year), 'periodStart': f'{year-1}-04-01', 'periodEnd': f'{year}-03-31',
            'sourceUrl': url, 'status': 'review candidate; not published',
            'reviewNote': '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。', 'metrics': result}


def extract_hsbc(pages, url, year):
    if not any(re.search(rf'HSBC Holdings plc Annual Report and Accounts {year}\b', p) for p in pages[:10]):
        raise ValueError('HSBC Holdings annual report identity or year missing')
    if not any('The currency we report in is US dollars' in p for p in pages[:10]):
        raise ValueError('HSBC report currency missing')
    titles = {'profit': 'Consolidated income statement', 'cashflow': 'Consolidated statement of cash flows',
              'summary': 'Five-year summary consolidated balance sheet'}
    locations = {}
    for name, title in titles.items():
        matches = [i for i, p in enumerate(pages) if re.search(r'(?m)^' + re.escape(title) + r'\s*$', p)
                   and re.search(rf'\b{year}\s+{year-1}\s+{year-2}\b', p) and re.search(r'\$m\s+\$m\s+\$m', p)]
        if len(matches) != 1:
            raise ValueError(f'{title}: expected one statement with fiscal columns')
        idx = matches[0]
        if name != 'summary' and not re.search(rf'for the year ended 31 December {year}\b', pages[idx], re.I):
            raise ValueError(f'{title}: fiscal end missing')
        locations[name] = idx
    previous = {m['key']: {o['year']: o['value'] for o in m['observations']} for m in website_case('hsbc')['metrics']}
    result = []
    for key, label, statement in SPECS['hsbc']:
        idx = locations[statement]
        text = pages[idx]
        if key == 'attributableProfit':
            start = text.find('Attributable to:')
            end = text.find('Profit for the year', start)
            if start < 0 or end <= start:
                raise ValueError('attributable profit section missing')
            text = text[start:end]
        # Superscript footnote markers are concatenated to some labels in the PDF text.
        prefix = r'[ \t]+'.join(map(re.escape, label.split()))
        pattern = re.compile(r'(?m)^' + prefix + r'(?:\d+(?:,\d+)?)?[ \t]+(?:\d+[ \t]+)?(\(?[\d,]+\)?)[ \t]+(\(?[\d,]+\)?)[ \t]+\(?[\d,]+\)?(?:[ \t]+\(?[\d,]+\)?){0,2}[ \t]*$')
        matches = list(pattern.finditer(text))
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one unique row; found {len(matches)}')
        observations = []
        for yr, val in zip((year, year - 1), matches[0].groups()):
            n = parse_amount(val)
            old = previous.get(key, {}).get(str(yr))
            observations.append({'year': str(yr), 'value': n, 'previousValue': old,
                                 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if n == old else 'differs from snapshot; review possible restatement')})
        result.append({'key': key, 'originalLabel': label, 'statement': titles[statement], 'unit': 'US$ million',
                       'pdfPage': idx + 1, 'printedPage': None, 'observations': observations})
    return {'caseId': 'hsbc', 'fiscalYear': str(year), 'periodStart': f'{year}-01-01', 'periodEnd': f'{year}-12-31',
            'sourceUrl': url, 'status': 'review candidate; not published',
            'reviewNote': '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。', 'metrics': result}


def write_candidate(case_id, candidate):
    year = candidate.get('reportFiscalEndYear')
    if candidate.get('caseId') != case_id or candidate.get('stockCode') != STOCKS[case_id] or candidate.get('year') != year:
        raise ValueError('candidate issuer or fiscal year does not match')
    case = website_case(case_id)
    if not isinstance(year, int) or isinstance(year, bool) or year <= int(case['fiscalYears'][-1]['end'][:4]):
        raise ValueError('candidate is not newer than the website case')
    result = extract_report(case_id, candidate['url'], year)
    result['reportTitle'] = candidate.get('title')
    result['publicationDate'] = candidate.get('published')
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    target = OUTPUT / f'{case_id}.json'
    if target.exists() and target.read_text(encoding='utf-8') == rendered:
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=OUTPUT, delete=False) as out:
        temporary = out.name
        out.write(rendered)
    try:
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', action='store_true')
    parser.add_argument('--case', choices=sorted(SPECS))
    parser.add_argument('--url')
    parser.add_argument('--year', type=int)
    args = parser.parse_args()
    if args.candidate:
        if any(v is not None for v in (args.case, args.url, args.year)):
            parser.error('--candidate cannot be combined with --case, --url or --year')
        config = json.loads((ROOT / 'scripts/hk_listed_case_reports.json').read_text(encoding='utf-8'))
        errors = []
        for case_id in sorted(H_M_CASES):
            candidates = [c for c in config['candidates'] if c.get('caseId') == case_id]
            if not candidates:
                print(f'{case_id}: no newer report candidate')
                continue
            try:
                if case_id not in SPECS:
                    raise ValueError('new report found but financial extraction is not supported for this case')
                if len(candidates) != 1:
                    raise ValueError('duplicate candidates')
                write_candidate(case_id, candidates[0])
                print(f'{case_id}: financial candidate saved for review')
            except Exception as exc:
                errors.append(case_id)
                print(f'::error::{case_id}: {exc}', file=sys.stderr)
        return int(bool(errors))
    if not all(v is not None for v in (args.case, args.url, args.year)):
        parser.error('provide --candidate or all of --case, --url and --year')
    print(json.dumps(extract_report(args.case, args.url, args.year), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
