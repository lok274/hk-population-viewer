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


def chart_card(label, unit, rows, note=''):
    title = f'{label}（{unit}）'
    notes = f'<p>{escape(note)}</p>' if note else ''
    return (
        f'<article class="state-card" data-world-trend="{escape(title)}"><h4>{escape(title)}</h4>'
        f'{notes}<div data-world-trend-plot hidden></div>'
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
                                series.get('note', '')))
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
    return table('收入按年變動（按財年結束曆年）', ['企業', *map(str, latest_years)], rows)


def render_study(study):
    lines = [f'<section class="us-topic world-study" id="{study["id"]}"><h2>{escape(study["title"])}</h2>',
             f'<p>{escape(study["summary"])}</p>', '<h3>產業環節與企業</h3>', '<ol class="state-grid world-study-roles">']
    for company in study['companies']:
        name = escape(company['name'])
        link = f'<a href="{company_href(company)}">{name}五年走勢</a>'
        if company.get('standalone'):
            link = history(company)
        lines.append(
            f'<li class="state-card" id="company-{company["id"]}"><h4>{escape(company["role"])} · {name}</h4>'
            f'<p>{escape(company["description"])}</p>{source_list(company["sources"])}{link}</li>'
        )
    lines.append('</ol>')
    background = study['background']
    rows = [
        f'<tr data-year="{r["year"]}" data-value="{escape(r["value"])}"><th scope="row">{r["year"]}</th>'
        f'<td>{number(r["value"])}</td><td>{source_link(r["source"])}</td></tr>'
        for r in background['observations']
    ]
    lines.extend([
        '<h3>背景指標</h3>',
        chart_card(background['label'], background['unit'], table(background['label'], ['年份', '數值', '來源'], rows), background['scope']),
        '<h3>企業收入變動</h3>',
        '<p>以各公司原幣的收入計算。表內保留財年截至日。橫線表示年份或可比數值不足。</p>',
        comparison(study),
        '</section>',
    ])
    return '\n    '.join(lines)
