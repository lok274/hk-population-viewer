"""Refresh Japan's population and household series from the official dashboard."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys
from update_japan import fetch

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist/japan-population-detail-snapshot.js'
PREFIX = 'export const japanPopulationDetail = '
POP = 'https://www.stat.go.jp/english/data/jinsui/1.html'
VITAL = 'https://www.mhlw.go.jp/toukei/list/81-1.html'
HOUSEHOLD = 'https://www.stat.go.jp/english/data/kokusei/2025/summary.html'
SOCIAL = 'https://www.stat.go.jp/data/ssds/index.html'

# The final field fixes the expected official source survey.
SERIES = [
 ('age-young','age','0 至 14 歲人口比例','0201010010000020010','1','1','%','%',POP,'月度人口估計，包括通常居住日本的外國人；普查後可能回溯修訂。','00200524'),
 ('age-working','age','15 至 64 歲人口比例','0201010010000020020','1','1','%','%',POP,'月度人口估計；此年齡組不是實際勞動人口。','00200524'),
 ('age-older','age','65 歲或以上人口比例','0201010010000020030','1','1','%','%',POP,'月度人口估計，包括通常居住日本的外國人；並非退休人士比例。','00200524'),
 ('births','vital','活產人數','0203010000000010000','3','1','person','人',VITAL,'日本境內年度活產：父母至少一方具日本國籍；非婚生子女以母親具日本國籍為準。與包括外國人的人口估計口徑不同。','00450011'),
 ('deaths','vital','死亡人數','0203020000000010000','3','1','person','人',VITAL,'年度人口動態統計，日本境內日本人的死亡數；與包括外國人的人口估計口徑不同。','00450011'),
 ('natural-change','vital','人口自然增減','0203060000000010010','3','1','person','人',VITAL,'活產減死亡的官方年度數字；不包括遷入遷出。','00450011'),
 ('marriages','family','結婚宗數','0203070000000010010','3','1','pairs','對',SOCIAL,'丈夫住所位於日本，夫妻至少一方具日本國籍的年度婚姻數，包括一方為外國籍的夫婦；不是婚姻人口或婚姻率。Dashboard 可能落後原調查。','00200502'),
 ('divorces','family','離婚宗數','0203080100000010010','3','1','pairs','對',SOCIAL,'分居前住所位於日本，夫妻至少一方具日本國籍的年度離婚數，包括一方為外國籍的夫婦；不是離婚人口或離婚率。Dashboard 可能落後原調查。','00200502'),
 ('first-marriage-men','family','男性平均初婚年齡','0203070101000010010','3','1','age','歲',SOCIAL,'當年度初次結婚的新郎平均年齡；不是所有男性的平均年齡。Dashboard 可能落後原調查。','00200502'),
 ('first-marriage-women','family','女性平均初婚年齡','0203070102000010010','3','1','age','歲',SOCIAL,'當年度初次結婚的新娘平均年齡；不是所有女性的平均年齡。Dashboard 可能落後原調查。','00200502'),
 ('households','households','住戶數目','0202000000000010000','3','1','households','戶',HOUSEHOLD,'人口普查住戶數，約每五年公布；普查口徑與家庭戶數定義可能不同。','00200521'),
 ('single-households','households','單人住戶','0202010103000010020','3','1','households','戶',HOUSEHOLD,'人口普查的一般住戶中由一人組成的住戶；約每五年公布。','00200521'),
 ('household-size','households','一般住戶平均人數','0202030000000020010','3','1','person','人／戶',HOUSEHOLD,'人口普查的一般住戶平均人數；約每五年公布。','00200521'),
]
TOPICS = [('age','人口年齡結構'),('vital','出生與死亡'),('family','婚姻與家庭'),('households','住戶')]

def read_snapshot():
    if not OUTPUT.exists():
        return {'checkedAt': '', 'topics': []}
    text = OUTPUT.read_text(encoding='utf-8')
    if not text.startswith(PREFIX) or not text.rstrip().endswith(';'):
        raise ValueError('Invalid snapshot wrapper')
    return json.loads(text[len(PREFIX):].rstrip()[:-1])

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    snapshot = read_snapshot()
    old = {item['id']: item for topic in snapshot['topics'] for item in topic['items']}
    new, failures = dict(old), []
    for spec in SERIES:
        try:
            item = fetch(spec[:-1])
            if item['statCode'] != spec[-1]:
                raise ValueError('Original survey changed')
            for row in item['observations']:
                value = row['value']
                counts = spec[6] in ('households', 'pairs') or spec[0] in ('births', 'deaths', 'natural-change')
                if value is not None and ((spec[0] != 'natural-change' and value < 0) or (counts and not float(value).is_integer()) or (spec[6] == '%' and value > 100)):
                    raise ValueError(f"Invalid value for {row['period']}")
            previous = old.get(item['id'])
            if previous and (item['period'] < previous['period'] or item['officialName'] != previous['officialName']):
                raise ValueError('Latest period regressed or official series name changed')
            new[item['id']] = item
            print(f"{item['id']}: {item['period']} {item['value']}")
        except Exception as error:
            failures.append(spec[0])
            print(f'{spec[0]}: {error}', file=sys.stderr)
    if not old and failures:
        print('Initial snapshot incomplete; nothing written', file=sys.stderr)
        return 1
    topics = [{'id': key, 'label': label, 'items': [new[s[0]] for s in SERIES if s[1] == key and s[0] in new]} for key, label in TOPICS]
    changed = topics != snapshot['topics']
    if changed and args.write:
        OUTPUT.write_text(PREFIX + json.dumps({'checkedAt': date.today().isoformat(), 'topics': topics}, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed} written={changed and args.write}')
    if failures:
        print('Failed sources retained previous values: ' + ', '.join(failures), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
