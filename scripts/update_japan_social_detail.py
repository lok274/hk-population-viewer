"""Refresh selected Japanese education, research and medical data."""
import argparse
from datetime import date
import json
from pathlib import Path
import sys
from update_japan import fetch

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'dist' / 'japan-social-detail-snapshot.js'
PREFIX = 'export const japanSocialDetail = '
ED = 'https://www.mext.go.jp/b_menu/toukei/chousa01/kihon/1267995.htm'
RND = 'https://www.stat.go.jp/data/kagaku/index.html'
HEALTH = 'https://www.mhlw.go.jp/toukei/list/36-19.html'
SOCIAL_STATS = 'https://www.stat.go.jp/data/ssds/index.html'
WELFARE = 'https://www.stat.go.jp/english/data/nenkan/76nenkan/pdf/23e.pdf'

# Parameters match update_japan.fetch; the final value fixes the official survey code.
SERIES = [
 ('primary-schools','education','小學數目','1201010300000010000','3','1','number of schools','所',ED,'學校基本調查：包括國立、公立及私立學校；不包括義務教育學校。','00400001'),
 ('middle-schools','education','初中數目','1201010400000010000','3','1','number of schools','所',ED,'學校基本調查：包括國立、公立及私立學校；不包括義務教育學校。','00400001'),
 ('high-schools','education','高中數目','1201010500000010000','3','1','number of schools','所',ED,'學校基本調查：包括國立、公立及私立高中，與中等教育學校分開。','00400001'),
 ('primary-students','education','小學生人數','1201050300000010000','3','1','person','人',ED,'學校基本調查的小學生數；不包括義務教育學校學生。','00400001'),
 ('middle-students','education','初中學生人數','1201050400000010000','3','1','person','人',ED,'學校基本調查的初中學生數；不包括義務教育學校學生。','00400001'),
 ('high-students','education','高中學生人數','1201050500000010000','3','1','person','人',ED,'學校基本調查；按官方高中統計範圍，和大學生分開。','00400001'),
 ('primary-teachers','education','小學教師人數','1201040300000010000','3','1','person','人',SOCIAL_STATS,'社會及人口統計體系所列教師數；資料可能落後學校基本調查最新公布，不能直接用作最新師生比。','00200502'),
 ('middle-teachers','education','初中教師人數','1201040400000010000','3','1','person','人',SOCIAL_STATS,'社會及人口統計體系所列教師數；資料可能落後最新公布，不能直接用作最新師生比。','00200502'),
 ('high-teachers','education','高中教師人數','1201040500000010000','3','1','person','人',SOCIAL_STATS,'社會及人口統計體系所列教師數；資料可能落後最新公布，不能直接用作最新師生比。','00200502'),
 ('rd-total','technology','研發開支總額','1102010000000010000','4','1','million yen','百萬日圓',RND,'科學技術研究調查內部使用研究費；名義金額，按財政年度計算。','00200543'),
 ('rd-enterprise','technology','企業研發開支','1102010101000010010','4','1','million yen','百萬日圓',RND,'科學技術研究調查中企業的內部使用研究費；不是全部政府補助。','00200543'),
 ('rd-public','technology','非營利及公營機構研發開支','1102010102000010010','4','1','million yen','百萬日圓',RND,'科學技術研究調查的非營利團體與公營機構，按財政年度計算。','00200543'),
 ('rd-university','technology','大學及學院研發開支','1102010103000010010','4','1','million yen','百萬日圓',RND,'科學技術研究調查的大學等機構，按財政年度計算。','00200543'),
 ('nurses','health','執業護士人數','1504010001000010010','3','1','person','人',HEALTH,'衞生行政報告所列執業護士；不包括助產士、保健師或准護士；不是全職當量。','00450027'),
 ('welfare-households','security','生活保護受助家庭','1501010101000010010','4','1','households','戶',WELFARE,'按財政年度每月平均受助戶數，包含暫停保護的個案；與貧窮家庭數不同。Dashboard 更新速度可能落後原調查。','00200502'),
 ('welfare-persons','security','生活保護受助人數','1501010201000010010','4','1','person','人',WELFARE,'按財政年度每月平均受助人數；與貧窮人口數不同。Dashboard 更新速度可能落後原調查。','00200502'),
]
TOPICS = [('education','教育'),('technology','科技與研究'),('health','醫療與健康'),('security','社會保障')]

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
            for observation in item['observations']:
                value = observation['value']
                if value is not None and (value < 0 or (spec[6] != 'million yen' and not float(value).is_integer())):
                    raise ValueError(f"Invalid value for {observation['period']}")
            previous = old.get(item['id'])
            if previous and (item['period'] < previous['period'] or item['officialName'] != previous['officialName']):
                raise ValueError('Latest period regressed or official series name changed')
            new[item['id']] = item
            print(f"{item['id']}: {item['period']} {item['value']} {item['unit']}")
        except Exception as error:
            failures.append(spec[0])
            print(f'{spec[0]}: {error}', file=sys.stderr)
    if not old and failures:
        print('Initial snapshot incomplete; nothing written', file=sys.stderr)
        return 1
    topics = [{'id': key, 'label': label, 'items': [new[s[0]] for s in SERIES if s[1] == key and s[0] in new]} for key, label in TOPICS]
    changed = topics != snapshot['topics']
    if changed and args.write:
        OUTPUT.write_text(PREFIX + json.dumps({'checkedAt':date.today().isoformat(), 'topics':topics}, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    print(f'changed={changed} written={changed and args.write}')
    if failures:
        print('Failed sources retained previous values: ' + ', '.join(failures), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
