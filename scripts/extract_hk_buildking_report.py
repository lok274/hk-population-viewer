#!/usr/bin/env python3
"""Extract review-only Build King annual-report figures; never modify the site."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

from pypdf import PdfReader
from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
SPECS = (
    ('revenue', 'Revenue from services', 'profit'),
    ('costOfSales', 'Cost of sales', 'profit'),
    ('grossProfit', 'Gross profit', 'profit'),
    ('attributableProfit', 'Owners of the Company', 'profit'),
    ('contractAssets', 'Contract assets', 'position'),
    ('cash', 'Bank balances and cash', 'position'),
    ('borrowings', 'Bank loans - due within one year', 'position'),
    ('operatingCashFlow', 'Net cash from operating activities', 'cashflow'),
)
TITLES = {
    'profit': 'Consolidated Statement of Profit or Loss',
    'position': 'Consolidated Statement of Financial Position',
    'cashflow': 'Consolidated Statement of Cash Flows',
}


def old_observations():
    raw = (ROOT / 'dist/industry/section-f.js').read_text(encoding='utf-8').strip()
    if not raw.startswith('export default ') or not raw.endswith(';'):
        raise ValueError('Existing Build King module format changed')
    data = json.loads(raw[len('export default '):-1])
    cases = [item for item in data['cases'] if item['id'] == 'buildking']
    if len(cases) != 1:
        raise ValueError('Expected one Build King case')
    return {m['key']: {o['year']: o['value'] for o in m['observations']} for m in cases[0]['metrics']}


def extract_report(url, year):
    source = urlsplit(url)
    if source.scheme != 'https' or source.hostname not in ('www1.hkexnews.hk', 'www.buildking.hk') or source.username or source.password or not source.path.lower().endswith('.pdf'):
        raise ValueError('Expected a direct HTTPS PDF on an approved official issuer or HKEX domain')
    pdf = PdfReader(BytesIO(download(url)), strict=True)
    if pdf.is_encrypted or len(pdf.pages) < 10 or len(pdf.pages) > 1000:
        raise ValueError('Unexpected annual report size or encryption')
    pages = [p.extract_text(extraction_mode='layout') or '' for p in pdf.pages]
    cover = pages[0]
    if not re.search(rf'\b{year}\b', cover) or not re.search(r'ANNUAL\s+REPORT', cover, re.I):
        raise ValueError('Cover does not identify requested annual report')
    if not any('Build King Holdings Limited' in page for page in pages[:10]):
        raise ValueError('Issuer name missing from opening pages')
    title_pages = {}
    for name, title in TITLES.items():
        matches = [i for i, page in enumerate(pages) if re.match(r'^\s*' + re.escape(title) + r'\s*\n', page, re.I)]
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one {title} heading, found {len(matches)}')
        index = matches[0]
        heading = pages[index]
        if not re.search(rf'(?:For the year ended|At)\s+31 December\s+{year}\b', heading, re.I):
            raise ValueError(f'{title}: date missing or unexpected')
        title_pages[name] = index
    previous = old_observations()
    metrics = []
    for key, label, statement in SPECS:
        index = title_pages[statement]
        # Annual reports may put the operating-cash-flow table on the page before
        # its title, or continue it onto the next page. Do not search other sections.
        indices = [index] if statement != 'cashflow' else range(max(0, index - 1), min(len(pages), index + 2))
        row = re.compile(r'^\s*' + re.escape(label) + r'\s+(?:\d+\s+)?(\(?[\d,]+\)?|—)\s+(\(?[\d,]+\)?|—)\s*$', re.M)
        matches = [(i, m) for i in indices for m in row.finditer(pages[i])]
        if len(matches) != 1:
            raise ValueError(f'{label}: expected one row in {statement}, found {len(matches)}')
        page_number, match = matches[0]
        text = pages[page_number]
        header = text[:match.start()]
        if not re.search(rf'\b{year}\s+{year-1}\b', header) or len(re.findall(r'HK\$\s*[’\x27]\s*000', header)) < 2:
            raise ValueError(f'{label}: year columns or HK$ thousand units are ambiguous')
        if statement == 'cashflow' and not re.search(r'^\s*Operating activities\s*$', header, re.M):
            raise ValueError(f'{label}: operating-activities heading missing')
        observations = []
        for value_year, raw in zip((year, year - 1), match.groups()):
            if raw == '—':
                raise ValueError(f'{label}/{value_year}: source is missing or uses a dash')
            value = int(raw.strip('()').replace(',', '')) * (-1 if raw.startswith('(') else 1)
            old = previous.get(key, {}).get(str(value_year))
            observations.append({'year': str(value_year), 'value': value, 'comparison': 'no previous snapshot' if old is None else ('matches snapshot' if old == value else 'differs from snapshot; review possible restatement'), 'previousValue': old})
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        footer = lines[-1] if lines and re.fullmatch(r'\d{1,4}', lines[-1]) else None
        metrics.append({'key': key, 'originalLabel': label, 'statement': TITLES[statement], 'unit': 'HK$ thousand', 'pdfPage': page_number + 1, 'printedPage': footer, 'observations': observations})
    return {'caseId': 'buildking', 'fiscalYear': str(year), 'periodEnd': f'{year}-12-31', 'sourceUrl': url, 'status': 'review candidate; not published', 'metrics': metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url')
    parser.add_argument('--year', type=int)
    parser.add_argument('--candidate', action='store_true', help='Extract a discovered newer report into a review-only file')
    args = parser.parse_args()
    if args.candidate:
        if args.url is not None or args.year is not None:
            parser.error('--candidate cannot be combined with --url or --year')
        config = json.loads((ROOT / 'scripts/hk_listed_case_reports.json').read_text(encoding='utf-8'))
        candidates = [c for c in config['candidates'] if c.get('caseId') == 'buildking']
        if not candidates:
            print('No newer Build King annual report candidate; existing review data preserved.')
            return
        if len(candidates) != 1:
            raise ValueError('Expected at most one Build King candidate')
        candidate = candidates[0]
        year = candidate.get('reportFiscalEndYear')
        if (not isinstance(year, int) or isinstance(year, bool) or not 2000 <= year <= 2100
                or candidate.get('year') != year or candidate.get('stockCode') != '00240'):
            raise ValueError('Unexpected Build King candidate identity or year')
        previous_years = [int(y) for observations in old_observations().values() for y in observations]
        if not previous_years or year <= max(previous_years):
            raise ValueError('Candidate report is not newer than the published snapshot')
        result = extract_report(candidate['url'], year)
        result['reportTitle'] = candidate.get('title')
        result['publicationDate'] = candidate.get('published')
        result['reviewNote'] = '待人工核對數值、財政期間、審計、修訂、來源及頁碼；未修改網站或歷史說明。'
        target = ROOT / 'scripts/hk_buildking_candidate.json'
        rendered = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        if target.exists() and target.read_text(encoding='utf-8') == rendered:
            print('Build King review candidate unchanged.')
            return
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=target.parent, delete=False) as out:
            temporary = out.name
            out.write(rendered)
        try:
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        print('Build King annual report values saved for manual review; site unchanged.')
        return
    if args.url is None or args.year is None:
        parser.error('provide both --url and --year, or use --candidate')
    if not 2000 <= args.year <= 2100:
        parser.error('year must be between 2000 and 2100')
    print(json.dumps(extract_report(args.url, args.year), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
