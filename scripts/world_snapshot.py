"""Read and write the global catalogue and annual topic snapshots."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / 'dist/world-economies-catalog.js'
DATA_DIR = ROOT / 'dist/world-economy-data'
CATALOG_PREFIX = 'export const worldEconomyCatalog = '
DATA_PREFIX = 'export const worldEconomyTopics = '
WINDOW_YEARS = 10


def annual_window(latest):
    return range(latest - WINDOW_YEARS + 1, latest + 1)


def read_js(path, prefix):
    if not path.exists():
        return {}
    raw = path.read_text(encoding='utf-8').strip()
    if not raw.startswith(prefix) or not raw.endswith(';'):
        raise ValueError(f'Unexpected snapshot format: {path.name}')
    value = json.loads(raw[len(prefix):-1])
    if not isinstance(value, dict):
        raise ValueError(f'Invalid snapshot value: {path.name}')
    return value


def read_catalog():
    return read_js(CATALOG_PATH, CATALOG_PREFIX)


def read_topic(topic):
    return read_js(DATA_DIR / f'{topic}.js', DATA_PREFIX)


def write_catalog(snapshot):
    _write_js(CATALOG_PATH, CATALOG_PREFIX, snapshot, indent=2)


def write_topic(topic, snapshot):
    _write_js(DATA_DIR / f'{topic}.js', DATA_PREFIX, snapshot, separators=(',', ':'))


def _write_js(path, prefix, snapshot, **format_options):
    content = prefix + json.dumps(snapshot, ensure_ascii=False, allow_nan=False, **format_options) + ';\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, suffix='.tmp', delete=False) as file:
            temporary = Path(file.name)
            file.write(content)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
