"""Refresh worldwide Global Findex survey indicators from the World Bank CSV."""

import argparse
from datetime import date
import sys

from update_southeast_asia_findex import GROUPS, LANDING, METRICS, download, latest_file, read_survey
from world_snapshot import read_catalog, read_topic, write_topic


TOPIC = 'development-findex-financial-access'
METRIC_CODES = ('account_t_d', 'g20_any', 'fin24aSD_ND')
GROUP_CODES = (('all', 'all'), ('gender', 'women'), ('gender', 'men'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    catalogue = read_catalog()
    codes = {entry['code'] for entry in catalogue['economies']}
    edition, url = latest_file()
    survey, years = read_survey(download(url, 48 * 1024 * 1024), codes)
    previous = read_topic(TOPIC)
    series = {}
    for metric in METRIC_CODES:
        slug, label, definition = METRICS[metric]
        for group in GROUP_CODES:
            group_slug, group_label, population = GROUPS[group]
            key = f'findex-{slug}-{group_slug}'
            data = {}
            for code in sorted(codes):
                if not any((code, group, year) in survey for year in years):
                    continue
                rows = []
                for year in years:
                    record = survey.get((code, group, year))
                    value = record[metric] if record else None
                    note = ('此調查年度沒有該項估計。' if value is None else
                            '2011 年未問流動貨幣帳戶。' if metric == 'account_t_d' and year == '2011' else
                            '屬 2021 調查輪次，實際於 2022 年訪問。' if code == 'VNM' and year == '2022' else '')
                    rows.append([year, value, '調查估計' if value is not None else '缺數', note])
                data[code] = rows
            if not any(row[1] is not None for rows in data.values() for row in rows):
                raise ValueError(f'No worldwide Global Findex observations for {key}')
            series[key] = {
                'id': key, 'topic': 'financial-access', 'indicator': metric,
                'label': f'{label}（{group_label}）', 'unit': '%',
                'description': definition, 'frequency': 'A',
                'source': LANDING, 'sourceDownload': url, 'sourceOrganization': '世界銀行 Global Findex',
                'sourceNote': f'分母為{population}。只呈列實際調查年份；缺數不插值。', 'sourceNoteLanguage': 'zh-Hant',
                'databaseUpdatedAt': str(edition), 'data': data,
            }
    result = {'databaseUpdatedAt': str(edition), 'downloadUrl': url, 'series': series}
    old = {key: previous.get(key) for key in result}
    if previous and int(previous['databaseUpdatedAt']) > edition:
        raise ValueError('Global Findex edition regressed')
    for key, item in previous.get('series', {}).items():
        if key not in series:
            raise ValueError(f'Published Global Findex series disappeared: {key}')
        for code, rows in item['data'].items():
            incoming = {row[0]: row[1] for row in series[key]['data'].get(code, [])}
            if any(row[1] is not None and incoming.get(row[0]) is None for row in rows):
                raise ValueError(f'Published Global Findex value disappeared: {key}/{code}')
    changed = old != result
    if changed and args.write:
        write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **result})
    total = sum(row[1] is not None for item in series.values() for rows in item['data'].values() for row in rows)
    print(f'Global Findex {edition}: {len(series)} series, {total} observations, {len(years)} survey years; changed={changed}')
    if changed:
        print(f'review: Global Findex {edition}：覆蓋、修訂及調查年份需人工核對。')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'Global Findex refresh failed, preserving snapshot: {error}')
