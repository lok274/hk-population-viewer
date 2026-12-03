"""Generate one static HTML entry point for each World Bank economy."""
import argparse
from html import escape
import json
from pathlib import Path
import re

from world_industry_profiles import read_profiles, render_profile
from world_geography_profiles import read_geography_profiles, render_geography
from world_industry_studies import history, read_studies, render_study
from world_development_context import read_sections, render_culture, render_events, validate_culture, validate_events

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'dist/world-economies-catalog.js'
TEMPLATE = ROOT / 'scripts/world-economy-template.html'
STUDY_TEMPLATE = ROOT / 'scripts/world-industry-studies-template.html'
STUDY_PAGE = ROOT / 'dist/world-industry-studies.html'
PREFIX = 'export const worldEconomyCatalog = '


def read_catalog():
    raw = CATALOG.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Unexpected global economy catalogue format')
    obj = json.loads(raw[len(PREFIX):-1])
    economies = obj.get('economies')
    if not isinstance(economies, list) or len(economies) < 200:
        raise ValueError('Global economy catalogue is missing entries')
    seen = set()
    for row in economies:
        code = row.get('code', '')
        if not re.fullmatch(r'[A-Z0-9]{3}', code) or code in seen or not isinstance(row.get('name'), str):
            raise ValueError('Invalid or duplicate economy page code')
        seen.add(code)
    return economies


def render(template, economy, profile, geography, histories, studies, events, culture):
    has_charts = bool(histories) or bool(culture and culture['series'])
    page = (template
            .replace('{{CODE}}', escape(economy['code'], quote=True))
            .replace('{{NAME}}', escape(economy['name'], quote=True))
            .replace('{{GEOGRAPHY_LINK}}', '<a href="#geography-development">地理與發展</a>' if geography else '')
            .replace('{{GEOGRAPHY}}', render_geography(geography, studies) if geography else '')
            .replace('{{PROFILE_LINK}}', '<a href="#industry-profile">特色產業與企業</a>' if profile else '')
            .replace('{{PROFILE}}', render_profile(economy, profile, histories) if profile else '')
            .replace('{{EVENTS_LINK}}', '<a href="#major-events">近期事件與政策</a>' if events else '')
            .replace('{{EVENTS}}', render_events(events) if events else '')
            .replace('{{CULTURE_LINK}}', '<a href="#culture-development">文化與創意產業</a>' if culture else '')
            .replace('{{CULTURE}}', render_culture(culture) if culture else '')
            .replace('{{HISTORY_SCRIPT}}', '<script type="module" src="./world-industry-history.js?v=20261202"></script>' if has_charts else ''))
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
    sections = ('PROFILE', 'GEOGRAPHY', 'EVENTS', 'CULTURE')
    tokens = ['{{' + name + suffix + '}}' for name in sections for suffix in ('', '_LINK')]
    if any(template.count(token) != 1 for token in [*tokens, '{{HISTORY_SCRIPT}}']):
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
