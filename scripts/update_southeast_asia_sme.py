"""Refresh the Southeast Asia series in ADB's official SME Monitor annexes."""

import argparse
import io
import json
import re
import sys
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from pypdf import PdfReader
from pypdf.errors import PdfReadError


ADB = "https://www.adb.org"
PUBLICATIONS = ADB + "/publications/series/asia-small-medium-sized-enterprise-monitor"
SNAPSHOT = Path(__file__).resolve().parents[1] / "dist/southeast-asia-sme-snapshot.js"
EXPORT = "export const southeastAsiaSme = "
COUNTRIES = {
    "Brunei Darussalam": "BN",
    "Cambodia": "KH",
    "Indonesia": "ID",
    "Lao People's Democratic Republic": "LA",
    "Malaysia": "MY",
    "Myanmar": "MM",
    "Philippines": "PH",
    "Singapore": "SG",
    "Thailand": "TH",
    "Timor-Leste": "TL",
    "Viet Nam": "VN",
}
REQUIRED_COUNTRIES = set(COUNTRIES) - {"Myanmar", "Timor-Leste"}
TABLES = {
    "A-1": (
        "MSMEs to Total Enterprises and MSME Employees to Total Workforce",
        "Scale of MSMEs Employment by MSMEs",
        2,
    ),
    "A-5": (
        "MSME Loans to Total Bank Loans and to GDP, and MSME Nonperforming Loans to Total MSME Loans",
        "MSME Loans to Total MSME Loans to GDP MSME NPLs",
        3,
    ),
}
SERIES = (
    ("sme-enterprise-share", "中小微企佔企業比例", "中小微企佔當地企業總數的比例。"),
    ("sme-employment-share", "中小微企僱員佔比", "採亞洲開發銀行附表的就業分母（total workforce），各國實際涵蓋範圍依國別表。"),
    ("sme-loan-share", "中小微企貸款佔銀行貸款比例", "中小微企貸款餘額佔當地銀行貸款的比例。"),
)
NOTES = {
    ("ID", "sme-enterprise-share"): "印尼 2019 年資料來自合作社及中小企部，2021 年起採 8 月全國勞動力調查。",
    ("ID", "sme-employment-share"): "印尼 2019 年數字列於 2025 年區域附表，國別表由 2020 年起列出。圖表將兩段分開。",
    ("TH", "sme-loan-share"): "泰國以商業銀行貸款計算此比例；國別表的貸款金額另涵蓋公共金融機構。",
}


def fetch(url, accept, referer=None):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": accept}
    if referer:
        headers["Referer"] = referer
    limit = 30 * 1024 * 1024
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers=headers), timeout=45) as response:
                final_url = urlparse(response.geturl())
                if (final_url.scheme, final_url.netloc) != ("https", "www.adb.org"):
                    raise ValueError(f"ADB source redirected off the official host: {url}")
                contents = response.read(limit + 1)
            if len(contents) > limit:
                raise ValueError(f"ADB response exceeds the download limit: {url}")
            return contents
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def latest_report():
    index = fetch(PUBLICATIONS, "text/html").decode("utf-8")
    editions = re.findall(
        r'href="(?:https://www\.adb\.org)?(/publications/asia-sme-monitor-(20[0-9]{2})[-a-z0-9]*)"',
        index,
    )
    if not editions:
        raise ValueError("ADB annual publication links are missing")
    year = max(int(edition) for _, edition in editions)
    path = f"/publications/asia-sme-monitor-{year}"
    if (path, str(year)) not in editions:
        raise ValueError(f"Review the ADB publication listing for {year}; the annual report link has changed")
    publication = ADB + path
    html = fetch(publication, "text/html").decode("utf-8")
    paths = set(re.findall(
        rf'href="(?:https://www\.adb\.org)?(/sites/default/files/publication/\d+/asia-sme-monitor-{year}\.pdf)"',
        html,
    ))
    if len(paths) != 1:
        raise ValueError(f"Review the official PDF link for the ADB {year} report: {publication}")
    return year, publication, ADB + paths.pop()


def layout_lines(page):
    return [
        " ".join(line.replace("’", "'").split())
        for line in page.extract_text(extraction_mode="layout").splitlines()
        if line.strip()
    ]


def parse_rows(reader, toc, table, report_year):
    title, column_titles, groups = TABLES[table]
    entry = re.compile(rf"{table} {re.escape(title)} (\d+)")
    labels = {match[1] for line in toc if (match := entry.fullmatch(line))}
    if len(labels) != 1:
        raise ValueError(f"Expected one ADB table of contents entry for {table}")
    label = labels.pop()
    indexes = [i for i, page_label in enumerate(reader.page_labels) if page_label == label]
    if len(indexes) != 1:
        raise ValueError(f"Unable to locate unique printed page {label} for {table}")
    index = indexes[0]
    lines = layout_lines(reader.pages[index])
    if not {f"{table}. {title}", "(% per year)", column_titles}.issubset(lines):
        raise ValueError(f"Unexpected ADB title, columns, or unit for {table} on printed page {label}")
    heading = next((line.split() for line in lines if re.fullmatch(r"20\d{2}(?: 20\d{2})+", line)), [])
    years = list(dict.fromkeys(heading))
    if (
        len(years) < 2
        or years != [str(year) for year in range(int(years[0]), int(years[-1]) + 1)]
        or int(years[-1]) > report_year
        or heading != years * groups
    ):
        raise ValueError(f"Unexpected ADB year columns in {table}: {heading}")
    start = next((i for i, line in enumerate(lines) if line.startswith("Southeast Asia ")), None)
    end = next((i for i, line in enumerate(lines) if line.startswith("The Pacific ")), None)
    if start is None or end is None or start >= end:
        raise ValueError(f"Unable to locate the Southeast Asia section in {table}")
    region = lines[start + 1:end]
    countries = "|".join(map(re.escape, COUNTRIES))
    row_pattern = re.compile(rf"({countries}) (.+)")
    rows = {}
    while region:
        row = region.pop(0)
        if row.startswith("Lao People's ") and region[:2] == ["Democratic", "Republic"]:
            row = row.replace("Lao People's ", "Lao People's Democratic Republic ", 1)
            del region[:2]
        match = row_pattern.fullmatch(row)
        if not match:
            raise ValueError(f"Unrecognized Southeast Asia row in {table}: {row}")
        country, cells = match[1], match[2].split()
        if country in rows or len(cells) != len(heading):
            raise ValueError(f"Unexpected cell count or duplicate for {country} in {table}")
        values = []
        for cell in cells:
            if cell in {"…", "..."}:
                values.append(None)
            elif re.fullmatch(r"\d+(?:\.\d+)?", cell) and 0 <= float(cell) <= 100:
                values.append(float(cell))
            else:
                raise ValueError(f"Unrecognized value for {country} in {table}: {cell}")
        rows[country] = values
    if REQUIRED_COUNTRIES - rows.keys():
        raise ValueError(f"ADB rows missing in {table}: {sorted(REQUIRED_COUNTRIES - rows.keys())}")
    return years, rows, index + 1


def observations(report_year, publication, pdf_url):
    document = fetch(pdf_url, "application/pdf", referer=publication)
    if not document.startswith(b"%PDF-"):
        raise ValueError(f"ADB did not provide a PDF for {report_year}: {pdf_url}")
    reader = PdfReader(io.BytesIO(document))
    metadata = reader.metadata
    if not metadata or f"Asia Small and Medium-Sized Enterprise Monitor {report_year}" not in (metadata.title or ""):
        raise ValueError(f"Unexpected ADB document title for {report_year}")
    toc = [line for page in reader.pages[:12] for line in layout_lines(page)]
    enterprises = parse_rows(reader, toc, "A-1", report_year)
    lending = parse_rows(reader, toc, "A-5", report_year)
    data = {code: [] for code in COUNTRIES.values()}
    first_years = {}
    for (years, rows, page), series_index, group in ((enterprises, 0, 0), (enterprises, 1, 1), (lending, 2, 0)):
        series_id, label, definition = SERIES[series_index]
        first_years[series_id] = years[0]
        for country, values in rows.items():
            code = COUNTRIES[country]
            selected = values[group * len(years):(group + 1) * len(years)]
            if all(value is None for value in selected):
                continue
            definition_note = NOTES.get((code, series_id), "")
            data[code].append({
                "id": series_id,
                "label": label,
                "unit": "%",
                "description": definition + "企業分類及統計範圍按各地資料來源。" + definition_note,
                "source": f"{pdf_url}#page={page}",
                "observations": [
                    {
                        "year": year,
                        "value": value,
                        "status": (
                            "缺數" if value is None
                            else "B" if (code, series_id, year) == ("ID", "sme-employment-share", "2020")
                            else "官方公布"
                        ),
                    }
                    for year, value in zip(years, selected, strict=True)
                ],
            })
    return data, first_years


def retain_old_windows(previous, year, data, first_years):
    if year < previous["publicationYear"]:
        raise ValueError("ADB publication series returned an earlier edition")
    series_order = {series[0]: index for index, series in enumerate(SERIES)}
    for code, existing in previous["data"].items():
        candidates = {series["id"]: series["observations"] for series in data[code]}
        for series in existing:
            series_id = series["id"]
            current = candidates.get(series_id, [])
            numeric_years = {row["year"] for row in current if row["value"] is not None}
            previous_years = {row["year"] for row in series["observations"] if row["value"] is not None}
            if not current and max(previous_years) < first_years[series_id]:
                data[code].append(series)
                continue
            if not current or max(numeric_years) < max(previous_years):
                raise ValueError(f"{code} {series_id} unexpectedly lost its latest observation")
            in_window = {year for year in previous_years if year >= current[0]["year"]}
            if in_window - numeric_years:
                raise ValueError(f"{code} {series_id} unexpectedly lost {sorted(in_window - numeric_years)}")
        data[code].sort(key=lambda series: series_order[series["id"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write a candidate snapshot if data changed")
    args = parser.parse_args()
    try:
        previous = None
        if SNAPSHOT.exists():
            text = SNAPSHOT.read_text(encoding="utf-8").strip()
            if not text.startswith(EXPORT) or not text.endswith(";"):
                raise ValueError("Unrecognized existing SME snapshot")
            previous = json.loads(text[len(EXPORT):-1])
        year, publication, pdf_url = latest_report()
        data, first_years = observations(year, publication, pdf_url)
        if previous:
            retain_old_windows(previous, year, data, first_years)
        candidate = {"publicationYear": year, "publication": publication, "data": data}
        changed = not previous or candidate != {key: previous[key] for key in candidate}
        if args.write and changed:
            payload = {"checkedAt": date.today().isoformat(), **candidate}
            with io.StringIO() as contents:
                contents.write(EXPORT)
                json.dump(payload, contents, ensure_ascii=False, indent=2)
                contents.write(";\n")
                temporary = SNAPSHOT.with_suffix(".tmp")
                temporary.write_text(contents.getvalue(), encoding="utf-8", newline="\n")
            temporary.replace(SNAPSHOT)
        covered = sum(bool(series) for series in data.values())
        print(f"ADB SME Monitor {year}: {covered}/{len(data)} countries have observations; changed={changed}; written={args.write and changed}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, PdfReadError) as error:
        print(f"ADB SME refresh failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
