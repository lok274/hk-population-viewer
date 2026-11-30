#!/usr/bin/env python3
"""Discover four official institutional reports; never update financial observations."""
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
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.current = [dict(attrs).get('href', ''), []]

    def handle_data(self, data):
        if self.current is not None:
            self.current[1].append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.current is not None:
            href, parts = self.current
            self.links.append((href, ' '.join(' '.join(parts).split())))
            self.current = None


def find_report(case, links):
    candidates = []
    for href, label in links:
        url = urljoin(case['index'], href)
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != urlparse(case['index']).hostname:
            continue
        kind = case['kind']
        match = None
        if kind == 'kfbg':
            match = re.fullmatch(r'(20\d{2})\s*/\s*(20\d{2})', label)
            if match and parsed.path.lower().endswith('.pdf') and int(match[2]) == int(match[1]) + 1:
                candidates.append((int(match[2]), label, url))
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
            links = Links()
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
