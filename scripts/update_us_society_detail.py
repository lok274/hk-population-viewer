"""Refresh US emissions and electricity retail snapshots independently for review."""
import argparse
from datetime import datetime, timezone
from html import escape, unescape
from io import BytesIO
import math
from pathlib import Path
import re
from urllib.parse import urlsplit

from update_society import bar_card, fetch, replace_card, source_table

ROOT = Path(__file__).resolve().parents[1]
EPA = 'https://www.epa.gov/air-emissions-inventories/air-pollutant-emissions-trends-data'
EIA = 'https://www.eia.gov/electricity/annual/table.php?t=epa_02_05.html'


def history_table(title, labels, history, unit):
    headings = ''.join(f'<th scope="col">{escape(label)}</th>' for label in labels)
    rows = ''.join(f'<tr><th scope="row">{year}</th>' + ''.join(f'<td>{value:,.1f}</td>' for value in values) + '</tr>' for year, values in history)
    return (f'<details><summary>查看最近十年完整數據</summary><div class="society-table-wrap" tabindex="0" role="region" aria-label="{title}歷史數據表">'
            f'<table><caption>{title}（{unit}）</caption><thead><tr><th scope="col">年度</th>{headings}</tr></thead><tbody>{rows}</tbody></table></div></details>')


def air_card():
    import openpyxl
    document = fetch(EPA).decode('utf-8-sig')
    links = re.findall(r'<a\s+href="([^"]+)"[^>]*>(?:(?!</a>).)*National Tier 1 CAPS Trends \(xlsx\)', document, re.I | re.S)
    if len(links) != 1:
        raise ValueError('EPA national Tier 1 workbook link not found or ambiguous')
    url = unescape(links[0])
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname != 'www.epa.gov' or not parsed.path.endswith('.xlsx'):
        raise ValueError('Unexpected EPA workbook URL')
    workbook = openpyxl.load_workbook(BytesIO(fetch(url)), read_only=True, data_only=True)
    if 'kilotons (1000 short tons=2,000,000 lbs)' not in str(workbook['README']['A1'].value):
        raise ValueError('Unexpected EPA short-ton unit')
    names = ['二氧化硫', '氮氧化物', 'PM₁₀', 'PM₂.₅', '揮發性有機化合物', '一氧化碳']
    series = []
    for name in ('SO2', 'NOX', 'PM10Primary', 'PM25Primary', 'VOC', 'CO'):
        sheet = workbook[name]
        rows = list(sheet.iter_rows(values_only=True))
        if rows[1][0] != 'National Emissions Totals (thousands of tons)':
            raise ValueError(f'Unexpected EPA geography or unit in {name}')
        headers = [row for row in rows if row[0] == 'Source Category']
        totals = [row for row in rows if row[0] == 'Total']
        if len(headers) != 1 or not totals:
            raise ValueError(f'Unexpected EPA total in {name}')
        # The first Total is the all-source total; a later duplicate may follow a chart.
        result = {}
        for year, value in zip(headers[0][1:], totals[0][1:]):
            if isinstance(year, int) and year >= 2000:
                if year in result or not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
                    raise ValueError(f'Invalid EPA value: {name} {year}')
                result[year] = value
        series.append(result)
    common = set.intersection(*(set(s) for s in series))
    years = sorted(common)[-10:]
    if len(years) != 10 or any(max(s) != years[-1] for s in series) or years != list(range(years[-1]-9, years[-1]+1)):
        raise ValueError('EPA pollution series missing annual values')
    if years[-1] >= datetime.now(timezone.utc).year:
        raise ValueError('EPA latest year is incomplete')
    year = years[-1]
    if year == 2025:
        # Do not keep the 2025 carry-forward explanation if EPA revises it.
        plain = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', document)).split())
        if not all(phrase in plain for phrase in ('Year 2024 data is primarily the 2023 NEI carried forward',
                                                   'draft wildland fire estimates',
                                                   'with 2024 estimates carried forward for all other data points')):
            raise ValueError('EPA 2025 methodology changed; review the explanation')
    note = ('2024、2025 多類排放沿用 2023 清單估計，部分電廠及野火使用較新資料，野火為初步估計。' if year == 2025 else '最新年度可能沿用較早清單的部分估計；詳見官方方法說明。')
    description = f'{year} 年全國估計，包含野火；不包括生物源。不同污染物不可相加，PM₁₀ 包含 PM₂.₅。這是排放量，並非空氣濃度。{note}'
    unit = '千美制短噸'
    history = [(str(y), [s[y] for s in series]) for y in years]
    card = bar_card('主要空氣污染物排放', description, unit, list(zip(names, history[-1][1])), str(year), EPA, '美國環保署 · 空氣污染物排放趨勢')
    return str(year), card.replace('</article>', history_table('主要空氣污染物排放', names, history, unit) + '</article>')


def electricity_card():
    document = fetch(EIA).decode('utf-8-sig')
    if 'Thousand Megawatthours' not in document:
        raise ValueError('Unexpected EIA electricity unit')
    plain = ' '.join(unescape(re.sub(r'<[^>]+>', ' ', document)).split())
    if 'Values are final.' not in plain:
        raise ValueError('EIA final status not confirmed; review the source')
    rows = source_table(EIA, 'Annual Totals')
    if rows[0] != ['Period', 'Residential', 'Commercial', 'Industrial', 'Transportation', 'All Sectors']:
        raise ValueError('Unexpected EIA electricity categories')
    start = rows.index(['Annual Totals']) + 1
    history = []
    for row in rows[start:]:
        if len(row) != 6 or not re.fullmatch(r'\d{4}', row[0]):
            break
        if not all(re.fullmatch(r'[\d,]+', value) for value in row[1:]):
            raise ValueError('Invalid EIA annual values')
        values = [int(value.replace(',', '')) for value in row[1:]]
        if any(value < 0 for value in values) or abs(sum(values[:4]) - values[4]) > 4:
            raise ValueError('EIA sector totals do not match')
        history.append((int(row[0]), values[:4]))
    history = history[-10:]
    if len(history) != 10 or [y for y, _ in history] != list(range(history[-1][0]-9, history[-1][0]+1)) or history[-1][0] >= datetime.now(timezone.utc).year:
        raise ValueError('EIA annual history incomplete')
    year = history[-1][0]
    names = ['住宅', '商業', '工業', '運輸']
    desc = f'{year} 年售予最終用戶的電量；涵蓋 50 州及華盛頓特區，包括電力服務供應商，不等同發電量或全部用電。官方標為最終數據；帳單期間未必與曆年完全一致。2023 年起商業與工業分類的呈報方式有所改善。'
    unit = '千兆瓦時（千 MWh）'
    card = bar_card('按用戶類別售電量', desc, unit, list(zip(names, history[-1][1])), str(year), EIA, '美國能源資訊署 · 售電量表 2.5')
    return str(year), card.replace('</article>', history_table('按用戶類別售電量', names, history, unit) + '</article>')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', choices=['air', 'electricity'], required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    path = ROOT / 'dist' / 'us-society.html'
    old = path.read_text(encoding='utf-8')
    year, card = (air_card if args.source == 'air' else electricity_card)()
    title = '主要空氣污染物排放' if args.source == 'air' else '按用戶類別售電量'
    new = replace_card(old, title, card, year, '2025')
    if args.write and new != old:
        path.write_text(new, encoding='utf-8', newline='\n')
    print(f'{args.source}: official candidate validated; changed={new != old}; written={args.write and new != old}')


if __name__ == '__main__':
    main()
