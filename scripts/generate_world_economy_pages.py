"""Generate one static HTML entry point for each World Bank economy."""
import argparse
from html import escape
import json
from pathlib import Path
import re

from world_industry_profiles import read_profiles, render_profile

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'dist/world-economies-catalog.js'
TEMPLATE = ROOT / 'scripts/world-economy-template.html'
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


def render(template, economy, profile):
    return (template
            .replace('{{CODE}}', escape(economy['code'], quote=True))
            .replace('{{NAME}}', escape(economy['name'], quote=True))
            .replace('{{PROFILE_LINK}}', '<a href="#industry-profile">特色產業與企業</a>' if profile else '')
            .replace('{{PROFILE}}', render_profile(economy, profile) if profile else ''))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--require-profiles', action='store_true', help='Require one verified industry profile for every current economy')
    args = parser.parse_args()
    template = TEMPLATE.read_text(encoding='utf-8')
    if any(template.count(field) == 0 for field in ('{{CODE}}', '{{NAME}}', '{{PROFILE_LINK}}', '{{PROFILE}}')):
        raise ValueError('Economy page template is missing placeholders')
    if template.count('{{PROFILE_LINK}}') != 1 or template.count('{{PROFILE}}') != 1:
        raise ValueError('Economy page template has duplicate profile placeholders')
    economies = read_catalog()
    profiles = read_profiles(ROOT / 'scripts/world-industry-profiles')
    codes = {economy['code'] for economy in economies}
    missing = sorted(codes - profiles.keys())
    extra = sorted(profiles.keys() - codes)
    if extra:
        print(f'profiles_outside_catalogue={",".join(extra)}')
    print(f'profiles_missing={",".join(missing)}')
    if args.require_profiles and (missing or extra):
        parser.error('Profile dataset does not match the current economy catalogue')
    changed = []
    for economy in economies:
        path = ROOT / 'dist' / f"world-economy-{economy['code'].lower()}.html"
        content = render(template, economy, profiles.get(economy['code']))
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            changed.append(path)
            if args.write:
                path.write_text(content, encoding='utf-8')
    print(f'economies={len(economies)}; profiles={len(codes & profiles.keys())}; pages_changed={len(changed)}; written={bool(changed and args.write)}')


if __name__ == '__main__':
    main()
