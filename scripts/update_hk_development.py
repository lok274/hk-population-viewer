"""Refresh Hong Kong development indicators from C&SD for human review."""
import argparse
from datetime import date
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'window.HK_DEVELOPMENT = window.HK_DEVELOPMENT || {};\nwindow.HK_DEVELOPMENT['


def spec(title, source, unit, note, series, base):
    return {'title': title, 'table': source, 'unit': unit, 'note': note, 'series': series, 'base': base}


SPECS = {
    'income': spec('住戶每月入息分布', '130-06609', '千戶',
        '全年家庭住戶現金收入估計，包括沒有就業成員的住戶；包括政府現金補助，不包括實物福利。收入區間不等同貧窮線；四捨五入後分項與總數可能有差異。',
        [('少於 4,000 元', {'MDHI': '<4000'}), ('4,000–5,999 元', {'MDHI': '4000-5999'}), ('6,000–7,999 元', {'MDHI': '6000-7999'}), ('8,000–9,999 元', {'MDHI': '8000-9999'}), ('10,000–14,999 元', {'MDHI': '10000-14999'}), ('15,000–19,999 元', {'MDHI': '15000-19999'}), ('20,000–24,999 元', {'MDHI': '20000-24999'}), ('25,000–29,999 元', {'MDHI': '25000-29999'}), ('30,000–34,999 元', {'MDHI': '30000-34999'}), ('35,000–39,999 元', {'MDHI': '35000-39999'}), ('40,000 元或以上', {'MDHI': '40000_and_over'})],
        {'LQTYPE': '', 'sv': 'DH', 'svDesc': "No. ('000)"}),
    'work': spec('按行業劃分的工作時數中位數', '210-06311A', '小時／七天',
        '綜合住戶統計調查全年估計，15 歲或以上就業人士不包括外籍家庭傭工；數字包含自僱、放假及兼職人士，按主要工作的行業分類，時間包括所有工作，不能與僱主統計直接比較。',
        [('製造', {'MIND': 1}), ('建造', {'MIND': 2}), ('進出口貿易及批發', {'MIND': 3}), ('零售、住宿及膳食', {'MIND': 4}), ('運輸、倉儲、郵遞及資訊通訊', {'MIND': 5}), ('金融、保險、地產及商業服務', {'MIND': 6}), ('公共行政及社會個人服務', {'MIND': 7}), ('其他行業', {'MIND': 8})],
        {'SEX': '', 'sv': 'MDNHRWKEM_XFDH', 'svDesc': 'Hours'}),
    'population': spec('人口年齡結構', '110-01004', '每千名 15–64 歲人口',
        '年中居住人口。少年指 15 歲以下，老年指 65 歲及以上；此為年齡結構比率，不等於實際經濟負擔。臨時數字可能修訂。',
        [('少年兒童', {'sv': 'CDEPR'}), ('65 歲或以上', {'sv': 'EDEPR'})], {'svDesc': 'Ratio'}),
    'health': spec('按機構類別劃分的病床', '930-92083', '張',
        '年底病床數。私家醫院 2019 年起包括日間病床；醫管局醫院、私家醫院及懲教機構為不同類別。病床數量不等於可即時使用的病床或醫療服務質素。',
        [('醫院管理局醫院', {'TYPE_INS': 'HA_HOSP'}), ('私家醫院', {'TYPE_INS': 'PRIVATE_HOSP'}), ('懲教機構醫院', {'TYPE_INS': 'HOSP_CORR_INS'})],
        {'DC': '', 'sv': 'HOSP_BED', 'svDesc': 'Number'}),
    'professionals': spec('註冊醫護專業人員', '930-92082', '人',
        '年底註冊人數，並非當時在港執業或可即時提供服務的人數；醫生包括本地及海外名冊正式註冊者，不包括有限度註冊。註冊及登記護士數量為完整註冊或登記者；助產士與護士可能重疊，因此各類不能相加。',
        [('醫生', {'OCC': 'DOCTORS'}), ('牙醫', {'OCC': 'DENTIST'}), ('註冊護士', {'OCC': 'REG_NURSE'}), ('登記護士', {'OCC': 'ENROL_NURSE'}), ('助產士', {'OCC': 'MIDWIVES'}), ('藥劑師', {'OCC': 'PHARMACIST'}), ('物理治療師', {'OCC': 'PHYSIO'}), ('職業治療師', {'OCC': 'OCCUP_THER'})],
        {'sv': 'REG_H_PRO', 'svDesc': 'Number'}),
    'finance': spec('一般收入帳目收支', '340-47001', '百萬港元',
        '財政年度由 4 月 1 日至翌年 3 月 31 日；收入及開支包括與基金之間的轉撥，一般收入帳目不等同包含全部基金的政府整體收支，也不能直接當作政府財政盈餘。',
        [('直接稅', {'TYPE_GRA': 'REV_1', 'sv': 'REV_GRA'}), ('間接稅', {'TYPE_GRA': 'REV_2', 'sv': 'REV_GRA'}), ('其他收入', {'TYPE_GRA': 'REV_3', 'sv': 'REV_GRA'}), ('由基金轉入', {'TYPE_GRA': 'REV_4', 'sv': 'REV_GRA'}), ('收入總額', {'TYPE_GRA': 'REV_5', 'sv': 'REV_GRA'}), ('期內實際開支', {'TYPE_GRA': 'EXP_1', 'sv': 'EXP_GRA'}), ('轉撥基金', {'TYPE_GRA': 'EXP_2', 'sv': 'EXP_GRA'}), ('開支總額', {'TYPE_GRA': 'EXP_8', 'sv': 'EXP_GRA'})],
        {'svDesc': 'HK$ million'}),
    'spending': spec('政府消費開支按用途', '310-32023', '百萬港元',
        '曆年、現價國民帳口徑的政府消費，不是政府總開支或財政年度預算；現金福利轉移等不在政府消費開支內，不能以此判斷社會福利總支出。',
        [('經濟事務', {'GDP_COMPONENT': 'GCE_econ'}), ('教育', {'GDP_COMPONENT': 'GCE_edu'}), ('環境保護', {'GDP_COMPONENT': 'GCE_envir'}), ('衞生', {'GDP_COMPONENT': 'GCE_health'}), ('房屋及社區設施', {'GDP_COMPONENT': 'GCE_housing'}), ('一般公共服務', {'GDP_COMPONENT': 'GCE_public'}), ('康樂文化及宗教', {'GDP_COMPONENT': 'GCE_recre'}), ('公共秩序及安全', {'GDP_COMPONENT': 'GCE_safety'}), ('社會保障', {'GDP_COMPONENT': 'GCE_social'})],
        {'sv': 'CUR', 'svDesc': 'HK$ million'}),
    'internet': spec('住戶家中可上網比例', '720-90001', '%',
        '專題住戶調查；包括以任何裝置在家上網。分母為相應調查年度全部住戶；不表示連線速度或人人均可負擔服務。',
        [('可在家上網的住戶', {'TYPE_IT_USAGE': 'With_Internet_as'})],
        {'sv': 'IT_HH', 'svDesc': 'Rate (%)'}),
    'water': spec('淡水供應與消耗', '990-92072', '百萬立方米',
        '按曆年統計；列出廣東供水、本地集水量及總用水量。供應來源與使用量是不同概念，不應把這三項相加；2023–2025 年 12 月供水曾因維修暫停。',
        [('廣東供水', {'sv': 'IMPT_GUADONG'}), ('本地水塘集水量', {'sv': 'NAT_YED_REVOR'}), ('淡水用量', {'sv': 'COMP_TT'})],
        {'svDesc': 'Million cubic metres'}),
    'education': spec('按教育程度劃分的勞動人口參與率', '210-06203A', '%',
        '綜合住戶統計調查全年估計；15 歲或以上陸上非住院人口，不包括外籍家庭傭工。教育程度指最高曾就讀程度，未必已完成；各組年齡結構不同，差異不能證明教育造成就業機會差異。',
        [('小學及以下', {'EDU': 'GHS_1'}), ('中學', {'EDU': 'GHS_2'}), ('專上非學位', {'EDU': 'GHS_3.1'}), ('專上學位', {'EDU': 'GHS_3.2'})],
        {'AGE': '', 'SEX': '', 'sv': 'LFPR_XFDH', 'svDesc': '(%)'}),
}

ACCESS_URL = 'https://www.ha.org.hk/HAConnect/zh/WaitingTime/NewCaseSP/416?fontsize=small'
SOCIAL_URL = 'https://www.swd.gov.hk/tc/pubsvc/socsecu/ss_info/statistics/statistics_ss/'


class SocialTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables, self.table, self.row, self.cell = [], None, None, None

    def handle_starttag(self, tag, attrs):
        if tag == 'table': self.table = []
        elif tag == 'tr' and self.table is not None: self.row = []
        elif tag in ('th', 'td') and self.row is not None: self.cell = []

    def handle_data(self, data):
        if self.cell is not None: self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ('th', 'td') and self.cell is not None:
            self.row.append(' '.join(''.join(self.cell).split())); self.cell = None
        elif tag == 'tr' and self.row is not None:
            self.table.append(self.row); self.row = None
        elif tag == 'table' and self.table is not None:
            self.tables.append(self.table); self.table = None


def make_social(topic):
    with urlopen(Request(SOCIAL_URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as response:
        target = urlsplit(response.geturl())
        if target.scheme != 'https' or target.hostname != 'www.swd.gov.hk': raise ValueError('Unexpected Social Welfare Department redirect')
        content = response.read(3_000_001)
        if len(content) > 3_000_000: raise ValueError('Social welfare page too large')
    html = content.decode('utf-8')
    heading = '按個案類別劃分的綜援個案數目' if topic == 'social' else '按津貼類別劃分的公共福利金個案數目'
    match = re.search(heading + r'（於(\d{4})年(\d{1,2})月(\d{1,2})日）', html)
    if not match: raise ValueError('Social assistance period missing')
    observation_date = date(*(int(value) for value in match.groups()))
    if observation_date > datetime.now(timezone.utc).date(): raise ValueError('Social assistance date is in the future')
    period = observation_date.isoformat()
    parser = SocialTables(); parser.feed(html)
    categories = ['年老', '永久性殘疾', '健康欠佳', '單親', '低收入', '失業', '其他'] if topic == 'social' else ['高齡津貼', '長者生活津貼', '廣東計劃', '福建計劃', '高額傷殘津貼', '普通傷殘津貼']
    column = '個案類別' if topic == 'social' else '津貼類別'
    candidates = [table for table in parser.tables if table and table[0] == [column, '個案數目']]
    if len(candidates) != 1: raise ValueError('Social assistance table missing or ambiguous')
    rows = candidates[0][1:]
    if topic == 'benefits':
        if len(rows) != 8 or rows[4][:2] != ['傷殘津貼', '高額傷殘津貼'] or rows[6][0] != '合計':
            raise ValueError('Public allowance categories changed')
        rows = rows[:4] + [rows[4][1:], rows[5], rows[7]]
    if any(len(row) != 2 for row in rows) or [row[0] for row in rows] != [*categories, '總計']:
        raise ValueError('Social assistance categories changed')
    numbers = [re.sub(r'\s+', '', row[1]) for row in rows]
    if any(not re.fullmatch(r'\d+', value) for value in numbers): raise ValueError('Invalid social assistance count')
    counts = [int(value) for value in numbers]
    if sum(counts[:-1]) != counts[-1] or counts[-1] == 0: raise ValueError('Social assistance totals do not match')
    title = '按類別劃分的綜援個案' if topic == 'social' else '按類別劃分的公共福利金個案'
    note = ('截至所示日期的綜合社會保障援助個案，分類按個案主要情況；個案可包括多名受助人，不能當作受助人數或貧窮人口。計劃資格及申請情況亦會影響數字。' if topic == 'social' else
            '截至所示日期的公共福利金計劃個案，包括高齡、長者生活、廣東、福建及傷殘津貼。個案數不等同合資格人口或貧窮人口；計劃資格及申請情況會影響數字。')
    return {'title': title, 'unit': '宗', 'note': note,
            'source': SOCIAL_URL, 'period': period, 'fiscal': False,
            'series': [{'label': label, 'observations': [{'year': period, 'value': value, 'status': '表列數字'}]} for label, value in zip(categories, counts)]}


class AccessRows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.row = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == 'ul' and dict(attrs).get('id') == 'waiting-time-card-first-body':
            self.active = True
        elif self.active and tag == 'li':
            if self.row is not None:
                raise ValueError('Nested waiting-time rows')
            self.row = []

    def handle_data(self, data):
        if self.active and self.row is not None and data.strip():
            self.row.append(data.strip())

    def handle_endtag(self, tag):
        if self.active and tag == 'li':
            self.rows.append(self.row)
            self.row = None
        elif self.active and tag == 'ul':
            self.active = False


def make_access():
    req = Request(ACCESS_URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urlopen(req, timeout=60) as response:
        target = urlsplit(response.geturl())
        if target.scheme != 'https' or target.hostname != 'www.ha.org.hk':
            raise ValueError('Unexpected Hospital Authority redirect')
        content = response.read(3_000_001)
        if len(content) > 3_000_000:
            raise ValueError('Waiting-time page exceeds size limit')
    html = content.decode('utf-8')
    for heading in ('緊急新症(中位數)', '半緊急新症(中位數)', '穩定新症(中位數)', '穩定新症(最長)'):
        if heading not in html:
            raise ValueError('Waiting-time categories changed; review before update')
    match = re.search(r'於過去12個月\((\d{4})年(\d{2})月(\d{2})日至(\d{4})年(\d{2})月(\d{2})日\),\s*內科門診共有([\d,]+)個預約新症', html)
    if not match:
        raise ValueError('Waiting-time reporting period is missing or changed')
    sy, sm, sd, ey, em, ed, count = match.groups()
    start, end = date(int(sy), int(sm), int(sd)), date(int(ey), int(em), int(ed))
    if not 350 <= (end - start).days <= 370 or end > datetime.now(timezone.utc).date():
        raise ValueError('Unexpected waiting-time reporting period')
    period = f'{start.isoformat()} 至 {end.isoformat()}'
    reader = AccessRows()
    reader.feed(html)
    if not 2 <= len(reader.rows) <= 12:
        raise ValueError('Waiting-time network rows missing or ambiguous')
    series, names = [], set()
    for row in reader.rows:
        if not row or row.count('星期') != 4:
            raise ValueError('Waiting-time row units changed')
        label, tokens = row[0], [x for x in row[1:] if x != '星期']
        if label in names or len(label) > 30 or not re.fullmatch(r'[\u4e00-\u9fff]+', label):
            raise ValueError('Invalid or duplicate hospital network')
        names.add(label)
        parsed = []
        less = False
        for token in tokens:
            if token == '少於':
                if less: raise ValueError('Ambiguous waiting-time value')
                less = True
            elif re.fullmatch(r'\d+', token):
                parsed.append((int(token), less)); less = False
            else:
                raise ValueError('Waiting-time row format changed')
        if less or len(parsed) != 4 or parsed[2][1] or not 0 <= parsed[2][0] <= 1000:
            raise ValueError('Stable-case median is missing or not exact')
        series.append({'label': label, 'observations': [{'year': period, 'value': parsed[2][0], 'status': '表列數字'}]})
    note = (f'醫管局內科專科門診過去 12 個月共有 {int(count.replace(",", "")):,} 個預約新症；'
            '此處只顯示各聯網經分流的穩定新症輪候時間中位數，不包括緊急、半緊急或其他專科。'
            '中位數表示半數個案不超過所示時間，不是每名病人的實際等候時間。')
    if '港島東' in names and '港島西' in names:
        note += '此報告沿用舊聯網界線；港島東與港島西已於 2026 年 4 月合併。'
    return {'title': '內科專科穩定新症輪候時間', 'unit': '星期', 'note': note,
            'source': ACCESS_URL, 'period': period, 'fiscal': False, 'series': series}


def fetch(table):
    url = f'https://www.censtatd.gov.hk/api/get.php?id={table}&lang=en&full_series=1'
    req = Request(url, headers={'User-Agent': 'Python Request', 'Content-Type': 'application/json'})
    with urlopen(req, timeout=60) as response:
        target = urlsplit(response.geturl())
        if target.scheme != 'https' or target.hostname != 'www.censtatd.gov.hk':
            raise ValueError('Unexpected official API redirect')
        raw = response.read(30_000_001)
        if len(raw) > 30_000_000:
            raise ValueError('Official API response exceeds size limit')
        data = json.loads(raw)
    if data.get('header', {}).get('status', {}).get('code') != 0 or not isinstance(data.get('dataSet'), list):
        raise ValueError(f'Unexpected official response: {table}')
    return data['dataSet']


def make_dataset(cfg):
    rows = fetch(cfg['table'])
    sets = []
    for label, dimensions in cfg['series']:
        wanted = {**cfg['base'], **dimensions}
        values = {}
        for row in rows:
            if row.get('freq') != 'Y' or any(row.get(k) != v for k, v in wanted.items()):
                continue
            year = str(row.get('period'))
            value = row.get('figure')
            status = row.get('sd_value')
            if not re.fullmatch(r'\d{4}', year) or int(year) > datetime.now(timezone.utc).year:
                raise ValueError(f'Invalid year: {year}')
            if status not in ('', 'p', 'r') or not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0 or year in values:
                raise ValueError(f'Unsupported status, value or duplicate: {cfg["table"]}, {label}, {year}')
            values[year] = {'year': year, 'value': value, 'status': {'': '表列數字', 'p': '臨時數字', 'r': '修訂數字'}[status]}
        if not values:
            raise ValueError(f'No official series: {cfg["table"]}, {label}')
        sets.append((label, values))
    last = max(max(data) for _, data in sets)
    if any(max(data) != last for _, data in sets):
        raise ValueError(f'Latest periods differ in {cfg["table"]}')
    years = sorted(set.union(*(set(data) for _, data in sets)))[-6:]
    return {'title': cfg['title'], 'unit': cfg['unit'], 'note': cfg['note'],
            'source': f'https://www.censtatd.gov.hk/tc/web_table.html?id={cfg["table"]}',
            'period': last, 'fiscal': cfg['table'] == '340-47001',
            'series': [{'label': label, 'observations': [data[y] for y in years if y in data]} for label, data in sets]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--topic', required=True, choices=[*SPECS, 'access', 'social', 'benefits'])
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = make_access() if args.topic == 'access' else make_social(args.topic) if args.topic in ('social', 'benefits') else make_dataset(SPECS[args.topic])
    path = ROOT / 'dist' / f'hk-detail-{args.topic}.js'
    start = PREFIX + json.dumps(args.topic) + '] = '
    old = None
    if path.exists():
        text = path.read_text(encoding='utf-8')
        if not text.startswith(start) or not text.rstrip().endswith(';'):
            raise ValueError('Snapshot format invalid')
        old = json.loads(text[len(start):].rstrip()[:-1])
        if data['period'] < old['period']:
            raise ValueError('Official snapshot period went backwards')
    if old:
        data['checkedAt'] = old['checkedAt']
    else:
        data['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
    changed = old != data
    if changed:
        data['checkedAt'] = datetime.now(timezone.utc).date().isoformat()
        if args.write:
            path.write_text(start + json.dumps(data, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8', newline='\n')
    print(f'{args.topic}: official period={data["period"]}; changed={changed}; written={args.write and changed}')


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        main()
    except Exception as error:
        print(f'Hong Kong development data failed: {error}', file=sys.stderr)
        sys.exit(1)
