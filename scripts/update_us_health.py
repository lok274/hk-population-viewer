"""Refresh national life expectancy and infant mortality from CDC FastStats."""
import argparse
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit

from update_society import bar_card, fetch, replace_card, stat_card

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://portugues.cdc.gov/nchs/fastats/life-expectancy.htm'


def life_expectancy():
    page = fetch(SOURCE).decode('utf-8')
    sections = re.findall(r'Life expectancy at birth</div>\s*<div class="card-body bg-white">(.*?)</div>', page, flags=re.S)
    if len(sections) != 1:
        raise ValueError('Unexpected CDC life expectancy section')
    section = sections[0]
    source = re.findall(r'href="(https://www\.cdc\.gov/nchs/products/databriefs/db\d+\.htm)"[^>]*>Mortality in the United States,\s*(\d{4}),\s*data tables for figure 1', section)
    male = re.findall(r'<li>Males:\s*([\d.]+) years</li>', section)
    female = re.findall(r'<li>Females:\s*([\d.]+) years</li>', section)
    if len(source) != 1 or len(male) != 1 or len(female) != 1:
        raise ValueError('Unexpected CDC source, year or sex categories')
    url, year = source[0]
    values = [float(male[0]), float(female[0])]
    if any(not 40 <= value <= 110 for value in values):
        raise ValueError('Invalid CDC life expectancy values')
    card = bar_card('出生時預期壽命', f'{year} 年美國最終死亡統計 · 反映當年死亡率，並非對個人壽命的預測。', '歲', list(zip(['男性', '女性'], values)), year, url, 'CDC · 美國死亡統計')
    print(f'CDC life expectancy: year={year}; male={values[0]}; female={values[1]}')
    return '出生時預期壽命', card, year


def infant_mortality():
    page = fetch('https://portugues.cdc.gov/nchs/fastats/infant-health.htm').decode('utf-8')
    sections = re.findall(r'Mortality</div>\s*<div class="card-body bg-white">(.*?)</div>', page, flags=re.S)
    if len(sections) != 1:
        raise ValueError('Unexpected CDC infant mortality section')
    section = sections[0]
    source = re.findall(r'href="(https://www\.cdc\.gov/nchs/products/databriefs/db\d+\.htm)"[^>]*>Mortality in the United States,\s*(\d{4}),\s*data table for figure 5', section)
    rates = re.findall(r'<li>Deaths per 100,000 live births:\s*([\d.]+)</li>', section)
    counts = re.findall(r'<li>Number of infant deaths:\s*([\d,]+)</li>', section)
    if len(source) != 1 or len(rates) != 1 or len(counts) != 1:
        raise ValueError('Unexpected CDC infant mortality source, year or values')
    url, year = source[0]
    rate, count = float(rates[0]), int(counts[0].replace(',', ''))
    if not 0 < rate < 10000 or not 0 < count < 1_000_000:
        raise ValueError('Invalid CDC infant mortality values')
    description = f'{year} 年美國最終死亡統計：一歲以下死亡人數 {count:,} 人。分母為同年活產數；每十萬活產嬰兒的死亡人數。'
    card = stat_card('嬰兒死亡率', f'{rate:,.1f} / 10 萬活產', description, year, url, 'CDC · 美國死亡統計')
    print(f'CDC infant mortality: year={year}; deaths={count}; rate per 100,000={rate}')
    return '嬰兒死亡率', card, year


def unmet_care():
    page = fetch('https://portugues.cdc.gov/nchs/fastats/access-to-health-care.htm').decode('utf-8')
    matches = re.findall(r'Percent of adults age 18 and older who failed to obtain needed medical care due to cost:\s*([\d.]+)%</li>\s*</ul>\s*<p>Source:\s*<a[^>]*href="([^"]+)"[^>]*>Early Release of Selected Estimates Based on Data From the (\d{4}) National Health Interview Survey', page, flags=re.I)
    if len(matches) != 1:
        raise ValueError('Unexpected CDC unmet medical care value or report')
    raw, path, year = matches[0]
    url = urljoin('https://www.cdc.gov', path)
    parsed = urlsplit(url)
    value = float(raw)
    if parsed.scheme != 'https' or parsed.hostname != 'www.cdc.gov' or not parsed.path.startswith('/nchs/data/nhis/earlyrelease/') or not parsed.path.lower().endswith('.pdf') or not 0 <= value <= 100:
        raise ValueError('Unexpected CDC report or percentage')
    desc = f'{year} 年國家健康訪問調查初步估計 · 18 歲或以上非機構平民人口，回憶過去 12 個月因費用未取得所需醫療；有抽樣誤差，初步數字可能修訂。不包括所有非金錢原因造成的障礙。'
    card = stat_card('因費用未取得所需醫療', f'{value:.1f}%', desc, year, url, 'CDC · 國家健康訪問調查初步報告')
    print(f'CDC unmet medical care: year={year}; percent={value}')
    return '因費用未取得所需醫療', card, year


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    path = ROOT / 'dist/us-society.html'
    old = path.read_text(encoding='utf-8')
    new = old
    errors = []
    for get_card in (life_expectancy, infant_mortality, unmet_care):
        try:
            title, card, year = get_card()
            new = replace_card(new, title, card, year, '2024')
        except Exception as error:
            errors.append(f'{get_card.__name__}: {error}')
    if args.write and new != old:
        path.write_text(new, encoding='utf-8', newline='\n')
    print(f'Health candidate changed={new != old}; written={args.write and new != old}')
    for error in errors:
        print(f'CDC source failed, earlier value retained: {error}', file=sys.stderr)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    main()
