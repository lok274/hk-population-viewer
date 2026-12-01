"""Collect independent official candidates and prepare one reviewable snapshot."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ('population', 'update_china_population_detail.py', None),
    *[(f'economy-{group}', 'update_china_economy.py', group) for group in ('annual', 'quarter', 'monthly', 'price', 'income')],
    *[(f'society-{group}', 'update_china_society.py', group) for group in ('education', 'health', 'environment', 'technology', 'culture', 'fiscal', 'annual-price', 'transport', 'development-detail', 'development-prices', 'education-final', 'education-finance-final', 'population-sample-final', 'insurance-final', 'insurance-detail-final', 'migrant-final', 'research-final', 'culture-final')],
    ('society-health-final', 'update_china_health.py', None),
]


def collect(source):
    name, script, group = source
    cmd = [sys.executable, str(ROOT / 'scripts' / script), '--json']
    if group:
        cmd.extend(['--group', group])
    if name == 'society-health-final':
        match = re.search(r"^const health = '([^']+)';$", (ROOT / 'dist' / 'china-snapshot.js').read_text(encoding='utf-8'), re.M)
        if not match:
            return name, None, 'Last national health bulletin URL is missing'
        cmd.extend(['--official-url', match.group(1)])
    if group in {'research-final', 'quarter', 'population-sample-final'}:
        anchor = {'research-final': 'rd', 'quarter': 'quarter', 'population-sample-final': 'populationSample'}[group]
        match = re.search(r"^const " + anchor + r" = '([^']+)';$", (ROOT / 'dist' / 'china-snapshot.js').read_text(encoding='utf-8'), re.M)
        if not match:
            return name, None, 'Last official bulletin URL is missing'
        cmd.extend(['--previous-url', match.group(1)])
    if group == 'migrant-final':
        from apply_china_candidates import field, string
        lines = (ROOT / 'dist' / 'china-snapshot.js').read_text(encoding='utf-8').splitlines()
        found = [line for line in lines if "id: 'migrant-housing-area'" in line]
        if len(found) != 1:
            return name, None, 'Last migrant survey URL is missing or ambiguous'
        cmd.extend(['--previous-url', string(field(found[0], 'sourceUrl'))])
    env = {**os.environ, 'PYTHONUTF8': '1'}
    for attempt in range(2):
        try:
            # The provincial health bulletin is sometimes served slowly; both copies must be checked.
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding='utf-8', env=env,
                                    timeout=600 if name == 'society-health-final' else 180)
            if not result.returncode:
                return name, result.stdout, None
            error = result.stderr.strip() or f'exit {result.returncode}'
            transient = any(marker in error.lower() for marker in ('urlopen error', 'http error 500', 'http error 502', 'http error 503', 'http error 504', 'http error 429', 'timed out'))
        except (OSError, subprocess.TimeoutExpired, UnicodeError) as exc:
            error = str(exc)
            transient = isinstance(exc, (OSError, subprocess.TimeoutExpired))
        if attempt == 0 and transient:
            print(f'Retrying {name} after a connection failure', file=sys.stderr)
            continue
        return name, None, error


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    failures = []
    with tempfile.TemporaryDirectory(prefix='china-candidates-') as directory:
        paths = []
        with ThreadPoolExecutor(max_workers=3) as executor:
            for name, candidate, error in executor.map(collect, SOURCES):
                if error:
                    failures.append(name)
                    print(f'FAILED {name}: {error}', file=sys.stderr)
                    continue
                path = Path(directory) / (name + '.json')
                path.write_text(candidate, encoding='utf-8')
                paths.append((name, str(path)))
                print(f'OK {name}')
        if not paths:
            raise ValueError('No official sources succeeded')
        for name, path in paths:
            cmd = [sys.executable, str(ROOT / 'scripts' / 'apply_china_candidates.py'), path]
            if args.write:
                cmd.append('--write')
            if name.endswith('-final'):
                cmd.append('--allow-older-final')
            result = subprocess.run(cmd, cwd=ROOT, env={**os.environ, 'PYTHONUTF8': '1'})
            if result.returncode:
                failures.append(name)
                print(f'FAILED {name}: candidate validation rejected', file=sys.stderr)
    if failures:
        print('Some sources failed; existing values for those sources were preserved.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError) as error:
        print(f'China refresh failed: {error}', file=sys.stderr)
        sys.exit(1)
