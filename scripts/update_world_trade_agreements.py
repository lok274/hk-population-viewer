"""Refresh the WTO list of notified regional trade agreements in force."""
import argparse
from datetime import date, datetime
from io import BytesIO
import json
from pathlib import Path
import sys
import time
from urllib.request import Request, urlopen

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'dist/world-trade-agreements.js'
PREFIX = 'export const worldTradeAgreements = '
SOURCE = 'https://rtais.wto.org/UI/ExportAllRTAList.aspx'
PROFILE = 'https://rtais.wto.org/UI/PublicShowRTAIDCard.aspx?rtaid='
VALID_STATUSES = {'In Force', 'In force for at least one Party'}
HEADERS = (
    'RTA ID', 'RTA Name', 'Coverage', 'Type', 'Notification', 'Status',
    'Date of Signature (G)', 'Date of Signature (S)',
    'Date of Notification (G)', 'Date of Notification (S)',
    'Date of Entry into Force (G)', 'Date of Entry into Force (S)',
    'Inactive Date', 'Accession?', 'RTA Composition', 'Region',
    'Cross-regional', 'All Parties WTO members?', 'Current signatories',
    'Original signatories', 'Specific Entry/Exit dates',
    'WTO Consideration Process (G)', 'Consideration Date (G)',
    'WTO Consideration Process (S)', 'Consideration Date (S)',
    'End of implementation period (G)', 'End of implementation period (S)',
    'Remarks',
)


def download():
    request = Request(SOURCE, headers={
        'User-Agent': 'Mozilla/5.0',
        'Accept': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    for attempt in range(3):
        try:
            with urlopen(request, timeout=45) as response:
                content = response.read()
                if not content.startswith(b'PK\x03\x04') or len(content) < 50_000:
                    raise ValueError('WTO agreement download is not an XLSX workbook')
                return content
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def iso_date(value):
    if value is None or value == '':
        return None
    if isinstance(value, (datetime, date)):
        return value.date().isoformat() if isinstance(value, datetime) else value.isoformat()
    if isinstance(value, str):
        for pattern in ('%d-%b-%Y', '%Y-%m-%d'):
            try:
                return datetime.strptime(value.strip(), pattern).date().isoformat()
            except ValueError:
                pass
    raise ValueError(f'Unexpected WTO agreement date: {value}')


def parse(content):
    book = load_workbook(BytesIO(content), read_only=True, data_only=True)
    if not {'AllRTAs', 'RTA Changes'}.issubset(book.sheetnames):
        raise ValueError('WTO workbook sheets changed')
    sheet = book['AllRTAs']
    rows = sheet.values
    if tuple(next(rows)) != HEADERS:
        raise ValueError('WTO agreement columns changed')
    by_id = {}
    all_statuses = {}
    for row in rows:
        identifier = row[0]
        if not isinstance(identifier, int) or identifier in all_statuses:
            raise ValueError('Invalid or duplicate WTO agreement ID')
        all_statuses[identifier] = row[5]
        if row[5] not in VALID_STATUSES or row[13] == 'Yes':
            continue
        parties = [part.strip() for part in (row[18] or '').split(';') if part.strip()]
        if len(parties) < 2 or not row[1] or not row[2] or not row[3]:
            raise ValueError(f'Incomplete WTO agreement {identifier}')
        goods_date, services_date = iso_date(row[10]), iso_date(row[11])
        if not (goods_date or services_date):
            raise ValueError(f'Agreement {identifier} has no entry-into-force date')
        by_id[identifier] = {
            'id': identifier, 'name': row[1], 'coverage': row[2],
            'type': row[3], 'status': row[5], 'goodsDate': goods_date,
            'servicesDate': services_date, 'parties': parties,
            'partyDates': row[20] or '', 'sourceUrl': PROFILE + str(identifier),
        }
    if not 350 <= len(by_id) <= 600:
        raise ValueError(f'Unexpected WTO agreement count: {len(by_id)}')

    changes = book['RTA Changes'].values
    change_header = tuple(next(changes))
    if change_header[:4] != ('RTA ID', 'RTA Name', 'Parties concerned', 'Changes affect'):
        raise ValueError('WTO amendment columns changed')
    for row in changes:
        identifier = row[0]
        if identifier not in by_id:
            continue
        when = iso_date(row[6]) or iso_date(row[4])
        if not when:
            continue
        item = {'date': when, 'scope': row[3] or '', 'parties': (row[2] or '').strip()}
        prior = by_id[identifier].get('latestChange')
        if not prior or item['date'] > prior['date']:
            by_id[identifier]['latestChange'] = item
    return sorted(by_id.values(), key=lambda row: (max(row['goodsDate'] or '', row['servicesDate'] or ''), row['id']), reverse=True), all_statuses


def read_prior():
    if not TARGET.exists():
        return None
    raw = TARGET.read_text(encoding='utf-8').strip()
    if not raw.startswith(PREFIX) or not raw.endswith(';'):
        raise ValueError('Invalid existing WTO agreement snapshot')
    return json.loads(raw[len(PREFIX):-1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = read_prior()
    agreements, statuses = parse(download())
    if old:
        for item in old['agreements']:
            if item['id'] not in {new['id'] for new in agreements} and statuses.get(item['id']) not in {'Inactive'}:
                raise ValueError(f'Previously published WTO agreement disappeared: {item["id"]}')
    changed = not old or agreements != old['agreements']
    if changed and args.write:
        payload = {'checkedAt': date.today().isoformat(), 'sourceUrl': SOURCE,
                   'agreements': agreements}
        TARGET.write_text(PREFIX + json.dumps(payload, ensure_ascii=False,
                          separators=(',', ':')) + ';\n', encoding='utf-8')
    print(f'agreements={len(agreements)}; changed={changed}; written={changed and args.write}')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(f'WTO agreement refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
