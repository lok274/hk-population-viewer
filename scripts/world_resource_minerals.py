"""Refresh country mine output and reserves from the USGS MCS commodity release."""

import argparse
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
from io import StringIO
import json
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from world_snapshot import read_catalog, read_topic, write_topic


BASE = 'https://www.sciencebase.gov/catalog/'
CENTER_ID = '5c8c03e4e4b0938824529f7d'
TOPIC = 'physical-mineral-resources'
EDITION_TITLE = re.compile(r'(?:U\.S\. Geological Survey )?Mineral Commodity Summaries (\d{4}) Data Release(?: \(ver\.[^()]+\))?')
ITEM_ID = re.compile(r'[a-f0-9]{24}')
NUMBER = re.compile(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?')
MINE_TABLE = 'World Mine Production and Reserves'
FIELDS = {'MCS chapter', 'Section', 'Country', 'Statistics', 'Statistics_detail', 'Unit', 'Year', 'Value', 'Notes', 'Other notes'}
ALIASES = {
    'Burma': 'MMR', 'Congo (Kinshasa)': 'COD', 'Egypt': 'EGY', 'Iran': 'IRN',
    'Korea, North': 'PRK', 'Korea, Republic of': 'KOR', 'Russia': 'RUS', 'Syria': 'SYR',
    'Turkey': 'TUR', 'Vietnam': 'VNM', 'World total': 'WLD',
}


@dataclass(frozen=True)
class Mineral:
    label: str
    chapter: str
    units: tuple[str, str]
    section: str = MINE_TABLE
    production: str = 'Mine production'
    reserves: str = 'Reserves'
    reserve_units: tuple[str, str] | None = None


MINERALS = {
    'copper': Mineral('銅', 'COPPER', ('thousand metric tons', '千公噸（含銅量）'),
                      section='World Mine and Refinery Production and Reserves'),
    'lithium': Mineral('鋰', 'LITHIUM', ('metric tons', '公噸（含鋰量）')),
    'cobalt': Mineral('鈷', 'COBALT', ('metric tons', '公噸（含鈷量）')),
    'nickel': Mineral('鎳', 'NICKEL', ('metric tons', '公噸（含鎳量）')),
    'rare-earths': Mineral('稀土', 'RARE EARTHS', ('metric tons', '公噸（稀土氧化物當量）')),
    'iron-ore': Mineral('鐵礦石', 'IRON ORE', ('thousand metric tons', '千公噸（可用礦石）'),
                        production='Mine production: Usable ore', reserves='Reserves (million metric tons): Crude ore',
                        reserve_units=('million metric tons', '百萬公噸（原礦）')),
    'graphite': Mineral('天然石墨', 'GRAPHITE (NATURAL)', ('metric tons', '公噸')),
    'bauxite': Mineral('鋁土礦', 'BAUXITE AND ALUMINA', ('thousand metric dry tons', '千公噸（乾重）'),
                       section='World Alumina Refinery and Bauxite Mine Production and Bauxite Reserves',
                       production='Bauxite, mine production', reserves='Bauxite reserves'),
    'gold': Mineral('黃金', 'GOLD', ('metric tons', '公噸（含金量）')),
    'phosphate-rock': Mineral('磷礦石', 'PHOSPHATE ROCK', ('thousand metric tons', '千公噸（可銷售磷礦石）')),
}


def download(url, limit):
    request = Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                target = urlsplit(response.url)
                if target.scheme != 'https' or target.hostname != 'www.sciencebase.gov':
                    raise ValueError('Unexpected USGS download redirect')
                content = response.read(limit + 1)
            if not 0 < len(content) <= limit:
                raise ValueError('Empty or oversized USGS response')
            return content
        except HTTPError as error:
            if attempt == 2 or (error.code < 500 and error.code != 429):
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def list_items(parent):
    query = urlencode({'format': 'json', 'parentId': parent, 'max': 100})
    listing = json.loads(download(BASE + 'items?' + query, 2_000_000))
    items = listing['items']
    if not isinstance(items, list) or not items or len(items) != listing['total']:
        raise ValueError('Incomplete USGS catalogue response')
    return items


def latest_release():
    releases = []
    for item in list_items(CENTER_ID):
        title = EDITION_TITLE.fullmatch(item['title'])
        if title:
            releases.append((int(title[1]), item['id']))
    if not releases:
        raise ValueError('USGS MCS release not found')
    edition = max(year for year, _ in releases)
    parents = [item for year, item in releases if year == edition]
    if len(parents) != 1 or not ITEM_ID.fullmatch(parents[0]) or edition > date.today().year:
        raise ValueError('Unexpected USGS MCS edition')
    parent = parents[0]
    title = f'Mineral Commodity Summaries {edition} Data Release - Commodity Salient U.S. and World Statistics'
    children = [item['id'] for item in list_items(parent) if item['title'] == title]
    if len(children) != 1 or not ITEM_ID.fullmatch(children[0]):
        raise ValueError(f'USGS MCS {edition} has no unique commodity release')
    child = children[0]
    source = BASE + 'item/' + child
    metadata = json.loads(download(source + '?format=json', 2_000_000))
    if metadata['id'] != child or metadata['parentId'] != parent or metadata['title'] != title:
        raise ValueError('USGS MCS commodity item identity changed')
    assets = [item for item in metadata['files'] if item['name'] == f'MCS{edition}_Commodities_Data.csv']
    if len(assets) != 1:
        raise ValueError('USGS MCS commodity CSV not found')
    asset = assets[0]
    url = asset['url']
    parsed = urlsplit(url)
    size = asset['size']
    checksum = asset['checksum']['value']
    if (parsed.scheme != 'https' or parsed.hostname != 'www.sciencebase.gov'
            or parsed.path != '/catalog/file/get/' + child or asset['contentType'] != 'text/csv'
            or type(size) is not int or not 0 < size <= 20_000_000
            or asset['checksum']['type'] != 'MD5' or not re.fullmatch(r'[0-9a-f]{29,32}', checksum)):
        raise ValueError('Unexpected USGS MCS commodity CSV metadata')
    uploaded = date.fromisoformat(asset['dateUploaded'][:10]).isoformat()
    payload = download(url, size)
    actual = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    if len(payload) != size or actual.lstrip('0') != checksum.lstrip('0'):
        raise ValueError('USGS MCS commodity download did not match metadata')
    return edition, f'USGS MCS {edition} · {uploaded} · {actual[:8]}', source, url, payload


def csv_rows(payload):
    try:
        contents = payload.decode('utf-8-sig')
    except UnicodeDecodeError:
        contents = payload.decode('cp1252')
    rows = csv.DictReader(StringIO(contents, newline=''), strict=True)
    fields = rows.fieldnames or []
    if len(fields) != len(set(fields)) or FIELDS - set(fields):
        raise ValueError('Unexpected USGS MCS commodity CSV fields')
    for row in rows:
        if None in row or any(row[field] is None for field in FIELDS):
            raise ValueError('Incomplete USGS MCS commodity CSV row')
        yield row


def parse_point(row):
    raw = row['Value'].strip()
    note = row['Notes'].strip()
    qualifiers = {'W': '保密', 'NA': '來源未提供', 's': '數量小，來源未單列數值', 'XX': '來源未能計算'}
    if raw in qualifiers:
        status = qualifiers[raw]
        return None, status, ' '.join(filter(None, (f'USGS 原表：{raw}（{status}）。', note)))
    if raw.startswith(('>', '<')) and NUMBER.fullmatch(raw[1:]):
        status = '只公布下限' if raw[0] == '>' else '只公布上限'
        return None, status, ' '.join(filter(None, (f'USGS 原表：{raw}（{status}）。', note)))
    if raw == '—':
        return 0, '來源列為零', ' '.join(filter(None, ('USGS 原表以「—」表示零。', note)))
    if not NUMBER.fullmatch(raw):
        raise ValueError(f'Unexpected USGS MCS value: {row["MCS chapter"]} {row["Country"]} {raw!r}')
    numeric = raw.replace(',', '')
    number = float(numeric) if '.' in numeric else int(numeric)
    status = '估算' if 'Estimated.' in note.split(' -- ') else '已公布'
    return number, status, note


def prepare_series(rows, edition, version, source, download_url, names):
    series = {}
    names = {**names, **ALIASES}
    for key, mineral in MINERALS.items():
        for kind, detail, units in (
            ('Production', mineral.production, mineral.units),
            ('Reserves', mineral.reserves, mineral.reserve_units or mineral.units),
        ):
            is_reserve = kind == 'Reserves'
            years = [str(edition - 1)] if is_reserve else [str(edition - 2), str(edition - 1)]
            notes = set()
            points = {}
            for row in rows:
                if (row['MCS chapter'] != mineral.chapter or row['Section'].rstrip(':') != mineral.section
                        or row['Statistics'] != kind or row['Statistics_detail'] not in (detail, detail + ': rounded', detail + ', rounded')):
                    continue
                country = row['Country']
                year = row['Year']
                if country == 'Other countries':
                    continue
                if row['Unit'] != units[0] or year not in years or country not in names:
                    raise ValueError(f'Unexpected USGS MCS figure scope: {mineral.chapter} {country} {year} {row["Unit"]}')
                code = names[country]
                point = (code, year)
                if point in points:
                    raise ValueError(f'Duplicate USGS MCS figure: {mineral.chapter} {kind} {code} {year}')
                value, status, note = parse_point(row)
                points[point] = [year, value, status, note]
                notes.add(row['Other notes'].strip())
            absent = [year for year in years if ('WLD', year) not in points]
            locations = sorted({code for code, _ in points})
            if absent or not any(value[1] is not None for (code, _), value in points.items() if code != 'WLD'):
                raise ValueError(f'Incomplete USGS MCS figures for {mineral.chapter} {kind}')
            block = 'reserve' if is_reserve else 'output'
            row_key = f'mineral-{key}-{block}'
            desc = ('USGS 評估在當時條件下可經濟開採的儲量。只列原表所載的項目。'
                    if is_reserve else '各地每年礦山開採產量。USGS 公布的世界總量可能有四捨五入或排除保密產量。')
            if key == 'iron-ore':
                desc += ' 儲量按原礦重量，產量按可用礦石重量。'
            series[row_key] = {
                'id': row_key, 'topic': 'resources', 'resourceGroup': '礦產',
                'label': mineral.label + ('儲量' if is_reserve else '礦山產量'),
                'unit': units[1], 'description': desc,
                'indicator': f'MCS {mineral.chapter} · {detail}', 'frequency': 'A',
                'source': source, 'sourceDownload': download_url,
                'methodology': f'https://pubs.usgs.gov/publication/mcs{edition}',
                'sourceOrganization': '美國地質調查局（USGS）',
                'sourceNote': ' '.join(filter(None, sorted(notes))), 'databaseUpdatedAt': version,
                'data': {code: [points.get((code, year), [year, None, '', '']) for year in years] for code in locations},
            }
            if is_reserve:
                series[row_key]['periodLabel'] = '儲量參考年'
    return {'databaseUpdatedAt': version, 'series': series}


def review_changes(previous, current, edition):
    prior_edition = re.match(r'USGS MCS (\d{4})', previous.get('databaseUpdatedAt', ''))
    if prior_edition and int(prior_edition[1]) > edition:
        raise ValueError('USGS MCS release moved backwards')
    for key, item in current['series'].items():
        old = previous.get('series', {}).get(key, {}).get('data', {})
        data = item['data']
        values = {(code, row[0]): row[1:] for code, rows in data.items() for row in rows if row[1] is not None}
        existing = {(code, row[0]): row[1:] for code, rows in old.items() for row in rows if row[1] is not None}
        missing = existing.keys() - values.keys()
        if prior_edition and int(prior_edition[1]) == edition:
            reported = {(code, row[0]) for code, rows in data.items() for row in rows if row[1] is not None or row[2]}
            if missing - reported:
                raise ValueError(f'{key}: previously published USGS MCS figures disappeared within the same edition')
        revised = sum(existing[point] != values[point] for point in existing.keys() & values.keys())
        coverage = len({code for code, _ in values if code != 'WLD'})
        years = sorted({year for _, year in values})
        print(f'review: USGS {key} {years[0]}–{years[-1]}; economies={coverage}; '
              f'added={len(values.keys() - existing.keys())}; revised={revised}; retired={len(missing)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated candidate snapshot.')
    args = parser.parse_args()
    catalogue = read_catalog()
    names = {item['name']: item['code'] for item in catalogue['economies']}
    previous = read_topic(TOPIC)
    edition, version, source, download_url, payload = latest_release()
    snapshot = prepare_series(list(csv_rows(payload)), edition, version, source, download_url, names)
    review_changes(previous, snapshot, edition)
    if args.write and snapshot != previous:
        write_topic(TOPIC, snapshot)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
        sys.exit(f'USGS MCS refresh failed; previous snapshot retained: {error}')
