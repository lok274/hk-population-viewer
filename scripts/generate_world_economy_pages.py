"""Generate one static HTML entry point for each World Bank economy."""
import argparse
from html import escape
import json
from pathlib import Path
import re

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


def render(template, economy):
    return (template
            .replace('{{CODE}}', escape(economy['code'], quote=True))
            .replace('{{NAME}}', escape(economy['name'], quote=True)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    template = TEMPLATE.read_text(encoding='utf-8')
    if '{{CODE}}' not in template or '{{NAME}}' not in template:
        raise ValueError('Economy page template is missing placeholders')
    changed = []
    for economy in read_catalog():
        path = ROOT / 'dist' / f"world-economy-{economy['code'].lower()}.html"
        content = render(template, economy)
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            changed.append(path)
            if args.write:
                path.write_text(content, encoding='utf-8')
    print(f'economies={len(read_catalog())}; pages_changed={len(changed)}; written={bool(changed and args.write)}')


if __name__ == '__main__':
    main()
