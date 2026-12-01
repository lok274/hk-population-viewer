"""Refresh the Statistics Bureau's quarterly prefectural unemployment estimates."""
import argparse
from calendar import monthrange
from datetime import date
from io import BytesIO
import json
import math
from pathlib import Path
import re
import unicodedata
from urllib.request import Request, urlopen

import openpyxl

TARGET = Path(__file__).resolve().parents[1] / 'dist' / 'japan-prefecture-unemployment.js'
SOURCE = 'https://www.e-stat.go.jp/stat-search/file-download?fileKind=0&statInfId=000031831380'
NAMES = '北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県'.split()
QUARTERS = {'1~3月': 1, '4~6月': 2, '7~9月': 3, '10~12月': 4}
PREFIX = 'export const unemploymentModel = '


def fetch():
    with urlopen(Request(SOURCE, headers={'User-Agent': 'Japan-prefecture-statistics/1.0'}), timeout=120) as response:
        if response.geturl().split('/')[2] != 'www.e-stat.go.jp':
            raise ValueError('Unexpected source redirect')
        book = openpyxl.load_workbook(BytesIO(response.read()), read_only=True, data_only=True)
    sheet = book['時系列表 第６表']
    rows = list(sheet.iter_rows(values_only=True))
    if (rows[2][2] != '[四半期平均]' or '完全失業率（モデル推計値）' not in str(rows[3][4])
            or list(rows[6][2:49]) != NAMES):
        raise ValueError('Unexpected table title or prefecture order')
    observations = []
    year = None
    for row in rows[7:]:
        if row[0] is not None:
            match = re.fullmatch(r'(\d{4})年', str(row[0]))
            if not match:
                raise ValueError('Unexpected year')
            year = int(match[1])
        if row[1] is None:
            break
        label = unicodedata.normalize('NFKC', str(row[1])).replace('～', '~')
        if year is None or label not in QUARTERS:
            raise ValueError('Unexpected quarter')
        values = list(row[2:49])
        if all(value is None for value in values):
            continue
        quarter = QUARTERS[label]
        today = date.today()
        if date(year, quarter * 3, monthrange(year, quarter * 3)[1]) > today or len(values) != 47:
            raise ValueError('Unexpected data period or number of prefectures')
        for value in values:
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100):
                raise ValueError('Unexpected unemployment rate')
        period = f'{year}-Q{quarter}'
        if observations and period <= observations[-1][0]:
            raise ValueError('Duplicate or unordered period')
        observations.append((period, values))
    observations = observations[-40:]
    if len(observations) != 40:
        raise ValueError('Fewer than 40 published quarters')
    periods = [row[0] for row in observations]
    ordinal = lambda period: int(period[:4]) * 4 + int(period[-1])
    if any(ordinal(b) - ordinal(a) != 1 for a, b in zip(periods, periods[1:])):
        raise ValueError('Published quarters are not consecutive')
    return {'source': SOURCE, 'periods': periods,
            'values': [[row[1][i] for row in observations] for i in range(47)]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = fetch()
    current = None
    if TARGET.exists():
        text = TARGET.read_text(encoding='utf-8')
        if text.startswith(PREFIX):
            current = json.loads(text[len(PREFIX):].rstrip().removesuffix(';'))
    if current and current.get('periods') and data['periods'][-1] < current['periods'][-1]:
        raise ValueError('Source would roll the latest published quarter backwards')
    if current and all(current.get(k) == v for k, v in data.items()):
        print('No change; snapshot retained')
        return
    result = {'checkedAt': date.today().isoformat(), **data}
    print(f"Validated {len(data['periods'])} quarters, {data['periods'][0]} to {data['periods'][-1]}, 47 prefectures")
    if args.write:
        TARGET.write_text(PREFIX + json.dumps(result, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')


if __name__ == '__main__':
    main()
