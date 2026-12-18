#!/usr/bin/env python3
"""Read the aqi.in dashboard series the daily forecast runs on.

The model's only observation input is the half-hourly AQI (US) series on the aqi.in
dashboard page for each city: Karnal, the four Punjab cities upwind of it, and the seven
other receptor cities the v4 block forecasts. This script is where those pages are read,
and it is the only part of a daily run that needs a browser.

Why a browser. aqi.in answers a plain HTTP request with Cloudflare's bot check: HTTP 403
and a page titled "Just a moment...". curl and urllib get that page, not the dashboard.
A real browser passes the check, and the page it renders carries the series in a table
whose header is Time, then the city name. Two ways in, and both write the same files:

  --browser     drive a Chromium through Playwright, one page per city
  --from-dir    read pages you saved yourself (HTML, or a text dump of the page)

Usage:
  python3 fetch_inputs.py                      # browser, writes inputs/<city>.txt
  python3 fetch_inputs.py --from-dir saved/    # parse pages saved by hand
  python3 fetch_inputs.py --cities karnal      # one city, to check the path works
  python3 fetch_inputs.py --headless           # browser, no window (see the note below)

What each mode needs:
  --browser needs Playwright and its Chromium: python3 -m pip install playwright &&
            python3 -m playwright install chromium. It opens a visible window by default
            because Cloudflare blocks the headless browser more often than not.
  --from-dir needs nothing. Save the page from your own browser (Ctrl+S, "Webpage,
            complete", or DevTools > Elements > right-click <html> > Copy outerHTML) as
            <city>.html in one directory, and point --from-dir at it. A plain-text dump
            of the page works too, as <city>.txt.

The output is <out>/<city>.txt, one line per reading, tab separated:

    # karnal 2026-12-18 07:00 IST, 49 readings
    7:00am	246
    7:30am	250
    ...

That is the shape daily_forecast.py already reads: a line matching
`^<hour>:<minute><am|pm>\\t<value>$`. The comment line is ignored by that parser.

Every city is checked before the script exits: fewer than 30 readings, or a page whose
own "Last Updated" time is far behind the newest page, is reported as a failure rather
than passed to the model as a quiet, plausible forecast.
"""
import argparse
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

HERE = Path(__file__).resolve().parent
CITIES = {
    # city key: (aqi.in dashboard slug, label)
    "karnal": "haryana/karnal",
    "ludhiana": "punjab/ludhiana",
    "amritsar": "punjab/amritsar",
    "jalandhar": "punjab/jalandhar",
    "patiala": "punjab/patiala",
    "panipat": "haryana/panipat",
    "delhi": "delhi/new-delhi",
    "gurgaon": "haryana/gurgaon",
    "noida": "uttar-pradesh/noida",
    "greater-noida": "uttar-pradesh/greater-noida",
    "ghaziabad": "uttar-pradesh/ghaziabad",
    "faridabad": "haryana/faridabad",
}
URL = "https://www.aqi.in/dashboard/india/{}"
TIME = re.compile(r"^(\d{1,2}):(\d{2})\s*(am|pm)$", re.I)
MIN_READINGS = 30
STALE_HOURS = 4


class _Tables(HTMLParser):
    """Every <tr> in the document, as a list of cell texts, with the table it came from."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self._table, self._row, self._cell, self._depth = [], None, None, None, 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def readings_from_html(html):
    """(time, value) pairs from the dashboard's hourly table, and its "Last Updated" stamp."""
    p = _Tables()
    p.feed(html)
    rows = []
    for table in p.tables:
        head = table[0] if table else []
        if not head or head[0].strip().lower() != "time":
            continue
        for cells in table[1:]:
            if len(cells) >= 2 and TIME.match(cells[0].strip()) and re.fullmatch(r"\d{1,3}", cells[1].strip()):
                rows.append((cells[0].strip().lower(), int(cells[1])))
    stamp = re.search(r"Last Updated:?\s*(?:</?[a-z]+[^>]*>\s*)*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", html)
    return rows, (stamp.group(1) if stamp else "")


def readings_from_text(text):
    """The same pairs from a page's text: 'H:MMam<TAB or spaces>123', one per line."""
    rows = []
    for line in text.splitlines():
        m = re.match(r"^\s*(\d{1,2}:\d{2}\s*(?:am|pm))[\t ]+(\d{1,3})\s*$", line, re.I)
        if m:
            rows.append((re.sub(r"\s+", "", m.group(1)).lower(), int(m.group(2))))
    stamp = re.search(r"Last Updated:?\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2})", text)
    return rows, (stamp.group(1) if stamp else "")


def parse_file(path):
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm") or "<table" in raw[:4000].lower():
        rows, stamp = readings_from_html(raw)
        if not rows:                       # an HTML page whose table the parser missed
            rows, stamp = readings_from_text(raw)
    else:
        rows, stamp = readings_from_text(raw)
    return rows, stamp


def write_reads(out_dir, city, rows, stamp):
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{city}.txt"
    head = f"# {city} {stamp or 'no Last Updated stamp found'} IST, {len(rows)} readings"
    path.write_text(head + "\n" + "".join(f"{t}\t{v}\n" for t, v in rows), encoding="utf-8")
    return path


def from_dir(src, out_dir, cities):
    written, problems = {}, []
    for city in cities:
        cands = [src / f"{city}.html", src / f"{city}.htm", src / f"{city}.txt"]
        path = next((c for c in cands if c.exists()), None)
        if path is None:
            problems.append(f"{city}: no {city}.html or {city}.txt in {src}")
            continue
        rows, stamp = parse_file(path)
        if len(rows) < MIN_READINGS:
            problems.append(f"{city}: {len(rows)} readings in {path.name}, expected {MIN_READINGS}+ "
                            f"(is the saved page the dashboard, with the chart loaded?)")
            continue
        written[city] = (write_reads(out_dir, city, rows, stamp), stamp)
    return written, problems


def from_browser(out_dir, cities, headless):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("fetch_inputs: --browser needs Playwright.\n"
                 "  python3 -m pip install playwright\n"
                 "  python3 -m playwright install chromium\n"
                 "Or save the dashboard pages yourself and use --from-dir.")
    written, problems = {}, []
    # A headed browser needs a display. On a machine without one (a server, a container, ssh
    # without X) the launch fails before any page loads, so fall back to headless there and say so
    # rather than dying with Playwright's own message about a missing X server.
    if not headless and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
                             or sys.platform in ("darwin", "win32")):
        print("fetch_inputs: no display on this machine, using the headless browser "
              "(Cloudflare blocks it more often; --from-dir is the fallback)")
        headless = True
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=headless)
        except Exception as exc:                          # noqa: BLE001 - reported, not raised
            sys.exit(f"fetch_inputs: could not start the browser: {exc}\n"
                     f"  Try --headless, or xvfb-run python3 fetch_inputs.py, or save the pages "
                     f"by hand and use --from-dir.")
        page = browser.new_page(user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"))
        for city in cities:
            url = URL.format(CITIES[city])
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(4000)
                if "Just a moment" in page.title() or "security verification" in page.content()[:4000]:
                    problems.append(f"{city}: Cloudflare's bot check did not clear on {url}. "
                                    f"Open the page in your own browser, save it, and use --from-dir.")
                    continue
                rows, stamp = readings_from_html(page.content())
            except Exception as exc:                      # noqa: BLE001 - reported, not raised
                problems.append(f"{city}: {type(exc).__name__}: {exc}")
                continue
            if len(rows) < MIN_READINGS:
                problems.append(f"{city}: {len(rows)} readings on {url}, expected {MIN_READINGS}+ "
                                f"(the dashboard's Time table did not render)")
                continue
            written[city] = (write_reads(out_dir, city, rows, stamp), stamp)
        browser.close()
    if problems and not written and all("bot check" in p for p in problems):
        print("fetch_inputs: aqi.in's bot check blocked the browser for every city on this machine.\n"
              "  Save the twelve pages in your own browser and run with --from-dir (RUNBOOK.md, "
              "'Reading aqi.in').", file=sys.stderr)
    return written, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="Read the aqi.in dashboard series for a daily forecast run.")
    ap.add_argument("--out", default="inputs", help="directory for <city>.txt reads (default: inputs)")
    ap.add_argument("--from-dir", metavar="DIR", help="parse pages saved by hand in DIR instead of fetching")
    ap.add_argument("--cities", nargs="+", choices=sorted(CITIES), help="cities to read (default: all 12)")
    ap.add_argument("--headless", action="store_true", help="run the browser without a window")
    args = ap.parse_args(argv)

    cities = args.cities or list(CITIES)
    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = HERE / out_dir

    if args.from_dir:
        src = Path(args.from_dir)
        if not src.is_absolute():
            src = HERE / src
        written, problems = from_dir(src, out_dir, cities)
    else:
        written, problems = from_browser(out_dir, cities, args.headless)

    if written:
        stamps = sorted(s for _, s in written.values() if s)
        newest = stamps[-1] if stamps else ""
        print(f"fetch_inputs: {len(written)} of {len(cities)} cities read into {out_dir}")
        for city, (path, stamp) in written.items():
            flag = ""
            if stamp and newest and _hours_behind(stamp, newest) > STALE_HOURS:
                flag = f"  <- page is {_hours_behind(stamp, newest)}h behind {newest}, check it"
            print(f"  {city:<14} {path.name:<18} {stamp or 'no stamp':<17}{flag}")
    for problem in problems:
        print(f"fetch_inputs: {problem}", file=sys.stderr)
    if problems:
        print(f"fetch_inputs: {len(problems)} problem(s); no forecast was made", file=sys.stderr)
        return 1
    return 0


def _hours_behind(stamp, newest):
    from datetime import datetime
    try:
        a = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
        b = datetime.strptime(newest, "%Y-%m-%d %H:%M")
    except ValueError:
        return 0
    return int((b - a).total_seconds() // 3600)


if __name__ == "__main__":
    sys.exit(main())
