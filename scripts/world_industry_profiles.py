"""Validate editorial profiles and render them into the local economy pages."""

from datetime import date
from html import escape
import json
import re
from urllib.parse import urlsplit


EU_COUNTRIES = frozenset('AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE'.split())
SOUTHEAST_ASIA = frozenset('BN KH ID LA MY MM PH SG TH TL VN'.split())
SPECIAL_PAGES = {
    'HKG': './industry.html#industry-list',
    'USA': './us-industry.html#industries',
    'CHN': './china-industry.html#industries',
    'JPN': './japan-industry.html#companies',
}
DETAIL_TITLES = {
    'operations': '產品與服務',
    'business-model': '客戶與營運方式',
    'local-role': '與當地的關係',
    'milestone': '發展里程碑',
    'evidence': '文件記錄與資料範圍',
}


def object_without_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate key: {key}')
        result[key] = value
    return result


def require_text(record, *fields):
    for field in fields:
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f'Missing or invalid text: {field}')


def check_source(source):
    require_text(source, 'label', 'url')
    url = source['url']
    parsed = urlsplit(url)
    if parsed.scheme not in {'http', 'https'} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError(f'Invalid public source URL: {url}')
    if any(character.isspace() or character in '<>"\\' for character in url):
        raise ValueError(f'Source URL must be encoded: {url}')


def check_sources(record):
    sources = record.get('sources')
    if not isinstance(sources, list) or not sources:
        raise ValueError('The introduction must cite an original source')
    for source in sources:
        check_source(source)


def check_description(record):
    require_text(record, 'name', 'summary')
    check_sources(record)


def check_case_details(case, seen_ids):
    require_text(case, 'id')
    case_id = case['id']
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', case_id) or case_id in seen_ids:
        raise ValueError(f'Invalid or duplicate company ID: {case_id}')
    seen_ids.add(case_id)

    details = case.get('details')
    if not isinstance(details, list) or not details:
        raise ValueError(f'Company case needs sourced details: {case_id}')
    for detail in details:
        require_text(detail, 'kind', 'text')
        if detail['kind'] not in DETAIL_TITLES:
            raise ValueError(f'Unknown company detail type: {detail["kind"]}')
        if 'period' in detail or detail['kind'] == 'milestone':
            require_text(detail, 'period')
        check_sources(detail)


def check_measure(record, *fields):
    require_text(record, 'label', 'value', 'unit', 'scope', *fields)
    if not re.fullmatch(r'-?[0-9]+(?:\.[0-9]+)?', record['value']):
        raise ValueError('Expected a decimal value with original precision')
    check_source(record['source'])


def check_profile(profile):
    industry = profile['industry']
    check_description(industry)
    if 'stat' in industry:
        check_measure(industry['stat'], 'period')
    cases = profile.get('cases', [])
    if not isinstance(cases, list) or len(cases) > 2:
        raise ValueError('Expected up to two cases')
    seen_ids = set()
    for case in cases:
        check_description(case)
        check_case_details(case, seen_ids)
        financials = case.get('financials', [])
        if not isinstance(financials, list) or len(financials) > 2:
            raise ValueError('Expected up to two financial measures')
        for row in financials:
            check_measure(row, 'fiscalEnd', 'status')
            if date.fromisoformat(row['fiscalEnd']).isoformat() != row['fiscalEnd']:
                raise ValueError('Expected a fiscal end date in YYYY-MM-DD format')
            if 'fiscalYear' in row:
                require_text(row, 'fiscalYear')
        if len({row['fiscalEnd'] for row in financials}) > 1:
            raise ValueError('Expected financial measures from a single fiscal year')


def read_profiles(directory):
    profiles = {}
    for path in sorted(directory.glob('*.json')):
        records = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=object_without_duplicate_keys)
        for code, profile in records.items():
            try:
                if not re.fullmatch(r'[A-Z0-9]{3}', code) or code in profiles:
                    raise ValueError('Invalid or repeated economy code')
                check_profile(profile)
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f'{path.name} ({code}): {error}') from error
            profiles[code] = profile
    return profiles


def source_link(source):
    return f'<a href="{escape(source["url"])}">{escape(source["label"])}</a>'


def source_list(sources):
    return '<p class="world-wdi-source">來源：' + ' · '.join(map(source_link, sources)) + '</p>'


def measure_value(row):
    value = row['value']
    sign = '-' if value.startswith('-') else ''
    integer, dot, decimal = value.removeprefix('-').partition('.')
    return f'{sign}{int(integer):,}{dot}{decimal} {escape(row["unit"])}'


def render_metrics(rows, financial=False):
    result = ['<dl class="world-profile-metrics">']
    for row in rows:
        if financial:
            year = f'{escape(row["fiscalYear"])} 財年 · ' if 'fiscalYear' in row else ''
            period = f'{year}財年截至 {escape(row["fiscalEnd"])} · {escape(row["status"])}'
        else:
            period = escape(row['period'])
        result.append(f'<dt>{escape(row["label"])}</dt>')
        result.append(f'<dd><strong>{measure_value(row)}</strong><br>'
                      f'<small>{period} · {escape(row["scope"])} · {source_link(row["source"])}</small></dd>')
    return ''.join(result) + '</dl>'


def related_page(economy):
    code = economy['code']
    iso2 = economy['iso2'].upper()
    if code in SPECIAL_PAGES:
        return SPECIAL_PAGES[code]
    if iso2 in EU_COUNTRIES:
        member = 'el' if iso2 == 'GR' else iso2.lower()
        return f'./eu-country-{member}.html#companies'
    if iso2 in SOUTHEAST_ASIA:
        return f'./southeast-asia-{iso2.lower()}.html#companies'
    return ''


def render_case(case, history=''):
    anchor = f'company-{escape(case["id"])}'
    name = escape(case['name'])
    lines = [f'<article class="state-card world-company-card" id="{anchor}" tabindex="-1">',
             f'<h3>{name}</h3>', f'<p>{escape(case["summary"])}</p>', source_list(case['sources'])]
    if case.get('financials'):
        lines.append(render_metrics(case['financials'], financial=True))
    else:
        lines.append('<p>未有可核實的全年財務數字。</p>')
    lines.extend([f'<a class="world-company-link" href="#{anchor}" aria-label="案例連結：{name}">案例連結</a>',
                  '<details class="world-company-details">', f'<summary aria-label="詳細介紹：{name}">詳細介紹</summary>'])
    for detail in case['details']:
        title = DETAIL_TITLES[detail['kind']]
        if 'period' in detail:
            title += f' · {escape(detail["period"])}'
        lines.extend([f'<h4>{title}</h4>', f'<p>{escape(detail["text"])}</p>', source_list(detail['sources'])])
    lines.append('</details>')
    if history:
        lines.append(history)
    lines.append('</article>')
    return lines


def render_profile(economy, profile, histories):
    industry = profile['industry']
    result = ['<section class="us-topic world-industry-profile" id="industry-profile">',
              '<h2>特色產業與企業</h2>',
              f'<h3>{escape(industry["name"])}</h3>',
              f'<p>{escape(industry["summary"])}</p>',
              source_list(industry['sources'])]
    if 'stat' in industry:
        result.append(render_metrics([industry['stat']]))
    cases = profile.get('cases', [])
    if cases:
        result.append('<div class="state-grid">')
        for case in cases:
            result.extend(render_case(case, histories.get(case['id'], '')))
        result.append('</div>')
        if any(case.get('financials') for case in cases):
            result.append('<p class="us-lead">企業數字採用各自報表的財年、貨幣及範圍。集團合併業績可涵蓋境內外業務，與上面的本地產業統計口徑不同。</p>')
    if href := related_page(economy):
        result.append(f'<p><a href="{href}">查看地區專頁的行業數據與企業案例</a></p>')
    result.append('</section>')
    return '\n    '.join(result)
