"""Refresh BLS BED Table 7 survival rates by industry or state."""

import argparse
import sys
from urllib.error import HTTPError

from update_us_states import STATES
from world_snapshot import read_topic, write_topic
from world_us_establishment_survival import (
    HORIZONS,
    METHOD,
    download_table,
    read_table,
    survival_rows,
)


INDUSTRIES = {
    '11': ('農林漁獵業', 'Agriculture, Forestry, Fishing and Hunting'),
    '21': ('採礦、採石及油氣開採業', 'Mining, Quarrying, and Oil and Gas Extraction'),
    '22': ('公用事業', 'Utilities'),
    '23': ('建造業', 'Construction'),
    '31': ('製造業', 'Manufacturing'),
    '42': ('批發業', 'Wholesale Trade'),
    '44': ('零售業', 'Retail Trade'),
    '48': ('運輸及倉儲業', 'Transportation and Warehousing'),
    '51': ('資訊業', 'Information'),
    '52': ('金融及保險業', 'Finance and Insurance'),
    '53': ('房地產及租賃業', 'Real Estate and Rental and Leasing'),
    '54': ('專業、科學及技術服務業', 'Professional, Scientific, and Technical Services'),
    '55': ('公司及企業管理', 'Management of Companies and Enterprises'),
    '56': ('行政支援及廢物處理服務業', 'Administrative and Waste Services'),
    '61': ('教育服務業', 'Educational Services'),
    '62': ('醫療保健及社會援助', 'Health Care and Social Assistance'),
    '71': ('藝術、娛樂及康樂業', 'Arts, Entertainment, and Recreation'),
    '72': ('住宿及餐飲服務業', 'Accommodation and Food Services'),
    '81': ('其他服務業（公共行政除外）', 'Other Services (except Public Administration)'),
}
STATE_NAMES = dict([
    ('AL', 'Alabama'), ('AK', 'Alaska'), ('AZ', 'Arizona'), ('AR', 'Arkansas'),
    ('CA', 'California'), ('CO', 'Colorado'), ('CT', 'Connecticut'), ('DE', 'Delaware'),
    ('DC', 'District of Columbia'), ('FL', 'Florida'), ('GA', 'Georgia'), ('HI', 'Hawaii'),
    ('ID', 'Idaho'), ('IL', 'Illinois'), ('IN', 'Indiana'), ('IA', 'Iowa'),
    ('KS', 'Kansas'), ('KY', 'Kentucky'), ('LA', 'Louisiana'), ('ME', 'Maine'),
    ('MD', 'Maryland'), ('MA', 'Massachusetts'), ('MI', 'Michigan'), ('MN', 'Minnesota'),
    ('MS', 'Mississippi'), ('MO', 'Missouri'), ('MT', 'Montana'), ('NE', 'Nebraska'),
    ('NV', 'Nevada'), ('NH', 'New Hampshire'), ('NJ', 'New Jersey'), ('NM', 'New Mexico'),
    ('NY', 'New York'), ('NC', 'North Carolina'), ('ND', 'North Dakota'), ('OH', 'Ohio'),
    ('OK', 'Oklahoma'), ('OR', 'Oregon'), ('PA', 'Pennsylvania'), ('RI', 'Rhode Island'),
    ('SC', 'South Carolina'), ('SD', 'South Dakota'), ('TN', 'Tennessee'), ('TX', 'Texas'),
    ('UT', 'Utah'), ('VT', 'Vermont'), ('VA', 'Virginia'), ('WA', 'Washington'),
    ('WV', 'West Virginia'), ('WI', 'Wisconsin'), ('WY', 'Wyoming'),
])
TOPICS = {
    'industry': 'us-establishment-survival-industries',
    'state': 'us-establishment-survival-states',
}
SOURCE_BASE = 'https://www.bls.gov'
PAUSE_SECONDS = 1.25
RATE_LIMIT_EXIT = 75


def specs_for(scope):
    if scope == 'industry':
        return [
            (key, label, english, f'us_age_naics_{key}_table7.txt', (english,))
            for key, (label, english) in INDUSTRIES.items()
        ]
    if {abbr for abbr, _ in STATES.values()} != STATE_NAMES.keys():
        raise ValueError('BLS state list differs from the U.S. state catalogue')
    return [
        (abbr, label, STATE_NAMES[abbr], f'{abbr.lower()}_age_total_table7.txt',
         ('Total Private', STATE_NAMES[abbr]))
        for abbr, label in STATES.values()
    ]


def fetch_table(filename, headings):
    urls = tuple(f'{SOURCE_BASE}/{path}/{filename}' for path in ('bdm', 'bed'))
    failures = []
    for url in urls:
        try:
            raw = download_table(url, allowed_urls=urls, request_pause=PAUSE_SECONDS)
            return read_table(raw, scope_headings=headings)
        except HTTPError as error:
            if error.code == 429:
                raise
            failures.append(f'{url}: {error}')
        except (OSError, ValueError) as error:
            failures.append(f'{url}: {error}')
    raise ValueError(' | '.join(failures))


def build_group(spec, latest, cohorts):
    key, label, english, filename, _ = spec
    source = f'{SOURCE_BASE}/bdm/{filename}'
    version = f'{latest}-03'
    series = []
    for age, horizon in HORIZONS.items():
        rows = survival_rows(cohorts, age)
        series.append({
            'id': f'us-establishment-survival-{key.lower()}-{age}y',
            'topic': 'development',
            'provider': 'BLS',
            'label': f'{horizon}存活率',
            'unit': '%',
            'description': f'{label}同一開業批次的私人營業場所，開業{horizon}後到 3 月仍有受僱人員的比例。',
            'frequency': '年度',
            'periodLabel': '觀察年（3 月）',
            'indicator': f'BLS BED Table 7 · {english} · Survival Rates Since Birth · {age} year',
            'source': source,
            'methodology': METHOD,
            'sourceOrganization': '美國勞工統計局（U.S. Bureau of Labor Statistics）',
            'sourceNote': f'BLS BED Table 7, {english}, Survival Rates Since Birth. '
                          'Annual opening cohorts and subsequent observations are measured in March.',
            'databaseUpdatedAt': version,
            'sourceVersionLabel': '原表最新觀察期',
            'data': {key: rows},
        })
    return {
        'id': key, 'label': label, 'source': source, 'latestObservation': latest, 'series': series,
    }


def review_group(group, previous):
    key = group['id']
    if group['latestObservation'] < previous.get('latestObservation', 0):
        raise ValueError('BLS Table 7 is older than the saved snapshot')
    old_series = {item['id']: item for item in previous.get('series', [])}
    added = revised = 0
    revisions = []
    for item in group['series']:
        old = {row[0]: row for row in old_series.get(item['id'], {}).get('data', {}).get(key, [])}
        new = {row[0]: row for row in item['data'][key]}
        if old.keys() - new.keys():
            raise ValueError(f'BLS coverage shrank for {item["id"]}')
        added += len(new.keys() - old.keys())
        revised_periods = [period for period, row in new.items() if period in old and row != old[period]]
        revised += len(revised_periods)
        if revised_periods:
            revisions.append(f'{item["label"]} {", ".join(revised_periods)}')
    return added, revised, revisions


def refresh_scope(scope, previous):
    specs = specs_for(scope)
    previous_groups = {group['id']: group for group in previous.get('groups', [])}
    groups = []
    failures = []
    throttled = False
    changes = []
    for spec in specs:
        key, label, _, filename, headings = spec
        old = previous_groups.get(key, {})
        try:
            if throttled:
                raise ValueError('skipped after BLS rate limit')
            latest, cohorts = fetch_table(filename, headings)
            group = build_group(spec, latest, cohorts)
            added, revised, revisions = review_group(group, old)
            if added or revised:
                changes.append((key, label, added, revised, revisions))
            groups.append(group)
        except (OSError, ValueError) as error:
            throttled |= isinstance(error, HTTPError) and error.code == 429
            failures.append(key)
            if old:
                groups.append(old)
            print(f'BLS BED {scope} {key}{" retained" if old else " unavailable"}: {error}', file=sys.stderr)
    for key, label, added, revised, revisions in changes:
        periods = f' ({" | ".join(revisions)})' if revisions else ''
        print(f'review: BLS Table 7 {scope} {key} {label}: added={added}; revised={revised}{periods}')
    print(f'BLS BED {scope}: {len(specs)-len(failures)}/{len(specs)} validated; '
          f'failed={len(failures)}; added={sum(change[2] for change in changes)}; '
          f'revised={sum(change[3] for change in changes)}')
    if len(groups) != len(specs):
        print('BLS BED has incomplete coverage and no verified prior snapshot for some groups.', file=sys.stderr)
        return None, failures, throttled
    version = f'{max(group["latestObservation"] for group in groups)}-03'
    return {'databaseUpdatedAt': version, 'groups': groups}, failures, throttled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=TOPICS, required=True)
    parser.add_argument('--write', action='store_true', help='Write the validated candidate snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    topic = TOPICS[args.scope]
    try:
        previous = read_topic(topic)
        snapshot, failures, throttled = refresh_scope(args.scope, previous)
        if snapshot is not None and snapshot != previous:
            if args.write:
                write_topic(topic, snapshot)
                print(f'Wrote BLS BED {args.scope} candidate snapshot.')
            else:
                print(f'BLS BED {args.scope} has changes. Run with --write to save.')
        if failures:
            status = RATE_LIMIT_EXIT if throttled else 1
            parser.exit(status, f'BLS BED {args.scope} table check incomplete: {", ".join(failures)}\n')
        if snapshot == previous:
            print(f'BLS BED {args.scope} snapshot is up to date.')
    except (OSError, ValueError) as error:
        parser.exit(1, f'BLS BED {args.scope}: {error}\n')


if __name__ == '__main__':
    main()
