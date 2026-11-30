"""Track indexed national health bulletins and related notices for review."""

import argparse
import datetime as dt
import hashlib
from html.parser import HTMLParser
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'scripts' / 'china-health-notices.json'
INDEX = 'https://wjw.shanxi.gov.cn/zfxxgk/fdzdgknr/ghjh/'
HOST = 'wjw.shanxi.gov.cn'
SUBJECT = '我国卫生健康事业发展统计公报'
NOTE = '此清單監測山西省衛健委索引收錄的全國衛生公報及相關公告；標題、連結或文件內容變動只表示待人工核對，不代表統計數據已修訂。索引未收錄的公告無法保證發現。'


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.label = []
        self.links = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.label = []

    def handle_data(self, data):
        self.text.append(data)
        if self.href is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((' '.join(''.join(self.label).split()), self.href))
            self.href = None


def validate_url(url):
    if not isinstance(url, str):
        raise ValueError('Invalid official URL')
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname != HOST or parsed.username or parsed.password
            or parsed.port not in (None, 443) or parsed.fragment):
        raise ValueError('Notice must use the provincial health authority HTTPS domain')
    suffix = Path(parsed.path).suffix.lower()
    if suffix == '.pdf':
        return 'pdf'
    if suffix in ('.html', '.htm', '.shtml'):
        return 'html'
    raise ValueError('Unsupported official notice format')


def title_year(title):
    if not isinstance(title, str) or not title or len(title) > 300:
        raise ValueError('Invalid notice title')
    text = re.sub(r'\s+', '', title)
    if SUBJECT not in text:
        raise ValueError('Notice title is outside the national health bulletin scope')
    match = re.search(r'(20\d{2})年' + SUBJECT, text)
    if match:
        year = int(match.group(1))
    else:
        years = set(re.findall(r'(20\d{2})年', text))
        if len(years) != 1:
            raise ValueError('Notice year is missing or ambiguous')
        year = int(years.pop())
    if not 2000 <= year < dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Notice year is outside the supported range')
    return year


def download(url, limit):
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(request, timeout=60) as response:
        parsed = urlsplit(response.geturl())
        if (response.status != 200 or parsed.scheme != 'https' or parsed.hostname != HOST
                or parsed.username or parsed.password or parsed.port not in (None, 443)):
            raise ValueError('Unexpected official response or redirect')
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Official document exceeds size limit')
        return data, response.headers.get_content_charset()


def previous():
    data = json.loads(BASELINE.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'indexUrl', 'note', 'documents'}:
        raise ValueError('Invalid notice baseline')
    if data['indexUrl'] != INDEX or data['note'] != NOTE or not isinstance(data['documents'], list):
        raise ValueError('Unexpected notice index or baseline note')
    rows = {}
    for row in data['documents']:
        if not isinstance(row, dict) or set(row) != {'title', 'year', 'sourceUrl', 'format', 'sha256', 'detectedAt'}:
            raise ValueError('Invalid notice observation')
        if type(row['year']) is not int or title_year(row['title']) != row['year']:
            raise ValueError('Notice title/year mismatch')
        if validate_url(row['sourceUrl']) != row['format']:
            raise ValueError('Notice format mismatch')
        if not isinstance(row['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', row['sha256']):
            raise ValueError('Invalid notice SHA-256')
        try:
            dt.date.fromisoformat(row['detectedAt'])
        except (TypeError, ValueError):
            raise ValueError('Invalid notice date') from None
        if row['sourceUrl'] in rows:
            raise ValueError('Duplicate notice URL')
        rows[row['sourceUrl']] = row
    return rows


def indexed():
    found = {}
    failures = []

    def scan(url, text):
        page = Page()
        page.feed(text)
        for title, href in page.links:
            if SUBJECT not in re.sub(r'\s+', '', title):
                continue
            try:
                year = title_year(title)
                link = urljoin(url, href)
                kind = validate_url(link)
                candidate = (title, year, kind)
                if link in found and found[link] != candidate:
                    raise ValueError('Ambiguous indexed title for the same URL')
                found[link] = candidate
            except Exception as error:
                failures.append(url)
                print(f'Unable to verify indexed title {title}: {error}', file=sys.stderr)

    try:
        data, charset = download(INDEX, 4_000_000)
        text = data.decode(charset or 'utf-8-sig')
        scan(INDEX, text)
        counts = re.findall(r'var\s+countPage\s*=\s*(\d+)\s*;', text)
        if len(counts) != 1 or not 1 <= int(counts[0]) <= 100:
            raise ValueError('Official index pagination cannot be verified')
        for number in range(1, int(counts[0])):
            url = urljoin(INDEX, f'index_{number}.shtml')
            try:
                data, charset = download(url, 4_000_000)
                scan(url, data.decode(charset or 'utf-8-sig'))
            except Exception as error:
                failures.append(url)
                print(f'Unable to read official index page {url}: {error}', file=sys.stderr)
    except Exception as error:
        failures.append(INDEX)
        print(f'Unable to read official index {INDEX}: {error}', file=sys.stderr)
    if not found:
        failures.append(INDEX)
        print('No national bulletin found in official index', file=sys.stderr)
    return found, failures


def document_hash(url, year, kind):
    data, charset = download(url, 20_000_000)
    if kind == 'pdf':
        if not data.startswith(b'%PDF-'):
            raise ValueError('Official bulletin is not a PDF')
        pdf = PdfReader(BytesIO(data))
        if not 1 <= len(pdf.pages) <= 100:
            raise ValueError('Unexpected official PDF length')
        text = ''.join(page.extract_text() or '' for page in pdf.pages)
    else:
        page = Page()
        page.feed(data.decode(charset or 'utf-8-sig'))
        text = ''.join(page.text)
    normalized = re.sub(r'\s+', '', text)
    if len(normalized) < 30 or SUBJECT not in normalized or f'{year}年' not in normalized:
        raise ValueError('Official document title or year cannot be verified')
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = previous()
    current, failures = indexed()
    # Keep and recheck reviewed documents even if they later leave the index.
    sources = {url: (row['title'], row['year'], row['format']) for url, row in old.items()}
    sources.update(current)
    rows = dict(old)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    for url, (title, year, kind) in sources.items():
        try:
            sha256 = document_hash(url, year, kind)
            row = {'title': title, 'year': year, 'sourceUrl': url, 'format': kind, 'sha256': sha256}
            before = old.get(url)
            if before and all(before[key] == value for key, value in row.items()):
                continue
            rows[url] = {**row, 'detectedAt': today}
            print(f'Official document changed or newly indexed: {title}')
        except Exception as error:
            failures.append(url)
            print(f'Unable to verify official notice {url}: {error}', file=sys.stderr)
    if rows != old:
        data = {'indexUrl': INDEX, 'note': NOTE, 'documents': sorted(rows.values(), key=lambda row: (row['year'], row['sourceUrl']))}
        if args.write:
            name = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=BASELINE.parent, delete=False) as target:
                    name = target.name
                    target.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
                os.replace(name, BASELINE)
            finally:
                if name and os.path.exists(name):
                    os.unlink(name)
    else:
        print('Indexed national health notices unchanged')
    if failures:
        raise ValueError('Some notices could not be verified; their previous records were retained')


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'National health notice monitor failed: {error}', file=sys.stderr)
        sys.exit(1)
