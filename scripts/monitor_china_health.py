"""Record changes to the reviewed national health bulletin PDF for human review."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

from update_china_health import read_bulletin

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist' / 'china-snapshot.js'
BASELINE = ROOT / 'scripts' / 'china-health-watch.json'
NOTE = '文件網址或內容變動須人工核對；變動本身不代表統計數據已修訂。'


def official_url(url):
    if not isinstance(url, str):
        raise ValueError('Health bulletin URL is missing')
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.hostname != 'www.nhc.gov.cn'
            or parsed.username or parsed.password or parsed.port not in (None, 443)
            or parsed.fragment or not parsed.path.lower().endswith('.pdf')):
        raise ValueError('Health bulletin URL must be a national health authority HTTPS PDF')
    return url


def previous():
    data = json.loads(BASELINE.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'document', 'detectedAt', 'note'}:
        raise ValueError('Unexpected health monitor baseline')
    document = data['document']
    if not isinstance(document, dict) or set(document) != {'title', 'year', 'sourceUrl', 'sha256'}:
        raise ValueError('Unexpected health monitor document')
    year = document['year']
    if type(year) is not int or not 2025 <= year < dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Invalid baseline bulletin year')
    if document['title'] != f'{year}年我国卫生健康事业发展统计公报':
        raise ValueError('Invalid baseline bulletin title')
    if not isinstance(document['sha256'], str) or not re.fullmatch(r'[0-9a-f]{64}', document['sha256']):
        raise ValueError('Invalid baseline SHA-256')
    official_url(document['sourceUrl'])
    try:
        dt.date.fromisoformat(data['detectedAt'])
    except (TypeError, ValueError):
        raise ValueError('Invalid baseline observation date') from None
    if data['note'] != NOTE:
        raise ValueError('Unexpected baseline note')
    return data


def anchor():
    text = SNAPSHOT.read_text(encoding='utf-8')
    urls = re.findall(r"^const health = '([^']+)';$", text, re.M)
    if len(urls) != 1:
        raise ValueError('National health bulletin anchor missing or ambiguous')
    return official_url(urls[0])


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    baseline = previous()
    url = anchor()
    year, content, digest = read_bulletin(url)
    if year < baseline['document']['year']:
        raise ValueError('National health bulletin year is older than the reviewed baseline')
    if len(content) < 1000:
        raise ValueError('National bulletin text is missing or incomplete')
    document = {'title': f'{year}年我国卫生健康事业发展统计公报', 'year': year, 'sourceUrl': url, 'sha256': digest}
    if document == baseline['document']:
        print('National health bulletin unchanged')
        return
    print('National health bulletin file or URL changed; review is required')
    if not args.write:
        return
    candidate = {'document': document, 'detectedAt': dt.datetime.now(dt.timezone.utc).date().isoformat(), 'note': NOTE}
    name = None
    try:
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=BASELINE.parent, delete=False) as out:
            name = out.name
            out.write(json.dumps(candidate, ensure_ascii=False, indent=2) + '\n')
        os.replace(name, BASELINE)
    finally:
        if name and os.path.exists(name):
            os.unlink(name)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'National health bulletin monitor failed: {error}', file=sys.stderr)
        sys.exit(1)
