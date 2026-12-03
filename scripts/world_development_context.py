"""Read and render sourced development events and local cultural industries."""

from datetime import date
from html import escape
import json
import re

from world_industry_profiles import check_source, check_sources, object_without_duplicate_keys, require_text, source_link, source_list
from world_industry_studies import chart_card, number, table


def read_sections(directory, codes, validate):
    records = {}
    for path in sorted(directory.glob('*.json')):
        document = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=object_without_duplicate_keys)
        for code, record in document.items():
            try:
                if code not in codes or code in records:
                    raise ValueError('Invalid or repeated economy')
                validate(record)
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f'{path.name} ({code}): {error}') from error
            records[code] = record
    return records


def validate_events(events):
    if not isinstance(events, list) or not events:
        raise ValueError('Expected one or more sourced events')
    seen = set()
    for event in events:
        require_text(event, 'date', 'title', 'category', 'text', 'impact')
        period = event['date']
        if not re.fullmatch(r'20\d{2}(?:-\d{2}(?:-\d{2})?)?', period):
            raise ValueError('Expected event date ISO year, month or day')
        day = date.fromisoformat(period + {4: '-01-01', 7: '-01', 10: ''}[len(period)])
        if day.year < 2022:
            raise ValueError('Expected event from 2022 onward')
        identity = period, event['title']
        if identity in seen:
            raise ValueError('Repeated event')
        seen.add(identity)
        check_sources(event)


def validate_culture(record):
    require_text(record, 'title', 'text')
    check_sources(record)
    if not isinstance(record['cases'], list) or not record['cases']:
        raise ValueError('Expected at least one sourced cultural case')
    for case in record['cases']:
        require_text(case, 'name', 'text')
        check_sources(case)
    if not isinstance(record['series'], list):
        raise ValueError('Expected a list of cultural series')
    for series in record['series']:
        require_text(series, 'label', 'unit', 'scope')
        years = []
        for observation in series['observations']:
            require_text(observation, 'year', 'value', 'status')
            year, value = observation['year'], observation['value']
            if not re.fullmatch(r'\d{4}', year) or not re.fullmatch(r'-?\d+(?:\.\d+)?', value):
                raise ValueError('Expected a full year and exact reported decimal')
            check_source(observation['source'])
            if 'note' in observation:
                require_text(observation, 'note')
            if not isinstance(observation.get('breakBefore', False), bool):
                raise ValueError('Expected a boolean series break')
            years.append(year)
        if not years or sorted(set(years)) != years:
            raise ValueError('Expected distinct cultural observation years in ascending order')


def render_events(events):
    items = []
    for event in sorted(events, key=lambda item: item['date'], reverse=True):
        period = event['date']
        date_label = ''.join(f'{int(part)}{unit}' for part, unit in zip(period.split('-'), '年月日'))
        time = f'<time datetime="{period}">{date_label}</time>' if len(period) > 4 else date_label
        items.append(
            f'<li class="state-card"><p>{time} · {escape(event["category"])}</p>'
            f'<h3>{escape(event["title"])}</h3><p>{escape(event["text"])}</p>'
            f'<p><strong>發展影響</strong>　{escape(event["impact"])}</p>{source_list(event["sources"])}</li>'
        )
    return '\n    '.join([
        '<section class="us-topic world-context" id="major-events" tabindex="-1">',
        '<h2>近期重大事件與政策影響</h2>',
        '<p>從 2022 年起選取與這個經濟體發展相關的事件，說明政策、制度或外部衝擊如何影響當地。</p>',
        f'<ol class="state-grid world-study-roles world-events">{"".join(items)}</ol>',
        '</section>',
    ])


def render_culture(record):
    cases = [
        f'<article class="state-card"><h4>{escape(case["name"])}</h4><p>{escape(case["text"])}</p>{source_list(case["sources"])}</article>'
        for case in record['cases']
    ]
    cards = []
    for series in record['series']:
        observations = series['observations']
        headers = ['年份', '數值', '狀態']
        has_notes = any('note' in row for row in observations)
        if has_notes:
            headers.append('來源註腳')
        headers.append('來源')
        rows = []
        for row in observations:
            footnote = f'<td class="sea-footnote">{escape(row.get("note", "—"))}</td>' if has_notes else ''
            discontinuity = ' data-break="true"' if row.get('breakBefore') else ''
            rows.append(
                f'<tr data-year="{row["year"]}" data-value="{row["value"]}"{discontinuity}><th scope="row">{row["year"]}</th>'
                f'<td>{number(row["value"])}</td><td>{escape(row["status"])}</td>{footnote}<td>{source_link(row["source"])}</td></tr>'
            )
        unit = series['unit']
        label = f'{series["label"]}（{unit}）'
        latest = observations[-1]
        note = f'{latest["year"]} 年為 {number(latest["value"])} {unit}（{latest["status"]}）。{series["scope"]}'
        if latest.get('note'):
            note += f' 最新數值附原文註腳「{latest["note"]}」。'
        cards.append(chart_card(series['label'], unit,
                                table(label, headers, rows), note))
    series_panel = f'<h3>文化數據</h3><div class="state-grid">{"".join(cards)}</div>' if cards else ''
    return '\n    '.join([
        '<section class="us-topic world-context" id="culture-development" tabindex="-1">',
        '<h2>文化與創意產業</h2>',
        f'<h3>{escape(record["title"])}</h3>',
        f'<p>{escape(record["text"])}</p>',
        source_list(record['sources']),
        series_panel,
        '<h3>文化案例</h3>',
        f'<div class="state-grid">{"".join(cases)}</div>',
        '</section>',
    ])
