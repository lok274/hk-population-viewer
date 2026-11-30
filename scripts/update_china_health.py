"""Extract national health bulletin candidates from a provincial government copy."""

import argparse
import datetime as dt
import hashlib
from html.parser import HTMLParser
from io import BytesIO
import json
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from pypdf import PdfReader

HOSTS = {'wjw.shanxi.gov.cn', 'www.nhc.gov.cn'}
INDEX = 'https://wjw.shanxi.gov.cn/zfxxgk/fdzdgknr/ghjh/'
TITLE = r'(\d{4})年我国卫生健康事业发展统计公报'


def download(url, limit):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname not in HOSTS:
        raise ValueError('Unexpected government URL')
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as response:
        final = urlparse(response.geturl())
        if response.status != 200 or final.scheme != 'https' or final.hostname != parsed.hostname:
            raise ValueError('Unexpected government response')
        data = response.read(limit + 1)
        if len(data) > limit:
            raise ValueError('Government response exceeds size limit')
        return data


class Index(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.href = None
        self.text = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.href = dict(attrs).get('href')
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((''.join(self.text), self.href))
            self.href = None


def discover():
    parser = Index()
    parser.feed(download(INDEX, 4_000_000).decode('utf-8-sig'))
    found = {}
    for title, href in parser.links:
        match = re.fullmatch(TITLE, re.sub(r'\s+', '', title))
        if not match:
            continue
        year = int(match.group(1))
        url = urljoin(INDEX, href)
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != 'wjw.shanxi.gov.cn' or not parsed.path.lower().endswith('.pdf'):
            raise ValueError('Unexpected indexed bulletin URL')
        found.setdefault(year, set()).add(url)
    if not found:
        raise ValueError('No national health bulletin in provincial index')
    year = max(found)
    if year < 2025 or year >= dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Invalid bulletin year')
    if len(found[year]) != 1:
        raise ValueError('Ambiguous latest health bulletin')
    return year, found[year].pop()


def read_bulletin(pdf_url):
    data = download(pdf_url, 20_000_000)
    if not data.startswith(b'%PDF-'):
        raise ValueError('Bulletin attachment is not a PDF')
    reader = PdfReader(BytesIO(data))
    if not 2 <= len(reader.pages) <= 100:
        raise ValueError('Unexpected bulletin PDF length')
    first = re.sub(r'\s+', '', reader.pages[0].extract_text() or '')
    matches = re.findall(TITLE, first[:500])
    if len(matches) != 1:
        raise ValueError('Bulletin PDF year/title missing or ambiguous')
    year = int(matches[0])
    if year < 2025 or year >= dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Bulletin PDF year invalid')
    content = re.sub(r'\s+', '', ''.join(page.extract_text() or '' for page in reader.pages))
    return year, content, hashlib.sha256(data).hexdigest()


def extract(year, content, pdf_url, reprint):
    n = r'(\d+(?:\.\d+)?)'
    expressions = {
        'life-expectancy': rf'{year}年，我国居民人均预期寿命达到{n}岁',
        'beds': rf'{year}年末，全国医疗卫生机构床位{n}万张',
        'doctors': r'卫生技术人员中，执业（助理）医师' + n + r'万人',
        'nurses': r'执业（助理）医师\d+(?:\.\d+)?万人\d*[，,]注册护士' + n + r'万人',
        'health-visits': rf'{year}年，全国医疗卫生机构总诊疗人次{n}亿',
    }
    bounds = {'life-expectancy': (40, 100), 'beds': (1, 5000), 'doctors': (1, 2000), 'nurses': (1, 2000), 'health-visits': (1, 1000)}
    attribution = '國家衛健委公報，山西省衛健委轉載。' if reprint else '國家衛健委公報。'
    descriptions = {
        'life-expectancy': f'{attribution}反映當年死亡率，不是每個人的實際壽命。',
        'beds': f'年末全部醫療衛生機構床位；不等於醫院床位。{attribution}',
        'doctors': f'年末醫療衛生技術人員的部分類別。{attribution}',
        'nurses': f'年末醫療衛生技術人員的部分類別。{attribution}',
        'health-visits': f'一年內診療人次，同一人可多次就診。{attribution}',
    }
    result = []
    for key, pattern in expressions.items():
        values = {float(value) for value in re.findall(pattern, content)}
        if len(values) != 1:
            raise ValueError(f'Official value is missing or ambiguous: {key}')
        value = values.pop()
        if not bounds[key][0] <= value <= bounds[key][1]:
            raise ValueError(f'Official value is out of bounds: {key}')
        result.append({'id': key, 'value': value, 'period': str(year), 'status': '已公布', 'sourceUrl': pdf_url, 'description': descriptions[key]})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', action='store_true', required=True)
    parser.add_argument('--official-url', required=True)
    args = parser.parse_args()
    if urlparse(args.official_url).hostname != 'www.nhc.gov.cn':
        raise ValueError('Official bulletin must be hosted by the national health authority')
    provincial_year, provincial_url = discover()
    official_year, official_content, official_hash = read_bulletin(args.official_url)
    copy_year, copy_content, copy_hash = read_bulletin(provincial_url)
    if copy_year != provincial_year:
        raise ValueError('Provincial index and PDF years disagree')
    if copy_year == official_year and copy_hash != official_hash:
        raise ValueError('National and provincial copies differ; verify the latest official bulletin manually')
    if provincial_year > official_year:
        year, content, url, reprint = copy_year, copy_content, provincial_url, True
    else:
        year, content, url, reprint = official_year, official_content, args.official_url, False
    if dt.datetime.now(dt.timezone.utc).year >= year + 3:
        raise ValueError('No newer national health bulletin by the conservative reminder date')
    print(json.dumps(extract(year, content, url, reprint), ensure_ascii=False))


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'China health bulletin extraction failed: {error}', file=sys.stderr)
        sys.exit(1)
