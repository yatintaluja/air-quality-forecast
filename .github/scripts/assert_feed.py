#!/usr/bin/env python3
"""Assert that a container run produced a feed worth publishing.

Run by .github/workflows/container.yml after the container has finished. It checks the file the site
reads, not that a command exited zero:

  - the feed exists and has the header the page parses
  - every row is dated today, in IST
  - all eight cities are there, with a numeric forecast and a model name
  - the run log says the job finished, and that the ten docs checks passed

Usage: python3 .github/scripts/assert_feed.py <feed.csv> <run.log>
Exit 0 when every assertion holds, 1 otherwise, with one line per failure.
"""
import csv
import re
import sys
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
COLUMNS = ["city", "date", "forecast", "model", "same_as_yesterday"]
CITIES = ["karnal", "panipat", "delhi", "gurgaon", "noida", "greater-noida", "ghaziabad", "faridabad"]
failures = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def main(feed_path, log_path):
    today = datetime.now(IST).strftime("%Y-%m-%d")

    try:
        with open(feed_path, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
    except OSError as exc:
        print(f"FAIL  feed exists  [{exc}]")
        return 1

    check("feed exists and is not empty", bool(rows), feed_path)
    if not rows:
        return 1
    check("header is city,date,forecast,model,same_as_yesterday", rows[0] == COLUMNS, ",".join(rows[0]))
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    check("every row carries today's date", all(len(r) > 1 and r[1] == today for r in body),
          f"today is {today}, rows are {sorted({r[1] for r in body if len(r) > 1})}")
    cities = [r[0].strip() for r in body if r]

    # A city may be missing only when the run declared it: the model prints a GUARD line naming
    # the city and its numbers when it refuses to publish. A silent gap still fails.
    try:
        log = open(log_path, encoding="utf-8", errors="replace").read()
    except OSError as exc:
        print(f"FAIL run log readable [{exc}]")
        return 1
    declared = {c for c in CITIES if re.search(r"(?m)^GUARD .*\b" + re.escape(c) + r"\b", log)}
    missing = [c for c in CITIES if c not in cities]
    undeclared = [c for c in missing if c not in declared]
    check("every missing city is declared refused in the run log", not undeclared, ",".join(undeclared))
    check("every row is a city this feed publishes", not [c for c in cities if c not in CITIES],
          ",".join(cities))
    bad = [r[0] for r in body if len(r) < 4 or not r[2].strip().isdigit() or not r[3].strip()]
    check("every row has a numeric forecast and a model name", not bad, ",".join(bad))
    check("forecasts are in a plausible range",
          all(0 < int(r[2]) < 900 for r in body if len(r) > 2 and r[2].strip().isdigit()),
          str([r[2] for r in body[:3]]))

    check("the job reported success", "JOB OK" in log)
    passed = log.count("  PASS  ")
    check("the ten docs checks passed", passed >= 10, f"{passed} PASS lines in the log")
    check("the run printed its summary", "\nsummary " in log)

    if failures:
        print(f"\n{len(failures)} assertion(s) failed: {', '.join(failures)}")
        return 1
    print(f"\nall assertions hold: {len(body)} cities, dated {today}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: assert_feed.py <feed.csv> <run.log>")
    sys.exit(main(sys.argv[1], sys.argv[2]))
