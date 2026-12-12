"""Validate documented industry studies and render static, source-linked tables."""

from datetime import date
from decimal import Decimal
from html import escape
import json
import re

from world_industry_profiles import check_source, check_sources, object_without_duplicate_keys, require_text, source_link, source_list


METRICS = {'revenue', 'operating-profit', 'research', 'fixed-asset-purchases', 'attributable-profit'}


def check_company(company):
    require_text(company, 'id', 'economy', 'name', 'unit', 'framework', 'scope', 'role', 'description')
    check_sources(company)
    observed_metrics = set()
    expected_years = None
    for series in company['series']:
        require_text(series, 'id', 'label')
        if series['id'] not in METRICS or series['id'] in observed_metrics:
            raise ValueError(f'Invalid or duplicate metric: {series["id"]}')
        observed_metrics.add(series['id'])
        observations = series['observations']
        years = []
        for row in observations:
            require_text(row, 'fiscalYear', 'fiscalEnd', 'status')
            end = date.fromisoformat(row['fiscalEnd'])
            if not re.fullmatch(r'\d{4}', row['fiscalYear']) or end.isoformat() != row['fiscalEnd']:
                raise ValueError('Expected fiscal year and ISO fiscal-end date')
            years.append((row['fiscalYear'], end))
            if row['value'] is not None:
                if not re.fullmatch(r'-?\d+(?:\.\d+)?', row['value']):
                    raise ValueError('Expected an exact reported decimal')
                check_source(row['source'])
            elif 'source' in row:
                check_source(row['source'])
        if len(years) != 5 or sorted({y for y, _ in years}) != [y for y, _ in years] or sorted({d for _, d in years}) != [d for _, d in years]:
            raise ValueError('Expected five distinct fiscal years in ascending order')
        if expected_years is not None and years != expected_years:
            raise ValueError('All company metrics must use the same fiscal window')
        expected_years = years
    if 'revenue' not in observed_metrics:
        raise ValueError('Each company needs a revenue history')


def read_studies(directory, catalogue_codes, profiles):
    studies = []
    company_ids = set()
    topic_ids = set()
    for path in sorted(directory.glob('*.json')):
        document = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=object_without_duplicate_keys)
        for study in document:
            require_text(study, 'id', 'title', 'summary')
            if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', study['id']) or study['id'] in topic_ids:
                raise ValueError(f'Invalid or repeated study: {study["id"]}')
            topic_ids.add(study['id'])
            background = study['background']
            require_text(background, 'label', 'unit', 'scope')
            years = []
            for row in background['observations']:
                require_text(row, 'year', 'value')
                if not re.fullmatch(r'\d{4}', row['year']) or not re.fullmatch(r'-?\d+(?:\.\d+)?', row['value']):
                    raise ValueError(f'{study["id"]}: invalid background observation')
                years.append(row['year'])
                check_source(row['source'])
            if len(years) != 5 or sorted(set(years)) != years:
                raise ValueError(f'{study["id"]}: expected five distinct background years')
            for company in study['companies']:
                check_company(company)
                code, case_id = company['economy'], company['id']
                pair = (code, case_id)
                if code not in catalogue_codes or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', case_id) or pair in company_ids:
                    raise ValueError(f'{study["id"]}: invalid or duplicate company {pair}')
                existing = any(case_id == case['id'] for case in profiles.get(code, {}).get('cases', []))
                if existing == bool(company.get('standalone')):
                    raise ValueError(f'{study["id"]}: company placement does not match profiles: {pair}')
                company_ids.add(pair)
            role_map = study['roleMap']
            groups = role_map['groups']
            if role_map['kind'] not in ('sequence', 'parallel') or not groups:
                raise ValueError(f'{study["id"]}: invalid role diagram')
            members = []
            for group in groups:
                require_text(group, 'label')
                if not group['companyIds']:
                    raise ValueError(f'{study["id"]}: empty role group')
                members.extend(group['companyIds'])
            if sorted(members) != sorted(company['id'] for company in study['companies']):
                raise ValueError(f'{study["id"]}: role groups must include each company exactly once')
            studies.append(study)
    return studies


def number(value):
    return '缺數' if value is None else f'{Decimal(value):,}'


def table(label, headers, rows):
    headings = ''.join(f'<th scope="col">{escape(item)}</th>' for item in headers)
    return (
        f'<div class="state-table sea-table world-study-table" role="region" aria-label="{escape(label)}" tabindex="0">'
        f'<table><caption>{escape(label)}</caption><thead><tr>{headings}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def trend_chart(title, observations):
    points = [(int(row.get('fiscalYear') or row['year']), row['value'], row.get('breakBefore'))
              for row in observations]
    values = [Decimal(value) for _, value, _ in points if value is not None]
    if not values:
        return f'<p class="study-trend-empty">{points[0][0]} 至 {points[-1][0]} 年均缺數。</p>'

    low, high = min(min(values), 0), max(max(values), 0)

    def height(value):
        return 99 - float((value - low) / (high - low or 1)) * 64

    guides = ['<line class="trend-guide" x2="100%" y1="35" y2="35"/>',
              '<line class="trend-guide" x2="100%" y1="99" y2="99"/>']
    if low < 0 < high:
        zero = height(0)
        guides.append(f'<line class="trend-zero" x2="100%" y1="{zero:.1f}" y2="{zero:.1f}"/>')
    segments, marks, labels, readings = [], [], [], []
    previous = None
    widest = max(len(number(value)) for _, value, _ in points)
    long_labels = widest >= 6
    for index, (year, value, discontinuity) in enumerate(points):
        x = f'{100 * index / (len(points) - 1):g}%'
        formatted = number(value)
        readings.append(f'{year} 年 {formatted}' + ('（統計斷點）' if discontinuity else ''))
        labels.append(f'<text class="trend-year" x="{x}" y="145">{year}</text>')
        if value is None:
            labels.append(f'<text class="trend-missing" x="{x}" y="119">缺數</text>')
            previous = None
            continue
        y = height(Decimal(value))
        if previous and year == previous[0] + 1 and not discontinuity:
            segments.append(f'<line class="trend-segment" x1="{previous[1]}" y1="{previous[2]:.1f}" '
                            f'x2="{x}" y2="{y:.1f}"/>')
        previous = (year, x, y)
        marks.append(f'<circle class="trend-dot" cx="{x}" cy="{y:.1f}" r="3.5"/>')
        baseline = y - 10
        if long_labels:
            # On narrow cards, alternate above and below the entire plot so adjacent values never share a row.
            upper = index % 2 == 0
            narrow_baseline = 18 if upper else 119
            line_end = narrow_baseline + (4 if upper else -13)
            labels.append(f'<g class="trend-callout"><line class="trend-leader" x1="{x}" y1="{y + (-4 if upper else 4):.1f}" '
                          f'x2="{x}" y2="{line_end}"/><text class="trend-value" x="{x}" y="{baseline:.1f}" '
                          f'style="--narrow-offset:{narrow_baseline - baseline:.1f}px">{formatted}</text></g>')
        else:
            labels.append(f'<text class="trend-value" x="{x}" y="{baseline:.1f}">{formatted}</text>')
    description = escape('；'.join([title, *readings]))
    chart_class = ' class="study-trend-long"' if long_labels else ''
    gutter = max(4, widest) / 2 + .5
    return (f'<div class="study-trend" style="--label-gutter:{gutter:g}ch">'
            f'<svg{chart_class} width="100%" height="152" role="img" aria-label="{description}">'
            + ''.join(guides + segments + marks + labels) + '</svg></div>')


def chart_card(label, unit, rows, note='', *, observations=None):
    title = f'{label}（{unit}）'
    notes = f'<p>{escape(note)}</p>' if note else ''
    chart = trend_chart(title, observations) if observations is not None else '<div data-world-trend-plot hidden></div>'
    dynamic = '' if observations is not None else f' data-world-trend="{escape(title)}"'
    return (
        f'<article class="state-card"{dynamic}><h4>{escape(title)}</h4>{notes}{chart}'
        f'<details class="world-study-disclosure"><summary>數據表與來源 · {escape(label)}</summary>{rows}</details></article>'
    )


def history(company, study=None):
    cards = []
    for series in company['series']:
        rows = []
        for row in series['observations']:
            year, value = row['fiscalYear'], row['value']
            chart_value = '' if value is None else escape(value)
            series_break = 'true' if row.get('breakBefore') else 'false'
            source = source_link(row['source']) if 'source' in row else '—'
            rows.append(
                f'<tr data-year="{year}" data-value="{chart_value}" data-break="{series_break}"><th scope="row">{year}</th>'
                f'<td>{row["fiscalEnd"]}</td><td>{number(value)}</td><td>{escape(row["status"])}</td><td>{source}</td></tr>'
            )
        label = f'{series["label"]}（{company["unit"]}）'
        cards.append(chart_card(series['label'], company['unit'],
                                table(label, ['財年', '財年截至', '數值', '狀態', '來源'], rows),
                                series.get('note', ''), observations=series['observations']))
    notes = f'<p>{escape(company["note"])}</p>' if company.get('note') else ''
    link = f'<p><a href="./world-industry-studies.html#{study["id"]}">{escape(study["title"])}專題與比較</a></p>' if study else ''
    return (
        f'<details class="world-study-disclosure world-study-history" id="history-{company["id"]}">'
        f'<summary>五年走勢 · {escape(company["name"])}</summary>'
        f'<p>{escape(company["scope"])} · {escape(company["framework"])}</p>{notes}{link}'
        f'<div class="state-grid">{"".join(cards)}</div></details>'
    )


def company_href(company, local_study=False):
    if company.get('standalone'):
        return ('' if local_study else './world-industry-studies.html') + '#company-' + company['id']
    return f'./world-economy-{company["economy"].lower()}.html#history-{company["id"]}'


def revenue_chart(readings, years):
    magnitudes = (
        abs(change)
        for _, values in readings
        for year, (_, change) in values.items()
        if year in years and change is not None
    )
    maximum = max(magnitudes, default=0)
    charts = []
    for company, values in readings:
        bars = []
        for year in years:
            row, change = values.get(year, (None, None))
            period = str(year)
            if row:
                end = escape(row['fiscalEnd'])
                period = f'<time datetime="{end}">{end}</time>'

            mark = ''
            label = '缺數'
            if change == 0:
                mark = '<i class="revenue-zero"></i>'
                label = '0.0%'
            elif change is not None:
                side = 'positive' if change > 0 else 'negative'
                width = abs(change) * 50 / maximum
                mark = f'<i class="revenue-{side}" style="width:{width:.4f}%"></i>'
                label = f'{change:+.1f}%'

            bars.append(
                f'<li><span class="revenue-period">{period}</span>'
                f'<span class="revenue-track" aria-hidden="true">{mark}</span>'
                f'<span class="revenue-rate">{label}</span></li>'
            )
        charts.append(
            f'<figure><figcaption>{escape(company["name"])}</figcaption>'
            f'<ul role="list">{"".join(bars)}</ul></figure>'
        )
    return '<div class="study-revenue-charts">' + ''.join(charts) + '</div>'


def comparison(study):
    readings = []
    display_years = set()
    for company in study['companies']:
        revenue = next(series for series in company['series'] if series['id'] == 'revenue')
        years = {}
        previous = None
        for row in revenue['observations']:
            end = date.fromisoformat(row['fiscalEnd'])
            change = None
            if (previous and not row.get('breakBefore') and row['value'] is not None and
                    previous['value'] is not None and Decimal(previous['value']) > 0 and
                    350 <= (end - date.fromisoformat(previous['fiscalEnd'])).days <= 380):
                change = (Decimal(row['value']) / Decimal(previous['value']) - 1) * 100
            years[end.year] = (row, change)
            display_years.add(end.year)
            previous = row
        readings.append((company, years))
    latest_years = sorted(display_years)[-5:]
    rows = []
    for company, years in readings:
        cells = []
        for year in latest_years:
            row, change = years.get(year, (None, None))
            date_label = f'<small>{row["fiscalEnd"]}</small>' if row else ''
            change_label = f'{change:+.1f}%' if change is not None and change != 0 else '0.0%' if change == 0 else '—'
            cells.append(f'<td>{change_label}{date_label}</td>')
        rows.append(
            f'<tr><th scope="row"><a href="{company_href(company, local_study=True)}">{escape(company["name"])}</a></th>'
            + ''.join(cells) + '</tr>'
        )
    raw = table('收入按年變動（按財年結束曆年）', ['企業', *map(str, latest_years)], rows)
    return (revenue_chart(readings, latest_years) +
            '<details class="world-study-disclosure"><summary>完整比較表及財年截至日</summary>' + raw + '</details>')


def role_diagram(study):
    companies = {company['id']: company for company in study['companies']}
    kind = study['roleMap']['kind']
    tag = 'ol' if kind == 'sequence' else 'ul'
    caption = '產業環節與企業分工' if kind == 'sequence' else '企業業務分布'
    parts = [f'<figure class="role-map role-map-{kind}"><figcaption>{caption}</figcaption>',
             f'<{tag} class="role-groups">']
    for group in study['roleMap']['groups']:
        parts.append(f'<li class="role-group"><h3>{escape(group["label"])}</h3><ul class="role-firms">')
        for company_id in group['companyIds']:
            company = companies[company_id]
            name = escape(company['name'])
            href = '#history-' + company_id if company.get('standalone') else company_href(company)
            parts.append(
                f'<li id="company-{company_id}"><h4>{name}</h4><p class="firm-role">{escape(company["role"])}</p>'
                f'<details class="method-details"><summary>業務與來源</summary>'
                f'<p>{escape(company["description"])}</p>{source_list(company["sources"])}</details>'
                f'<a class="history-link" href="{href}" aria-label="{name}五年走勢">五年走勢</a></li>'
            )
        parts.append('</ul></li>')
    parts.append(f'</{tag}></figure>')
    return '\n'.join(parts)


def render_study(study):
    lines = [f'<section class="us-topic world-study" id="{study["id"]}"><h2>{escape(study["title"])}</h2>',
             role_diagram(study),
             f'<details class="method-details"><summary>產業背景與統計口徑</summary><p>{escape(study["summary"])}</p></details>']
    background = study['background']
    rows = [
        f'<tr data-year="{r["year"]}" data-value="{escape(r["value"])}"><th scope="row">{r["year"]}</th>'
        f'<td>{number(r["value"])}</td><td>{source_link(r["source"])}</td></tr>'
        for r in background['observations']
    ]
    lines.extend([
        '<h3>背景指標</h3>',
        chart_card(background['label'], background['unit'], table(background['label'], ['年份', '數值', '來源'], rows),
                   background['scope'], observations=background['observations']),
        '<details class="world-study-disclosure study-revenue-details"><summary>企業收入變動</summary>',
        '<p>按各公司原幣收入計算。以 0% 為中線，向右是增長，向左是跌幅。</p>',
        comparison(study),
        '</details>',
    ])
    standalone = [company for company in study['companies'] if company.get('standalone')]
    if standalone:
        lines.append('<h3>企業五年財務數據</h3>')
        lines.extend(history(company) for company in standalone)
    lines.append('</section>')
    return '\n    '.join(lines)
