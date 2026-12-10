"""Refresh three firm operating obstacles from the World Bank Enterprise Surveys API."""

import argparse
from datetime import date
import math
import re
import sys

from update_world_economies import api_records
from world_snapshot import read_catalog, read_topic, write_topic


TOPIC = 'development-enterprise-obstacles-industry'
SOURCE = 'https://www.enterprisesurveys.org/en/data'
SPECS = [
    ('IC.FRM.FIN.FIN16', 'firms-finance-constraint', '視融資為主要障礙的企業比例',
     'Percent of firms identifying access to finance as a major constraint'),
    ('IC.FRM.INFRA.IN16', 'firms-electricity-outage', '經歷停電的企業比例',
     'Percent of firms experiencing electrical outages'),
    ('IC.FRM.WRKF.WK10', 'firms-skills-constraint', '視員工技能不足為主要障礙的企業比例',
     'Percent of firms identifying an inadequately educated workforce as a major constraint'),
]


def collect(code, key, label, expected_title, codes):
    _, metadata = api_records('indicator/' + code, {'source': 13})
    if (len(metadata) != 1 or metadata[0].get('name') != expected_title
            or str((metadata[0].get('source') or {}).get('id')) != '13'):
        raise ValueError(f'Enterprise Surveys definition changed: {code}')
    meta, records = api_records('country/all/indicator/' + code, {'source': 13, 'date': '2000:2030'})
    if meta.get('sourceid') != '13' or not isinstance(meta.get('lastupdated'), str) or len(records) < 1000:
        raise ValueError(f'Enterprise Surveys API source or coverage changed: {code}')
    data = {}
    count = 0
    latest = 0
    for record in records:
        iso3, year, value = record.get('countryiso3code'), record.get('date'), record.get('value')
        if iso3 not in codes or not re.fullmatch(r'20\d\d', year or ''):
            continue
        if record.get('indicator', {}).get('id') != code:
            raise ValueError(f'Enterprise Surveys series mismatch: {code}/{iso3}')
        if value is not None and (type(value) not in (float, int) or not math.isfinite(value) or not 0 <= value <= 100):
            raise ValueError(f'Invalid Enterprise Surveys observation: {code}/{iso3}/{year}')
        rows = data.setdefault(iso3, {})
        if year in rows:
            raise ValueError(f'Duplicate Enterprise Surveys observation: {code}/{iso3}/{year}')
        rows[year] = [year, value, '企業調查估計' if value is not None else '缺數', '']
        if value is not None:
            count += 1
            latest = max(latest, int(year))
    if count < 150 or latest < 2018:
        raise ValueError(f'Enterprise Surveys valid coverage too low: {code}')
    years = [str(year) for year in range(latest - 14, latest + 1)]
    data = {iso3: [rows.get(year, [year, None, '缺數', '']) for year in years]
            for iso3, rows in sorted(data.items()) if any(year in rows for year in years)}
    return {
        'id': key, 'topic': 'industry', 'indicator': code, 'label': label, 'unit': '%',
        'description': '企業主管／擁有人調查所得的企業比例；抽樣範圍為受訪的正式私營企業，年份為調查年度。',
        'frequency': 'A', 'source': SOURCE,
        'sourceDownload': 'https://api.worldbank.org/v2/country/all/indicator/' + code + '?source=13',
        'sourceOrganization': '世界銀行 Enterprise Surveys',
        'sourceNote': f'此 World Bank Indicators API 來源最後更新於 {meta["lastupdated"]}，目前只到 {latest} 年；後續較新的企業調查未必同步於此 API。調查輪次不連續，缺數不補值。',
        'sourceNoteLanguage': 'zh-Hant', 'databaseUpdatedAt': meta['lastupdated'],
        'data': data,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {entry['code'] for entry in read_catalog()['economies']}
    series = {key: collect(code, key, label, title, codes) for code, key, label, title in SPECS}
    versions = {item['databaseUpdatedAt'] for item in series.values()}
    if len(versions) != 1:
        raise ValueError('Enterprise Surveys indicators mix API versions')
    result = {'databaseUpdatedAt': versions.pop(), 'series': series}
    old = read_topic(TOPIC)
    if old and result['databaseUpdatedAt'] < old['databaseUpdatedAt']:
        raise ValueError('Enterprise Surveys API edition regressed')
    changed = {key: old.get(key) for key in result} != result
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **result})
    print(f'Enterprise Surveys obstacles: {len(series)} series; changed={changed}')
    if changed:
        print('review: 世界銀行企業調查障礙：核對樣本期間、來源更新日期及同年度修訂。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'Enterprise Surveys refresh failed, preserving snapshot: {error}')
