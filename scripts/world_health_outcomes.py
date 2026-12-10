"""Refresh WHO healthy life expectancy and leading causes of death."""

import argparse
from collections import defaultdict
from datetime import date
import json
import math
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from world_snapshot import read_catalog, read_topic, write_topic


HALE_API = 'https://ghoapi.azureedge.net/api/WHOSIS_000002'
CAUSE_API = 'https://xmart-api-public.who.int/DEX_CMS/GHE_FULL'
HALE_SOURCE = 'https://data.who.int/indicators/i/C64284D'
CAUSE_SOURCE = 'https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/ghe-leading-causes-of-death/'
TOPIC = 'development-who-health'
CAUSE_ZH = {
    'Alcohol use disorders': '酒精使用障礙',
    'Alzheimer disease and other dementias': '阿茲海默病及其他認知障礙症',
    'Asthma': '哮喘', 'Birth asphyxia and birth trauma': '分娩窒息及產傷',
    'COVID-19': '2019 冠狀病毒病',
    'Cardiomyopathy, myocarditis, endocarditis': '心肌病、心肌炎及心內膜炎',
    'Chronic obstructive pulmonary disease': '慢性阻塞性肺病',
    'Cirrhosis of the liver': '肝硬化',
    'Collective violence and legal intervention': '集體暴力及執法相關傷害',
    'Colon and rectum cancers': '結直腸癌', 'Congenital anomalies': '先天畸形',
    'Diabetes mellitus': '糖尿病', 'Diarrhoeal diseases': '腹瀉病', 'Falls': '跌倒',
    'HIV/AIDS': '愛滋病毒／愛滋病', 'Hypertensive heart disease': '高血壓性心臟病',
    'Interpersonal violence': '人際暴力', 'Ischaemic heart disease': '缺血性心臟病',
    'Kidney diseases': '腎臟疾病', 'Liver cancer': '肝癌',
    'Lower respiratory infections': '下呼吸道感染', 'Malaria': '瘧疾',
    'Meningitis': '腦膜炎', 'Natural disasters': '自然災害',
    'Preterm birth complications': '早產併發症', 'Prostate cancer': '前列腺癌',
    'Road injury': '道路交通傷害', 'Stomach cancer': '胃癌', 'Stroke': '中風',
    'Trachea, bronchus, lung cancers': '氣管、支氣管及肺癌', 'Tuberculosis': '結核病',
}


def fetch(url, expected_host):
    with urlopen(Request(url, headers={'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}), timeout=120) as response:
        if urlsplit(response.url).hostname != expected_host:
            raise ValueError('WHO data redirected outside official API host')
        payload = response.read(16_000_001)
    if not 100 < len(payload) <= 16_000_000:
        raise ValueError('WHO API response size changed')
    return json.loads(payload)


def complete_rows(base, filters, selection, minimum, maximum):
    query = urlencode({'$filter': filters, '$select': selection, '$top': maximum, '$count': 'true'})
    result = fetch(base + '?' + query, urlsplit(base).hostname)
    rows = result.get('value')
    count = result.get('@odata.count')
    if not isinstance(rows, list) or not isinstance(count, int) or not minimum <= count <= maximum or count != len(rows):
        raise ValueError('Incomplete WHO OData response')
    return rows


def hale_rows():
    filters = "SpatialDimType eq 'COUNTRY' and Dim1 eq 'SEX_BTSX'"
    fields = 'SpatialDim,TimeDim,TimeDimType,Dim2,NumericValue,Low,High,Date'
    collected = []
    total = None
    for offset in range(0, 10_000, 1000):
        url = HALE_API + '?' + urlencode({'$filter': filters, '$select': fields,
                                          '$top': 1000, '$skip': offset, '$orderby': 'Id', '$count': 'true'})
        result = fetch(url, 'ghoapi.azureedge.net')
        rows = result.get('value')
        if total is None:
            total = result.get('@odata.count')
            if not isinstance(total, int) or not 3500 <= total <= 10_000:
                raise ValueError('Unexpected WHO HALE total')
        if result.get('@odata.count') != total or not isinstance(rows, list) or len(rows) != min(1000, total - offset):
            raise ValueError('Incomplete WHO HALE page')
        collected.extend(rows)
        if len(collected) == total:
            return collected
    raise ValueError('WHO HALE pagination exceeded limit')


def build_hale(codes):
    rows = hale_rows()
    observations = defaultdict(dict)
    release_dates = set()
    for row in rows:
        iso3, year = row['SpatialDim'], row['TimeDim']
        if iso3 not in codes:
            continue
        value = row['NumericValue']
        if (row['TimeDimType'] != 'YEAR' or row['Dim2'] is not None or type(year) is not int
                or not 1990 <= year <= date.today().year or type(value) not in (float, int)
                or not math.isfinite(value) or not 0 < value < 110):
            raise ValueError(f'WHO healthy lifespan schema changed: {iso3}/{year}')
        if year in observations[iso3]:
            raise ValueError(f'Duplicate WHO HALE observation: {iso3}/{year}')
        low, high = row['Low'], row['High']
        if not (isinstance(low, (int, float)) and isinstance(high, (int, float)) and low <= value <= high):
            raise ValueError(f'Invalid WHO HALE interval: {iso3}/{year}')
        release_dates.add(row['Date'][:10])
        observations[iso3][year] = [str(year), value, 'WHO 模型估算', f'不確定區間 {low:g}–{high:g} 年。']
    if len(observations) < 150 or not release_dates:
        raise ValueError('WHO healthy lifespan coverage unexpectedly low')
    latest = max(year for points in observations.values() for year in points)
    years = range(latest - 9, latest + 1)
    data = {iso3: [points.get(year, [str(year), None, '缺數', '']) for year in years]
            for iso3, points in sorted(observations.items()) if any(year in points for year in years)}
    release = max(release_dates)
    return {
        'id': 'healthy-life-expectancy', 'topic': 'health', 'indicator': 'WHOSIS_000002',
        'label': '出生時健康預期壽命', 'unit': '年', 'frequency': 'A',
        'description': '按當年死亡率和健康狀況估計，新生兒預期可健康生活的年數。',
        'source': HALE_SOURCE,
        'sourceOrganization': '世界衛生組織（WHO）',
        'sourceNote': 'WHO 模型估算；區間反映不確定性。與一般出生時預期壽命不同。',
        'sourceNoteLanguage': 'zh-Hant', 'databaseUpdatedAt': release, 'data': data,
    }


def build_causes(codes):
    available = fetch('https://xmart-api-public.who.int/DEX_CMS/REF_YEAR_COD?'
                      + urlencode({'$select': 'CODE,TITLE', '$orderby': 'SEQUENCE desc', '$top': 20}),
                      'xmart-api-public.who.int').get('value')
    years = [int(row['CODE']) for row in available if isinstance(row, dict)
             and str(row.get('CODE', '')).isdigit()]
    if not years or not 2023 <= max(years) <= date.today().year:
        raise ValueError('WHO GHE available-year list changed')
    year = max(years)
    rows = complete_rows(CAUSE_API,
                         f"FLAG_RANKABLE eq 1 and DIM_SEX_CODE eq 'TOTAL' and DIM_AGEGROUP_CODE eq 'TOTAL' and DIM_YEAR_CODE eq {year}",
                         'DIM_COUNTRY_CODE,DIM_GHECAUSE_CODE,DIM_GHECAUSE_TITLE,VAL_DTHS_RATE100K_NUMERIC',
                         15_000, 40_000)
    countries = defaultdict(list)
    seen = set()
    for row in rows:
        iso3, code = row['DIM_COUNTRY_CODE'], row['DIM_GHECAUSE_CODE']
        if iso3 not in codes:
            continue
        value, title = row['VAL_DTHS_RATE100K_NUMERIC'], row['DIM_GHECAUSE_TITLE']
        if (not isinstance(code, int) or not isinstance(title, str) or not title.strip()
                or type(value) not in (float, int) or not math.isfinite(value) or value < 0):
            raise ValueError(f'WHO GHE cause schema changed: {iso3}/{code}')
        if (iso3, code) in seen:
            raise ValueError(f'Duplicate WHO GHE cause: {iso3}/{code}')
        seen.add((iso3, code))
        countries[iso3].append((value, code, title.strip()))
    if len(countries) < 150:
        raise ValueError('WHO GHE cause country coverage unexpectedly low')
    series = {}
    for rank in range(1, 6):
        key = f'leading-death-cause-{rank}'
        data = {}
        labels = {}
        for iso3, causes in sorted(countries.items()):
            ordered = sorted(causes, key=lambda entry: (-entry[0], entry[1]))
            if len(ordered) < rank:
                continue
            value, cause_code, title = ordered[rank - 1]
            labels[iso3] = f'第 {rank} 大死因：{CAUSE_ZH.get(title, title)}'
            data[iso3] = [[str(year), value, 'WHO GHE 估算', f'官方死因名稱：{title}；GHE 代碼 {cause_code}。']]
        series[key] = {
            'id': key, 'topic': 'health', 'indicator': 'GHE_FULL/FLAG_RANKABLE',
            'label': f'第 {rank} 大死因', 'labelsByEconomy': labels,
            'unit': '人／十萬人口', 'frequency': 'A',
            'description': 'WHO 按全年齡、男女合計的粗死亡率排序；不是年齡標準化死亡率。',
            'source': CAUSE_SOURCE,
            'sourceOrganization': '世界衛生組織（WHO）',
            'sourceNote': f'{year} 年 WHO Global Health Estimates；不同估計版本不可直接拼接。',
            'sourceNoteLanguage': 'zh-Hant', 'databaseUpdatedAt': f'GHE {year}', 'data': data,
        }
    return series


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    codes = {row['code'] for row in read_catalog()['economies']}
    previous = read_topic(TOPIC)
    series = dict(previous.get('series', {}))
    failed = []
    for name, getter in [('HALE', lambda: {'healthy-life-expectancy': build_hale(codes)}),
                         ('GHE', lambda: build_causes(codes))]:
        try:
            series.update(getter())
        except (OSError, ValueError, KeyError, TypeError) as error:
            failed.append(name)
            print(f'{name}: {error}', file=sys.stderr)
    expected = {'healthy-life-expectancy', *(f'leading-death-cause-{rank}' for rank in range(1, 6))}
    if set(series) != expected:
        failed.append('snapshot-incomplete')
    if not failed:
        result = {'databaseUpdatedAt': series['leading-death-cause-1']['databaseUpdatedAt'] + ' / ' + series['healthy-life-expectancy']['databaseUpdatedAt'],
                  'series': series}
        changed = {key: previous.get(key) for key in result} != result
        if changed and args.write:
            write_topic(TOPIC, {'checkedAt': date.today().isoformat(), **result})
        print(f'WHO health outcomes: {len(series)} series; changed={changed}')
        if changed:
            print('review: WHO 健康預期壽命與主要死因：核對覆蓋、死因排名、修訂及方法。')
    return int(bool(failed))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f'WHO health refresh failed, preserving snapshot: {error}')
