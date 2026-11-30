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
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from pypdf import PdfReader
from china_health_notice_match import candidate_title, identify_notice

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'scripts' / 'china-health-notices.json'
INDEX = 'https://wjw.shanxi.gov.cn/zfxxgk/fdzdgknr/ghjh/'
PDS_INDEX = 'https://wjw.pds.gov.cn/channels/10096.html'
HOSTS = {'wjw.shanxi.gov.cn', 'wjw.pds.gov.cn'}
ATTACHMENT_EXTENSIONS = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.csv', '.zip', '.ppt', '.pptx', '.rar', '.7z', '.txt'}
NOTE = '此清單監測山西省及平頂山市衛健委索引收錄的全國衛生公報及相關公告；標題、連結或文件內容變動只表示待人工核對，不代表統計數據已修訂。索引未收錄的公告無法保證發現。'


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.title = None
        self.label = []
        self.links = []
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.title = dict(attrs).get('title')
            self.label = []

    def handle_data(self, data):
        self.text.append(data)
        if self.href is not None:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((' '.join((self.title or ''.join(self.label)).split()), self.href))
            self.href = None
            self.title = None


def validate_url(url):
    if not isinstance(url, str):
        raise ValueError('Invalid official URL')
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.username or parsed.password
            or parsed.port not in (None, 443) or parsed.fragment):
        raise ValueError('Notice must use the provincial health authority HTTPS domain')
    suffix = Path(parsed.path).suffix.lower()
    if suffix == '.pdf':
        return 'pdf'
    if suffix in ('.html', '.htm', '.shtml'):
        return 'html'
    raise ValueError('Unsupported official notice format')


class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        old = urlsplit(request.full_url)
        new = urlsplit(newurl)
        if (new.scheme != 'https' or new.hostname != old.hostname or new.hostname not in HOSTS
                or new.username or new.password or new.port not in (None, 443)):
            raise ValueError('Unexpected official redirect')
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def download(url, limit):
    source = urlsplit(url)
    if (source.scheme != 'https' or source.hostname not in HOSTS or source.username or source.password
            or source.port not in (None, 443) or source.fragment):
        raise ValueError('Unexpected official URL')
    request = Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with build_opener(SameHostRedirect()).open(request, timeout=60) as response:
        parsed = urlsplit(response.geturl())
        if (response.status != 200 or parsed.scheme != 'https' or parsed.hostname != source.hostname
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
        if not isinstance(row, dict) or set(row) not in ({'title', 'year', 'sourceUrl', 'format', 'sha256', 'detectedAt'}, {'title', 'year', 'sourceUrl', 'format', 'sha256', 'detectedAt', 'attachments'}):
            raise ValueError('Invalid notice observation')
        if row['year'] is not None and (type(row['year']) is not int or not 2000 <= row['year'] <= dt.datetime.now(dt.timezone.utc).year):
            raise ValueError('Invalid notice year')
        if not candidate_title(row['title']):
            raise ValueError('Invalid notice title')
        if validate_url(row['sourceUrl']) != row['format']:
            raise ValueError('Notice format mismatch')
        if not isinstance(row['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', row['sha256']):
            raise ValueError('Invalid notice SHA-256')
        attachments = row.get('attachments', [])
        if not isinstance(attachments, list) or (row['format'] != 'html' and attachments):
            raise ValueError('Invalid notice attachments')
        seen = set()
        for item in attachments:
            if (not isinstance(item, dict) or set(item) != {'sourceUrl', 'sha256', 'linked'}
                    or attachment_url(row['sourceUrl'], item['sourceUrl']) != item['sourceUrl']
                    or not isinstance(item['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', item['sha256'])
                    or type(item['linked']) is not bool or item['sourceUrl'] in seen):
                raise ValueError('Invalid or duplicate notice attachment')
            seen.add(item['sourceUrl'])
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
            if not candidate_title(title):
                continue
            try:
                link = urljoin(url, href)
                kind = validate_url(link)
                candidate = (title, kind)
                if link in found and found[link] != candidate:
                    raise ValueError('Ambiguous indexed title for the same URL')
                found[link] = candidate
            except Exception as error:
                failures.append(url)
                print(f'Unable to verify indexed title {title}: {error}', file=sys.stderr)

    try:
        first_count = len(found)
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
        if len(found) == first_count:
            raise ValueError('No relevant candidate found in Shanxi index')
    except Exception as error:
        failures.append(INDEX)
        print(f'Unable to read official index {INDEX}: {error}', file=sys.stderr)
    try:
        first_count = len(found)
        data, charset = download(PDS_INDEX, 4_000_000)
        text = data.decode(charset or 'utf-8-sig')
        scan(PDS_INDEX, text)
        counts = re.findall(r'共\s*(\d+)\s*页', text)
        if len(counts) != 1 or not 1 <= int(counts[0]) <= 100:
            raise ValueError('Official index pagination cannot be verified')
        for number in range(2, int(counts[0]) + 1):
            url = f'https://wjw.pds.gov.cn/channels/10096_{number}.html'
            try:
                data, charset = download(url, 4_000_000)
                scan(url, data.decode(charset or 'utf-8-sig'))
            except Exception as error:
                failures.append(url)
                print(f'Unable to read official index page {url}: {error}', file=sys.stderr)
        if len(found) == first_count:
            raise ValueError('No relevant candidate found in Pingdingshan index')
    except Exception as error:
        failures.append(PDS_INDEX)
        print(f'Unable to read official index {PDS_INDEX}: {error}', file=sys.stderr)
    if not found:
        failures.append(INDEX)
        print('No national bulletin found in official index', file=sys.stderr)
    return found, failures


def document_hash(url, kind):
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
    if len(normalized) < 30:
        raise ValueError('Official document text is missing or incomplete')
    return hashlib.sha256(data).hexdigest(), page if kind == 'html' else None, text


def attachment_url(base, href):
    url = urljoin(base, href)
    parts = urlsplit(url)
    url = urlunsplit((parts.scheme, parts.netloc, quote(parts.path, safe='/%:@'), parts.query, parts.fragment))
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.hostname != urlsplit(base).hostname
            or parsed.username or parsed.password or parsed.port not in (None, 443) or parsed.fragment
            or Path(parsed.path).suffix.lower() not in ATTACHMENT_EXTENSIONS):
        raise ValueError('Attachment must use a supported format on the same official health authority host')
    return url


def attachments_for(page, url, previous, failures):
    linked = set()
    for label, href in page.links:
        if not href or Path(urlsplit(href).path).suffix.lower() not in ATTACHMENT_EXTENSIONS:
            if href and '附件' in label:
                failures.append(href)
                print(f'Unrecognised official attachment; review manually: {href}', file=sys.stderr)
            continue
        try:
            linked.add(attachment_url(url, href))
        except ValueError as error:
            failures.append(href)
            print(f'Unable to verify official attachment {href}: {error}', file=sys.stderr)
    before = {item['sourceUrl']: item for item in previous}
    rows = {}
    for link in sorted(set(before) | linked):
        try:
            data, _ = download(link, 20_000_000)
            suffix = Path(urlsplit(link).path).suffix.lower()
            if not data or data.lstrip().lower().startswith((b'<!doctype html', b'<html')):
                raise ValueError('Official attachment is empty or an HTML error page')
            if suffix == '.pdf':
                if not data.startswith(b'%PDF-'):
                    raise ValueError('Official attachment is not a PDF')
                pdf = PdfReader(BytesIO(data))
                if not 1 <= len(pdf.pages) <= 500:
                    raise ValueError('Unexpected attachment PDF length')
            elif suffix in {'.docx', '.xlsx', '.pptx', '.zip'} and not data.startswith(b'PK\x03\x04'):
                raise ValueError('Official attachment is not a ZIP-based document')
            rows[link] = {'sourceUrl': link, 'sha256': hashlib.sha256(data).hexdigest(), 'linked': link in linked}
        except Exception as error:
            failures.append(link)
            if link in before:
                rows[link] = {**before[link], 'linked': link in linked}
            print(f'Unable to verify official attachment {link}: {error}', file=sys.stderr)
    return list(rows.values())


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = previous()
    current, failures = indexed()
    # Keep and recheck reviewed documents even if they later leave the index.
    sources = {url: (row['title'], row['format']) for url, row in old.items()}
    sources.update(current)
    rows = dict(old)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    for url, (title, kind) in sources.items():
        try:
            sha256, page, text = document_hash(url, kind)
            classification, year = identify_notice(title, text)
            standard = re.fullmatch(r'(20\d{2})年我国卫生健康事业发展统计公报', re.sub(r'\s+', '', title))
            if kind == 'pdf' and standard:
                normalized = re.sub(r'\s+', '', text)
                if f'{standard.group(1)}年我国卫生健康事业发展统计公报' not in normalized:
                    raise ValueError('Official PDF does not match its indexed bulletin title and year')
            if classification == 'unrelated':
                if url in old:
                    raise ValueError('Previously recorded notice no longer identifies the bulletin')
                continue
            row = {'title': title, 'year': year, 'sourceUrl': url, 'format': kind, 'sha256': sha256}
            before = old.get(url)
            if kind == 'html':
                row['attachments'] = attachments_for(page, url, before.get('attachments', []) if before else [], failures)
            if before and all(before.get(key) == value for key, value in row.items()):
                continue
            rows[url] = {**row, 'detectedAt': today}
            print(f'Official document changed or newly indexed: {title}')
        except Exception as error:
            failures.append(url)
            print(f'Unable to verify official notice {url}: {error}', file=sys.stderr)
    if rows != old:
        data = {'indexUrl': INDEX, 'note': NOTE, 'documents': sorted(rows.values(), key=lambda row: (row['year'] or 0, row['sourceUrl']))}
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
