#!/usr/bin/env python3
"""Discover official institutional reports; never update financial observations."""
import argparse
import json
import os
import re
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'scripts' / 'hk_case_reports.json'
TARGET = ROOT / 'scripts' / 'hk_case_reports_candidates.json'


class Links(HTMLParser):
    def __init__(self, include_image_alt=False):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.current = None
        self.include_image_alt = include_image_alt

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.current = [dict(attrs).get('href', ''), []]
        elif tag == 'img' and self.current is not None and self.include_image_alt:
            self.current[1].append(dict(attrs).get('alt', ''))

    def handle_data(self, data):
        if self.current is not None:
            self.current[1].append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.current is not None:
            href, parts = self.current
            self.links.append((href, ' '.join(' '.join(parts).split())))
            self.current = None


class OceanParkCards(HTMLParser):
    """Keep each displayed report year and its Financial Report link together."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self.current = None
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'div':
            if self.current is not None:
                self.depth += 1
            elif any(part.endswith('__cardsItem') for part in attrs.get('class', '').split()):
                self.current = {'text': [], 'reports': []}
                self.depth = 1
        elif tag == 'a' and self.current is not None and attrs.get('aria-label') == 'Financial Report':
            self.current['reports'].append(attrs.get('href', ''))

    def handle_data(self, data):
        if self.current is not None:
            self.current['text'].append(data)

    def handle_endtag(self, tag):
        if tag == 'div' and self.current is not None:
            self.depth -= 1
            if self.depth == 0:
                self.cards.append(self.current)
                self.current = None


def find_ocean_park(case, html):
    parser = OceanParkCards()
    parser.feed(html)
    years = []
    for card in parser.cards:
        text = ' '.join(' '.join(card['text']).split())
        matches = re.findall(r'\bAnnual Report (20\d{2})\s*-\s*(20\d{2})\b', text)
        if len(matches) != 1:
            raise ValueError('annual-report card title is missing or ambiguous')
        start, end = map(int, matches[0])
        if end != start + 1:
            raise ValueError('annual-report card fiscal years are not adjacent')
        years.append((end, start, card))
    if not years:
        raise ValueError('no annual-report cards found')
    latest_year = max(row[0] for row in years)
    latest = [row for row in years if row[0] == latest_year]
    if len(latest) != 1:
        raise ValueError('ambiguous latest annual-report card')
    end, start, card = latest[0]
    if len(card['reports']) != 1:
        raise ValueError('latest annual-report card has no unique Financial Report link')
    url = urljoin(case['index'], card['reports'][0])
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'api.oceanpark.com.hk' or parsed.username or parsed.password or not parsed.path.lower().endswith('.pdf'):
        raise ValueError('Financial Report URL is not an approved official PDF')
    if end < case['displayed_end_year']:
        raise ValueError('latest report is older than the website case')
    return {'name': case['name'], 'section': case['section'], 'end_year': end,
            'report_label': f'Annual Report {start}-{end} Financial Report', 'report_url': url,
            'index_url': case['index'], 'note': case['note']}


def find_report(case, links):
    candidates = []
    for href, label in links:
        url = urljoin(case['index'], href)
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != urlparse(case['index']).hostname:
            if case['kind'] == 'polyu' and re.fullmatch(r'(20\d{2})\s*/\s*(\d{2})', label):
                raise ValueError('PolyU fiscal-year link points to an unapproved domain')
            continue
        kind = case['kind']
        match = None
        if kind == 'kfbg':
            match = re.fullmatch(r'(20\d{2})\s*/\s*(20\d{2})', label)
            if match and parsed.path.lower().endswith('.pdf') and int(match[2]) == int(match[1]) + 1:
                candidates.append((int(match[2]), label, url))
        elif kind == 'polyu':
            match = re.fullmatch(r'(20\d{2})\s*/\s*(\d{2})', label)
            filename = re.fullmatch(r'/fo/docdrive/Financial_Information/Financial_Reports/FR(\d{2})-(\d{2})(?:_eng)?\.pdf', parsed.path, re.I)
            if match:
                if not filename:
                    raise ValueError('unrecognised PolyU fiscal-year PDF filename')
                start, end = int(match[1]), int(match[1][:2] + match[2])
                if end != start + 1 or filename[1] != match[1][2:] or filename[2] != match[2]:
                    raise ValueError('PolyU fiscal year does not match the PDF filename')
                candidates.append((end, label, url))
        elif kind == 'treasury_accrual':
            match = re.fullmatch(r'Accrual-based consolidated financial statements of the Government for the year ended 31 March (20\d{2})', label, re.I)
            if match and parsed.path.startswith('/internet/eharch_annu_accr'):
                candidates.append((int(match[1]), label, url))
        elif kind == 'hospital_authority':
            match = re.fullmatch(r'HA Annual Report (20\d{2})\s*-\s*(20\d{2})', label)
            if match and int(match[2]) == int(match[1]) + 1 and parsed.path.lower().endswith('/ha_view_content.asp'):
                candidates.append((int(match[2]), label, url))
        elif kind == 'bis':
            match = re.fullmatch(r'/publications/annual-report-(20\d{2})', parsed.path)
            if match and label.startswith('Annual Report'):
                candidates.append((int(match[1]), f'Annual Report {match[1]}', url))
        else:
            raise ValueError(f'unknown parser: {kind}')
    if not candidates:
        raise ValueError('no matching annual report found; the source or format may have changed')
    year = max(row[0] for row in candidates)
    latest = set(row for row in candidates if row[0] == year)
    if len(latest) != 1:
        raise ValueError('ambiguous latest annual report')
    year, label, report_url = latest.pop()
    if year < case['displayed_end_year']:
        raise ValueError('latest report is older than the website case')
    return {'name': case['name'], 'section': case['section'], 'end_year': year,
            'report_label': label, 'report_url': report_url, 'index_url': case['index'],
            'note': case['note']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text(encoding='utf-8'))
    existing = json.loads(TARGET.read_text(encoding='utf-8')) if TARGET.exists() else {}
    candidate = dict(existing)
    errors = []
    for case in config['cases']:
        try:
            req = Request(case['index'], headers={'User-Agent': 'Mozilla/5.0 (compatible; HKIndustryReportMonitor/1.0)'})
            with urlopen(req, timeout=30) as response:
                final = urlparse(response.geturl())
                if final.scheme != 'https' or final.hostname != urlparse(case['index']).hostname:
                    raise ValueError('index redirected to an unexpected host')
                content = response.read(5_000_001)
                if len(content) > 5_000_000:
                    raise ValueError('source exceeds size limit')
                html = content.decode('utf-8', errors='strict')
            if case['kind'] == 'ocean_park':
                result = find_ocean_park(case, html)
            else:
                links = Links(include_image_alt=case['kind'] == 'polyu')
                links.feed(html)
                result = find_report(case, links.links)
            previous = existing.get(case['id'])
            if previous and result['end_year'] < previous['end_year']:
                raise ValueError('latest report is older than the previously recorded report')
            candidate[case['id']] = result
            print(f"{case['id']}: {result['report_label']} ({result['report_url']})")
        except Exception as exc:
            errors.append(case['id'])
            print(f"::error::{case['id']}: official index could not be checked: {exc}", file=sys.stderr)
    if candidate != existing:
        print('Official report candidates changed; financial values were not updated.')
        if args.write:
            data = json.dumps(candidate, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=TARGET.parent, delete=False) as out:
                out.write(data)
                name = out.name
            os.replace(name, TARGET)
    else:
        print('No report candidate changes.')
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
