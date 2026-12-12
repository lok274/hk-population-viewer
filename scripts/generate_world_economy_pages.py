"""Generate one static HTML entry point for each World Bank economy."""
import argparse
from html import escape
import json
import re

from world_industry_profiles import read_profiles, render_profile
from world_geography_profiles import read_geography_profiles, render_geography
from world_industry_studies import history, read_studies, render_study
from world_development_context import read_sections, render_culture, render_events, validate_culture, validate_events
from world_snapshot import ROOT, read_catalog as read_catalog_snapshot

TEMPLATE = ROOT / 'scripts/world-economy-template.html'
STUDY_TEMPLATE = ROOT / 'scripts/world-industry-studies-template.html'
STUDY_PAGE = ROOT / 'dist/world-industry-studies.html'
HIGHLIGHTS = ROOT / 'dist/world-economy-highlights.js'
HIGHLIGHT_SERIES = (
    ('population', 'population', 'population'),
    ('economy', 'gdp-growth', 'economy'),
    ('prices', 'inflation', 'prices'),
    ('labour', 'unemployment', 'labour'),
)
SECTION_LINKS = {
    'GEOGRAPHY': ('geography-development', '地理與發展'),
    'PROFILE': ('industry-profile', '特色產業與企業'),
    'EVENTS': ('major-events', '發展事件選例'),
    'CULTURE': ('culture-development', '文化與創意產業'),
}


def read_catalog():
    economies = read_catalog_snapshot().get('economies')
    if not isinstance(economies, list) or len(economies) < 200:
        raise ValueError('Global economy catalogue is missing entries')
    seen = set()
    for row in economies:
        code = row.get('code', '')
        if not re.fullmatch(r'[A-Z0-9]{3}', code) or code in seen or not isinstance(row.get('name'), str):
            raise ValueError('Invalid or duplicate economy page code')
        seen.add(code)
    return economies


def render_highlights(economies):
    snapshots = {}
    for topic, _, _ in HIGHLIGHT_SERIES:
        path = ROOT / 'dist/world-economy-data' / f'{topic}.js'
        content = path.read_text(encoding='utf-8').strip()
        prefix = 'export const worldEconomyTopics = '
        if not content.startswith(prefix) or not content.endswith(';'):
            raise ValueError(f'Invalid WDI topic module: {topic}')
        snapshots[topic] = json.loads(content[len(prefix):-1])
    result = {}
    for economy in economies:
        code = economy['code']
        cards = []
        for topic, series_id, anchor in HIGHLIGHT_SERIES:
            snapshot = snapshots[topic]
            series = snapshot['series'][series_id]
            rows = series['data'].get(code)
            if not isinstance(rows, list):
                raise ValueError(f'Missing WDI highlight: {code}/{series_id}')
            cards.append({
                'label': series['label'], 'unit': series['unit'], 'topic': anchor,
                'source': series['source'], 'checkedAt': snapshot['checkedAt'],
                'rows': rows,
            })
        result[code] = cards
    return 'export const worldEconomyHighlights = ' + json.dumps(result, ensure_ascii=False, separators=(',', ':')) + ';\n'


def render(template, economy, profile, geography, histories, studies, events, culture):
    has_charts = bool(histories) or bool(culture and culture['series'])
    fields = {
        'CODE': escape(economy['code'], quote=True),
        'NAME': escape(economy['name'], quote=True),
        'GEOGRAPHY': render_geography(geography, studies) if geography else '',
        'PROFILE': render_profile(economy, profile, histories) if profile else '',
        'EVENTS': render_events(events) if events else '',
        'CULTURE': render_culture(culture) if culture else '',
        'HISTORY_STYLE': '\n  <link rel="stylesheet" href="./world-study-trends.css?v=20261212-point-labels">' if histories else '',
        'HISTORY_SCRIPT': '<script type="module" src="./world-industry-history.js?v=20261212-chart-values"></script>' if has_charts else '',
    }
    for section, (anchor, label) in SECTION_LINKS.items():
        fields[section + '_LINK'] = f'<a href="#{anchor}">{label}</a>' if fields[section] else ''
    page = re.sub(r'\{\{([A-Z_]+)\}\}', lambda token: fields.get(token[1], token[0]), template)
    if economy['code'] == 'LAO':
        page = page.replace('老撾', '寮國')
    if economy['code'] == 'KOR':
        focus_assets = ('  <link rel="stylesheet" href="./korea-focus.css?v=20261212">\n'
                        '  <script type="module" src="./korea-focus.js?v=20261212"></script>\n')
        page = page.replace('</head>', focus_assets + '</head>', 1)
    return re.sub(r'(?m)^[ \t]+$', '', page)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--require-profiles', action='store_true', help='Require one verified industry profile for every current economy')
    parser.add_argument('--require-geography', action='store_true', help='Require one sourced geography profile for every current economy')
    parser.add_argument('--require-events', action='store_true', help='Require one sourced development event for every current economy')
    parser.add_argument('--require-culture', action='store_true', help='Require one sourced cultural profile for every current economy')
    args = parser.parse_args()
    template = TEMPLATE.read_text(encoding='utf-8')
    if any(template.count(field) == 0 for field in ('{{CODE}}', '{{NAME}}')):
        raise ValueError('Economy page template is missing placeholders')
    tokens = ['{{' + name + suffix + '}}' for name in SECTION_LINKS for suffix in ('', '_LINK')]
    if any(template.count(token) != 1 for token in [*tokens, '{{HISTORY_SCRIPT}}', '{{HISTORY_STYLE}}']):
        raise ValueError('Economy page template must include each section placeholder once')
    economies = read_catalog()
    profiles = read_profiles(ROOT / 'scripts/world-industry-profiles')
    geographies = read_geography_profiles(ROOT / 'scripts/world-geography-profiles')
    codes = {economy['code'] for economy in economies}
    missing = sorted(codes - profiles.keys())
    extra = sorted(profiles.keys() - codes)
    if extra:
        print(f'profiles_outside_catalogue={",".join(extra)}')
    print(f'profiles_missing={",".join(missing)}')
    if args.require_profiles and (missing or extra):
        parser.error('Profile dataset does not match the current economy catalogue')
    missing_geography = sorted(codes - geographies.keys())
    extra_geography = sorted(geographies.keys() - codes)
    if extra_geography:
        print(f'geography_outside_catalogue={",".join(extra_geography)}')
    print(f'geography_missing={",".join(missing_geography)}')
    if args.require_geography and (missing_geography or extra_geography):
        parser.error('Geography dataset does not match the current economy catalogue')
    all_events = read_sections(ROOT / 'scripts/world-development-events', codes, validate_events)
    cultures = read_sections(ROOT / 'scripts/world-culture-profiles', codes, validate_culture)
    missing_events = sorted(codes - all_events.keys())
    print(f'events_missing={",".join(missing_events)}')
    if args.require_events and missing_events:
        parser.error('Event dataset does not cover the current economy catalogue')
    missing_culture = sorted(codes - cultures.keys())
    print(f'culture_missing={",".join(missing_culture)}')
    if args.require_culture and missing_culture:
        parser.error('Cultural profiles do not cover the current economy catalogue')
    studies = read_studies(ROOT / 'scripts/world-industry-studies', codes, profiles)
    histories = {}
    related_studies = {}
    for study in studies:
        for company in study['companies']:
            code = company['economy']
            if not company.get('standalone'):
                histories.setdefault(code, {})[company['id']] = history(company, study)
            related_studies.setdefault(code, {})[study['id']] = study
    changed = []
    highlights = render_highlights(economies)
    if not HIGHLIGHTS.exists() or HIGHLIGHTS.read_text(encoding='utf-8') != highlights:
        changed.append(HIGHLIGHTS)
        if args.write:
            HIGHLIGHTS.write_text(highlights, encoding='utf-8')
    for economy in economies:
        path = ROOT / 'dist' / f"world-economy-{economy['code'].lower()}.html"
        code = economy['code']
        content = render(template, economy, profiles.get(code), geographies.get(code),
                         histories.get(code, {}), related_studies.get(code, {}).values(),
                         all_events.get(code), cultures.get(code))
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            changed.append(path)
            if args.write:
                path.write_text(content, encoding='utf-8')
    if studies:
        study_template = STUDY_TEMPLATE.read_text(encoding='utf-8')
        nav = ''.join(f'<a href="#{s["id"]}">{escape(s["title"])}</a>' for s in studies)
        content = study_template.replace('{{STUDY_NAV}}', nav).replace('{{STUDIES}}', '\n    '.join(map(render_study, studies)))
        if not STUDY_PAGE.exists() or STUDY_PAGE.read_text(encoding='utf-8') != content:
            changed.append(STUDY_PAGE)
            if args.write:
                STUDY_PAGE.write_text(content, encoding='utf-8')
    print(f'economies={len(economies)}; profiles={len(codes & profiles.keys())}; events={len(all_events)}; cultures={len(cultures)}; pages_changed={len(changed)}; written={bool(changed and args.write)}')


if __name__ == '__main__':
    main()
