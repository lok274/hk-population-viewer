"""Discover newer NBS yearbooks and preserve review leads, never numeric estimates."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from update_china_population_detail import Index

ROOT = Path(__file__).resolve().parents[1]
WATCH = ROOT / 'scripts' / 'china-industry-yearbook-watch.json'
INDEX = 'https://www.stats.gov.cn/sj/ndsj/'


def read_source(url, limit):
    source = urlsplit(url)
    if (source.scheme != 'https' or source.hostname != 'www.stats.gov.cn' or source.username or source.password
            or source.port not in (None, 443) or source.query or source.fragment or not source.path.startswith('/sj/ndsj/')):
        raise ValueError('Unexpected yearbook URL')
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45) as response:
        final = urlsplit(response.geturl())
        if final.scheme != 'https' or final.hostname != source.hostname or final.path != source.path or final.query or final.fragment:
            raise ValueError('Unexpected yearbook redirect')
        raw = response.read(limit + 1)
        if len(raw) > limit:
            raise ValueError('Yearbook source too large')
        return raw


def html(raw):
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('gb18030')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write', action='store_true')
    mode.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    previous = json.loads(WATCH.read_text(encoding='utf-8'))
    checked = previous['checkedThroughYear']
    if type(checked) is not int or not 2000 <= checked <= 2100 or not isinstance(previous['candidates'], list):
        raise ValueError('Invalid yearbook watch state')
    old = {row['year']: row for row in previous['candidates']}
    if len(old) != len(previous['candidates']):
        raise ValueError('Duplicate yearbook watch entries')
    index = Index()
    index.feed(html(read_source(INDEX, 2_000_000)))
    books = {}
    for title, href in index.links:
        match = re.fullmatch(r'\s*(20\d\d)年\s*', title)
        if not match:
            continue
        year = int(match[1])
        if year < checked:
            continue
        if year > datetime.now(timezone.utc).year:
            raise ValueError(f'Future yearbook in catalogue: {year}')
        url = urljoin(INDEX, href)
        parsed = urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname != 'www.stats.gov.cn' or parsed.username or parsed.password
                or parsed.port not in (None, 443) or not parsed.path.startswith('/sj/ndsj/') or parsed.query or parsed.fragment):
            raise ValueError(f'Unexpected official yearbook catalogue URL: {year}')
        if year == checked and parsed.path != f'/sj/ndsj/{year}/indexch.htm':
            raise ValueError(f'Reviewed baseline yearbook URL changed: {year}')
        if year in books and books[year] != url:
            raise ValueError(f'Ambiguous yearbook catalogue: {year}')
        books[year] = url
    if checked not in books or max(books, default=0) < checked:
        raise ValueError('Official yearbook catalogue missing reviewed baseline')
    failures = []
    candidates = dict(old)
    for year in sorted(y for y in books if y > checked):
        if urlsplit(books[year]).path != f'/sj/ndsj/{year}/indexch.htm':
            previous_entry = old.get(year)
            previous_verified = (previous_entry.get('previousVerifiedSource') if previous_entry and
                                 previous_entry.get('status') == '新年鑑網址格式有變，來源須人工核對' else previous_entry)
            candidates[year] = {'year': year, 'indexUrl': books[year], 'status': '新年鑑網址格式有變，來源須人工核對'}
            if previous_verified:
                candidates[year]['previousVerifiedSource'] = previous_verified
            failures.append(f'yearbook {year}: official catalogue URL format changed; manual review required')
            continue
        try:
            main_raw = read_source(books[year], 2_000_000)
            main_text = html(main_raw)
            if not re.search(rf'中国统计年鉴\s*{year}', main_text):
                raise ValueError('Yearbook title or year mismatch')
            toc_url = urljoin(books[year], 'left.htm')
            toc_raw = read_source(toc_url, 4_000_000)
            toc = Index()
            toc.feed(html(toc_raw))
            links = {urljoin(books[year], href) for title, href in toc.links
                     if re.match(r'^\s*3[-－]6\s*分行业增加值', title)}
            if len(links) != 1:
                raise ValueError('Yearbook industry table link missing or ambiguous')
            value_url = links.pop()
            parsed = urlsplit(value_url)
            if not re.fullmatch(rf'/sj/ndsj/{year}/html/[A-Za-z0-9._-]+\.jpg', parsed.path, re.I):
                raise ValueError('Unexpected yearbook industry table path')
            value_raw = read_source(value_url, 10_000_000)
            if not value_raw.startswith(b'\xff\xd8\xff'):
                raise ValueError('Yearbook industry table is not a JPEG image')
            candidates[year] = {'year': year, 'indexUrl': books[year], 'indexSha256': sha(main_raw),
                                'tocUrl': toc_url, 'tocSha256': sha(toc_raw), 'valueSource': value_url,
                                'valueSha256': sha(value_raw), 'status': '新年鑑線索，數字須人工核對'}
            print(f'OK yearbook {year}: {value_url}')
        except Exception as error:
            failures.append(f'yearbook {year}: {error}')
            if year not in candidates:
                candidates[year] = {'year': year, 'indexUrl': books[year], 'status': '新年鑑線索，來源須人工核對'}
    for year in old:
        if year > checked and year not in books:
            failures.append(f'yearbook {year}: previously listed source is missing from catalogue')
    candidate = {'checkedThroughYear': checked, 'candidates': [candidates[y] for y in sorted(candidates)]}
    if candidate != previous:
        print('Yearbook review leads changed; no statistics updated')
        if args.write:
            temp = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=WATCH.parent, delete=False) as f:
                    temp = f.name
                    f.write(json.dumps(candidate, ensure_ascii=False, indent=2) + '\n')
                os.replace(temp, WATCH)
            finally:
                if temp and os.path.exists(temp): os.unlink(temp)
    else:
        print('Yearbook review leads unchanged')
    for error in failures:
        print(f'Official source failure: {error}', file=sys.stderr)
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'Yearbook monitor failed: {error}', file=sys.stderr)
        sys.exit(1)
