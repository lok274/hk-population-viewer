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
    *[(f'society-{group}', 'update_china_society.py', group) for group in ('education', 'health', 'environment', 'technology', 'culture', 'education-final', 'insurance-final', 'research-final')],
]


def collect(source):
    name, script, group = source
    cmd = [sys.executable, str(ROOT / 'scripts' / script), '--json']
    if group:
        cmd.extend(['--group', group])
    if group in {'research-final', 'quarter'}:
        anchor = 'rd' if group == 'research-final' else 'quarter'
        match = re.search(r"^const " + anchor + r" = '([^']+)';$", (ROOT / 'dist' / 'china-snapshot.js').read_text(encoding='utf-8'), re.M)
        if not match:
            return name, None, 'Last official bulletin URL is missing'
        cmd.extend(['--previous-url', match.group(1)])
    env = {**os.environ, 'PYTHONUTF8': '1'}
    try:
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding='utf-8', env=env, timeout=180)
        if result.returncode:
            return name, None, result.stderr.strip() or f'exit {result.returncode}'
        return name, result.stdout, None
    except (OSError, subprocess.TimeoutExpired, UnicodeError) as error:
        return name, None, str(error)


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
