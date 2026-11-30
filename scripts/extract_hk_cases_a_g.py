#!/usr/bin/env python3
"""Extract review-only figures from six HK industry case reports; never update the site."""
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
TARGET = ROOT / 'scripts' / 'hk_financial_candidates'
CASES = {
    'kfbg': ('a', 'Kadoorie Farm and Botanic Garden', 'HKD'),
    'wai-kee-quarrying': ('b', 'Wai Kee Holdings Limited', 'HK$ thousand'),
    'vtech': ('c', 'VTech Holdings Limited', 'US$ million'),
    'clp': ('d', 'CLP Holdings Limited', 'HK$ million'),
    'baguio': ('e', 'Baguio Green Group Limited', 'HK$ thousand'),
    'hktv': ('g', 'Hong Kong Technology Venture Company Limited', 'HK$ thousand'),
}
CODES = {'wai-kee-quarrying': '00610', 'vtech': '00303', 'clp': '00002', 'baguio': '01397', 'hktv': '01137'}
ROWS = {
    'wai-kee-quarrying': [
        ('group-revenue', 'Revenue from goods and services', 'profit'),
        ('group-cost-of-sales', 'Cost of sales', 'profit'),
        ('group-gross-profit', 'Gross profit', 'profit'),
        ('attributable-profit', 'Owners of the Company', 'profit'),
        ('operating-cash-flow', 'Net cash from operating activities', 'cashflow'),
        ('cash', 'Bank balances and cash', 'position'),
    ],
    'vtech': [
        ('revenue', 'Revenue', 'profit'), ('costOfSales', 'Cost of sales', 'profit'),
        ('grossProfit', 'Gross profit', 'profit'), ('operatingProfit', 'Operating profit', 'profit'),
        ('attributableProfit', 'Profit for the year and attributable to shareholders of the Company', 'profit'),
        ('research', 'Research and development expenses', 'profit'),
        ('inventory', 'Stocks', 'position'), ('cash', 'Deposits and cash', 'position'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
    ],
    'clp': [
        ('revenue', 'Revenue', 'profit'), ('operatingProfit', 'Operating profit', 'profit'),
        ('attributableProfit', 'Shareholders', 'profit'),
        ('fuelAndOtherCosts', 'Fuel and other operating expenses', 'profit'),
        ('powerPurchaseCost', 'Purchases and distributions of electricity and gas', 'profit'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('operatingCashFlow', 'Net cash inflow from operating activities', 'cashflow'),
        ('capitalExpenditure', 'Capital expenditure', 'cashflow'),
    ],
    'baguio': [
        ('revenue', 'Revenue', 'profit'), ('costOfServices', 'Cost of services', 'profit'),
        ('grossProfit', 'Gross profit', 'profit'), ('operatingProfit', 'Profit from operations', 'profit'),
        ('attributableProfit', 'Equity shareholders of the Company', 'profit'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
    ],
    'hktv': [
        ('revenue', 'Turnover', 'profit'),
        ('costOfInventories', 'Cost of inventories', 'profit'),
        ('otherOperatingExpenses', 'Other operating expenses', 'profit'),
        ('cash', 'Cash and cash equivalents', 'position'),
        ('leaseCurrent', 'Lease liabilities', 'position'),
        ('operatingCashFlow', 'Net cash generated from operating activities', 'cashflow'),
    ],
}


def read_case(case_id):
    section = CASES[case_id][0]
    raw = (ROOT / 'dist' / 'industry' / f'section-{section}.js').read_text(encoding='utf-8').strip()
    if not raw.startswith('export default ') or not raw.endswith(';'):
        raise ValueError('invalid case module')
    matches = [c for c in json.loads(raw[len('export default '):-1])['cases'] if c['id'] == case_id]
    if len(matches) != 1:
        raise ValueError('case identity is not unique')
    return matches[0]


def number(value):
    if value in ('–', '—', '-'):
        raise ValueError('source uses a missing value or dash')
    if ('(' in value or ')' in value) and not re.fullmatch(r'\([^()]+\)', value):
        raise ValueError('unbalanced accounting parentheses')
    negative = value.startswith('(') and value.endswith(')')
    raw = value.strip('()')
    if not re.fullmatch(r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?', raw):
        raise ValueError('unexpected value')
    raw = raw.replace(',', '')
    result = float(raw) if '.' in raw else int(raw)
    return -result if negative else result


def get_row(text, label, *, after=None, trailing=False, missing=False):
    if after:
        pieces = text.split(after)
        if len(pieces) != 2:
            raise ValueError(f'{label}: required accounting context missing or ambiguous')
        text = pieces[1]
        if label == 'Equity shareholders of the Company':
            text = text.split('Total comprehensive income for the year attributable to:', 1)[0]
    amount = r'(?:\([\d,.]+\)|[\d,.]+|[–—-])'
    end = r'(?:[ \t]+[^\d\n].*)?$' if trailing else r'[ \t]*$'
    pattern = rf'^{re.escape(label)}(?:[ \t]+\d+(?:\([a-zA-Z]\))?)?[ \t]+({amount})[ \t]+({amount}){end}'
    matches = re.findall(pattern, text, re.M)
    if len(matches) != 1:
        raise ValueError(f'{label}: expected one row, found {len(matches)}')
    return [None if missing and v in ('–', '—', '-') else number(v) for v in matches[0]]


def extract_report(case_id, url, year):
    if case_id not in CASES or not isinstance(year, int) or not 2000 <= year <= 2100:
        raise ValueError('invalid case or year')
    section, identity, unit = CASES[case_id]
    source = urlsplit(url)
    allowed = {'www1.hkexnews.hk', 'www.hkexnews.hk', 'www.waikee.com', 'www.baguio.com.hk', 'www.clpgroup.com', 'www.kfbg.org'}
    if source.scheme != 'https' or source.hostname not in allowed or source.username or source.password or not source.path.lower().endswith('.pdf'):
        raise ValueError('not an approved official PDF')
    pdf = PdfReader(BytesIO(download(url)), strict=True)
    if pdf.is_encrypted or not 5 <= len(pdf.pages) <= 1000:
        raise ValueError('invalid report length or encryption')
    plain_pages = [' '.join((page.extract_text() or '').split()) if '/Contents' in page else '' for page in pdf.pages]
    pages = {}

    def layout(i):
        if i not in pages:
            text = pdf.pages[i].extract_text(extraction_mode='layout') or ''
            pages[i] = '\n'.join(' '.join(line.split()) for line in text.splitlines() if line.strip())
        return pages[i]
    opening = ' '.join(plain_pages[:12])
    if identity.casefold() not in opening.casefold() or str(year) not in opening:
        raise ValueError('issuer name or year not found in opening pages')
    case = read_case(case_id)
    fiscal_end = {f['label']: f['end'][:4] for f in case['fiscalYears']}
    old = {m['key']: {fiscal_end.get(o['year'], o['year']): o['value'] for o in m['observations']} for m in case['metrics']}
    end = case['fiscalYears'][-1]['end'][5:]
    if end not in ('03-31', '12-31'):
        raise ValueError('unexpected fiscal year end')
    metrics = []

    def add(key, label, vals, page_no, statement, *, calculation=None, metric_unit=None, source_note=None):
        observations = []
        for obs_year, value in zip((year, year - 1), vals):
            previous = old.get(key, {}).get(str(obs_year))
            observations.append({'year': str(obs_year), 'value': value, 'previousValue': previous,
                                 'comparison': 'missing in source; review required' if value is None else ('not in snapshot' if previous is None else ('matches snapshot' if value == previous else 'differs; review possible restatement'))})
        item = {'key': key, 'originalLabel': label, 'statement': statement, 'unit': metric_unit or unit,
                'pdfPage': page_no + 1, 'observations': observations}
        lines = layout(page_no).splitlines()
        item['printedPage'] = lines[-1] if lines and re.fullmatch(r'\d{1,4}', lines[-1]) else None
        if calculation:
            item['calculation'] = calculation
        if source_note:
            item['sourceNote'] = source_note
        metrics.append(item)

    if case_id == 'kfbg':
        matched = [i for i, text in enumerate(plain_pages) if 'financialfigures(excludingdepreciation)' in re.sub(r'\s+', '', text.lower()) and re.search(rf'Year Ended 31\.3\.{year}\b', text, re.I)]
        if len(matched) != 1:
            raise ValueError('KFBG financial summary or fiscal year missing')
        i = matched[0]
        text = layout(i)
        if not re.search(rf'Year Ended 31\.3\.{year}\s+Year Ended 31\.3\.{year-1}', text, re.I) or '(HK$)' not in text:
            raise ValueError('KFBG summary year columns or unit changed')
        expense = text.split('Expenditure (HK$)', 1)[1].split('Income (HK$)', 1)[0]
        income = text.split('Income (HK$)', 1)[1].split('*From', 1)[0]
        capital = get_row(expense, 'Capital', trailing=True)
        operational = get_row(expense, 'Operating', trailing=True)
        jcncc = get_row(expense, 'Jockey Club Nature Conservation Centre', trailing=True)
        add('income', 'Income - Total', get_row(income, 'Total', trailing=True), i, 'financial figures excluding depreciation')
        add('operating-expenditure', 'Operating', operational, i, 'financial figures excluding depreciation')
        add('capital-expenditure', 'Capital + Jockey Club Nature Conservation Centre', [a + b for a, b in zip(capital, jcncc)], i, 'financial figures excluding depreciation', calculation='Capital plus separately presented Jockey Club Nature Conservation Centre capital')
        add('total-resource-spend', 'Operating + Capital + Jockey Club Nature Conservation Centre', [a + b + c for a, b, c in zip(operational, capital, jcncc)], i, 'financial figures excluding depreciation', calculation='Operating plus Capital plus separately presented Jockey Club Nature Conservation Centre capital')
        government = text.split('Income-Governmentfunding', 1)[1].split('Self-generated income', 1)[0]
        if not re.search(rf'31\.3\.{year}\s+31\.3\.{year-1}', government):
            raise ValueError('government funding years not found')
        government = re.sub(r'(?m)^FinancialSnapshot\S+\s+(?=Total\s)', '', government)
        add('government-funding', 'Income - Government funding total', get_row(government, 'Total', trailing=True), i, 'income - government funding')
    else:
        month = 'March' if end == '03-31' else 'December'
        fiscal_date = r'31\s*(?:st)?\s+' + month + r'\s*,?\s*' + str(year)
        year_header = re.compile(rf'\b{year}\s+{year-1}\b')
        if unit == 'US$ million':
            unit_pattern = r'US\$\s*million'
        elif unit == 'HK$ million':
            unit_pattern = r'HK\$\s*M\b'
        else:
            unit_pattern = r'HK\$\s*[’\x27]\s*000'
        names = {'profit': 'consolidated statement of profit or loss', 'position': 'consolidated statement of financial position', 'cashflow': 'consolidated statement of cash flows'}
        if case_id == 'baguio':
            names['profit'] += ' and other comprehensive income'
        if case_id == 'hktv':
            names['profit'] = 'consolidated income statement'
            names['cashflow'] = 'consolidated cash flow statement'
        indices = {}
        for kind, title in names.items():
            title_date = re.compile(re.escape(title) + r'\s+(?:for the year ended|as at|at)\s+' + fiscal_date, re.I)
            found = [i for i, plain in enumerate(plain_pages) if title_date.search(plain) and year_header.search(layout(i)) and len(re.findall(unit_pattern, layout(i), re.I)) >= 2]
            if len(found) > 1:
                labels = [label for _, label, row_kind in ROWS[case_id] if row_kind == kind]
                found = [i for i in found if all(re.search(r'^' + re.escape(label) + r'\s', layout(i), re.M) for label in labels)]
            if len(found) != 1:
                raise ValueError(f'{kind}: expected one dated official statement with years and units, found {len(found)}')
            indices[kind] = found[0]
        for key, label, kind in ROWS[case_id]:
            i = indices[kind]
            after = None
            if case_id in ('wai-kee-quarrying', 'baguio') and key.startswith('attributable'):
                after = '(Loss) profit for the year attributable to:' if case_id == 'wai-kee-quarrying' else 'Profit for the year attributable to:'
            add(key, label, get_row(layout(i), label, after=after), i, names[kind])

        if case_id == 'vtech':
            # A zero is valid only where the report explicitly states no borrowings.
            phrase = re.compile(rf'\bThe Group had no borrowings as at 31 March {year}\s+and 31 March {year-1}\.', re.I)
            found = [i for i, text in enumerate(plain_pages) if 'Liquidity and Financial Resources' in text and phrase.search(text)]
            if len(found) == 1:
                add('borrowings', 'The Group had no borrowings', [0, 0], found[0], 'management liquidity and financial resources', source_note='Management discussion explicitly states no borrowings for both dates; not a balance-sheet line.')

        if case_id == 'hktv':
            i = indices['profit']
            labels = [label for label in ('Profit for the year', 'Loss for the year') if re.search(r'^' + re.escape(label) + r'[ \t]', layout(i), re.M)]
            if len(labels) == 1:
                try:
                    add('attributableProfit', labels[0], get_row(layout(i), labels[0]), i, names['profit'], source_note='Total group result; review separately whether the result is attributable to shareholders.')
                except ValueError:
                    pass
            # GMV is an operating measure in management discussion, not HKFRS revenue.
            amount = r'(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?'
            gmv = re.compile(rf'\bGMV on completed orders,\s*reaching HK\$({amount}) million\s*\({year-1}:\s*HK\$({amount}) million\)', re.I)
            found = [(i, gmv.findall(text)) for i, text in enumerate(plain_pages) if 'FINANCIAL REVIEW' in text]
            found = [(i, rows[0]) for i, rows in found if len(rows) == 1]
            if len(found) == 1:
                i, values = found[0]
                add('gmv', 'GMV on completed orders', [number(v) for v in values], i, 'management financial review', metric_unit='HK$ million', source_note='Management operating statistic, not audited financial statement revenue.')

        if case_id == 'wai-kee-quarrying':
            candidates = [i for i, text in enumerate(plain_pages) if 'Segment revenue and results' in text and re.search(rf'Year ended 31st December,? {year}\b', text) and re.search(rf'Year ended 31st December,? {year-1}\b', text) and 'Quarrying' in text]
            if len(candidates) == 1:
                i = candidates[0]
                text = layout(i)
                yr = []
                for target_year in (year, year - 1):
                    part = re.split(rf'Year ended 31st December,? {target_year}\b', text, flags=re.I)
                    if len(part) != 2:
                        break
                    segment = part[1].split('Year ended 31st December', 1)[0]
                    if not re.search(r'Gross elimination External profit \(loss\)', segment) or len(re.findall(unit_pattern, segment, re.I)) < 4:
                        break
                    match = re.findall(r'^Quarrying[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]*$', segment, re.M)
                    if len(match) != 1:
                        break
                    yr.append([number(v) for v in match[0]])
                if len(yr) == 2:
                    for key, column, label in [('quarry-gross-revenue', 0, 'Quarrying gross segment revenue'), ('quarry-external-revenue', 2, 'Quarrying external segment revenue'), ('quarry-segment-result', 3, 'Quarrying segment result')]:
                        add(key, label, [row[column] for row in yr], i, 'segment revenue and results')
            i = indices['position']
            if i + 1 < len(pdf.pages) and 'Non-current liabilities' in layout(i + 1) and year_header.search(layout(i + 1)) and len(re.findall(unit_pattern, layout(i + 1), re.I)) >= 2:
                try:
                    current = get_row(layout(i).split('Current liabilities', 1)[1], 'Bank loans')
                    noncurrent = get_row(layout(i + 1).split('Non-current liabilities', 1)[1], 'Bank loans', missing=True)
                    add('bank-borrowings', 'Current and non-current bank loans', [a + b if b is not None else None for a, b in zip(current, noncurrent)], i, names['position'], calculation='Current bank loans plus non-current bank loans; source dashes remain missing pending review')
                    metrics[-1]['additionalPdfPages'] = [i + 2]
                except (IndexError, ValueError):
                    pass
                try:
                    add('bonds', 'Bonds', get_row(layout(i + 1), 'Bonds'), i + 1, names['position'])
                except ValueError:
                    pass

        if case_id == 'baguio':
            i = indices['position']
            text = layout(i)
            if 'Current liabilities' in text and 'Non-current liabilities' in text and 'Net assets' in text:
                current = text.split('Current liabilities', 1)[1].split('Non-current liabilities', 1)[0]
                noncurrent = text.split('Non-current liabilities', 1)[1]
                if not re.search(r'^Bank borrowings\s', noncurrent, re.M):
                    try:
                        add('borrowings', 'Bank borrowings', get_row(current, 'Bank borrowings'), i, names['position'])
                    except ValueError:
                        pass
            candidates = [i for i, text in enumerate(plain_pages) if 'Segment revenue and results' in text and 'Waste management and recycling business' in text and re.search(rf'31 December {year}\b', text) and re.search(rf'31 December {year-1}\b', text)]
            if len(candidates) == 1:
                i = candidates[0]
                text = layout(i)
                yr = []
                for target_year in (year, year - 1):
                    pieces = re.split(rf'31 December {target_year}\b', text)
                    if len(pieces) != 2:
                        break
                    section_text = pieces[1].split('Waste', 1)[0]
                    if not re.search(r'Waste\s+Cleaning management Landscaping Pest\s+services and recycling services management', text):
                        break
                    rows = []
                    for label in ('Revenue from external customers', 'Segment results'):
                        matches = re.findall(r'^' + re.escape(label) + r'[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]+([\d,()]+)[ \t]*$', section_text, re.M)
                        if len(matches) != 1:
                            break
                        rows.append(number(matches[0][1]))
                    if len(rows) != 2:
                        break
                    yr.append(rows)
                if len(yr) == 2:
                    add('wasteRevenue', 'Waste management and recycling revenue from external customers', [row[0] for row in yr], i, 'segment revenue and results')
                    add('wasteGrossProfit', 'Waste management and recycling segment results', [row[1] for row in yr], i, 'segment revenue and results')

        if case_id == 'clp':
            candidates = [i for i, text in enumerate(plain_pages) if 'Consolidated Statement of Financial Position (HK$M)' in text and 'Bank loans and other borrowings' in text and re.search(rf'\b{year}\s+{year-1}\b', text)]
            if len(candidates) == 1:
                i = candidates[0]
                text = layout(i)
                matches = re.findall(r'^Bank loans and other borrowings[ \t]+([\d,]+)[ \t]+([\d,]+)#?[ \t]+[\d,]+#?[ \t]+[\d,]+#?[ \t]+[\d,]+#?[ \t]*$', text, re.M)
                if len(matches) == 1 and 'Consolidated Statement of Financial Position (HK$M)' in text:
                    add('borrowings', 'Bank loans and other borrowings', [number(v) for v in matches[0]], i, 'five-year financial summary; review source footnotes')
            candidates = [i for i, text in enumerate(plain_pages) if re.search(r'\b3\. Revenue\b', text) and 'Sales of electricity in Hong Kong' in text and re.search(rf'\b{year}\s+{year-1}\b', text)]
            if len(candidates) == 1:
                i = candidates[0]
                try:
                    add('hkElectricityRevenue', 'Sales of electricity in Hong Kong', get_row(layout(i), 'Sales of electricity in Hong Kong'), i, 'note 3 revenue')
                except ValueError:
                    pass

    captured = {m['key'] for m in metrics}
    not_captured = [m['key'] for m in case['metrics'] if m['key'] not in captured]
    start = f'{year - 1}-04-01' if end == '03-31' else f'{year}-01-01'
    return {'caseId': case_id, 'fiscalYear': str(year), 'periodStart': start, 'periodEnd': f'{year}-{end}', 'sourceUrl': url,
            'status': 'review candidate only; financial and narrative case not updated', 'metrics': metrics,
            'notExtracted': not_captured,
            'reviewNote': '核對財政期間、報表、單位、審計、修訂及來源頁碼；未擷取項目及管理層解說須人手處理。' + (' 嘉道理財務摘要的審計標題和腳註互相矛盾，須人工核對。' if case_id == 'kfbg' else '')}


def candidates():
    listed = json.loads((ROOT / 'scripts' / 'hk_listed_case_reports.json').read_text(encoding='utf-8'))['candidates']
    institutions = json.loads((ROOT / 'scripts' / 'hk_case_reports_candidates.json').read_text(encoding='utf-8'))
    for candidate in listed:
        case_id = candidate.get('caseId')
        if case_id not in CASES:
            continue
        year = candidate.get('reportFiscalEndYear')
        yield case_id, candidate.get('url'), year, candidate.get('year'), candidate.get('stockCode')
    for case_id, candidate in institutions.items():
        if case_id not in CASES:
            continue
        year = candidate.get('end_year')
        yield case_id, candidate.get('report_url'), year, year, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--candidate', action='store_true')
    group.add_argument('--check-current', choices=CASES)
    args = parser.parse_args()
    if args.check_current:
        case = read_case(args.check_current)
        year = int(case['fiscalYears'][-1]['end'][:4])
        counts = {}
        for metric in case['metrics']:
            source_id = metric['observations'][-1]['sourceId']
            counts[source_id] = counts.get(source_id, 0) + 1
        source = max(counts, key=counts.get)
        url = next(s['url'] for s in case['sources'] if s['id'] == source)
        result = extract_report(args.check_current, url, year)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    errors = []
    for case_id, url, year, reported_year, stock_code in candidates():
        try:
            current = int(read_case(case_id)['fiscalYears'][-1]['end'][:4])
            if not isinstance(year, int) or isinstance(year, bool) or year != reported_year:
                raise ValueError('candidate years disagree or are invalid')
            if case_id in CODES and stock_code != CODES[case_id]:
                raise ValueError('candidate stock code does not match the case')
            if case_id not in CODES and stock_code is None and year == current:
                continue
            if year <= current:
                raise ValueError('candidate year is not newer than published case')
            result = extract_report(case_id, url, year)
            TARGET.mkdir(exist_ok=True)
            target = TARGET / f'{case_id}.json'
            content = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
            if not target.exists() or target.read_text(encoding='utf-8') != content:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET, delete=False) as out:
                    temp = out.name
                    out.write(content)
                try:
                    os.replace(temp, target)
                finally:
                    if os.path.exists(temp):
                        os.unlink(temp)
            print(f'{case_id}: report figures prepared for review')
        except Exception as exc:
            errors.append(case_id)
            print(f'::error::{case_id}: {exc}', file=sys.stderr)
    if errors:
        raise SystemExit(1)
    print('A–G case candidates checked; website unchanged.')


if __name__ == '__main__':
    main()
