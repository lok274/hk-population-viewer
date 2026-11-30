"""Build a reviewed mainland industry snapshot from NBS releases."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from update_china_population_detail import Bulletin, Index, fetch_html

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist' / 'china-industry-snapshot.js'
YEARBOOK = ROOT / 'scripts' / 'china-industry-yearbook-2025.json'
INDEX = 'https://www.stats.gov.cn/sj/zxfb/'
PREFIX = 'window.CHINA_INDUSTRY_SNAPSHOT = '
SEEDS = {
    'final': {2024: 'https://www.stats.gov.cn/sj/zxfb/202512/t20251226_1962144.html'},
    'preliminary': {2025: 'https://www.stats.gov.cn/sj/zxfb/202601/t20260120_1962349.html'},
    'wages': {2023: 'https://www.stats.gov.cn/sj/zxfb/202405/t20240520_1950434.html', 2024: 'https://www.stats.gov.cn/sj/zxfb/202505/t20250516_1959826.html', 2025: 'https://www.stats.gov.cn/sj/zxfb/202605/t20260515_1963707.html'},
}
GDP = [
    ('agriculture', '农林牧渔业', '農林牧漁業'), ('industry', '工业', '工業'),
    ('manufacturing', '制造业', '製造業'), ('construction', '建筑业', '建築業'),
    ('wholesale', '批发和零售业', '批發和零售業'), ('transport', '交通运输、仓储和邮政业', '交通運輸、倉儲和郵政業'),
    ('accommodation', '住宿和餐饮业', '住宿和餐飲業'), ('finance', '金融业', '金融業'),
    ('real-estate', '房地产业', '房地產業'), ('information', '信息传输、软件和信息技术服务业', '資訊傳輸、軟件和資訊技術服務業'),
    ('business', '租赁和商务服务业', '租賃和商務服務業'), ('other', '其他行业', '其他行業'),
]
WAGES = [
    ('agriculture', '农、林、牧、渔业', '農、林、牧、漁業'), ('mining', '采矿业', '採礦業'),
    ('manufacturing', '制造业', '製造業'), ('utilities', '电力、热力、燃气及水生产和供应业', '電力、熱力、燃氣及水生產和供應業'),
    ('construction', '建筑业', '建築業'), ('wholesale', '批发和零售业', '批發和零售業'),
    ('transport', '交通运输、仓储和邮政业', '交通運輸、倉儲和郵政業'), ('accommodation', '住宿和餐饮业', '住宿和餐飲業'),
    ('information', '信息传输、软件和信息技术服务业', '資訊傳輸、軟件和資訊技術服務業'), ('finance', '金融业', '金融業'),
    ('real-estate', '房地产业', '房地產業'), ('business', '租赁和商务服务业', '租賃和商務服務業'),
    ('scientific', '科学研究和技术服务业', '科學研究和技術服務業'), ('environment', '水利、环境和公共设施管理业', '水利、環境和公共設施管理業'),
    ('personal-services', '居民服务、修理和其他服务业', '居民服務、修理和其他服務業'), ('education', '教育', '教育'),
    ('health', '卫生和社会工作', '衛生和社會工作'), ('culture', '文化、体育和娱乐业', '文化、體育和娛樂業'),
    ('public-administration', '公共管理、社会保障和社会组织', '公共管理、社會保障和社會組織'),
]


def official(url):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'www.stats.gov.cn' or parsed.username or parsed.password or parsed.port not in (None, 443):
        raise ValueError('Source is not an official statistics bureau HTTPS URL')
    return url


def compact(s):
    return re.sub(r'\s+', '', s)


def number(s):
    s = compact(s)
    if not re.fullmatch(r'-?\d+(?:\.\d+)?', s):
        raise ValueError(f'Invalid official numeric value: {s!r}')
    return float(s) if '.' in s else int(s)


def fetch(url):
    parser = Bulletin()
    parser.feed(fetch_html(official(url)))
    return parser.rows, compact(''.join(parser.chunks))


def discover():
    found = {key: {} for key in SEEDS}
    failures = []
    def page(number):
        url = INDEX if number == 0 else f'{INDEX}index_{number}.html'
        parser = Index()
        parser.feed(fetch_html(url))
        if not parser.links:
            raise ValueError('Empty official release index')
        return parser.links
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(page, i): i for i in range(16)}
        for future in as_completed(futures):
            try:
                for title, href in future.result():
                    title = compact(title)
                    patterns = (
                        ('final', r'国家统计局关于(\d{4})年国内生产总值最终核实的公告'),
                        ('preliminary', r'(\d{4})年四季度和全年国内生产总值初步核算结果'),
                        ('wages', r'(\d{4})年城镇单位就业人员年平均工资情况'),
                    )
                    for key, pattern in patterns:
                        match = re.fullmatch(pattern, title)
                        if match:
                            year = int(match.group(1))
                            url = official(urljoin(INDEX, href))
                            if year in found[key] and found[key][year] != url:
                                raise ValueError(f'Ambiguous {key} source for {year}')
                            found[key][year] = url
            except Exception as error:
                failures.append(f'index page {futures[future]}: {error}')
    return found, failures


def unique_row(rows, name, length):
    candidates = {tuple(row) for row in rows if len(row) == length and compact(row[0]).lstrip('#') == name}
    if len(candidates) != 1:
        raise ValueError(f'Missing or conflicting official row: {name}')
    return next(iter(candidates))


def extract_gdp(year, url, status):
    rows, text = fetch(url)
    if status == '最終核實':
        if f'{year}年国内生产总值最终核实' not in text or f'{year}年GDP最终核实数' not in text:
            raise ValueError('GDP final title/year mismatch')
        headers = [i for i, row in enumerate(rows) if len(row) == 4 and compact(row[0]) == '行业' and '现价总量' in compact(row[1]) and '不变价增速' in compact(row[2]) and '产业结构' in compact(row[3])]
        total_column, growth_column, share_column, length = 1, 2, 3, 4
    else:
        if f'{year}年四季度和全年国内生产总值初步核算结果' not in text or f'{year}年四季度和全年GDP初步核算数据' not in text:
            raise ValueError('GDP preliminary title/year mismatch')
        headers = [i for i, row in enumerate(rows) if row == ['', '绝对额（亿元）', '比上年同期增长（%）'] and rows[i + 1] == ['四季度', '全年', '四季度', '全年']]
        total_column, growth_column, share_column, length = 2, 4, None, 5
    if not headers:
        raise ValueError('GDP table or units not found')
    segments = [rows[i + 1:i + 20] for i in headers]
    if any(segment != segments[0] for segment in segments[1:]):
        raise ValueError('Conflicting duplicate GDP tables')
    table = segments[0]
    total = number(unique_row(table, 'GDP', length)[total_column])
    if not 0 < total < 5_000_000:
        raise ValueError('GDP total outside bounds')
    items = []
    for id_, name, label in GDP:
        row = unique_row(table, name, length)
        value, growth = number(row[total_column]), number(row[growth_column])
        share = number(row[share_column]) if share_column else round(value * 100 / total, 2)
        if not 0 <= value <= total or not -100 < growth < 100 or not 0 <= share <= 100:
            raise ValueError(f'Invalid GDP industry value: {name}')
        items.append({'id': id_, 'label': label, 'value': value, 'growth': growth, 'share': share})
    return {'year': year, 'status': status, 'sourceUrl': url, 'total': total,
            'shareBasis': '官方表列' if status == '最終核實' else '按同年增加值除以 GDP 計算', 'industries': items}


def extract_wages(year, url):
    rows, text = fetch(url)
    if f'{year}年城镇单位就业人员年平均工资情况' not in text or f'{year}年城镇非私营单位分行业门类就业人员年平均工资及增速' not in text or f'{year}年城镇私营单位分行业门类就业人员年平均工资及增速' not in text:
        raise ValueError('Wage source title/year or table labels missing')
    heads = [i for i, row in enumerate(rows) if len(row) == 4 and compact(row[0]) == '行业' and row[1] == f'{year}年' and row[2] == f'{year-1}年' and compact(row[3]) in ('名义增长率', '增长速度')]
    tables = []
    for i in heads:
        if i == 0 or '单位：元，%' not in rows[i - 1]:
            raise ValueError('Wage table units missing')
        data = rows[i + 2:i + 21]
        if len(data) < 18 or any(len(row) != 4 for row in data[:18]):
            raise ValueError('Wage table rows missing')
        if data not in tables:
            tables.append(data)
    if len(tables) != 2:
        raise ValueError('Wage private and non-private tables missing or ambiguous')
    out = []
    for idx, current_year in enumerate((year, year - 1), start=1):
        groups = []
        for n, table in enumerate(tables):
            group = []
            for id_, name, label in WAGES[:19 if n == 0 else 18]:
                row = unique_row(table, name, 4)
                value = number(row[idx])
                if not 0 < value < 10_000_000:
                    raise ValueError('Wage outside bounds')
                group.append({'id': id_, 'label': label, 'value': value})
            groups.append(group)
        out.append({'year': current_year, 'reportYear': year, 'status': '官方表列', 'sourceUrl': url, 'nonPrivate': groups[0], 'private': groups[1]})
    return out


def yearbook_observations():
    data = json.loads(YEARBOOK.read_text(encoding='utf-8'))
    hashes = {}
    for prefix in ('value', 'growth'):
        url = official(data[prefix + 'Source'])
        with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as response:
            if response.status != 200 or urlparse(response.geturl()).hostname != 'www.stats.gov.cn' or urlparse(response.geturl()).scheme != 'https':
                raise ValueError('Unexpected yearbook image response')
            image = response.read(10_000_001)
            if len(image) > 10_000_000 or not image.startswith(b'\xff\xd8\xff'):
                raise ValueError('Invalid yearbook image')
            hashes[prefix] = hashlib.sha256(image).hexdigest()
    changed = any(hashes[prefix] != data[prefix + 'Sha256'] for prefix in hashes)
    value_ids = ('agriculture', 'mining', 'manufacturing', 'utilities', 'construction', 'wholesale', 'transport', 'accommodation', 'information', 'finance', 'real-estate', 'business', 'scientific', 'environment', 'personal-services', 'education', 'health', 'culture', 'public-administration')
    growth_ids = ('agriculture', 'industry', 'construction', 'wholesale', 'transport', 'accommodation', 'finance', 'real-estate')
    result = []
    for year in sorted(data['values']):
        values = data['values'][year]
        growth = data['growthIndices'][year]
        if len(values) != 20 or len(growth) != len(growth_ids):
            raise ValueError('Invalid manually transcribed yearbook dimensions')
        total = values[0]
        amounts = dict(zip(value_ids, values[1:]))
        amounts['industry'] = round(sum(amounts[k] for k in ('mining', 'manufacturing', 'utilities')), 1)
        amounts['other'] = round(sum(amounts[k] for k in ('scientific', 'environment', 'personal-services', 'education', 'health', 'culture', 'public-administration')), 1)
        rates = {key: round(index - 100, 1) for key, index in zip(growth_ids, growth)}
        industries = []
        for id_, _, label in GDP:
            value = amounts[id_]
            item = {'id': id_, 'label': label, 'value': value, 'growth': rates.get(id_), 'share': round(value * 100 / total, 2)}
            if id_ in ('industry', 'other'):
                item['valueBasis'] = '按年鑑表列分項相加，四捨五入可能有差異'
            industries.append(item)
        row = {'year': int(year), 'status': '2025年鑑修訂數字' if not changed else '年鑑來源有變，數字待核對',
               'sourceUrl': data['valueSource'], 'growthSourceUrl': data['growthSource'], 'total': total,
               'growthBasis': '按官方不變價指數（上年＝100）減 100 計算',
               'shareBasis': '按同年增加值除以 GDP 計算', 'industries': industries,
               'detailedIndustries': [{'id': id_, 'label': label, 'value': amounts[id_]}
                                      for id_, _, label in WAGES]}
        if changed:
            row['sourceReview'] = {'valueSha256': hashes['value'], 'growthSha256': hashes['growth']}
        result.append(row)
    return result


def load_snapshot():
    if not SNAPSHOT.exists():
        return {'checkedAt': dt.datetime.now(dt.timezone.utc).date().isoformat(), 'gdp': [], 'wages': []}
    data = SNAPSHOT.read_text(encoding='utf-8')
    if not data.startswith(PREFIX) or not data.rstrip().endswith(';'):
        raise ValueError('Invalid existing industry snapshot')
    data = json.loads(data[len(PREFIX):].rstrip()[:-1])
    if set(data) != {'checkedAt', 'gdp', 'wages'} or not isinstance(data['gdp'], list) or not isinstance(data['wages'], list):
        raise ValueError('Unexpected industry snapshot structure')
    return data


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--write', action='store_true')
    modes.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    old = load_snapshot()
    found, failures = discover()
    sources = {key: dict(value) for key, value in SEEDS.items()}
    for row in old['gdp']:
        if row['status'] in ('最終核實', '初步核算'):
            sources['final' if row['status'] == '最終核實' else 'preliminary'][row['year']] = official(row['sourceUrl'])
    for row in old['wages']:
        # The source may report the previous year as well as the current year.
        report_year = row.get('reportYear')
        if report_year is None:
            known = [year for year, url in SEEDS['wages'].items() if url == row['sourceUrl']]
            if len(known) != 1:
                raise ValueError('Cannot verify wage report year from its known source')
            report_year = known[0]
        if type(report_year) is not int or report_year not in (row['year'], row['year'] + 1):
            raise ValueError('Invalid wage report year')
        sources['wages'][report_year] = official(row['sourceUrl'])
    for key in sources:
        sources[key].update(found[key])
    gdp = {row['year']: row for row in old['gdp']}
    wages = {row['year']: row for row in old['wages']}
    try:
        for row in yearbook_observations():
            if row['year'] not in gdp or gdp[row['year']]['status'] in ('2025年鑑修訂數字', '年鑑來源有變，數字待核對'):
                gdp[row['year']] = row
        print('OK 2025 yearbook images')
    except Exception as error:
        failures.append(f'2025 yearbook images: {error}')
    for key in ('preliminary', 'final', 'wages'):
        for year, url in sorted(sources[key].items()):
            try:
                if year < 2016 or year >= dt.datetime.now(dt.timezone.utc).year:
                    raise ValueError('Source year outside supported window')
                if key == 'wages':
                    for row in extract_wages(year, url):
                        current = wages.get(row['year'])
                        if not current or row['reportYear'] >= current.get('reportYear', current['year']):
                            wages[row['year']] = row
                else:
                    row = extract_gdp(year, url, '最終核實' if key == 'final' else '初步核算')
                    current = gdp.get(year)
                    yearbook = current and current['status'] in ('2025年鑑修訂數字', '年鑑來源有變，數字待核對')
                    release = re.search(r'/t(\d{4})\d{4}_', url)
                    if yearbook:
                        if release and int(release.group(1)) < 2025:
                            continue
                        gdp[year] = {**current, 'pendingOfficialSource': url,
                                     'pendingReason': '新公告與年鑑版本的先後及修訂須人工核對，原數字未改'}
                        raise ValueError('New historical GDP publication needs manual vintage review before replacing the yearbook')
                    if key == 'final' or not current or current['status'] != '最終核實':
                        gdp[year] = row
                print(f'OK {key} {year}')
            except Exception as error:
                failures.append(f'{key} {year}: {error}')
    candidate = {'checkedAt': old['checkedAt'], 'gdp': [gdp[y] for y in sorted(gdp)[-10:]], 'wages': [wages[y] for y in sorted(wages)[-10:]]}
    if candidate != old:
        candidate['checkedAt'] = dt.datetime.now(dt.timezone.utc).date().isoformat()
        print('China industry candidate changed; review official sources and statistical definitions')
        if args.write:
            name = None
            try:
                with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=SNAPSHOT.parent, delete=False) as target:
                    name = target.name
                    target.write(PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n')
                os.replace(name, SNAPSHOT)
            finally:
                if name and os.path.exists(name):
                    os.unlink(name)
    else:
        print('China industry snapshot unchanged')
    if failures:
        for failure in failures:
            print(f'Official source failure: {failure}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'China industry refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
