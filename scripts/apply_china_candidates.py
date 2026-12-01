"""Apply independently validated China observations to the review snapshot."""

import argparse
import ast
import datetime as dt
import json
import math
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / 'dist' / 'china-snapshot.js'
ALLOWED_HOSTS = {'www.stats.gov.cn', 'www.moe.gov.cn', 'hudong.moe.gov.cn', 'www.nhc.gov.cn', 'www.nhsa.gov.cn', 'wjw.shanxi.gov.cn', 'zwgk.mct.gov.cn'}
GROUPS = (
    {'age-0-15', 'age-16-59', 'age-60-plus'}, {'male', 'female'},
    {'urban-population', 'rural-population'}, {'births', 'deaths'},
    {'gdp-quarter-growth', 'gdp-quarter', 'primary-gdp', 'secondary-gdp', 'tertiary-gdp'}, {'exports', 'imports'},
    {'income-urban', 'income-rural'},
    {'primary-students', 'junior-students', 'senior-students', 'tertiary-students'},
    {'primary-schools', 'junior-schools'}, {'primary-teachers', 'junior-teachers'},
    {'primary-pupil-teacher', 'junior-pupil-teacher'},
    {'sample-households', 'sample-household-size'},
    {'sample-university', 'sample-high-school', 'sample-junior-school', 'sample-primary-school'},
    {'rd-basic', 'rd-applied', 'rd-experimental'}, {'rd-business', 'rd-government', 'rd-universities'},
    {'doctors', 'nurses'}, {'coal-share', 'clean-energy-share'},
    {'fiscal-revenue', 'fiscal-expenditure'},
    {'pension-workers', 'pension-residents'}, {'dibao-urban', 'dibao-rural'},
    {'hospital-public', 'hospital-private'}, {'internet-national', 'internet-rural'},
    {'capacity-thermal', 'capacity-hydro', 'capacity-nuclear', 'capacity-wind', 'capacity-solar'},
    {'insurance-workers', 'insurance-residents'},
    {'insurance-workers-hospital-pay', 'insurance-residents-hospital-pay'},
    {'insurance-workers-hospital-cost', 'insurance-residents-hospital-cost'},
    {'longterm-care-insured', 'longterm-care-beneficiaries'},
    {'migrant-bathing', 'migrant-internet'},
    {'rail-passengers', 'road-passengers', 'water-passengers', 'air-passengers'},
)
MONTHLY = {'urban-unemployment', 'exports', 'imports', 'cpi', 'cpi-core'}
QUARTERLY = {'gdp-quarter-growth', 'gdp-quarter', 'primary-gdp', 'secondary-gdp', 'tertiary-gdp'}
INCOME = {'income-national', 'income-urban', 'income-rural', 'income-median'}
SIGNED = {'gdp-annual-growth', 'gdp-quarter-growth', 'cpi', 'cpi-core', 'cpi-annual',
          'cpi-food-annual', 'cpi-clothing-annual', 'cpi-housing-annual', 'cpi-household-annual',
          'cpi-transport-annual', 'cpi-education-annual', 'cpi-health-annual', 'cpi-other-annual'}
POPULATION_SAMPLE = {'sample-households', 'sample-household-size', 'sample-university',
                     'sample-high-school', 'sample-junior-school', 'sample-primary-school'}
INSURANCE_FINAL = {'medical-insurance', 'insurance-workers', 'insurance-residents',
                   'insurance-workers-hospital-pay', 'insurance-residents-hospital-pay',
                   'insurance-workers-hospital-cost', 'insurance-residents-hospital-cost',
                   'longterm-care-insured', 'longterm-care-beneficiaries',
                   'medical-assistance-fund', 'medical-assistance-insured'}
MIGRANT_FINAL = {'migrant-housing-area', 'migrant-bathing', 'migrant-internet'}
FIELD = r"(?:'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"|[-A-Za-z0-9_.]+)"


def field(line, key):
    match = re.search(r'\b' + re.escape(key) + r':\s*(' + FIELD + r')', line)
    if not match:
        raise ValueError(f'Missing {key} in snapshot')
    return match.group(1)


def string(value):
    return ast.literal_eval(value) if value.startswith(("'", '"')) else value


def period_end(period):
    match = re.fullmatch(r'(\d{4})(?:-(?:Q([1-4])(?:–Q([2-4]))?|(\d{2})))?', period)
    if not match:
        raise ValueError(f'Invalid period: {period}')
    year, quarter, end_quarter, month = match.groups()
    if end_quarter and quarter != '1':
        raise ValueError(f'Invalid cumulative period: {period}')
    month = int(month) if month else (int(end_quarter or quarter) * 3 if quarter else 12)
    if not 1 <= month <= 12 or int(year) > dt.datetime.now(dt.timezone.utc).year:
        raise ValueError(f'Invalid period: {period}')
    return int(year), month


def replace_field(line, key, value):
    pattern = r'(\b' + re.escape(key) + r':\s*)' + FIELD
    result, count = re.subn(pattern, lambda match: match.group(1) + json.dumps(value, ensure_ascii=False, allow_nan=False), line)
    if count != 1:
        raise ValueError(f'Ambiguous {key} in snapshot')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('candidates', nargs='+', type=Path)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--allow-older-final', action='store_true')
    args = parser.parse_args()
    content = SNAPSHOT.read_text(encoding='utf-8')
    lines = content.splitlines(keepends=True)
    constants = dict(re.findall(r"^const (\w+) = '([^']+)';$", content, re.M))
    history_locations = {}
    for index, line in enumerate(lines):
        match = re.fullmatch(r'\s*"(rail-passengers|library-loans)":\s*(\[.*\])(,?)\s*', line)
        if match:
            history_locations[match.group(1)] = index
    if set(history_locations) != {'rail-passengers', 'library-loans'}:
        raise ValueError('Missing historical series')
    locations = {}
    for index, line in enumerate(lines):
        match = re.search(r"\{ id: '([^']+)'", line)
        if match:
            if match.group(1) in locations:
                raise ValueError('Duplicate snapshot ID')
            locations[match.group(1)] = index
    candidates = []
    for path in args.candidates:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, list) or not data:
            raise ValueError(f'Empty or invalid candidates: {path}')
        candidates.extend(data)
    ids = [row.get('id') for row in candidates]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate candidate IDs')
    for group in GROUPS:
        present = group.intersection(ids)
        if present and present != group:
            raise ValueError(f'Incomplete comparison group: {sorted(group - present)}')
        if present and len({row['period'] for row in candidates if row['id'] in group}) != 1:
            raise ValueError(f'Mixed comparison periods: {sorted(group)}')
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    changed = {}
    for row in candidates:
        if not isinstance(row, dict) or set(row) - {'id', 'value', 'period', 'status', 'sourceUrl', 'label', 'description'}:
            raise ValueError('Unexpected candidate fields')
        key = row.get('id')
        if key not in locations:
            raise ValueError(f'Unknown candidate ID: {key}')
        value, period, status, url = (row.get(k) for k in ('value', 'period', 'status', 'sourceUrl'))
        if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 1e12:
            raise ValueError(f'Invalid value: {key}')
        if value < 0 and key not in SIGNED:
            raise ValueError(f'Negative value is invalid: {key}')
        if not isinstance(period, str) or not isinstance(status, str) or not status or len(status) > 60:
            raise ValueError(f'Invalid metadata: {key}')
        pattern = (r'\d{4}-\d{2}' if key in MONTHLY else
                   r'\d{4}-Q[1-4]' if key in QUARTERLY else
                   r'\d{4}(?:-Q1(?:–Q[23])?)?' if key in INCOME else r'\d{4}')
        if not re.fullmatch(pattern, period):
            raise ValueError(f'Wrong frequency for {key}: {period}')
        parsed = urlsplit(url if isinstance(url, str) else '')
        if parsed.scheme != 'https' or parsed.hostname not in ALLOWED_HOSTS or parsed.username or parsed.password:
            raise ValueError(f'Invalid official source: {key}')
        for name in ('label', 'description'):
            if name in row and (not isinstance(row[name], str) or not row[name] or len(row[name]) > 500):
                raise ValueError(f'Invalid {name}: {key}')
        index = locations[key]
        line = lines[index]
        old_period = string(field(line, 'period'))
        if period_end(period) < period_end(old_period):
            if (args.allow_older_final and status == '已公布' and string(field(line, 'status')).startswith('初步')
                    and re.fullmatch(r'\d{4}', period) and re.fullmatch(r'\d{4}', old_period)
                    and int(old_period) - int(period) == 1):
                continue
            raise ValueError(f'Candidate period is older than snapshot: {key} {period} < {old_period}')
        if period == old_period and status.startswith('初步') and string(field(line, 'status')) == '已公布':
            continue
        old_value = float(field(line, 'value'))
        old_source = string(field(line, 'sourceUrl'))
        old_source = constants.get(old_source, old_source)
        fields = {k: row[k] for k in ('value', 'period', 'status', 'sourceUrl', 'label', 'description') if k in row}
        description_changed = key in {'age-60-plus', 'pm25', 'air-quality', 'water-quality'} and 'description' in row and string(field(line, 'description')) != row['description']
        research_source_changed = key in {'rd-spending', 'rd-gdp-share'} and status == '已公布' and url != old_source
        quarter_source_changed = key in QUARTERLY and urlsplit(url).path.rsplit('/', 1)[-1] != urlsplit(old_source).path.rsplit('/', 1)[-1]
        health_source_changed = key in {'life-expectancy', 'beds', 'doctors', 'nurses', 'health-visits'} and parsed.hostname == 'www.nhc.gov.cn' and old_source != url
        sample_source_changed = key in POPULATION_SAMPLE and url != old_source
        culture_source_changed = key == 'library-loans' and url != old_source
        insurance_source_changed = key in INSURANCE_FINAL and parsed.hostname == 'www.nhsa.gov.cn' and old_source != url
        migrant_source_changed = key in MIGRANT_FINAL and old_source != url
        if value == old_value and period == old_period and status == string(field(line, 'status')) and not description_changed and not research_source_changed and not quarter_source_changed and not health_source_changed and not sample_source_changed and not culture_source_changed and not insurance_source_changed and not migrant_source_changed:
            continue
        if key in history_locations and period_end(period) > period_end(old_period):
            history_index = history_locations[key]
            match = re.fullmatch(r'(\s*"[^\"]+":\s*)(\[.*\])(,?)(\s*)', lines[history_index])
            if not match:
                raise ValueError(f'Invalid historical series: {key}')
            records = json.loads(match.group(2))
            if not isinstance(records, list) or any(not isinstance(item, dict) or set(item) != {'period', 'value', 'status', 'sourceUrl'} for item in records):
                raise ValueError(f'Invalid historical record: {key}')
            records = [item for item in records if item['period'] != old_period]
            records.append({'period': old_period, 'value': old_value, 'status': string(field(line, 'status')), 'sourceUrl': old_source})
            records.sort(key=lambda item: period_end(item['period']))
            lines[history_index] = match.group(1) + json.dumps(records[-9:], ensure_ascii=False, separators=(',', ':')) + match.group(3) + match.group(4)
        for name, val in fields.items():
            line = replace_field(line, name, val)
        if re.search(r'\bcheckedAt:', line):
            line = replace_field(line, 'checkedAt', today)
        else:
            line = re.sub(r'\s*}(,?\s*)$', lambda m: f', checkedAt: "{today}" }}' + m.group(1), line)
        lines[index] = line
        changed[key] = row
    if 'rd-spending' in changed and changed['rd-spending']['status'] == '已公布':
        url = changed['rd-spending']['sourceUrl']
        if "'" in url:
            raise ValueError('Invalid research source URL')
        indices = [i for i, line in enumerate(lines) if re.match(r"^const rd = '[^']+';", line)]
        if len(indices) != 1:
            raise ValueError('Missing previous research source')
        lines[indices[0]] = f"const rd = '{url}';\n"
    sample_changes = POPULATION_SAMPLE.intersection(changed)
    if sample_changes:
        urls = {changed[key]['sourceUrl'] for key in sample_changes}
        if len(urls) != 1:
            raise ValueError('Population sample candidates have different sources')
        url = urls.pop()
        if "'" in url:
            raise ValueError('Invalid population sample source URL')
        indices = [i for i, line in enumerate(lines) if re.match(r"^const populationSample = '[^']+';", line)]
        if len(indices) != 1:
            raise ValueError('Missing previous population sample source')
        # An independently accepted subgroup must not rewrite other observations' provenance.
        if url != constants['populationSample']:
            for key in POPULATION_SAMPLE - sample_changes:
                index = locations[key]
                if field(lines[index], 'sourceUrl') == 'populationSample':
                    lines[index] = replace_field(lines[index], 'sourceUrl', constants['populationSample'])
        lines[indices[0]] = f"const populationSample = '{url}';\n"
    if 'gdp-quarter-growth' in changed:
        url = changed['gdp-quarter-growth']['sourceUrl']
        if "'" in url:
            raise ValueError('Invalid GDP source URL')
        indices = [i for i, line in enumerate(lines) if re.match(r"^const quarter = '[^']+';", line)]
        if len(indices) != 1:
            raise ValueError('Missing previous GDP source')
        lines[indices[0]] = f"const quarter = '{url}';\n"
    for group in GROUPS:
        periods = {string(field(lines[locations[key]], 'period')) for key in group}
        if len(periods) != 1:
            raise ValueError(f'Updated comparison group would mix periods: {sorted(group)}')
    for key, highlight in (('gdp-quarter-growth', 'gdpGrowth'), ('cpi', 'cpi')):
        if key not in changed:
            continue
        indexes = [i for i, line in enumerate(lines) if re.match(r'\s*' + highlight + r':\s*\{', line)]
        if len(indexes) != 1:
            raise ValueError(f'Missing homepage highlight: {highlight}')
        i = indexes[0]
        for name in ('value', 'period', 'status', 'sourceUrl'):
            lines[i] = replace_field(lines[i], name, changed[key][name])
        if highlight == 'gdpGrowth':
            lines[i] = replace_field(lines[i], 'description', '當季按年實質增長，不是累計增長。')
    if not changed:
        print('China snapshot unchanged')
        return
    print('Changed: ' + ', '.join(sorted(changed)))
    if args.write:
        candidate = ''.join(lines)
        temporary = SNAPSHOT.with_suffix('.js.tmp')
        try:
            temporary.write_text(candidate, encoding='utf-8', newline='\n')
            temporary.replace(SNAPSHOT)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f'China candidate rejected: {error}', file=sys.stderr)
        sys.exit(1)
