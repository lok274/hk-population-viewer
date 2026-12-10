"""Refresh international development observations from the official UN SDG release."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html import unescape
import json
import math
import re
import sys
import time
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from world_snapshot import annual_window, read_catalog, read_topic, write_topic

M49 = 'https://unstats.un.org/unsd/methodology/m49/overview/'
API = 'https://unstats.un.org/SDGAPI/v1/sdg/Series/'
METADATA = 'https://unstats.un.org/sdgs/metadata/files/'
UIS_API = 'https://api.uis.unesco.org/api/public/'
ILO = '國際勞工組織（ILO）'
WHO = '世界衛生組織（WHO）'
UNDRR = '聯合國減災辦公室（UNDRR）'
PAGE_SIZE = 1000
SEX_TOTAL = {'Sex': 'BOTHSEX'}
HOUSEHOLD_TOTAL = {'Location': 'ALLAREA', 'Quantile': '_T', **SEX_TOTAL}
NATURE_STATUS = {
    'C': '各地官方資料', 'CA': '經調整的各地資料', 'E': '估算值',
    'G': '全球監測資料', 'M': '模型估算', 'N': '不適用', 'NA': '來源未標明資料性質',
}
# id, topic, API code, UN indicator, Chinese label, display unit, API unit, custodian, metadata, dimensions, description
SPECS = [
    ('youth-neet', 'labour', 'SL_TLF_NEET_19ICLS', '8.6.1',
     '15 至 24 歲未就業、未就學及未受訓比例', '%', 'PERCENT', ILO,
     'Metadata-08-06-01.pdf', {'Age': '15-24', **SEX_TOTAL},
     '佔 15 至 24 歲人口的比例。採第 19 屆國際勞工統計師會議口徑，留意各年調查期。'),
    ('informal-employment', 'labour', 'SL_ISV_IFEM_19ICLS', '8.3.1',
     '非正式就業比率', '%', 'PERCENT', ILO,
     'Metadata-08-03-01.pdf', {'Age': '15+', 'Activity': 'TOTAL', **SEX_TOTAL},
     '按第 19 屆國際勞工統計師會議口徑，在全部行業 15 歲或以上就業人口中，屬非正式就業的比例。'),
    ('labour-income-share', 'labour', 'SL_EMP_GTOTL', '10.4.1',
     '勞動收入佔 GDP', '%', 'PERCENT', ILO,
     'Metadata-10-04-01.pdf', {'Age': 'ALLAGE'},
     '僱員報酬及自僱人士勞動收入佔 GDP 的比例。僱員報酬包括僱主社會保險供款。'),
    ('lower-secondary-completion', 'education', 'CR.2', '4.1.2',
     '初中完成率', '%', 'PERCENT', '聯合國教科文組織統計研究所（UIS）',
     'https://databrowser.uis.unesco.org/resources/bulk', {},
     '在比初中最後一年級預定就讀年齡高 3 至 5 歲的人口中，已完成該年級的比例。'),
    ('lower-secondary-reading-proficiency', 'education', 'SE_TOT_PRFL', '4.1.1',
     '初中結束時達最低閱讀能力的學生', '%', 'PERCENT', '聯合國教科文組織統計研究所（UIS）',
     'Metadata-04-01-01.pdf', {'Sex': 'BOTHSEX', 'Education level': 'LOWSEC', 'Type of skill': 'SKILL_READ'},
     '按各地所用學習評估，初中結束時達最低閱讀能力的學生比例。不同評估及年份不一定可直接比較。'),
    ('lower-secondary-math-proficiency', 'education', 'SE_TOT_PRFL', '4.1.1',
     '初中結束時達最低數學能力的學生', '%', 'PERCENT', '聯合國教科文組織統計研究所（UIS）',
     'Metadata-04-01-01.pdf', {'Sex': 'BOTHSEX', 'Education level': 'LOWSEC', 'Type of skill': 'SKILL_MATH'},
     '按各地所用學習評估，初中結束時達最低數學能力的學生比例。不同評估及年份不一定可直接比較。'),
    ('uhc-services', 'health', 'SH_ACS_UNHC_25', '3.8.1',
     '基本醫療服務覆蓋指數', '指數（0–100）', 'INDEX', WHO,
     'Metadata-03-08-01.pdf', {},
     '採 2025 年方法，綜合 14 項醫療服務及服務可及性的指標。'),
    ('uhc-financial-hardship', 'health', 'SH_OOP_XPD_EARNNET40', '3.8.2',
     '自付醫療費造成財務困難的人口比例', '%', 'PERCENT', WHO + '及世界銀行',
     'https://www.who.int/data/gho/data/themes/topics/topic-details/GHO/financial-hardship-in-health-and-components-sdg-3.8.2-2025-definition',
     {'Age': 'ALLAGE', 'Type_of_household': '_T', **HOUSEHOLD_TOTAL},
     '採 2025 年方法。住戶有自付醫療費且超過可支配預算 40% 的人口比例。可支配預算按住戶收入或消費扣除社會貧窮線估算。'),
    ('social-protection-coverage', 'living', 'SI_COV_BENFTS', '1.3.1',
     '獲至少一項社會保障的人口比例', '%', 'PERCENT', ILO,
     'Metadata-01-03-01a.pdf', SEX_TOTAL,
     '人口中領取至少一項社會保障現金福利，或正在向至少一項社會保險計劃供款的比例。'),
    ('disaster-directly-affected', 'environment', 'VC_DSR_DAFF', '1.5.1',
     '每十萬人中直接受災人數', '人／十萬人口', 'PER_100000_POP', UNDRR,
     'Metadata-13-01-01.pdf', {},
     '每十萬人中因災害而受傷、患病、家園受損，或生計受影響的人數。按各地報告，統計完整程度可有差異。'),
    ('disaster-direct-loss-gdp', 'environment', 'VC_DSR_LSGP', '1.5.2',
     '災害直接經濟損失佔 GDP', '%', 'PERCENT', UNDRR,
     'Metadata-11-05-02.pdf', {},
     '官方報告的災害直接經濟損失佔同一地區 GDP 的比例。缺報的年份保持空白。'),
]


def request(url):
    for attempt in range(3):
        try:
            headers = {'User-Agent': 'Global-Economy-Statistics-Viewer/1.0'}
            with urlopen(Request(url, headers=headers), timeout=75) as response:
                destination = urlparse(response.geturl())
                if destination.scheme != 'https' or destination.hostname != urlparse(url).hostname:
                    raise ValueError('Unexpected official data redirect')
                return response.read()
        except OSError as error:
            if attempt == 2:
                raise ValueError(f'{urlparse(url).path}: {error}') from error
            time.sleep(2 ** attempt)


def area_mapping(codes):
    html = request(M49).decode('utf-8')
    table = re.search(r'<table\b[^>]*\bid\s*=\s*"downloadTableEN"[^>]*>(.*?)</table>', html, re.S | re.I)
    if not table:
        raise ValueError('Official M49 country table is unavailable')
    body = re.sub(r'<!--.*?-->', '', table.group(1), flags=re.S)
    result = {}
    for record in re.findall(r'<tr\b[^>]*>(.*?)</tr>', body, flags=re.S | re.I):
        cells = [unescape(re.sub(r'<[^>]+>', '', cell)).strip()
                 for cell in re.findall(r'<td\b[^>]*>(.*?)</td>', record, flags=re.S | re.I)]
        if not cells or cells[9:12] == ['M49 Code', 'ISO-alpha2 Code', 'ISO-alpha3 Code']:
            continue
        if len(cells) < 12 or not re.fullmatch(r'[0-9]{3}', cells[9]) or not re.fullmatch(r'[A-Z]{3}', cells[11]):
            raise ValueError('Unexpected M49 country row')
        area, iso3 = str(int(cells[9])), cells[11]
        if iso3 in codes:
            if area in result or iso3 in result.values():
                raise ValueError(f'Duplicate M49 code: {area} / {iso3}')
            result[area] = iso3
    unmapped = codes - set(result.values())
    if unmapped - {'CHI', 'XKX'}:
        raise ValueError('Unverified M49 geography: ' + ', '.join(sorted(unmapped)))
    return result


def observations(series_code, release):
    base_query = {'seriesCode': series_code, 'releaseCode': release, 'pageSize': PAGE_SIZE}
    total = pages = None
    count = 0
    last_page_boundary = None
    for page in range(1, 1000):
        obj = json.loads(request(API + 'Data?' + urlencode({**base_query, 'page': page})))
        if not isinstance(obj, dict) or obj.get('pageNumber') != page or obj.get('size') != PAGE_SIZE:
            raise ValueError('Unexpected UN SDG page or page size')
        if not isinstance(obj.get('totalElements'), int) or not isinstance(obj.get('totalPages'), int):
            raise ValueError('Unexpected UN SDG pagination totals')
        if page == 1:
            total, pages = obj['totalElements'], obj['totalPages']
            if total <= 0 or pages != math.ceil(total / PAGE_SIZE):
                raise ValueError('Invalid UN SDG total or page count')
        elif (obj['totalElements'], obj['totalPages']) != (total, pages):
            raise ValueError('UN SDG row count changed during pagination')
        rows = obj.get('data')
        if not isinstance(rows, list) or len(rows) != min(PAGE_SIZE, total - count):
            raise ValueError('Incomplete UN SDG page')
        if rows[0] == last_page_boundary:
            raise ValueError('UN SDG page boundary repeated')
        last_page_boundary = rows[-1]
        count += len(rows)
        for row in rows:
            if not isinstance(row, dict) or row.get('series') != series_code:
                raise ValueError('UN SDG observation series changed')
            yield row
        if page == pages:
            return
    raise ValueError('Too many UN SDG pages')



def pack_series(spec, by_economy, release, source_note, provider):
    key, topic, series_code, _, label, unit, _, custodian, metadata_path, _, description = spec
    if not by_economy:
        raise ValueError('No applicable current economy rows')
    latest = max(int(period) for points in by_economy.values() for period in points)
    periods = [str(year) for year in annual_window(latest)]
    data = {
        iso3: [points.get(year, [year, None, '', '']) for year in periods]
        for iso3, points in sorted(by_economy.items()) if any(year in points for year in periods)
    }
    return {
        'id': key, 'topic': topic, 'indicator': series_code, 'label': label, 'unit': unit,
        'description': description, 'source': metadata_path if metadata_path.startswith('https://') else METADATA + metadata_path,
        'sourceOrganization': custodian + ('、聯合國全球 SDG 指標資料庫' if provider == 'UNSD' else ''),
        'sourceNote': source_note, 'databaseUpdatedAt': release, 'frequency': 'A', 'data': data,
    }


def fetch_completion(spec, codes, current_year):
    version = json.loads(request(UIS_API + 'versions/default'))['version']
    if not isinstance(version, str) or not re.fullmatch(r'\d{8}-[0-9a-f]{8}', version):
        raise ValueError('Unexpected UIS default edition')
    series_code = spec[2]
    params = {'indicator': series_code, 'version': version, 'footnotes': 'true', 'indicatorMetadata': 'true'}
    response = json.loads(request(UIS_API + 'data/indicators?' + urlencode(params)))
    if not isinstance(response, dict) or response.get('hints') != []:
        raise ValueError('Unexpected UIS data response')
    metadata = response['indicatorMetadata']
    if (len(metadata) != 1 or metadata[0].get('indicatorCode') != series_code
            or metadata[0].get('name') != 'Completion rate, lower secondary education, both sexes (%)'):
        raise ValueError('UIS indicator definition changed')
    glossaries = [term['definition'] for term in metadata[0]['glossaryTerms']
                  if term.get('language') == 'en' and term.get('definition', '').startswith('SDG Indicator 4.1.2:')]
    rows = response['records']
    if (len(glossaries) != 1 or not isinstance(rows, list)
            or len(rows) != metadata[0]['dataAvailability']['totalRecordCount']):
        raise ValueError('Incomplete UIS definitions or records')
    definition = metadata[0]['name'] + '\n' + glossaries[0]
    by_economy = defaultdict(dict)
    for row in rows:
        iso3 = row['geoUnit']
        if row['indicatorId'] != series_code:
            raise ValueError('Unexpected UIS indicator code')
        if iso3 not in codes:
            continue
        year, value = row['year'], row['value']
        if (type(year) is not int or not 1900 <= year <= current_year
                or type(value) not in {int, float} or not 0 <= value <= 100
                or row.get('magnitude') is not None):
            raise ValueError(f'{iso3}:{year}: invalid UIS observation')
        status = row['qualifier']
        footnotes = row['footnotes'] or []
        if status is not None and not isinstance(status, str):
            raise ValueError(f'{iso3}:{year}: invalid UIS qualifier')
        if any(not isinstance(note.get('value'), str) for note in footnotes):
            raise ValueError(f'{iso3}:{year}: invalid UIS footnote')
        notes = '；'.join(f"{note['type']}：{note['value']}" for note in footnotes)
        period = str(year)
        if period in by_economy[iso3]:
            raise ValueError(f'{iso3}:{year}: duplicate UIS observation')
        by_economy[iso3][period] = [period, value, status or '來源未另註狀態', notes]
    return pack_series(spec, by_economy, version, definition, 'UIS')


def fetch(spec, metadata, areas, current_year):
    key, _, series_code, indicator, _, _, api_unit, _, _, dimensions, _ = spec
    matching = [row for row in metadata if row.get('code') == series_code]
    if len(matching) != 1:
        raise ValueError('Missing or ambiguous current UN SDG release')
    meta = matching[0]
    release = meta.get('release')
    indicators = meta.get('indicator')
    if (not isinstance(release, str) or not re.fullmatch(r'\d{4}\.Q[1-4]\.G\.\d{2}', release)
            or not isinstance(indicators, list) or indicator not in indicators or not meta.get('description')):
        raise ValueError('Unexpected UN SDG release metadata')
    dimensions = {**dimensions, 'Reporting Type': 'G'}
    by_economy = defaultdict(dict)
    for row in observations(series_code, release):
        iso3 = areas.get(row.get('geoAreaCode'))
        if not iso3:
            continue
        recorded_dimensions = row.get('dimensions')
        reported_indicators = row.get('indicator')
        if (not isinstance(recorded_dimensions, dict) or set(recorded_dimensions) != set(dimensions)
                or not isinstance(reported_indicators, list) or not reported_indicators
                or any(tag not in indicators for tag in reported_indicators)):
            raise ValueError(f'{iso3}: unexpected UN SDG dimensions or indicator')
        # Disaster series are published under several SDG targets. Read the Goal 1 copy once.
        if recorded_dimensions != dimensions or indicator not in reported_indicators:
            continue
        year = row.get('timePeriodStart')
        if (isinstance(year, bool) or not isinstance(year, (float, int)) or not float(year).is_integer()
                or not 1900 <= year <= current_year):
            raise ValueError(f'{iso3}: invalid annual period')
        period = str(int(year))
        attributes = row.get('attributes')
        if not isinstance(attributes, dict) or attributes.get('Units') != api_unit:
            raise ValueError(f'{iso3}:{period}: unexpected UN SDG unit')
        value = float(row['value'])
        bounded = api_unit in {'PERCENT', 'INDEX'} and key != 'disaster-direct-loss-gdp'
        if not math.isfinite(value) or value < 0 or (bounded and value > 100) or row.get('valueType') != 'Float':
            raise ValueError(f'{iso3}:{period}: invalid UN SDG value')
        nature = attributes.get('Nature')
        label_status = NATURE_STATUS.get(nature)
        if not label_status:
            raise ValueError(f'{iso3}:{period}: unknown UN SDG data nature')
        status = attributes.get('Observation Status')
        if status not in (None, 'A', 'U'):
            raise ValueError(f'{iso3}:{period}: unknown UN SDG status: {status}')
        state = f'{label_status}（{nature}）'
        if status == 'U':
            state += '、來源標示低可靠性（U）'
        source, footnotes = row.get('source'), row.get('footnotes')
        if not isinstance(source, str) or not source.strip() or not isinstance(footnotes, list) or any(
                not isinstance(note, str) for note in footnotes):
            raise ValueError(f'{iso3}:{period}: invalid UN SDG source or footnotes')
        note = '；'.join(['來源：' + source, *filter(None, footnotes)])
        point = [period, value, state, note]
        if period in by_economy[iso3] and by_economy[iso3][period] != point:
            raise ValueError(f'{iso3}:{period}: conflicting UN SDG observations')
        by_economy[iso3][period] = point
    return pack_series(spec, by_economy, release, meta['description'] + f' (SDG {indicator})', 'UNSD')


def report_changes(before, after, codes):
    data = after['data']
    old = before['data'] if before else {}
    window = next(iter(data.values()))
    first, last = window[0][0], window[-1][0]
    previous_last = max((rows[-1][0] for rows in old.values()), default=None)
    if previous_last and last < previous_last:
        raise ValueError(f'Latest data year regressed from {previous_last} to {last}')
    if before and after['databaseUpdatedAt'] < before['databaseUpdatedAt']:
        raise ValueError('UN SDG release regressed')
    if before and before['indicator'] != after['indicator']:
        raise ValueError('UN SDG indicator code changed')
    old_points = {(iso3, row[0]): row[1:] for iso3, rows in old.items() for row in rows if row[1] is not None}
    new_points = {(iso3, row[0]): row[1:] for iso3, rows in data.items() for row in rows if row[1] is not None}
    for iso3, year in old_points.keys() - new_points.keys():
        if iso3 in codes and first <= year <= last:
            raise ValueError(f'{iso3}:{year}: previously published UN SDG value disappeared')
    added = len(new_points.keys() - old_points.keys())
    revised = sum(new_points[key] != old_points[key] for key in new_points.keys() & old_points.keys())
    if before != after:
        provider = 'UIS' if after['topic'] == 'education' else 'UNSD'
        print(f"review: {provider} {after['label']}（{after['indicator']}，{after['databaseUpdatedAt']}）"
              f"：最新 {previous_last or '—'} → {last}，覆蓋 {len(old)} → {len(data)}/{len(codes)}，"
              f"新增 {added} 筆，修訂 {revised} 筆")
    if not before:
        earliest = min(year for _, year in new_points)
        print(f"{after['indicator']}: earliest observation {earliest}; latest {last}; {len(new_points)} observations")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    catalogue = read_catalog()
    codes = {entry['code'] for entry in catalogue['economies']}
    today = date.today()
    topics = sorted({spec[1] for spec in SPECS})
    snapshot_names = {topic: f'development-sdg-{topic}' for topic in topics}
    old_files = {topic: read_topic(name) for topic, name in snapshot_names.items()}
    series = {topic: dict(old_files[topic].get('series', {})) for topic in topics}
    errors = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        completion = next(spec for spec in SPECS if spec[1] == 'education')
        futures = {completion[0]: pool.submit(fetch_completion, completion, codes, today.year)}
        try:
            areas = area_mapping(codes)
            metadata = json.loads(request(API + 'List?allreleases=false'))
            if not isinstance(metadata, list) or any(not isinstance(row, dict) for row in metadata):
                raise ValueError('Invalid UN SDG series catalogue')
        except (OSError, ValueError) as error:
            errors.append('UNSD')
            print(f'UNSD catalogue or geography: {error}', file=sys.stderr)
        else:
            futures.update({spec[0]: pool.submit(fetch, spec, metadata, areas, today.year)
                            for spec in SPECS if spec != completion})
        for key, topic, *_ in SPECS:
            if key not in futures:
                continue
            try:
                item = futures[key].result()
                report_changes(series[topic].get(key), item, codes)
                series[topic][key] = item
            except (OSError, ValueError, KeyError, TypeError) as error:
                errors.append(key)
                print(f'{key}: {error}', file=sys.stderr)
    for topic in topics:
        expected = {spec[0] for spec in SPECS if spec[1] == topic}
        if series[topic].keys() != expected:
            missing = ', '.join(sorted(expected - series[topic].keys()))
            unexpected = ', '.join(sorted(series[topic].keys() - expected))
            errors.append(topic)
            print(f'{topic}: incomplete snapshot; missing [{missing}], unexpected [{unexpected}]', file=sys.stderr)
            continue
        releases = {item['databaseUpdatedAt'] for item in series[topic].values()}
        result = {'databaseUpdatedAt': ' / '.join(sorted(releases)), 'series': series[topic]}
        if args.write and result != old_files[topic]:
            write_topic(snapshot_names[topic], result)
    return int(bool(errors))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'UN SDG refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
