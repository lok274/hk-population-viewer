"""Refresh mid-year usual and mobile residents from C&SD population announcements."""
import argparse
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / 'dist' / 'residents-snapshot.js'
PREFIX = 'export default '
DATA = 'https://www.censtatd.gov.hk/data/en/press_release/'
INDEX = DATA + 'press_release_series_92_index.json'
NUMBER = r'([\d][\d ,]*\d|\d)'


def get_json(url):
    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}), timeout=45) as response:
        return json.load(response)


def read_previous():
    if not DESTINATION.exists():
        return None
    content = DESTINATION.read_text(encoding='utf-8').strip()
    if not content.startswith(PREFIX) or not content.endswith(';'):
        raise ValueError('Unexpected residents snapshot')
    return json.loads(content[len(PREFIX):-1])


def required_match(pattern, body, label):
    matches = list(re.finditer(pattern, body, flags=re.IGNORECASE))
    if len(matches) != 1:
        raise ValueError(f'Unexpected population announcement text: {label}')
    return matches[0]


def number(value):
    digits = re.sub(r'[ ,]', '', value)
    if not digits.isdigit():
        raise ValueError('Invalid population figure')
    return int(digits) / 1000


def fetch(today):
    index = get_json(INDEX)
    if index['series']['92']['Series_Name'] != 'Population Figures':
        raise ValueError('Unexpected population announcement series')
    rows = {}
    entries = []
    for item in index['press_release']:
        title = item.get('title', '')
        match = re.fullmatch(r'(Mid-year|Year-end) population for (\d{4})', title, re.IGNORECASE)
        if item.get('status') == '2' and item.get('startTime', '')[:10] >= '2025-08-01' and not match:
            raise ValueError(f'Unrecognised population announcement title: {title}')
        if not match or int(match[2]) < 2025 or item.get('status') != '2':
            continue
        release_date = dt.date.fromisoformat(item['startTime'][:10])
        if release_date > today or item.get('Series_Code') != '92' or not str(item['PressReleaseID']).isdigit():
            raise ValueError('Unexpected publication date or identifier')
        entries.append((release_date, item, match[1].lower(), int(match[2])))
    for release_date, item, kind, year in sorted(entries, key=lambda entry: entry[0]):
        identifier = str(item['PressReleaseID'])
        release = get_json(DATA + f'press_release_{identifier}.json')
        if release['Series_Code'] != '92' or release['title'] != item['title'] or release['startTime'][:10] != release_date.isoformat():
            raise ValueError(f'Unexpected announcement metadata: {identifier}')
        body = ' '.join(re.sub(r'<[^>]*>', ' ', html.unescape(release['body'])).split())
        if kind == 'mid-year':
            total = required_match(r'provisional estimate of the Hong Kong population was ' + NUMBER + rf' at mid-{year}\b', body, identifier)[1]
            match = required_match(rf'Among the total population at mid-{year}, ' + NUMBER + r' were Usual Residents and ' + NUMBER + r' were Mobile Residents\.', body, identifier)
            usual, mobile, state = match[1], match[2], '暫定估算'
        else:
            match = required_match(rf'The revised figure for the mid-year population for {year} was ' + NUMBER + r'\. The number of Usual Residents was revised to ' + NUMBER + r' and the number of Mobile Residents to ' + NUMBER + r'\.', body, identifier)
            total, usual, mobile, state = match[1], match[2], match[3], '人口公告經修訂'
        total, usual, mobile = number(total), number(usual), number(mobile)
        if total <= 0 or usual < 0 or mobile < 0 or abs(total - usual - mobile) > 0.15:
            raise ValueError(f'Invalid resident totals: {identifier}')
        if str(year) in rows and rows[str(year)]['status'] == '人口公告經修訂' and state != '人口公告經修訂':
            raise ValueError('A provisional estimate would replace a revision')
        source_title = f'政府統計處：{year} 年中人口公告' if kind == 'mid-year' else f'政府統計處：{year} 年終人口公告（{year} 年中修訂）'
        rows[str(year)] = {'usual': usual, 'mobile': mobile, 'baseTotal': total, 'status': state,
                           'releaseDate': release_date.isoformat(),
                           'source': {'title': source_title, 'url': f'https://www.censtatd.gov.hk/en/press_release_detail.html?id={identifier}'}}
    if not rows or sorted(rows) != [str(year) for year in range(2025, int(max(rows)) + 1)]:
        raise ValueError('Mid-year resident announcements are incomplete')
    return rows


def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument('--dry-run', action='store_true')
    actions.add_argument('--write', action='store_true')
    args = parser.parse_args()
    previous = read_previous()
    today = dt.datetime.now(dt.timezone.utc).date()
    rows = fetch(today)
    if previous:
        for year, old in previous['residents'].items():
            if year not in rows or rows[year]['releaseDate'] < old['releaseDate'] or (old['status'] == '人口公告經修訂' and rows[year]['status'] != old['status']):
                raise ValueError(f'Older or missing announcement: {year}')
    if previous and previous['residents'] == rows:
        print('Hong Kong resident announcements unchanged')
        return
    if args.write:
        text = PREFIX + json.dumps({'checkedAt': today.isoformat(), 'residents': rows}, ensure_ascii=False, indent=2) + ';\n'
        path = None
        try:
            with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=DESTINATION.parent, delete=False) as output:
                path = output.name
                output.write(text)
            os.replace(path, DESTINATION)
        finally:
            if path and os.path.exists(path):
                os.unlink(path)
        print('Hong Kong resident announcements validated and written')
    else:
        print('Hong Kong resident announcements validated; changes available')


if __name__ == '__main__':
    main()
