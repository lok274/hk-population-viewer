"""Refresh national establishment survival rates from BLS BED Table 7."""

import argparse
from datetime import date
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from world_snapshot import read_topic, write_topic


SNAPSHOT = 'development-us-establishment-survival'
SOURCE = 'https://www.bls.gov/bdm/us_age_naics_00_table7.txt'
MIRROR = 'https://www.bls.gov/bed/us_age_naics_00_table7.txt'
METHOD = 'https://www.bls.gov/bdm/bdagefaq.htm'
TITLE = 'Table 7. Survival of private sector establishments by opening year'
FIRST_COHORT = 1994
HORIZONS = {1: '一年', 2: '兩年', 3: '三年', 5: '五年', 10: '十年'}
MISSING = {'_': '原表無數據（BLS _）', 'N': '未達披露標準（BLS N）'}
COUNT = re.compile(r'(?:\d{1,3}(?:,\d{3})*|\d+|[_N])')
DECIMAL = re.compile(r'(?:\d+\.\d|[_N])')
HEADINGS = (
    TITLE,
    'Total Private',
    'Surviving Total Employment Survival Rates Survival Rates of Average Employment',
    "Establishments of Survivors Since Birth Previous Year's of Survivors",
    'Survivors',
)


def download_table(url, *, allowed_urls=(SOURCE, MIRROR), request_pause=0):
    request = Request(url, headers={
        'User-Agent': 'Global-Economy-Statistics-Viewer/1.0',
        'Accept': 'text/plain, text/html;q=0.8',
    })
    for attempt in range(3):
        if request_pause:
            time.sleep(request_pause)
        try:
            with urlopen(request, timeout=30) as response:
                if response.geturl() not in allowed_urls or response.headers.get_content_type() != 'text/plain':
                    raise ValueError('Unexpected source URL or response type for BLS BED Table 7')
                data = response.read(250_001)
                if len(data) > 250_000:
                    raise ValueError('BLS BED Table 7 exceeded its expected size')
                return data
        except (URLError, TimeoutError) as error:
            if isinstance(error, HTTPError):
                if error.code not in (429, 500, 502, 503, 504) or (request_pause and error.code == 429):
                    raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def read_row(line):
    cells = line.split()
    if len(cells) != 7 or cells[0] != 'March' or not re.fullmatch(r'\d{4}', cells[1]):
        raise ValueError(f'Unexpected BLS BED observation: {line!r}')
    _, year, count, employment, since_birth, from_prior, average = cells
    if (not COUNT.fullmatch(count) or not COUNT.fullmatch(employment)
            or any(not DECIMAL.fullmatch(cell) for cell in (since_birth, from_prior, average))):
        raise ValueError(f'Unexpected BLS BED observation fields: {line!r}')
    value = None if since_birth in MISSING else float(since_birth)
    if value is not None and not 0 <= value <= 100:
        raise ValueError(f'BLS BED survival rate out of range: {value}')
    status = MISSING.get(since_birth, '')
    return int(year), (value, status)


def normalize_scope(value):
    return re.sub(r'[^a-z0-9]', '', value.casefold())


def read_table(raw, *, scope_headings=None):
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    parts = re.split(r'^[ \t]*Annual openings[ \t]*$', text, flags=re.MULTILINE)
    header = tuple(' '.join(line.split()) for line in parts[0].splitlines() if line.strip())
    if scope_headings is None:
        matches_header = header == HEADINGS
    else:
        matches_header = (
            header[:1] == HEADINGS[:1]
            and header[-3:] == HEADINGS[-3:]
            and tuple(map(normalize_scope, header[1:-3])) == tuple(map(normalize_scope, scope_headings))
        )
    if not matches_header or len(parts) == 1:
        raise ValueError(f'Unexpected BLS BED Table 7 title, scope or columns: {header[:6]!r}')
    blocks, last = parts[1:-1], parts[-1]
    last, note, footer = last.partition('NOTE:')
    if not note or any(marker not in footer for marker in ("'_'", "'N'", 'disclosure standards', 'not available')):
        raise ValueError('Missing BLS BED Table 7 definition of source flags')

    cohorts = {}
    for block in [*blocks, last]:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            raise ValueError('Empty BLS BED Table 7 cohort')
        opening = re.fullmatch(r'Year ended: March (\d{4})', lines[0])
        if not opening:
            raise ValueError(f'Unexpected BLS BED opening cohort: {lines[0]!r}')
        cohort = int(opening[1])
        if cohort in cohorts:
            raise ValueError(f'Duplicate BLS BED opening cohort: {cohort}')
        rows = dict(read_row(line) for line in lines[1:])
        if len(rows) != len(lines) - 1 or rows.get(cohort) != (100.0, ''):
            raise ValueError(f'Missing opening baseline or duplicate March observation for cohort {cohort}')
        cohorts[cohort] = rows

    latest = max(cohorts)
    if list(cohorts) != list(range(FIRST_COHORT, latest + 1)):
        raise ValueError('BLS BED opening cohorts are out of order or incomplete')
    for cohort, rows in cohorts.items():
        if list(rows) != list(range(cohort, latest + 1)):
            raise ValueError(f'Incomplete BLS BED observation years for opening cohort {cohort}')
    if not date.today().year - 1 <= latest <= date.today().year:
        raise ValueError(f'Stale or implausible BLS BED edition through March {latest}')
    return latest, cohorts


def fetch_official_table():
    failures = []
    for url in (SOURCE, MIRROR):
        try:
            table = read_table(download_table(url))
        except (OSError, ValueError) as error:
            failures.append(f'{url}: {error}')
            continue
        print(f'BLS BED Table 7 downloaded from {url}.')
        return table
    raise ValueError('No current BLS Table 7 download. ' + ' | '.join(failures))


def survival_rows(cohorts, age):
    latest = max(cohorts)
    rows = []
    for cohort in range(FIRST_COHORT, latest - age + 1):
        year = cohort + age
        value, status = cohorts[cohort][year]
        rows.append([str(year), value, status, f'開業批次為截至 {cohort} 年 3 月的 12 個月。'])
    return rows


def build_snapshot(latest, cohorts):
    version = f'{latest}-03'
    series = {}
    for age, time_label in HORIZONS.items():
        series_id = f'us-establishment-survival-{age}y'
        rows = survival_rows(cohorts, age)
        if not any(row[1] is not None for row in rows):
            raise ValueError(f'Missing all published observations for {series_id}')
        series[series_id] = {
            'id': series_id,
            'topic': 'development',
            'provider': 'BLS',
            'label': f'美國私營營業場所{time_label}存活率',
            'unit': '%',
            'description': f'在同一個截至 3 月的開業批次中，{time_label}後到 3 月仍有受僱人員的比例。'
                           '勞工統計局以場所首次有受僱人員計作開業。一間企業旗下的分店各自按場所計算。',
            'frequency': '年度',
            'periodLabel': '觀察年（3 月）',
            'indicator': f'BLS BED Table 7 · Survival Rates Since Birth · {age} year',
            'source': SOURCE,
            'methodology': METHOD,
            'sourceOrganization': '美國勞工統計局（U.S. Bureau of Labor Statistics）',
            'sourceNote': 'BLS BED Table 7, Total Private, Survival Rates Since Birth. '
                          'Annual opening cohorts and subsequent observations are measured in March.',
            'databaseUpdatedAt': version,
            'sourceVersionLabel': '原表最新觀察期',
            'data': {'USA': rows},
        }
    return {'databaseUpdatedAt': version, 'latestObservation': latest, 'series': series}


def review(snapshot, previous):
    if snapshot['latestObservation'] < previous.get('latestObservation', 0):
        raise ValueError('BLS BED source is older than the saved snapshot')
    for key, series in snapshot['series'].items():
        rows = series['data']['USA']
        previous_rows = previous.get('series', {}).get(key, {}).get('data', {}).get('USA', [])
        old = {row[0]: row for row in previous_rows}
        new = {row[0]: row for row in rows}
        if old.keys() - new.keys():
            raise ValueError(f'BLS BED history disappeared for {key}')
        added = new.keys() - old.keys()
        revised = [period for period, row in new.items() if period in old and row != old[period]]
        revisions = f' ({", ".join(revised)})' if revised else ''
        print(f'review: {key} March {rows[0][0]}–{rows[-1][0]}; '
              f'added={len(added)}; revised={len(revised)}{revisions}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-file', type=Path, help='Read a locally saved official BLS Table 7.')
    parser.add_argument('--write', action='store_true', help='Write the validated snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        table = read_table(args.source_file.read_bytes()) if args.source_file else fetch_official_table()
        snapshot = build_snapshot(*table)
        previous = read_topic(SNAPSHOT)
        review(snapshot, previous)
        if snapshot == previous:
            print('BLS BED establishment survival snapshot is up to date.')
        elif args.write:
            write_topic(SNAPSHOT, snapshot)
            print('Wrote validated BLS BED establishment survival snapshot.')
        else:
            print('BLS BED establishment survival snapshot has changes. Run with --write to save.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'BLS BED establishment survival: {error}\n')


if __name__ == '__main__':
    main()
