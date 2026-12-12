"""Refresh top origin and destination migrant stocks from UN DESA's official workbook."""

import argparse
from collections import defaultdict
from datetime import date
from io import BytesIO
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_development_sdg import request
from world_m49 import area_mapping
from world_snapshot import read_catalog, read_topic, write_topic


LANDING = 'https://www.un.org/development/desa/pd/content/international-migrant-stock/'
TOPIC = 'development-migrant-partners'
LINK = re.compile(r'(https://www\.un\.org/development/desa/pd/sites/[^"\s]+/undesa_pd_(\d{4})_ims_stock_by_sex_destination_and_origin\.xlsx)')


def workbook_url():
    html = request(LANDING).decode('utf-8')
    matches = sorted((int(year), url) for url, year in LINK.findall(html))
    if not matches or matches[-1][0] < 2024:
        raise ValueError('Official UN DESA destination and origin workbook link is unavailable')
    return matches[-1]


def download(url):
    with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}), timeout=90) as response:
        if urlsplit(response.url).hostname != 'www.un.org':
            raise ValueError('UN DESA workbook redirected to an unexpected host')
        payload = response.read(25 * 1024 * 1024 + 1)
    if not 1_000_000 < len(payload) <= 25 * 1024 * 1024:
        raise ValueError('UN DESA workbook size is outside the reviewed range')
    return payload


def build(payload, edition, url, codes):
    book = load_workbook(BytesIO(payload), read_only=True, data_only=True)
    sheet = book['Table 1']
    rows = sheet.iter_rows(values_only=True)
    heading = next(row for row in rows if row[0] == 'Index')
    if heading[4:7] != ('Location code of destination', 'Region, development group, country or area of origin', 'Location code of origin'):
        raise ValueError('UN DESA migration table columns changed')
    year_col = next((index for index, value in enumerate(heading[7:], 7) if value == edition), None)
    if year_col is None:
        raise ValueError('UN DESA workbook has no matching observation year')
    areas = area_mapping(codes)
    incoming, outgoing = defaultdict(list), defaultdict(list)
    count = 0
    for row in rows:
        destination = areas.get(str(row[4]))
        origin = areas.get(str(row[6]))
        if not destination or not origin or destination == origin:
            continue
        value = row[year_col]
        if type(value) is not int or value < 0:
            raise ValueError(f'Invalid UN DESA migrant stock: {destination}/{origin}')
        if value == 0:
            continue
        incoming[destination].append((origin, value))
        outgoing[origin].append((destination, value))
        count += 1
    if count < 8_000:
        raise ValueError('UN DESA bilateral migrant stock table is incomplete')
    def top_five(groups):
        return {code: [[partner, value] for partner, value in sorted(items, key=lambda item: (-item[1], item[0]))[:5]]
                for code, items in sorted(groups.items())}
    return {
        'databaseUpdatedAt': str(edition), 'source': url,
        'sourceOrganization': '聯合國經濟和社會事務部人口司（UN DESA）',
        'description': f'{edition} 年中在某地居住而出生於另一地的移民存量估計；不是該年遷移人數。來源部分國家以國籍代替出生地。只列首五個有數值的經濟體。',
        'incoming': top_five(incoming), 'outgoing': top_five(outgoing),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {entry['code'] for entry in read_catalog()['economies']}
    edition, url = workbook_url()
    previous = read_topic(TOPIC)
    if previous and int(previous['databaseUpdatedAt']) > edition:
        raise ValueError('UN DESA migrant stock edition regressed')
    candidate = build(download(url), edition, url, codes)
    old = {key: previous.get(key) for key in candidate}
    if previous:
        for direction in ('incoming', 'outgoing'):
            missing = set(previous.get(direction, {})) - set(candidate[direction])
            if missing:
                raise ValueError(f'UN DESA migrant stock coverage disappeared: {direction}/{sorted(missing)}')
    changed = old != candidate
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **candidate})
    print(f'UN DESA migrant stock {edition}: origins for {len(candidate["incoming"])} destinations, destinations for {len(candidate["outgoing"])} origins; changed={changed}')
    if changed:
        print('review: UN DESA 雙邊移民存量：首五個來源及目的地、有關修訂和口徑需人工核對。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'UN DESA migrant stock refresh failed, preserving snapshot: {error}')
