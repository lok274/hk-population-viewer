"""Refresh the German BGR published point-in-time oil and gas reserves."""

import argparse
from datetime import datetime
from io import BytesIO
import json
import math
import re
import subprocess
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from openpyxl import load_workbook

from world_snapshot import annual_window, read_catalog, read_topic, write_topic


BGR_TOPIC_FILE = 'physical-fuel-reserves'
BGR_HOST = 'www.bgr.bund.de'
BGR_ALTERNATE_HOST = 'bgr.bund.de'
BGR_DOI_PREFIX = '10.25928'
BGR_SERIES = {
    'Erdöl': ('bgr-oil-reserves', '石油儲量', '百萬公噸', 'Mt',
              '年末石油儲量，涵蓋 BGR 統計的常規及非常規石油，包括油砂。'),
    'Erdgas': ('bgr-natural-gas-reserves', '天然氣儲量', '十億立方米', 'Mrd. m³',
               '年末天然氣儲量，涵蓋 BGR 統計的常規及非常規天然氣。'),
}
# The official notes use German names, including two distinct Congo entries.
BGR_ECONOMIES = dict(line.split('|') for line in '''Afghanistan|AFG
Ägypten|EGY
Albanien|ALB
Algerien|DZA
Angola|AGO
Äquatorialguinea|GNQ
Argentinien|ARG
Armenien|ARM
Aserbaidschan|AZE
Äthiopien|ETH
Australien|AUS
Bahrain|BHR
Bangladesch|BGD
Barbados|BRB
Belarus|BLR
Belgien|BEL
Belize|BLZ
Benin|BEN
Bolivien|BOL
Bosnien & Herzegowina|BIH
Botsuana|BWA
Brasilien|BRA
Brunei|BRN
Bulgarien|BGR
Chile|CHL
China|CHN
Côte d'Ivoire|CIV
Dänemark|DNK
Deutschland|DEU
Dominikanische Republik|DOM
Ecuador|ECU
Eritrea|ERI
Estland|EST
Falklandinseln|FLK
Frankreich|FRA
(Französisch-) Guyana|GUF
Gabun|GAB
Gambia|GMB
Georgien|GEO
Ghana|GHA
Grenada|GRD
Griechenland|GRC
Grönland|GRL
Guatemala|GTM
Guinea|GIN
Guinea-Bissau|GNB
Guyana|GUY
Haiti|HTI
Indien|IND
Indonesien|IDN
Irak|IRQ
Iran|IRN
Irland|IRL
Israel|ISR
Italien|ITA
Japan|JPN
Jemen|YEM
Jordanien|JOR
Kambodscha|KHM
Kamerun|CMR
Kanada|CAN
Kasachstan|KAZ
Katar|QAT
Kenia|KEN
Kirgisistan|KGZ
Kolumbien|COL
Komoren|COM
Kongo, Demokratische Republik|COD
Kongo, Republik|COG
Korea, Demokratische Volksrepublik|PRK
Korea, Republik|KOR
Kroatien|HRV
Kuba|CUB
Kuwait|KWT
Laos|LAO
Libanon|LBN
Liberia|LBR
Libyen|LBY
Litauen|LTU
Madagaskar|MDG
Malaysia|MYS
Mali|MLI
Malta|MLT
Marokko|MAR
Mauretanien|MRT
Mexiko|MEX
Mongolei|MNG
Mosambik|MOZ
Myanmar|MMR
Namibia|NAM
Neuseeland|NZL
Niederlande|NLD
Niger|NER
Nigeria|NGA
Norwegen|NOR
Oman|OMN
Österreich|AUT
Pakistan|PAK
Palästinensische Gebiete|PSE
Panama|PAN
Papua-Neuguinea|PNG
Paraguay|PRY
Peru|PER
Philippinen|PHL
Polen|POL
Portugal|PRT
Puerto Rico|PRI
Republik Moldau|MDA
Ruanda|RWA
Rumänien|ROU
Russische Föderation|RUS
São Tomé und Príncipe|STP
Saudi-Arabien|SAU
Schweden|SWE
Senegal|SEN
Serbien|SRB
Seychellen|SYC
Sierra Leone|SLE
Simbabwe|ZWE
Slowakei|SVK
Slowenien|SVN
Somalia|SOM
Spanien|ESP
Sri Lanka|LKA
Sudan|SDN
Südafrika|ZAF
Südsudan|SSD
Suriname|SUR
Syrien|SYR
Tadschikistan|TJK
Taiwan|TWN
Tansania|TZA
Thailand|THA
Timor-Leste|TLS
Togo|TGO
Trinidad und Tobago|TTO
Tschad|TCD
Tschechien|CZE
Tunesien|TUN
Türkei|TUR
Turkmenistan|TKM
Uganda|UGA
Ukraine|UKR
Ungarn|HUN
Uruguay|URY
Usbekistan|UZB
Venezuela|VEN
Vereinigte Arabische Emirate|ARE
Vereinigte Staaten|USA
Vereinigtes Königreich|GBR
Vietnam|VNM
Zypern|CYP'''.splitlines())


def discover_workbook():
    query = urlencode({'prefix': BGR_DOI_PREFIX, 'query': 'titles.title:Energiedaten', 'page[size]': 100})
    request = Request(f'https://api.datacite.org/dois?{query}', headers={'User-Agent': 'GlobalEconomiesData/1.0'})
    with urlopen(request, timeout=30) as response:
        catalog = json.load(response)
    if catalog['meta']['totalPages'] != 1:
        raise ValueError('Incomplete BGR DOI catalogue')
    releases = {}
    for item in catalog['data']:
        match = re.fullmatch(r'10\.25928/es-(\d{4})-tab', item['id'])
        if match is None:
            continue
        attributes = item['attributes']
        edition = match[1]
        if not any(title['title'].startswith(f'BGR Energiedaten {edition}') for title in attributes['titles']):
            raise ValueError(f'Unexpected BGR title for {item["id"]}')
        releases[edition] = (item['id'], attributes)
    edition = max(releases)
    doi, attributes = releases[edition]
    url = urlsplit(attributes['url'])
    if (url.scheme != 'https' or url.netloc != BGR_HOST
            or not re.fullmatch(rf'/[A-Za-z0-9/_-]*/energiedaten_{edition}\.(?:xlsx|html)', url.path)):
        raise ValueError(f'Unexpected BGR workbook path for {doi}')
    download = f'https://{BGR_HOST}{url.path.rsplit(".", 1)[0]}.xlsx?__blob=publicationFile&v=1'
    accession = datetime.fromisoformat(attributes['created']).date().isoformat()
    return edition, doi, str(attributes['publicationYear']), accession, download


def reserve_rows(rows, economy_codes):
    header = next(rows)
    if header[:5] != ('Ländergruppe', 'Land/Region', 'Förderung', 'Kumulierte Förderung', 'Reserven'):
        raise ValueError('Unexpected BGR reserve table columns')
    data = {}
    for group, country, _, _, value in rows:
        if country is None or group == '–' or country == 'Sudan & Südsudan':
            continue
        code = BGR_ECONOMIES.get(country.strip())
        if code is None:
            raise ValueError(f'Unmapped BGR economy: {country}')
        if code not in economy_codes:
            continue
        if code in data:
            raise ValueError(f'Duplicate BGR economy: {country}')
        if type(value) in (int, float) and math.isfinite(value) and value >= 0:
            data[code] = (value, '', '')
        elif value in (None, '–', 'k. A.'):
            data[code] = (None, '', f'BGR 未列出數值（{value}）。' if value is not None else '')
        elif isinstance(value, str) and re.fullmatch(r'<\s*\d+(?:,\d+)?', value):
            data[code] = (None, '', f'BGR 公布為 {value.replace(",", ".")}。')
        else:
            raise ValueError(f'Unexpected BGR reserve observation for {country}: {value!r}')
    return data


def read_workbook(content, doi, economy_codes):
    with BytesIO(content) as stream:
        workbook = load_workbook(stream, read_only=True, data_only=True)
        try:
            contents = [row[0] for row in workbook['Inhalt'].iter_rows(max_row=5, max_col=1, values_only=True)]
            reference = re.fullmatch(r'\(Datenstand:\s*(\d{4})\)', contents[1] or '')
            if reference is None or contents[4] != f'doi:{doi}':
                raise ValueError('BGR workbook does not match its DOI or reference year')
            year = int(reference[1])
            tables = {}
            for name, (*_, unit, _description) in BGR_SERIES.items():
                matches = []
                for sheet in workbook:
                    if not sheet.title.startswith('A-') or f'Übersicht {name} ' not in sheet.title:
                        continue
                    rows = sheet.iter_rows(max_col=5, values_only=True)
                    title = next(rows)[0]
                    table = re.fullmatch(rf'(A-\d+): Übersicht {name} {year} \[{re.escape(unit)}\]', title or '')
                    if table is not None:
                        matches.append((table[1], reserve_rows(rows, economy_codes)))
                if len(matches) != 1:
                    raise ValueError(f'Expected one BGR {name} reserves table in the workbook')
                tables[name] = matches[0]
            return year, tables
        finally:
            workbook.close()


def download_workbook(download):
    official = urlsplit(download)
    attempts = (
        (download, ()),
        (official._replace(netloc=BGR_ALTERNATE_HOST).geturl(), ('--http1.1',)),
        (official._replace(query='__blob=publicationFile').geturl(),
         ('--http1.1', '--tlsv1.2', '--tls-max', '1.2')),
    )
    failures = []
    for address, connection_options in attempts:
        reply = subprocess.run(
            ['curl', '--fail', '--silent', '--show-error', '--proto', '=https', '--proto-redir', '=https',
             '--location', '--max-redirs', '6', '--cookie', '', '--connect-timeout', '12', '--max-time', '45',
             '--max-filesize', '5000000', '--write-out', '\n%{url_effective}', *connection_options, address],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        host = urlsplit(address).netloc
        if reply.returncode:
            failures.append(f'{host}: {reply.stderr.decode("utf-8", errors="replace").strip() or reply.returncode}')
            continue
        workbook, _, effective_url = reply.stdout.rpartition(b'\n')
        final = urlsplit(effective_url.decode('ascii'))
        if final.scheme != 'https' or final.netloc not in (BGR_HOST, BGR_ALTERNATE_HOST):
            raise ValueError('BGR download redirected away from the official hosts')
        if workbook.startswith(b'PK\x03\x04'):
            if failures:
                print(f'BGR workbook recovered through {host} after {len(failures)} unsuccessful download attempt(s).')
            return workbook
        failures.append(f'{host}: response is not an XLSX file')
    raise RuntimeError('Unable to download the official BGR workbook: ' + ' | '.join(failures))


def refresh_reserves(economy_codes, write):
    edition, doi, published, accession, download = discover_workbook()
    workbook = download_workbook(download)
    year, tables = read_workbook(workbook, doi, economy_codes)
    previous = read_topic(BGR_TOPIC_FILE)
    if previous.get('databaseUpdatedAt', '') > accession:
        raise ValueError('BGR DOI accession date moved backwards')
    series = {}
    citation = f'BGR（{published}），BGR Energiedaten {edition}，doi:{doi}'
    for name, (series_id, label, unit, _, description) in BGR_SERIES.items():
        table, current = tables[name]
        coverage = sum(row[0] is not None for row in current.values())
        if coverage < 75:
            raise ValueError(f'BGR reserve coverage unexpectedly low for {series_id}: {coverage}')
        old_series = previous.get('series', {}).get(series_id, {})
        data = {}
        revised = 0
        for code in sorted(economy_codes):
            history = {int(row[0]): row for row in old_series.get('data', {}).get(code, [])}
            if history and max(history) > year:
                raise ValueError(f'BGR reference year moved backwards for {series_id}')
            value, status, note = current.get(code, (None, '', ''))
            old = history.get(year, [None, None])[1]
            if old is not None and value is None:
                raise ValueError(f'BGR observation disappeared for {series_id}, {code}, {year}')
            revised += old is not None and old != value
            observation_source = f'BGR Energiedaten {edition}，表 {table}。'
            history[year] = [str(year), value, status, f'{note}{observation_source}' if code in current else '']
            data[code] = [history[period] for period in annual_window(year) if period in history]
        series[series_id] = {
            'id': series_id,
            'topic': 'resources',
            'label': label,
            'unit': unit,
            'description': description,
            'indicator': f'BGR {table} {name}',
            'frequency': '年度（年末）',
            'source': download,
            'sourceNoteLanguage': 'zh-Hant-HK',
            'sourceOrganization': '德國聯邦地質與自然資源研究所（BGR）',
            'sourceNote': f'{citation}，表 {table}。儲量以當時技術及經濟條件估算。',
            'databaseUpdatedAt': accession,
            'provider': 'BGR',
            'resourceGroup': '能源資源',
            'data': data,
        }
        print(f'review: {series_id} {year} year-end, {coverage} economies with observations, {revised} revised values')
    snapshot = {'databaseUpdatedAt': accession, 'series': series}
    if snapshot == previous:
        print('BGR fuel reserves are up to date.')
    elif write:
        write_topic(BGR_TOPIC_FILE, snapshot)
        print('Wrote validated BGR fuel reserves.')
    else:
        print('BGR fuel reserves have changes. Run with --write to save.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Write the validated BGR reserve snapshot.')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8')
    economy_codes = {economy['code'] for economy in read_catalog()['economies']}
    refresh_reserves(economy_codes, args.write)


if __name__ == '__main__':
    main()
