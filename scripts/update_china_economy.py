"""Extract independent review candidates from official mainland China releases."""
import argparse
import datetime as dt
import json
import re
import sys
from urllib.parse import urljoin, urlparse

from update_china_population_detail import Bulletin, Index, discover_annual, fetch_html

INDEX = 'https://www.stats.gov.cn/sj/zxfb/'
NUMBER = r'-?\d+(?:\.\d+)?'


def documents(pattern):
    """Read the latest release from the authoritative chronological index."""
    matches = {}
    for page in range(16):
        index = INDEX if page == 0 else f'{INDEX}index_{page}.html'
        parser = Index()
        parser.feed(fetch_html(index))
        for title, href in parser.links:
            m = re.fullmatch(pattern, title)
            if not m:
                continue
            url = urljoin(INDEX, href)
            parsed = urlparse(url)
            if parsed.scheme != 'https' or parsed.hostname != 'www.stats.gov.cn':
                raise ValueError('Unexpected index link')
            date = re.search(r'/t(\d{8})_', parsed.path)
            if not date:
                raise ValueError('Index release date missing')
            matches[url] = (date.group(1), title, m.groups())
        if matches:
            newest = max(row[0] for row in matches.values())
            best = [(url, row) for url, row in matches.items() if row[0] == newest]
            if len(best) != 1:
                raise ValueError('Ambiguous latest official release')
            url, (_, title, groups) = best[0]
            return title, groups, url
    raise ValueError('Latest release not found in official index')


def document(url):
    parser = Bulletin()
    parser.feed(fetch_html(url))
    return parser, re.sub(r'\s+', '', ''.join(parser.chunks))


def number(s):
    if not re.fullmatch(NUMBER, s):
        raise ValueError(f'Unexpected numeric value {s!r}')
    return float(s) if '.' in s else int(s)


def item(key, value, period, url, status='已公布', **extra):
    return {'id': key, 'value': value, 'period': period, 'status': status, 'sourceUrl': url, **extra}


def quarter(previous_url=None):
    pattern = r'(\d{4})年([一二三四])季度(?:和全年|和上半年)?国内生产总值初步核算结果'
    try:
        title, groups, url = documents(pattern)
    except ValueError as error:
        if str(error) != 'Latest release not found in official index' or not previous_url:
            raise
        url = previous_url
        _, previous_text = document(url)
        titles = {match.group(0) for match in re.finditer(pattern, previous_text)}
        if len(titles) != 1:
            raise ValueError('Previous official GDP release missing or ambiguous')
        title = titles.pop()
        groups = re.fullmatch(pattern, title).groups()
    year, qchar = groups
    q = '一二三四'.index(qchar) + 1
    parser, text = document(url)
    if re.sub(r'\s+', '', title) not in text or not re.search(fr'{year}年{qchar}季度(?:和全年|和上半年)?GDP初步核算数据', text):
        raise ValueError('Quarterly GDP source title mismatch')
    headers = [i for i, row in enumerate(parser.rows) if row == ['', '绝对额（亿元）', '比上年同期增长（%）']]
    if not headers:
        raise ValueError('Quarterly GDP table header/units invalid')
    pos = headers[0] + 1
    if q != 1:
        columns = parser.rows[pos]
        expected_total = {2: '上半年', 3: '前三季度', 4: '全年'}[q]
        if columns != [f'{qchar}季度', expected_total, f'{qchar}季度', expected_total]:
            raise ValueError('Quarterly GDP column periods invalid')
        pos += 1
    names = ['GDP', '第一产业', '第二产业', '第三产业']
    rows = parser.rows[pos:pos + 4]
    for duplicate in headers[1:]:
        duplicate_pos = duplicate + (1 if q == 1 else 2)
        if parser.rows[duplicate_pos:duplicate_pos + 4] != rows or (q != 1 and parser.rows[duplicate + 1] != parser.rows[headers[0] + 1]):
            raise ValueError('Conflicting duplicate GDP tables')
    if [row[0] for row in rows] != names or any(len(row) != (3 if q == 1 else 5) for row in rows):
        raise ValueError('Quarterly GDP rows invalid')
    values = [number(row[1]) for row in rows]
    growth = number(rows[0][2 if q == 1 else 3])
    if any(not 0 < x < 5_000_000 for x in values) or not -100 < growth < 100 or abs(sum(values[1:]) - values[0]) > 5:
        raise ValueError('Quarterly GDP amounts inconsistent')
    period = f'{year}-Q{q}'
    label = f'第{("一", "二", "三", "四")[q - 1]}季'
    out = [item('gdp-quarter-growth', growth, period, url, '初步核算', label=f'{label}實質GDP按年增長'),
           item('gdp-quarter', values[0], period, url, '初步核算', label=f'{label}現價GDP')]
    out.extend(item(key, value, period, url, '初步核算') for key, value in zip(('primary-gdp', 'secondary-gdp', 'tertiary-gdp'), values[1:]))
    return out


def income():
    title, groups, url = documents(r'(\d{4})年(一季度|上半年|前三季度)?居民收入和消费支出情况')
    year, timespan = groups
    periods = {'一季度': ('Q1', '首季'), '上半年': ('Q1–Q2', '首兩季'), '前三季度': ('Q1–Q3', '前三季'), '': ('', '全年')}
    suffix, span = periods[timespan or '']
    period = f'{year}-{suffix}' if suffix else year
    parser, text = document(url)
    if re.sub(r'\s+', '', title) not in text:
        raise ValueError('Income source title mismatch')
    header = [i for i, row in enumerate(parser.rows) if len(row) == 3 and row[0] == '指标' and row[1] == '绝对量（元）']
    if not header:
        raise ValueError('Income table unit/header invalid')
    rows = parser.rows[header[0] + 1:]
    if any(parser.rows[pos + 1:pos + 12] != rows[:11] for pos in header[1:]):
        raise ValueError('Conflicting duplicate income tables')
    if len(rows) < 12 or rows[0][0] != '（一）全国居民人均可支配收入' or rows[1][0] != '按常住地分：' or rows[2][0] != '城镇居民' or rows[3][0] != '农村居民' or rows[9][0] != '（二）全国居民人均可支配收入中位数':
        raise ValueError('Income table sequence changed')
    values = [number(rows[i][1]) for i in (0, 2, 3, 9)]
    if any(not 0 < n < 1_000_000 for n in values):
        raise ValueError('Income amount outside plausible range')
    not_year = '並非全年或月薪' if suffix else '並非月薪'
    descriptions = [f'{span}累計平均數，{not_year}；不等於中位數。', f'{span}累計，按常住地劃分。', f'{span}累計，按常住地劃分。', f'{span}累計中位數；不是平均數，也不是個人月薪。']
    return [item(key, val, period, url, description=desc) for key, val, desc in zip(('income-national', 'income-urban', 'income-rural', 'income-median'), values, descriptions)]


def unique_matches(pattern, text, name):
    found = set(re.findall(pattern, text))
    if len(found) != 1:
        raise ValueError(f'{name} missing or ambiguous')
    return found.pop()


def optional_match(pattern, text, name):
    found = set(re.findall(pattern, text))
    if len(found) > 1:
        raise ValueError(f'{name} ambiguous')
    return next(iter(found), None)


def annual():
    year, url = discover_annual()
    _, text = document(url)
    if f'中华人民共和国{year}年国民经济和社会发展统计公报' not in text or '本公报中数据均为初步统计数' not in text:
        raise ValueError('Annual bulletin title/status missing')
    amount, direction, growth = unique_matches(r'初步核算，全年国内生产总值(?:\[\d+\])?(\d+)亿元，比上年(增长|下降)(' + NUMBER + r')%', text, 'annual GDP')
    jobs = unique_matches(r'年末全国就业人员(\d+)万人', text, 'annual employment')
    growth = number(growth) * (-1 if direction == '下降' else 1)
    amount, jobs = int(amount), int(jobs)
    if not 10000 < amount < 5000000 or not 10000 < jobs < 500000 or not -100 < growth < 100:
        raise ValueError('Annual economy value outside bounds')
    return [item('gdp-annual', amount, str(year), url, '初步核算'), item('gdp-annual-growth', growth, str(year), url, '初步核算'), item('employment', jobs, str(year), url, '初步數字')]


def monthly():
    title, _, url = documents(r'(?:\d{1,2}月份国民经济|1[—-]2月份国民经济|一季度国民经济|上半年国民经济|前三季度经济运行|\d{4}年国民经济).+')
    release = re.search(r'/t(\d{4})(\d{2})\d{2}_', url)
    if not release:
        raise ValueError('Monthly release date absent')
    release_year, release_month = map(int, release.groups())
    if title.startswith('1—2') or title.startswith('1-2'):
        month = 2
    elif title.startswith('一季度'):
        month = 3
    elif title.startswith('上半年'):
        month = 6
    elif title.startswith('前三季度'):
        month = 9
    elif re.match(r'\d{4}年', title):
        month = 12
    else:
        month = int(re.match(r'(\d{1,2})月份', title).group(1))
    if not 1 <= month <= 12:
        raise ValueError('Invalid monthly period')
    year = release_year - (month == 12 and release_month == 1)
    if re.match(r'\d{4}年', title) and int(title[:4]) != year:
        raise ValueError('Monthly publication year mismatch')
    _, text = document(url)
    if re.sub(r'\s+', '', title) not in text:
        raise ValueError('Monthly source title mismatch')
    jobs = number(unique_matches(fr'(?<![\d—–-]){month}月份，全国城镇调查失业率为(' + NUMBER + r')%', text, 'monthly unemployment'))
    trade = optional_match(fr'(?<![\d—–-]){month}月份，(?:货物)?进出口总额\d+亿元[^。]*。其中，出口(\d+)亿元[^；。]*；进口(\d+)亿元', text, 'monthly trade')
    if trade is None:
        if (not re.match(r'1[—-]2月份国民经济', title)
                or not re.search(r'1[—-]2月份，货物进出口总额\d+亿元', text)
                or re.search(r'(?<![\d—–-])2月(?:份)?，?(?:货物)?进出口', text)):
            raise ValueError('Monthly trade missing from the official release')
    values = [('urban-unemployment', jobs)]
    if trade:
        exports, imports = map(int, trade)
        if not 0 < exports < 5_000_000 or not 0 < imports < 5_000_000:
            raise ValueError('Monthly trade outside plausible bounds')
        values.extend((('exports', exports), ('imports', imports)))
    if not 0 <= jobs <= 100:
        raise ValueError('Monthly economy value outside plausible bounds')
    period = f'{year}-{month:02d}'
    return [item(k, v, period, url) for k, v in values]


def price():
    title, groups, url = documents(r'(\d{4})年(\d{1,2})月份居民消费价格同比.+')
    year, month = groups
    month = int(month)
    if not 1 <= month <= 12:
        raise ValueError('Invalid CPI period')
    parser, text = document(url)
    if re.sub(r'\s+', '', title) not in text or f'{year}年{month}月份居民消费价格主要数据' not in text:
        raise ValueError('CPI title or table period mismatch')
    heads = [i for i, row in enumerate(parser.rows) if len(row) == 4 and '环比涨跌幅' in row[1] and '同比涨跌幅' in row[2] and '（%）' in row[2]]
    if not heads:
        raise ValueError('CPI rate table header/units missing')
    pairs = []
    for pos in heads:
        rows = parser.rows[pos + 1:pos + 9]
        if len(rows) < 8 or rows[0][0] != '居民消费价格' or rows[7][0] != '其中：不包括食品和能源':
            raise ValueError('CPI rate table categories changed')
        pairs.append((number(rows[0][2]), number(rows[7][2])))
    if len(set(pairs)) != 1:
        raise ValueError('Conflicting duplicate CPI tables')
    cpi, core = pairs[0]
    if not -100 < cpi < 100 or not -100 < core < 100:
        raise ValueError('CPI value outside plausible bounds')
    period = f'{year}-{month:02d}'
    return [item('cpi', cpi, period, url), item('cpi-core', core, period, url)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', action='store_true', required=True)
    parser.add_argument('--group', choices=['quarter', 'income', 'annual', 'monthly', 'price'], required=True)
    parser.add_argument('--previous-url', help='Last reviewed GDP release, used only when the bounded official index has no quarterly result')
    args = parser.parse_args()
    if args.previous_url and args.group != 'quarter':
        raise ValueError('--previous-url is only applicable to quarterly GDP')
    result = quarter(args.previous_url) if args.group == 'quarter' else {'income': income, 'annual': annual, 'monthly': monthly, 'price': price}[args.group]()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'Economy extraction failed: {error}', file=sys.stderr)
        sys.exit(1)
