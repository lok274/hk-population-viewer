"""Refresh the World Bank's published governance scores and confidence intervals."""

import argparse
from datetime import date
from io import BytesIO
import json
import math
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from update_world_economies import CATALOG_PATH, CATALOG_PREFIX, DATA_DIR, DATA_PREFIX, WINDOW_YEARS, read_js


CATALOG_API = 'https://ddh-openapi.worldbank.org/resources?dataset_unique_id=0038026'
SOURCE = 'https://datacatalog.worldbank.org/search/dataset/0038026/worldwide-governance-indicators'
METHODOLOGY = 'https://www.worldbank.org/en/publication/worldwide-governance-indicators/documentation'
TARGET = DATA_DIR / 'development-wgi-governance.js'
EDITIONS = re.compile(r'WGI (\d{4}): Governance Estimates and Scores \((\d{4})-(\d{4})\) \(Excel\)')
COLUMNS = (
    'Economy (code)', 'Year', 'Governance dimension', 'Number of sources', 'Governance score (0-100)',
    'Lower threshold (90% conf. int. score)', 'Upper threshold (90% conf. int. score)',
)
DIMENSIONS = {
    'ge': (
        'government-effectiveness', '政府效能',
        '綜合反映受訪者及專家對公共服務、公務員體系、政策制定和執行的看法。',
        'Perceptions of the quality of public services and the civil service, the quality of policy formulation '
        'and implementation, and the credibility of the government’s commitment to its policies.',
    ),
    'rl': (
        'rule-of-law', '法治',
        '綜合反映受訪者及專家對遵守社會規則、合約執行、產權保障、警務和法院的看法。',
        'Perceptions of confidence in and compliance with the rules of society, including contract enforcement, '
        'property rights, the police, the courts, and the likelihood of crime and violence.',
    ),
    'va': (
        'voice-and-accountability', '公民發聲與問責',
        '綜合反映受訪者及專家對公民選擇政府、表達意見、結社及傳媒自由的看法。',
        'Perceptions of the extent to which citizens can participate in selecting their government, along with '
        'freedom of expression, freedom of association, and a free media.',
    ),
}


def download(url, limit):
    request = Request(url, headers={
        'User-Agent': 'Global-Economy-Statistics-Viewer/1.0', 'Accept': '*/*',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=60) as response:
                actual = urlsplit(response.url)
                requested = urlsplit(url)
                if actual.scheme != 'https' or actual.hostname != requested.hostname:
                    raise ValueError('Unexpected WGI download redirect')
                payload = response.read(limit + 1)
            if not 0 < len(payload) <= limit:
                raise ValueError('Empty or oversized WGI download')
            return payload
        except HTTPError as error:
            if attempt == 2 or (error.code != 429 and error.code < 500):
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def latest_release():
    metadata = json.loads(download(CATALOG_API, 2_000_000))
    if not isinstance(metadata, dict) or not isinstance(metadata.get('data'), list):
        raise ValueError('Unexpected WGI Data Catalog response')
    entries = metadata['data']
    if len(entries) != metadata.get('count'):
        raise ValueError('Incomplete WGI Data Catalog resource list')
    matches = []
    for resource in entries:
        title = EDITIONS.fullmatch(resource.get('name') or '')
        if not title:
            continue
        edition, first, last = map(int, title.groups())
        distribution = resource.get('distribution') or {}
        resource_id = resource.get('resource_unique_id') or ''
        url = distribution.get('url') or ''
        parsed = urlsplit(url)
        if (not re.fullmatch(r'DR\d+', resource_id) or (resource.get('dataset') or {}).get('unique_id') != '0038026'
                or distribution.get('distribution_format') != 'xlsx' or parsed.scheme != 'https'
                or parsed.hostname != 'datacatalogfiles.worldbank.org'
                or not parsed.path.startswith(f'/ddh-published/0038026/{resource_id}/')
                or not parsed.path.endswith('.xlsx') or not first <= last < edition <= date.today().year):
            raise ValueError('Unexpected official WGI workbook metadata')
        released = date.fromisoformat(resource['last_updated_date'][:10])
        size = int(distribution['distribution_size'])
        if not 0 < size < 32_000_000:
            raise ValueError('Unexpected WGI workbook size')
        matches.append((edition, released, first, last, url, size))
    if not matches:
        raise ValueError('Could not find an official WGI scores workbook')
    edition = max(item[0] for item in matches)
    latest = [item for item in matches if item[0] == edition]
    if len(latest) != 1:
        raise ValueError(f'Ambiguous WGI {edition} workbook')
    return latest[0]


def parse_dimension(sheet, dimension, codes, first, last):
    header = next(sheet.values)
    if any(header.count(column) != 1 for column in COLUMNS):
        raise ValueError(f'{dimension}: unexpected WGI workbook columns')
    indices = [header.index(column) for column in COLUMNS]
    observed = {}
    for row in sheet.iter_rows(min_row=2, max_col=max(indices) + 1, values_only=True):
        if all(item is None for item in row):
            continue
        code, year, kind, count, score, low, high = (row[index] for index in indices)
        if (not isinstance(code, str) or not re.fullmatch(r'[A-Z0-9]{3}', code)
                or type(year) is not int or not first <= year <= last or kind != dimension):
            raise ValueError(f'{dimension}: invalid WGI code, period or dimension: {code}, {year}, {kind}')
        if code not in codes:
            continue
        if (type(count) is not int or count < 1
                or any(type(value) not in (int, float) or not math.isfinite(value) for value in (score, low, high))
                or not 0 <= low <= score <= high <= 100):
            raise ValueError(f'{dimension}: invalid WGI score or interval: {code}, {year}')
        points = observed.setdefault(code, {})
        if year in points:
            raise ValueError(f'{dimension}: duplicate WGI point: {code}, {year}')
        points[year] = (score, low, high, count)
    if not observed or max(max(points) for points in observed.values()) != last:
        raise ValueError(f'{dimension}: missing WGI latest year {last}')
    data = {}
    bounds = {}
    window = range(last - WINDOW_YEARS + 1, last + 1)
    for code, points in sorted(observed.items()):
        if not any(year in points for year in window):
            continue
        data[code] = []
        bounds[code] = {}
        for year in window:
            if year not in points:
                data[code].append([str(year), None, '', ''])
                continue
            score, low, high, count = points[year]
            data[code].append([str(year), score, '估算', f'世銀採用 {count} 個資料來源。'])
            bounds[code][str(year)] = [low, high]
    return data, bounds


def valid_points(series, codes, first=None):
    bounds = series.get('bounds') or {}
    return {
        (code, period): (amount, status, note, bounds[code][period])
        for code, rows in series.get('data', {}).items()
        if code in codes
        for period, amount, status, note in rows
        if amount is not None and (first is None or int(period) >= first)
    }


def report_change(old, current, codes):
    previous = valid_points(old, codes)
    received = valid_points(current, codes)
    newest = max(int(year) for _, year in received)
    if valid_points(old, codes, newest - WINDOW_YEARS + 1).keys() - received.keys():
        raise ValueError(f'{current["id"]}: previously published results disappeared')
    revised = sum(previous[key] != received[key] for key in previous.keys() & received.keys())
    former_last = max((year for _, year in previous), default='none')
    former_coverage = len({code for code, _ in previous})
    coverage = len({code for code, _ in received})
    print(f'review: {current["id"]} {current["databaseUpdatedAt"]} '
          f'latest={former_last}->{newest}; coverage={former_coverage}->{coverage}/{len(codes)}; '
          f'added={len(received.keys() - previous.keys())}; revised={revised}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated candidate snapshot.')
    args = parser.parse_args()
    old = read_js(TARGET, DATA_PREFIX)
    catalogue = read_js(CATALOG_PATH, CATALOG_PREFIX)
    codes = {item['code'] for item in catalogue['economies']}
    edition, release_date, first, last, workbook_url, expected_size = latest_release()
    workbook = download(workbook_url, expected_size)
    if len(workbook) != expected_size:
        raise ValueError('Incomplete WGI workbook')
    version = f'WGI {edition} ({release_date})'
    snapshot = {'databaseUpdatedAt': version, 'series': {}}
    book = load_workbook(BytesIO(workbook), read_only=True, data_only=True)
    try:
        for dimension, (key, label, description, definition) in DIMENSIONS.items():
            data, bounds = parse_dimension(book[dimension], dimension, codes, first, last)
            series = {
                'id': key, 'topic': 'governance', 'label': label, 'unit': '分（0–100）',
                'description': description, 'indicator': dimension.upper(), 'frequency': 'A',
                'source': SOURCE, 'sourceDownload': workbook_url, 'methodology': METHODOLOGY,
                'sourceOrganization': '世界銀行 WGI', 'sourceNote': definition, 'databaseUpdatedAt': version,
                'data': data, 'bounds': bounds,
            }
            report_change(old.get('series', {}).get(key, {}), series, codes)
            snapshot['series'][key] = series
    finally:
        book.close()
    if args.write and old != snapshot:
        content = json.dumps(snapshot, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        temporary = TARGET.with_suffix('.js.tmp')
        temporary.write_text(DATA_PREFIX + content + ';\n', encoding='utf-8')
        temporary.replace(TARGET)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, InvalidFileException) as error:
        sys.exit(f'WGI refresh failed; previous snapshot retained: {error}')
