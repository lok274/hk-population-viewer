"""Use one checked UN M49 code table for a global refresh run."""

import argparse
from datetime import date
from html import unescape
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from world_snapshot import ROOT, read_catalog


SOURCE = 'https://unstats.un.org/unsd/methodology/m49/overview/'
CHECKED = ROOT / 'scripts' / 'world-m49-areas.json'
RUNTIME_ENV = 'WORLD_M49_SNAPSHOT'
EXCEPTIONS = {'CHI', 'XKX'}
ANCHORS = {'156': 'CHN', '344': 'HKG', '392': 'JPN', '840': 'USA'}
MAX_FALLBACK_DAYS = 180
CACHE_REVIEW_DAYS = 60


class StaleMappingError(ValueError):
    pass


def validate(snapshot, codes):
    if (not isinstance(snapshot, dict) or set(snapshot) != {'source', 'checkedAt', 'areas'}
            or snapshot['source'] != SOURCE or not isinstance(snapshot['areas'], dict)
            or not 240 <= len(snapshot['areas']) <= 300):
        raise ValueError('Reviewed UN M49 snapshot has an unexpected structure')
    try:
        checked = date.fromisoformat(snapshot['checkedAt'])
    except (TypeError, ValueError) as error:
        raise ValueError('Reviewed UN M49 check date is invalid') from error
    if checked > date.today():
        raise ValueError('Reviewed UN M49 check date is in the future')
    areas = snapshot['areas']
    if (any(not re.fullmatch(r'[1-9][0-9]{0,2}', key) or not re.fullmatch(r'[A-Z]{3}', value)
            for key, value in areas.items()) or len(set(areas.values())) != len(areas)):
        raise ValueError('Reviewed UN M49 country codes are invalid or duplicated')
    if any(areas.get(key) != value for key, value in ANCHORS.items()):
        raise ValueError('Reviewed UN M49 anchor identities changed')
    missing = set(codes) - set(areas.values()) - EXCEPTIONS
    if missing:
        raise ValueError('Economies need reviewed UN M49 codes: ' + ', '.join(sorted(missing)))
    return areas


def read_snapshot(path, codes):
    snapshot = json.loads(Path(path).read_text(encoding='utf-8'))
    validate(snapshot, codes)
    return snapshot


def used_mapping(areas, codes):
    return {area: iso for area, iso in areas.items() if iso in codes}


def parse_official(html, codes):
    table = re.search(r'<table\b[^>]*\bid\s*=\s*"downloadTableEN"[^>]*>(.*?)</table>', html, re.S | re.I)
    if not table:
        raise ValueError('Official UN M49 country table is unavailable')
    body = re.sub(r'<!--.*?-->', '', table.group(1), flags=re.S)
    areas = {}
    for record in re.findall(r'<tr\b[^>]*>(.*?)</tr>', body, flags=re.S | re.I):
        cells = [unescape(re.sub(r'<[^>]+>', '', cell)).strip()
                 for cell in re.findall(r'<td\b[^>]*>(.*?)</td>', record, flags=re.S | re.I)]
        if not cells or cells[9:12] == ['M49 Code', 'ISO-alpha2 Code', 'ISO-alpha3 Code']:
            continue
        if len(cells) < 12 or not re.fullmatch(r'[0-9]{3}', cells[9]) or not re.fullmatch(r'[A-Z]{3}', cells[11]):
            raise ValueError('Unexpected official UN M49 country row')
        key, value = str(int(cells[9])), cells[11]
        if key in areas or value in areas.values():
            raise ValueError(f'Duplicate official UN M49 country: {key}/{value}')
        areas[key] = value
    validate({'source': SOURCE, 'checkedAt': date.today().isoformat(), 'areas': areas}, codes)
    return areas


def download_official():
    last_error = None
    for attempt in range(2):
        try:
            request = Request(SOURCE, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'})
            with urlopen(request, timeout=25) as response:
                target = urlparse(response.geturl())
                if target.scheme != 'https' or target.hostname != 'unstats.un.org':
                    raise ValueError('Unexpected UN M49 redirect')
                content = response.read(2_000_001)
            if not 20_000 < len(content) <= 2_000_000:
                raise ValueError('Unexpected UN M49 response size')
            return content.decode('utf-8')
        except OSError as error:
            last_error = error
            if attempt == 0:
                time.sleep(2)
    raise OSError(f'UN M49 source unavailable: {last_error}')


def checked_mapping(codes):
    cached = read_snapshot(CHECKED, codes)
    try:
        official = parse_official(download_official(), codes)
    except OSError as error:
        age = (date.today() - date.fromisoformat(cached['checkedAt'])).days
        if age > MAX_FALLBACK_DAYS:
            raise StaleMappingError(f'UN M49 fallback is {age} days old; manual review required') from error
        print(f'::warning::UN M49 source unavailable; using checked {cached["checkedAt"]} map: {error}',
              file=sys.stderr)
        return cached, 'fallback'
    if used_mapping(official, codes) != used_mapping(cached['areas'], codes):
        raise ValueError('Official UN M49 identities used by this site changed; '
                         'review the checked map before updating')
    if official != cached['areas']:
        added = sorted(set(official) - set(cached['areas']), key=int)
        removed = sorted(set(cached['areas']) - set(official), key=int)
        changed = sorted((key for key in cached['areas'].keys() & official.keys()
                          if cached['areas'][key] != official[key]), key=int)
        print(f'::warning::UN M49 codes outside this site changed; review candidate '
              f'(added={added}, removed={removed}, remapped={changed})', file=sys.stderr)
    return {'source': SOURCE, 'checkedAt': date.today().isoformat(), 'areas': official}, 'fresh'


def area_mapping(codes):
    """Return only the reviewed M49-to-ISO mapping needed by this catalogue."""
    path = os.environ.get(RUNTIME_ENV)
    if path:
        snapshot = read_snapshot(path, codes)
        if used_mapping(snapshot['areas'], codes) != used_mapping(read_snapshot(CHECKED, codes)['areas'], codes):
            raise ValueError('Run-time UN M49 identities used by this site differ from the reviewed map')
    else:
        snapshot = checked_mapping(codes)[0]
    return used_mapping(snapshot['areas'], codes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true', required=True)
    parser.add_argument('--runtime-only', action='store_true',
                        help='Prepare only a run-time lookup; leave the reviewed repository cache to the global workflow')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    codes = {entry['code'] for entry in read_catalog()['economies']}
    checked = read_snapshot(CHECKED, codes)
    try:
        snapshot, mode = checked_mapping(codes)
    except StaleMappingError as error:
        print(f'UN M49 preparation failed: {error}', file=sys.stderr)
        return 1
    except ValueError as error:
        # The reviewed map remains usable for known codes, but the official
        # identity change must make this workflow fail and require review.
        args.output.write_text(json.dumps(checked, ensure_ascii=False) + '\n', encoding='utf-8')
        print(f'UN M49 source validation failed; reviewed mapping retained: {error}', file=sys.stderr)
        return 1
    args.output.write_text(json.dumps(snapshot, ensure_ascii=False) + '\n', encoding='utf-8')
    if mode == 'fresh':
        age = (date.today() - date.fromisoformat(checked['checkedAt'])).days
        area_changed = snapshot['areas'] != checked['areas']
        if not args.runtime_only and (age >= CACHE_REVIEW_DAYS or area_changed):
            snapshot['areas'] = dict(sorted(snapshot['areas'].items(), key=lambda item: int(item[0])))
            CHECKED.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print('m49_review=refresh' if not area_changed else 'm49_review=external_codes')
    print(f'm49_source={mode}')
    print(f'UN M49 {len(snapshot["areas"])} country/area codes; checked={snapshot["checkedAt"]}; source={mode}')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f'UN M49 preparation failed: {error}', file=sys.stderr)
        sys.exit(1)
