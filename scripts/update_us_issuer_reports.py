#!/usr/bin/env python3
"""Discover issuer-hosted annual filings for manual review; never update financials."""
import hashlib
import json
import re
import sys
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / 'scripts' / 'us-issuer-report-monitor.json'
SOURCES = {
    'retail': 'https://stock.walmart.com/sec-filings/annual-reports',
    'realestate': 'https://ir.prologis.com/financials/annual-reports',
    'arts': 'https://investors.livenationentertainment.com/sec-filings/annual-reports',
    'information': 'https://www.microsoft.com/en-us/investor/annual-reports',
    'transport': 'https://investors.ups.com/sec-filings/annual-filings',
}
HEADERS = {'User-Agent': 'hk-population-viewer issuer-report-monitor'}
MAX_BYTES = 20 * 1024 * 1024


class SameHostHttpsRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if (target.scheme != 'https' or target.username or target.password or target.port not in (None, 443)
                or target.hostname != urlsplit(req.full_url).hostname):
            raise ValueError('unexpected redirect host or protocol')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    original = urlsplit(url)
    if original.scheme != 'https' or original.username or original.password or original.port not in (None, 443):
        raise ValueError('source must be an uncredentialed HTTPS URL')
    with build_opener(SameHostHttpsRedirect()).open(Request(url, headers=HEADERS), timeout=45) as response:
        final = urlsplit(response.url)
        if (final.scheme != 'https' or final.username or final.password or final.port not in (None, 443)
                or final.hostname != original.hostname):
            raise ValueError('unexpected redirect host')
        content = response.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError('response exceeds size limit')
    return content


class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == 'tr':
            self.row = []
        elif self.row is not None and tag in ('td', 'th'):
            self.cell = {'text': [], 'links': []}
        elif self.cell is not None and tag == 'a':
            self.cell['links'].append(dict(attrs).get('href', ''))

    def handle_data(self, data):
        if self.cell is not None:
            self.cell['text'].append(data)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(self.cell)
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def filing_entries(html, source):
    parser = Rows()
    parser.feed(html.decode('utf-8', 'replace'))
    found = []
    for row in parser.rows:
        cells = [' '.join(' '.join(cell['text']).split()) for cell in row]
        forms = [s for s in cells if s in ('10-K', '10-K/A')]
        dates = [s for s in cells if re.fullmatch(r'\d{2}/\d{2}/\d{2}', s)]
        if len(forms) != 1 or len(dates) != 1:
            continue
        date = datetime.strptime(dates[0], '%m/%d/%y').date().isoformat()
        links = [urljoin(source, link) for cell in row for link in cell['links']]
        links = [link for link in links if urlsplit(link).scheme == 'https'
                 and urlsplit(link).hostname == urlsplit(source).hostname
                 and not urlsplit(link).username and not urlsplit(link).password
                 and urlsplit(link).port in (None, 443)
                 and re.search(r'/content/\d{10}-\d{2}-\d{6}/[^/?]+\.htm(?:\?|$)', link)]
        if not links:
            raise ValueError(f'filing {date} has no issuer-hosted HTML link')
        parts = urlsplit(links[0])
        url = urlunsplit((parts.scheme, parts.netloc, parts.path, '', ''))
        found.append({'form': forms[0], 'filed': date, 'url': url})
    if not any(row['form'] == '10-K' for row in found):
        raise ValueError('no identifiable annual 10-K rows')
    return sorted(found, key=lambda row: (row['filed'], row['url']), reverse=True)


def microsoft_entries(html):
    text = html.decode('utf-8', 'replace')
    urls = re.findall(r'https://www\.microsoft\.com/investor/reports/ar(\d{2})/index\.html', text, re.I)
    years = sorted({2000 + int(year) for year in urls}, reverse=True)
    if not years or years[0] < 2025 or years[0] > date.today().year:
        raise ValueError('Microsoft annual report list not recognised')
    return [{'form': 'annual report', 'filed': str(year),
             'url': f'https://www.microsoft.com/investor/reports/ar{year % 100:02d}/index.html'}
            for year in years[:5]]


def main():
    old = json.loads(OUTPUT.read_text(encoding='utf-8')) if OUTPUT.exists() else {}
    result = dict(old)
    failed = False
    for industry, source in SOURCES.items():
        try:
            html = fetch(source)
            entries = microsoft_entries(html) if industry == 'information' else filing_entries(html, source)
            annual = next(row for row in entries if row['form'] in ('10-K', 'annual report'))
            latest = date.fromisoformat(annual['filed'] if industry != 'information' else annual['filed'] + '-01-01')
            if (date.today() - latest).days > 550:
                raise ValueError('latest annual report listing is stale; manual review required')
            previous = old.get(industry, {}).get('reports', [])
            if previous and not set(x['url'] for x in previous).intersection(x['url'] for x in entries):
                raise ValueError('report list has no overlap with previous snapshot; manual review required')
            # Walmart and Prologis mirrors change page chrome; monitor their filing
            # list only, rather than generating spurious content-change alerts.
            if industry not in ('retail', 'realestate'):
                for entry in entries:
                    document = fetch(entry['url'])
                    # Issuer mirrors inject random CSP nonces; they are not filing content.
                    document = re.sub(rb'\snonce="[^"]*"', b'', document)
                    entry['sha256'] = hashlib.sha256(document).hexdigest()
            result[industry] = {'source': source, 'reports': entries}
            print(f"{industry}: {len(entries)} reports; latest {entries[0]['filed']}")
        except Exception as exc:
            failed = True
            print(f'::error::{industry} official source failed: {exc}', file=sys.stderr)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
