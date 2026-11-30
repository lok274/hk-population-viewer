#!/usr/bin/env python3
"""Refresh selected Hong Kong industry tables without touching company cases."""
import argparse
import json
import math
import os
import re
import tempfile
from pathlib import Path

from update_us_economy import download

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'export default '
TARGET = ROOT / 'dist' / 'industry-auto-data.js'
SECTIONS = 'CDEFGHIJKLMNPQRS'
TABLES = {'610-72001', '630-76001', '635-74002', '625-76101', '640-75101', '645-75001', '615-73031', '660-78001', '615-73012', '615-73051', '615-73001', '615-73002'}
SUMMARY_SPECS = {
    'F': ('615-73001', 'ind_ASBCRE_F', 'Construction', 'Selected statistics for all companies in the industry section of construction', (
        ('TR', '總收益', 'HK$ million'), ('OE', '經營開支', 'HK$ million'), ('IVA', '行業增加價值', 'HK$ million'),
        ('COMP_LAB', '僱員薪酬及只供應勞工的分判費用', 'HK$ million'), ('GS', '盈餘總額', 'HK$ million'),
        ('HC', '公司數目', 'Number'), ('PE_D_ASEA', '直接從業人數', 'Number'))),
    'M': ('615-73002', 'ind_ASBCRE_711', 'Architectural, Surveying and Engineering Services Industry', 'Selected statistics for all companies in the industry group of architectural, surveying and engineering services', (
        ('TR', '總收益', 'HK$ million'), ('OE', '經營開支', 'HK$ million'), ('IVA', '行業增加價值', 'HK$ million'),
        ('COMP', '僱員薪酬', 'HK$ million'), ('GS', '盈餘總額', 'HK$ million'),
        ('HC', '公司數目', 'Number'), ('PE_ASEA', '從業人數', 'Number'))),
}


def read_module(path):
    text = path.read_text(encoding='utf-8').strip()
    if not text.startswith(PREFIX) or not text.endswith(';'):
        raise ValueError(f'Unexpected module format: {path}')
    return json.loads(text[len(PREFIX):-1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    old = read_module(TARGET)
    tables = {}
    for table in sorted(TABLES):
        url = f'https://www.censtatd.gov.hk/api/get.php?id={table}&lang=en&full_series=1'
        data = json.loads(download(url))
        if data.get('header', {}).get('status', {}).get('code') != 0 or not isinstance(data.get('dataSet'), list):
            raise ValueError(f'{table}: invalid official table')
        notes = ' '.join(data['header'].get('tablenote', []))
        required_notes = {
            '645-75001': ('- Not applicable', 'does not compile gross surplus or industry value added', 'industry value added is not compiled for investment and holding companies'),
            '615-73031': ('- Not applicable',),
            '660-78001': ('[*2] Figure is not released due to precision consideration and/or in order to safeguard confidentiality',),
        }
        if any(note not in notes for note in required_notes.get(table, ())):
            raise ValueError(f'{table}: official footnote meaning changed')
        tables[table] = data
    candidate = {}
    for section in SECTIONS:
        raw = read_module(ROOT / 'dist' / 'industry' / f'section-{section.lower()}.js')
        if raw['code'] != section:
            raise ValueError('Wrong industry section')
        groups = {}
        for group in raw['groups']:
            metrics = group['metrics']
            if not metrics or any(metric['sourceId'] not in TABLES for metric in metrics):
                continue
            table = metrics[0]['sourceId']
            data = tables[table]
            if any(m['sourceId'] != table for m in metrics):
                raise ValueError(f'Mixed sources: {group["id"]}')
            expected_title = next(s['title'] for s in raw['sources'] if s['id'] == table)
            if data['header'].get('title') != expected_title:
                raise ValueError(f'{table}: table title changed')
            matching = [r for r in data['dataSet'] if r.get('IND') == group['id'] and r.get('freq') == 'Y'
                        and (table != '615-73012' or (r.get('GVCW_GRP') == '' and r.get('GVCW_GRPDesc') == 'Total'))
                        and (table != '660-78001' or r.get('ENT') == 'ent_SMW_ALL')]
            years = {r.get('period') for r in matching}
            if not years or any(not isinstance(y, str) or len(y) != 4 or not y.isdigit() for y in years):
                raise ValueError(f'{group["id"]}: unexpected years')
            year = max(years)
            if year < old[section][group['id']]['period']:
                raise ValueError(f'{group["id"]}: data older than snapshot')
            values = {}
            for metric in metrics:
                rows = [r for r in matching if r['period'] == year and r.get('sv') == metric['sourceSeries'] and r.get('svDesc') == metric['unit']]
                desc = re.sub(r'^\d+(?:\.\d+)?\.\s*', '', rows[0].get('INDDesc', '')) if len(rows) == 1 else ''
                if len(rows) != 1 or desc != group['labelEn']:
                    raise ValueError(f'{group["id"]}/{metric["key"]}: missing, duplicated, or classification changed')
                row = rows[0]
                if row.get('sd_value') != metric.get('sdValue', ''):
                    raise ValueError(f'{group["id"]}/{metric["key"]}: official footnote changed; review required')
                value = row.get('figure')
                if value == '' and metric['value'] is None:
                    value = None
                elif not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                    raise ValueError(f'{group["id"]}/{metric["key"]}: invalid or suppressed value')
                values[metric['key']] = value
            groups[group['id']] = {'period': year, 'values': values}
        if set(groups) != set(old[section]):
            raise ValueError(f'{section}: changed coverage')
        candidate[section] = groups
    by_table = {}
    for section in SECTIONS:
        raw = read_module(ROOT / 'dist' / 'industry' / f'section-{section.lower()}.js')
        for group in raw['groups']:
            if group['id'] in candidate[section]:
                by_table.setdefault(group['metrics'][0]['sourceId'], set()).add(candidate[section][group['id']]['period'])
    if any(len(periods) != 1 for periods in by_table.values()):
        raise ValueError('Some groups in the same table have different latest years')
    summaries = {}
    for section, (table, group_id, label, title, specs) in SUMMARY_SPECS.items():
        data = tables[table]
        if data['header'].get('title') != title:
            raise ValueError(f'{table}: summary title changed')
        rows = [r for r in data['dataSet'] if r.get('IND') == group_id and r.get('freq') == 'Y']
        years = {r.get('period') for r in rows}
        if not years or any(not isinstance(y, str) or len(y) != 4 or not y.isdigit() for y in years):
            raise ValueError(f'{table}: unexpected summary years')
        year = max(years)
        if section in old.get('summaries', {}) and year < old['summaries'][section]['period']:
            raise ValueError(f'{table}: summary older than snapshot')
        metrics = []
        for series, name, unit in specs:
            matches = [r for r in rows if r.get('period') == year and r.get('sv') == series and r.get('svDesc') == unit]
            if len(matches) != 1 or matches[0].get('INDDesc') != label or matches[0].get('sd_value') != '':
                raise ValueError(f'{table}/{series}: summary definition or footnote changed')
            value = matches[0].get('figure')
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
                raise ValueError(f'{table}/{series}: missing or suppressed summary value')
            metrics.append({'id': series, 'label': name, 'unit': unit, 'value': value})
        summaries[section] = {'period': year, 'table': table, 'metrics': metrics}
    candidate['summaries'] = summaries
    if candidate == old:
        print('C&SD industry tables validated; no observations changed.')
        return
    print('C&SD industry tables validated; observations changed.')
    if args.write:
        content = PREFIX + json.dumps(candidate, ensure_ascii=False, indent=2) + ';\n'
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', newline='\n', dir=TARGET.parent, delete=False) as out:
            temp = out.name
            out.write(content)
        try:
            os.replace(temp, TARGET)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)


if __name__ == '__main__':
    main()
