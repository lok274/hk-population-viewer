"""Summarize published WDI coverage without treating missing observations as zero."""

import sys

from world_snapshot import ROOT, read_catalog, read_topic


def priority_codes(economies):
    iso2 = {'HK', 'US', 'CN', 'JP'}
    iso2.update(path.stem.removeprefix('eu-country-').upper().replace('EL', 'GR')
                for path in (ROOT / 'dist').glob('eu-country-*.html'))
    iso2.update(path.stem.removeprefix('southeast-asia-').upper()
                for path in (ROOT / 'dist').glob('southeast-asia-??.html'))
    return {row['code'] for row in economies if row['iso2'] in iso2}


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    catalog = read_catalog()
    economies = catalog['economies']
    priority = priority_codes(economies)
    topics = {}
    summaries = []
    for indicator in catalog['indicators']:
        topic = indicator['topic']
        if topic not in topics:
            topics[topic] = read_topic(topic)['series']
        series = topics[topic][indicator['id']]
        values = series['data']
        latest = max((row[0] for rows in values.values() for row in rows if row[1] is not None), default='')
        present = {code for code, rows in values.items()
                   if any(row[1] is not None for row in rows)}
        summaries.append((indicator['label'], latest, len(present & priority), len(present)))

    print('## 全球 WDI 指標覆蓋')
    print()
    print(f'目錄快照核對：{catalog["checkedAt"]}；{len(summaries)} 項系列、'
          f'{len(economies)} 個經濟體；重點地區 {len(priority)} 個。')
    print('「有值」表示所列歷史窗口內至少一筆觀測；旁列該系列全球最新觀測年。缺數不等於漏收，亦不補零。')
    print()
    print('| 覆蓋較少的系列 | 全球最新觀測年 | 重點地區有值 | 全球有值 |')
    print('| --- | --- | ---: | ---: |')
    for label, latest, selected, all_countries in sorted(summaries, key=lambda row: (row[2], row[3], row[0]))[:12]:
        print(f'| {label} | {latest or "缺數"} | {selected}／{len(priority)} | '
              f'{all_countries}／{len(economies)} |')


if __name__ == '__main__':
    main()
