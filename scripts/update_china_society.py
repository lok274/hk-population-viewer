"""Read reviewable social indicators from the national annual bulletin.

Each group is independent; this program does not write the published snapshot.
"""
import argparse
import datetime as dt
import json
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from update_china_population_detail import Bulletin, Index, discover_annual, fetch_html


NUMBER = r'(\d+(?:\.\d+)?)'


def official_html(url, host):
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != host:
        raise ValueError('Unexpected official URL')
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as response:
        final = urlparse(response.geturl())
        if response.status != 200 or final.scheme != 'https' or final.hostname != host:
            raise ValueError('Unexpected official response')
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError('Official response too large')
        return data.decode(response.headers.get_content_charset() or 'utf-8')


def latest_link(index_url, title_pattern, host, min_year=2025):
    html = official_html(index_url, host)
    cdata = re.findall(r'<!\[CDATA\[(.*?)\]\]>', html, re.S)
    if cdata:
        html = ''.join(cdata)
    parser = Index()
    parser.feed(html)
    found = {}
    for title, href in parser.links:
        match = re.fullmatch(title_pattern, re.sub(r'\s+', '', title))
        if not match:
            continue
        year = int(match.group(1))
        url = urljoin(index_url, href)
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != host:
            raise ValueError('Unexpected announcement link')
        if year in found and found[year] != url:
            raise ValueError('Ambiguous announcement link')
        found[year] = url
    if not found:
        raise ValueError('No announcement in official index')
    year = max(found)
    if not min_year <= year < dt.datetime.now(dt.timezone.utc).year:
        raise ValueError('Unexpected announcement year')
    return year, found[year]


def text_of(html):
    parser = Bulletin()
    parser.feed(html)
    return re.sub(r'\[\d+\]', '', re.sub(r'\s+', '', ''.join(parser.chunks)))


def official_group(group, previous_url=None):
    if group == 'research-final':
        base = 'https://www.stats.gov.cn/sj/zxfb/'
        host = 'www.stats.gov.cn'
        found = []
        for page in range(7):
            index = base if page == 0 else f'{base}index_{page}.html'
            parser = Index()
            parser.feed(official_html(index, host))
            for title, href in parser.links:
                match = re.fullmatch(r'(\d{4})年全国科技经费投入统计公报', re.sub(r'\s+', '', title))
                if match:
                    year = int(match.group(1))
                    url = urljoin(index, href)
                    if urlparse(url).scheme != 'https' or urlparse(url).hostname != host:
                        raise ValueError('Unexpected research bulletin URL')
                    found.append((year, url))
            if found:
                break
        if not found:
            fallback = previous_url or 'https://www.stats.gov.cn/sj/zxfb/202610/t20261016_1965512.html'
            fallback_text = text_of(official_html(fallback, host))
            matches = {int(value) for value in re.findall(r'(\d{4})年全国科技经费投入统计公报', fallback_text)}
            if len(matches) != 1:
                raise ValueError('Previous research bulletin unavailable or ambiguous')
            found.append((matches.pop(), fallback))
        year = max(item[0] for item in found)
        urls = {url for candidate_year, url in found if candidate_year == year}
        if len(urls) != 1 or not 2025 <= year < dt.datetime.now(dt.timezone.utc).year:
            raise ValueError('Research bulletin link is ambiguous or outdated')
        url = urls.pop()
        text = text_of(official_html(url, host))
        if f'{year}年全国科技经费投入统计公报' not in text or '未包括香港特别行政区、澳门特别行政区和台湾省' not in text:
            raise ValueError('Research bulletin year or geography mismatch')
        fields = [
            ('rd-spending', r'全国共投入研究与试验发展（R&D）经费' + NUMBER + r'亿元', 500000),
            ('rd-gdp-share', r'研究与试验发展（R&D）经费投入强度（与国内生产总值之比）为' + NUMBER + r'%', 20),
            ('rd-basic', r'全国基础研究经费' + NUMBER + r'亿元', 500000),
            ('rd-applied', r'应用研究经费' + NUMBER + r'亿元', 500000),
            ('rd-experimental', r'试验发展经费' + NUMBER + r'亿元', 500000),
            ('rd-business', r'各类企业研究与试验发展（R&D）经费' + NUMBER + r'亿元', 500000),
            ('rd-government', r'政府属研究机构经费' + NUMBER + r'亿元', 500000),
            ('rd-universities', r'高等学校经费' + NUMBER + r'亿元', 500000),
        ]
    elif group == 'education-final':
        index = 'https://hudong.moe.gov.cn/jyb_sjzl/sjzl_fztjgb/'
        host = 'hudong.moe.gov.cn'
        year, url = latest_link(index, r'(\d{4})年全国教育事业发展统计公报', host)
        text = text_of(official_html(url, host))
        if f'{year}年全国教育事业发展统计公报' not in text or '未包括香港特别行政区、澳门特别行政区和台湾地区' not in text:
            raise ValueError('Education bulletin year or geography mismatch')
        fields = [
            ('compulsory-retention', r'九年义务教育巩固率' + NUMBER + r'%', 100),
            ('high-school-enrollment', r'高中阶段毛入学率' + NUMBER + r'%', 120),
            ('primary-students', r'全国小学阶段教育招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('junior-students', r'全国初中阶段教育招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('senior-students', r'全国普通高中教育招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('tertiary-students', r'全国普通、职业本专科共有在校生' + NUMBER + r'万人', 50000),
            ('education-schools', r'全国共有各级各类学校' + NUMBER + r'万所', 1000),
            ('education-teachers', r'各级各类学历教育在校生\d+(?:\.\d+)?万人，专任教师' + NUMBER + r'万人', 10000),
            ('primary-schools', r'全国共有普通小学' + NUMBER + r'万所', 1000),
            ('junior-schools', r'全国共有初中' + NUMBER + r'万所', 1000),
            ('primary-teachers', r'全国共有小学阶段教育专任教师' + NUMBER + r'万人', 10000),
            ('junior-teachers', r'全国共有初中阶段教育专任教师' + NUMBER + r'万人', 10000),
            ('primary-pupil-teacher', r'全国共有小学阶段教育专任教师\d+(?:\.\d+)?万人，生师比' + NUMBER + r'[:：]1', 100),
            ('junior-pupil-teacher', r'全国共有初中阶段教育专任教师\d+(?:\.\d+)?万人，生师比' + NUMBER + r'[:：]1', 100),
        ]
    elif group == 'population-sample-final':
        host = 'www.stats.gov.cn'
        base = 'https://www.stats.gov.cn/sj/zxfb/'
        found = []
        for page in range(7):
            index = base if not page else f'{base}index_{page}.html'
            p = Index()
            p.feed(official_html(index, host))
            for title, href in p.links:
                match = re.fullmatch(r'(\d{4})年全国1%人口抽样调查主要数据公报', re.sub(r'\s+', '', title))
                if match:
                    candidate_url = urljoin(index, href)
                    if urlparse(candidate_url).scheme != 'https' or urlparse(candidate_url).hostname != host:
                        raise ValueError('Unexpected sample bulletin URL')
                    found.append((int(match.group(1)), candidate_url))
        if not found:
            fallback = previous_url or 'https://www.stats.gov.cn/sj/zxfb/202605/t20260522_1963788.html'
            fallback_text = text_of(official_html(fallback, host))
            matches = {int(value) for value in re.findall(r'(\d{4})年全国1%人口抽样调查主要数据公报', fallback_text)}
            if len(matches) != 1:
                raise ValueError('Previous population sample bulletin unavailable or ambiguous')
            found = [(matches.pop(), fallback)]
        year = max(item[0] for item in found)
        urls = {candidate_url for y, candidate_url in found if y == year}
        if len(urls) != 1 or not 2025 <= year < dt.datetime.now(dt.timezone.utc).year:
            raise ValueError('Population sample year or URL ambiguous')
        url = urls.pop()
        text = text_of(official_html(url, host))
        if f'{year}年全国1%人口抽样调查主要数据公报' not in text or f'{year}年11月1日零时' not in text:
            raise ValueError('Population sample title or reference date mismatch')
        fields = [
            ('sample-households', r'全国共有家庭户' + NUMBER + r'万户', 100000),
            ('sample-household-size', r'平均每个家庭户人口为' + NUMBER + r'人', 20),
            ('sample-university', r'具有大学（指大专及以上）文化程度的人口为' + NUMBER + r'万人', 200000),
            ('sample-high-school', r'具有高中（含中专）文化程度的人口为' + NUMBER + r'万人', 200000),
            ('sample-junior-school', r'具有初中文化程度的人口为' + NUMBER + r'万人', 200000),
            ('sample-primary-school', r'具有小学文化程度的人口为' + NUMBER + r'万人', 200000),
        ]
    elif group == 'education-finance-final':
        host = 'hudong.moe.gov.cn'
        index = 'https://hudong.moe.gov.cn/jyb_sjzl/sjzl_jfzxgg/'
        year, url = latest_link(index, r'(\d{4})年全国教育经费执行情况统计公告', host, min_year=2024)
        text = text_of(official_html(url, host))
        if f'{year}年全国教育经费执行情况统计公告' not in text or '不包括香港特别行政区、澳门特别行政区、台湾地区' not in text:
            raise ValueError('Education finance year or geography mismatch')
        fields = [
            ('education-expenditure', rf'{year}年全国一般公共预算教育经费（包括教育事业费，基建经费和教育费附加）为' + NUMBER + r'亿元', 100000),
            ('education-finance-total', r'国家财政性教育经费（主要包括[^）]+）为' + NUMBER + r'亿元', 100000),
        ]
    elif group == 'culture-final':
        host = 'zwgk.mct.gov.cn'
        index = 'https://zwgk.mct.gov.cn/zfxxgkml/447/465/index_3081.html'
        year, url = latest_link(index, r'中华人民共和国文化和旅游部(\d{4})年文化和旅游发展统计公报', host)
        text = text_of(official_html(url, host))
        if f'{year}年文化和旅游发展统计公报' not in text or '公共图书馆方面' not in text:
            raise ValueError('Culture bulletin year or scope mismatch')
        fields = [('library-loans', r'书刊文献外借' + NUMBER + r'亿册次', 1000)]
    elif group == 'migrant-final':
        host = 'www.stats.gov.cn'
        base = 'https://www.stats.gov.cn/sj/zxfb/'
        found = []
        for page in range(4):
            index = base if not page else f'{base}index_{page}.html'
            p = Index()
            p.feed(official_html(index, host))
            for title, href in p.links:
                match = re.fullmatch(r'(\d{4})年农民工监测调查报告', re.sub(r'\s+', '', title))
                if match:
                    candidate_url = urljoin(index, href)
                    if urlparse(candidate_url).scheme != 'https' or urlparse(candidate_url).hostname != host:
                        raise ValueError('Unexpected migrant survey URL')
                    found.append((int(match.group(1)), candidate_url))
        if not found:
            fallback = previous_url or 'https://www.stats.gov.cn/sj/zxfb/202604/t20260430_1963472.html'
            fallback_text = text_of(official_html(fallback, host))
            matches = {int(value) for value in re.findall(r'(\d{4})年农民工监测调查报告', fallback_text)}
            if len(matches) != 1:
                raise ValueError('Previous migrant survey unavailable or ambiguous')
            found = [(matches.pop(), fallback)]
        year = max(item[0] for item in found)
        urls = {candidate_url for candidate_year, candidate_url in found if candidate_year == year}
        if len(urls) != 1 or not 2025 <= year < dt.datetime.now(dt.timezone.utc).year:
            raise ValueError('Migrant survey year or URL ambiguous')
        url = urls.pop()
        text = text_of(official_html(url, host))
        if f'{year}年农民工监测调查报告' not in text or '进城农民工生活状况' not in text:
            raise ValueError('Migrant survey year or scope mismatch')
        fields = [
            ('migrant-housing-area', r'进城农民工人均居住面积为' + NUMBER + r'平方米', 1000),
            ('migrant-bathing', r'有洗澡设施的户数占比为' + NUMBER + r'%', 100),
            ('migrant-internet', r'能上网的户数占比为' + NUMBER + r'%', 100),
        ]
    elif group in {'insurance-final', 'insurance-detail-final'}:
        index = 'https://www.nhsa.gov.cn/col/col7/index.html'
        host = 'www.nhsa.gov.cn'
        year, url = latest_link(index, r'(\d{4})年全国医疗保障事业发展统计公报', host)
        text = text_of(official_html(url, host))
        if f'{year}年全国医疗保障事业发展统计公报' not in text:
            raise ValueError('Insurance bulletin year mismatch')
        fields = [('medical-insurance', rf'截至{year}年底，全国基本医疗保险（以下简称基本医保）参保' + NUMBER + r'万人', 200000)] if group == 'insurance-final' else [
            ('insurance-workers', rf'截至{year}年底，职工医保参保' + NUMBER + r'万人', 200000),
            ('insurance-residents', r'居民医保）参保' + NUMBER + r'万人', 200000),
            ('insurance-workers-hospital-pay', rf'{year}年职工医保住院费用目录内基金支付比例' + NUMBER + r'%', 100),
            ('insurance-residents-hospital-pay', rf'{year}年居民医保住院费用目录内基金支付比例' + NUMBER + r'%', 100),
            ('insurance-workers-hospital-cost', rf'{year}年职工医保参保人员次均住院费用为' + NUMBER + r'元', 1000000),
            ('insurance-residents-hospital-cost', rf'{year}年居民医保次均住院费用' + NUMBER + r'元', 1000000),
            ('longterm-care-insured', r'长期护理保险参保人数共' + NUMBER + r'万人', 200000),
            ('longterm-care-beneficiaries', r'待遇享受人数' + NUMBER + r'万人', 200000),
            ('medical-assistance-fund', rf'{year}年全国医疗救助总金额' + NUMBER + r'亿元', 1000000),
            ('medical-assistance-insured', r'医疗救助基金资助' + NUMBER + r'万人', 200000),
        ]
    else:
        raise ValueError('Unknown formal group')
    result = []
    for field, expression, upper in fields:
        row = {'id': field, 'value': number(text, expression, field, upper), 'period': str(year), 'status': '已公布', 'sourceUrl': url}
        if group == 'population-sample-final':
            row['status'] = '抽樣推算'
            row['description'] = f'{year}年11月1日零時的1%人口抽樣調查推算，並非年末數。'
            if field == 'sample-households':
                row['description'] += '家庭戶以家庭成員關係為主。'
        if field == 'medical-insurance':
            row['description'] = '年末參保人數，採國家醫療保障局發布的公報。'
        if field == 'rd-spending':
            row['description'] = '全年研發支出，採科技經費統計公報。'
        result.append(row)
    return result


def number(text, expression, field, upper):
    matches = {float(value) for value in re.findall(expression, text)}
    if len(matches) != 1:
        raise ValueError(f'{field}: missing or ambiguous official value')
    value = matches.pop()
    if not 0 < value <= upper:
        raise ValueError(f'{field}: outside plausible range')
    return value


def extract(group, year, url, html):
    parser = Bulletin()
    parser.feed(html)
    text = re.sub(r'\s+', '', ''.join(parser.chunks))
    if f'中华人民共和国{year}年国民经济和社会发展统计公报' not in text:
        raise ValueError('Bulletin title/year mismatch')
    if '本公报中数据均为初步统计数' not in text or '未包括香港特别行政区、澳门特别行政区和台湾省' not in text:
        raise ValueError('Bulletin status or geographical scope missing')
    # Strip numbered reference markers without removing actual figures.
    text = re.sub(r'\[\d+\]', '', text)
    fields = {
        'education': [
            ('compulsory-retention', r'九年义务教育巩固率为' + NUMBER + r'%', 100),
            ('high-school-enrollment', r'高中阶段毛入学率为' + NUMBER + r'%', 120),
            ('primary-students', r'小学招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('junior-students', r'初中招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('senior-students', r'普通高中招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('tertiary-students', r'普通、职业本专科招生\d+(?:\.\d+)?万人，在校生' + NUMBER + r'万人', 50000),
            ('years-schooling', r'16[—–-]59岁人口平均受教育年限为' + NUMBER + r'年', 30),
        ],
        'health': [
            ('doctors', r'执业医师和执业助理医师' + NUMBER + r'万人', 2000),
            ('nurses', r'注册护士' + NUMBER + r'万人', 2000),
            ('beds', r'医疗卫生机构床位' + NUMBER + r'万张', 5000),
            ('health-visits', r'全年总诊疗人次' + NUMBER + r'亿人次', 1000),
            ('medical-insurance', r'参加基本医疗保险人数' + NUMBER + r'万人', 200000),
        ],
        'environment': [
            ('pm25', r'细颗粒物（PM2\.5）年平均浓度' + NUMBER + r'微克/立方米', 500),
            ('air-quality', r'空气质量达标的城市占' + NUMBER + r'%', 100),
            ('water-quality', r'水质优良（Ⅰ～Ⅲ类）断面比例为' + NUMBER + r'%', 100),
            ('coal-share', r'煤炭消费量占能源消费总量比重为' + NUMBER + r'%', 100),
            ('clean-energy-share', r'天然气、水电、核电、风电、太阳能发电等清洁能源消费量占能源消费总量比重为' + NUMBER + r'%', 100),
            ('energy-total', r'全年能源消费总量' + NUMBER + r'亿吨标准煤', 1000),
        ],
        'technology': [
            ('rd-spending', r'全年研究与试验发展（R&D）经费支出' + NUMBER + r'亿元', 500000),
            ('rd-gdp-share', r'研究与试验发展（R&D）经费支出\d+(?:\.\d+)?亿元[^。]*?与国内生产总值之比为' + NUMBER + r'%', 20),
            ('valid-patents', r'截至年末，有效发明专利' + NUMBER + r'万件', 50000),
        ],
        'fiscal': [
            ('fiscal-revenue', r'全国一般公共预算收入' + NUMBER + r'亿元', 10000000),
            ('fiscal-expenditure', r'全国一般公共预算支出' + NUMBER + r'亿元', 10000000),
            ('gdp-per-capita', r'全年人均国内生产总值' + NUMBER + r'元', 1000000),
        ],
        'annual-price': [],
        'transport': [],
        'culture': [
            ('public-libraries', r'全国共有公共图书馆' + NUMBER + r'个', 100000),
            ('domestic-trips', r'全年国内出游' + NUMBER + r'亿人次', 1000),
        ],
        'development-detail': [
            ('pension-workers', r'参加城镇职工基本养老保险人数' + NUMBER + r'万人', 200000),
            ('pension-residents', r'参加城乡居民基本养老保险人数' + NUMBER + r'万人', 200000),
            ('unemployment-insurance', r'参加失业保险人数' + NUMBER + r'万人', 200000),
            ('migrant-income', r'全国农民工人均月收入' + NUMBER + r'元', 1000000),
            ('dibao-urban', r'全国共有' + NUMBER + r'万人享受城市最低生活保障', 200000),
            ('dibao-rural', r'万人享受城市最低生活保障，' + NUMBER + r'万人享受农村最低生活保障', 200000),
            ('hospital-public', r'在医院中有公立医院' + NUMBER + r'万个', 1000),
            ('hospital-private', r'公立医院\d+(?:\.\d+)?万个，民营医院' + NUMBER + r'万个', 1000),
            ('village-health-stations', r'村卫生室' + NUMBER + r'万个', 1000),
            ('fixed-broadband', r'固定互联网宽带接入用户' + NUMBER + r'万户', 1000000),
            ('base-stations-5g', r'5G基站' + NUMBER + r'万个', 100000),
            ('internet-national', r'互联网普及率为' + NUMBER + r'%[，,]其中农村地区互联网普及率', 100),
            ('internet-rural', r'其中农村地区互联网普及率为' + NUMBER + r'%', 100),
            ('fiscal-tax-revenue', r'其中税收收入' + NUMBER + r'亿元', 10000000),
            ('capacity-thermal', r'火电装机容量' + NUMBER + r'万千瓦', 10000000),
            ('capacity-hydro', r'水电装机容量' + NUMBER + r'万千瓦', 10000000),
            ('capacity-nuclear', r'核电装机容量' + NUMBER + r'万千瓦', 10000000),
            ('capacity-wind', r'风电装机容量' + NUMBER + r'万千瓦', 10000000),
            ('capacity-solar', r'太阳能发电装机容量' + NUMBER + r'万千瓦', 10000000),
        ],
        'development-prices': [],
    }
    result = []
    for field, expression, upper in fields[group]:
        value = number(text, expression, field, upper)
        row = {'id': field, 'value': value, 'period': str(year), 'status': '初步數字', 'sourceUrl': url}
        if field == 'energy-total':
            row['status'] = '初步核算'
        if field in ('rd-spending', 'rd-gdp-share'):
            row['description'] = '全年初步統計數，研發經費統計公報發布後可能修訂。' if field == 'rd-spending' else '研發支出與當年現價GDP的比例。'
        if field == 'medical-insurance':
            row['description'] = '年末參保人數；年度公報為初步數字。'
        result.append(row)
    if group == 'environment':
        cities = number(text, r'在监测的(\d+)个地级及以上城市中，细颗粒物（PM2\.5）年平均浓度', 'monitoring cities', 1000)
        compliance_cities = number(text, r'在监测的(\d+)个地级及以上城市中，空气质量达标的城市占', 'compliance cities', 1000)
        sections = number(text, r'(\d+)个国家地表水考核断面中，水质优良（Ⅰ～Ⅲ类）', 'water sections', 100000)
        by_id = {row['id']: row for row in result}
        by_id['pm25']['description'] = f'{int(cities)}個地級及以上監測城市的年平均濃度，不是每個城市皆相同。'
        by_id['air-quality']['description'] = f'{int(compliance_cities)}個受監測地級及以上城市，不是土地面積比例。'
        by_id['water-quality']['description'] = f'{int(sections)}個國家考核斷面中，水質達I–III類的比例。'
    if group == 'annual-price':
        if not re.search(rf'表\d+{year}年居民消费价格比上年涨跌幅度', text):
            raise ValueError('Annual CPI table title/year missing')
        values = {row[1] for row in parser.rows if len(row) == 4 and row[0] == '居民消费价格' and re.fullmatch(r'-?\d+(?:\.\d+)?', row[1])}
        if len(values) != 1 or not -100 < float(next(iter(values))) < 100:
            raise ValueError('Annual CPI table value missing or conflicting')
        result.append({'id': 'cpi-annual', 'value': float(values.pop()), 'period': str(year), 'status': '初步數字', 'sourceUrl': url})
    if group == 'development-prices':
        if not re.search(rf'表\d+{year}年居民消费价格比上年涨跌幅度', text):
            raise ValueError('Annual CPI category table missing')
        for key, label in [('cpi-food-annual', '食品烟酒'), ('cpi-clothing-annual', '衣着'),
                           ('cpi-housing-annual', '居住'), ('cpi-household-annual', '生活用品及服务'),
                           ('cpi-transport-annual', '交通通信'), ('cpi-education-annual', '教育文化娱乐'),
                           ('cpi-health-annual', '医疗保健'), ('cpi-other-annual', '其他用品及服务')]:
            def normalized(cell):
                return re.sub(r'\[\d+\]', '', re.sub(r'^其中：', '', cell))
            values = {row[1] for row in parser.rows if len(row) == 4 and normalized(row[0]) == label
                      and re.fullmatch(r'-?\d+(?:\.\d+)?', row[1])}
            if len(values) != 1 or not -100 < float(next(iter(values))) < 100:
                raise ValueError(f'Annual CPI category missing or conflicting: {label}')
            result.append({'id': key, 'value': float(values.pop()), 'period': str(year),
                           'status': '初步數字', 'sourceUrl': url})
    if group == 'transport':
        if not re.search(rf'表\d+{year}年各种运输方式完成旅客运输量及其增长速度', text):
            raise ValueError('Passenger transport table title/year missing')
        for key, label in (('rail-passengers', '铁路'), ('road-passengers', '公路'), ('water-passengers', '水路'), ('air-passengers', '民航')):
            values = {row[2] for row in parser.rows if len(row) >= 3 and row[0] == label and row[1] == '亿人次' and re.fullmatch(r'\d+(?:\.\d+)?', row[2])}
            if len(values) != 1 or not 0 < float(next(iter(values))) < 10000:
                raise ValueError(f'{key}: passenger row missing or conflicting')
            result.append({'id': key, 'value': float(values.pop()), 'period': str(year), 'status': '初步數字', 'sourceUrl': url})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json', action='store_true', required=True)
    parser.add_argument('--group', required=True, choices=['education', 'health', 'environment', 'technology', 'culture', 'fiscal', 'annual-price', 'transport', 'development-detail', 'development-prices', 'education-final', 'education-finance-final', 'population-sample-final', 'insurance-final', 'insurance-detail-final', 'migrant-final', 'research-final', 'culture-final'])
    parser.add_argument('--previous-url', help='Last reviewed official research bulletin URL, for index fallback')
    args = parser.parse_args()
    if args.group.endswith('-final'):
        print(json.dumps(official_group(args.group, args.previous_url), ensure_ascii=False))
        return
    year, url = discover_annual()
    print(json.dumps(extract(args.group, year, url, fetch_html(url)), ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'China social extraction failed: {error}', file=sys.stderr)
        sys.exit(1)
