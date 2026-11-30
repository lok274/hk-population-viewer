"""Extract mainland population components from the latest official annual bulletin.

Prints review candidates as JSON. It never edits the published snapshot.
"""

import argparse
import datetime as dt
from html.parser import HTMLParser
import json
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

INDEX = 'https://www.stats.gov.cn/xxgk/sjfb/tjgb2020/'
USER_AGENT = 'Mozilla/5.0'


def fetch_html(url):
    if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'www.stats.gov.cn':
        raise ValueError('Not an official statistics bureau HTTPS URL')
    request = Request(url, headers={'User-Agent': USER_AGENT, 'Accept': 'text/html'})
    with urlopen(request, timeout=60) as response:
        if response.status != 200 or urlparse(response.geturl()).hostname != 'www.stats.gov.cn' or urlparse(response.geturl()).scheme != 'https':
            raise ValueError('Unexpected official response')
        content = response.read(4_000_001)
        if len(content) > 4_000_000:
            raise ValueError('Official response too large')
        return content.decode(response.headers.get_content_charset() or 'utf-8')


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

    def handle_data(self, text):
        if self.href is not None:
            self.text.append(text)

    def handle_endtag(self, tag):
        if tag == 'a' and self.href is not None:
            self.links.append((''.join(self.text).strip(), self.href))
            self.href = None


def discover_annual():
    parser = Index()
    parser.feed(fetch_html(INDEX))
    found = {}
    for title, href in parser.links:
        match = re.fullmatch(r'中华人民共和国(\d{4})年国民经济和社会发展统计公报', title)
        if not match:
            continue
        year = int(match.group(1))
        url = urljoin(INDEX, href)
        if urlparse(url).scheme != 'https' or urlparse(url).hostname != 'www.stats.gov.cn':
            raise ValueError('Invalid annual bulletin link')
        if year in found and found[year] != url:
            raise ValueError('Ambiguous bulletin link for year')
        found[year] = url
    if not found:
        raise ValueError('No annual bulletin found on official index')
    year = max(found)
    if year < 2025 or year >= dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Unexpected latest annual bulletin year')
    return year, found[year]


class Bulletin(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.table_depth = 0
        self.row = None
        self.cell = None
        self.rows = []
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.table_depth += 1
        elif tag == 'tr' and self.table_depth and self.row is None:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []

    def handle_data(self, text):
        self.chunks.append(text)
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if tag in ('td', 'th') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split()))
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == 'table':
            self.table_depth -= 1


def extract(year, url, html):
    parser = Bulletin()
    parser.feed(html)
    text = re.sub(r'\s+', '', ''.join(parser.chunks))
    if f'中华人民共和国{year}年国民经济和社会发展统计公报' not in text:
        raise ValueError('Bulletin title/year mismatch')
    if not re.search(r'本公报中数据均为初步统计数', text):
        raise ValueError('Bulletin preliminary status missing')
    if '各项统计数据均未包括香港特别行政区、澳门特别行政区和台湾省' not in text:
        raise ValueError('Bulletin geographical scope changed or missing')
    markers = re.findall(r'年末全国人口\[(\d+)\]\d+万人', text)
    if len(markers) != 1:
        raise ValueError('Population scope footnote reference missing or ambiguous')
    scope = (f'[{markers[0]}]全国人口是指我国大陆31个省、自治区、直辖市和现役军人的人口，'
             '不包括居住在31个省、自治区、直辖市的港澳台居民和外籍人员。')
    if text.count(scope) != 1:
        raise ValueError('Population geographical scope changed or missing')
    if not re.search(rf'表1{year}年年末人口数及其构成', text):
        raise ValueError('Annual population table title/year missing')
    headers = [i for i, row in enumerate(parser.rows) if len(row) >= 3 and row[:3] == ['指标', '年末数（万人）', '比重（%）']]
    if len(headers) != 1:
        raise ValueError('Annual population table unit/header missing or ambiguous')
    start = headers[0]
    expected = [
        ('total', r'全国人口'), ('urban-population', r'其中：城镇'), ('rural-population', r'乡村'),
        ('male', r'其中：男性'), ('female', r'女性'),
        ('age-0-15', r'其中：0[-—–]15岁（含不满16周岁）(?:\[\d+\])?'),
        ('age-16-59', r'16[-—–]59岁（含不满60周岁）'),
        ('age-60-plus', r'60周岁及以上'), ('age-65-plus', r'其中：65周岁及以上'),
    ]
    values = {}
    for offset, (key, label) in enumerate(expected, start=1):
        row = parser.rows[start + offset]
        if len(row) < 3 or not re.fullmatch(label, row[0]) or not re.fullmatch(r'\d+', row[1]) or not re.fullmatch(r'\d+(?:\.\d+)?', row[2]):
            raise ValueError(f'Population table row changed: {key}')
        values[key] = int(row[1])
    total = values['total']
    if not 10000 <= total <= 500000:
        raise ValueError('Population outside plausible range')
    for group in (('urban-population', 'rural-population'), ('male', 'female'), ('age-0-15', 'age-16-59', 'age-60-plus')):
        if sum(values[k] for k in group) != total:
            raise ValueError('Population subgroups do not add to total')
    if values['age-65-plus'] > values['age-60-plus']:
        raise ValueError('Population age groups are inconsistent')
    paragraph = re.findall(r'年末全国人口(?:\[\d+\])?(\d+)万人[^。]*。全年出生人口(\d+)万人[^。]*?死亡人口(\d+)万人', text)
    if len(paragraph) != 1 or int(paragraph[0][0]) != total:
        raise ValueError('Birth/death paragraph missing or mismatched')
    values['births'], values['deaths'] = map(int, paragraph[0][1:])
    if not 0 < values['births'] < total or not 0 < values['deaths'] < total:
        raise ValueError('Invalid births or deaths')
    result = []
    for key in ('age-0-15', 'age-16-59', 'age-60-plus', 'male', 'female', 'urban-population', 'rural-population', 'births', 'deaths'):
        item = {'id': key, 'value': values[key], 'period': str(year), 'status': '初步數字', 'sourceUrl': url}
        if key == 'age-60-plus':
            item['description'] = f"年末人口；其中65歲及以上為{values['age-65-plus']}萬人，不能與60歲以上再相加。"
        result.append(item)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', action='store_true', required=True)
    parser.parse_args()
    year, url = discover_annual()
    print(json.dumps(extract(year, url, fetch_html(url)), ensure_ascii=False))


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'Population extraction failed: {error}', file=sys.stderr)
        sys.exit(1)
