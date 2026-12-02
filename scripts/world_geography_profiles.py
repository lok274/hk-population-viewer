"""Read first-party geography explanations for the world economy pages."""

from html import escape
import json
import re

from world_industry_profiles import check_sources, object_without_duplicate_keys, require_text, source_list


def read_geography_profiles(directory):
    profiles = {}
    for path in sorted(directory.glob('*.json')):
        records = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=object_without_duplicate_keys)
        for code, record in records.items():
            try:
                if not re.fullmatch(r'[A-Z0-9]{3}', code) or code in profiles:
                    raise ValueError('Invalid or duplicate economy code')
                require_text(record, 'title', 'text')
                check_sources(record)
            except (AttributeError, KeyError, TypeError, ValueError) as error:
                raise ValueError(f'{path.name} ({code}): {error}') from error
            profiles[code] = record
    return profiles


def render_geography(record, studies):
    links = ' · '.join(f'<a href="./world-industry-studies.html#{study["id"]}">{escape(study["title"])}專題</a>' for study in studies)
    return '\n    '.join([
        '<section class="us-topic world-geography" id="geography-development" tabindex="-1">',
        '<h2>地理與發展</h2>',
        f'<h3>{escape(record["title"])}</h3>',
        f'<p>{escape(record["text"])}</p>',
        source_list(record['sources']),
        f'<p>{links}</p>' if links else '',
        '<details class="world-topic-details" id="geography-indicators">',
        '<summary>地理指標 · 5 項</summary>',
        '<div class="world-topic-panel"><p>各指標按實際可用年份顯示。'
        ' <noscript>請參閱下方的世界銀行資料庫。</noscript></p></div>',
        '</details>',
        '</section>',
    ])
