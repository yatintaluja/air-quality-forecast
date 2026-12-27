#!/usr/bin/env python3
"""Turn one day's model output into the two files the site's forecast feed reads.

The model scripts write their own run logs (`data/validation_log.csv` for the city,
`data/v4_log.csv` for the other seven). Neither of those is published. The page reads
`data/forecast_today.csv`, and `data/forecast_log.csv` is the record behind its
"forecast against the day" section. This script is the only place the second pair is
written, so the feed and its history can never disagree.

Usage:
  python3 make_feed.py                      # today, from the logs a run just wrote
  python3 make_feed.py --date 2026-12-18    # a specific day
  python3 make_feed.py --dry-run            # print the rows, write nothing

Both files are keyed on the date and the city, so running twice for one day replaces
that day's rows instead of appending a second copy: a re-run to fix a bad input leaves
one forecast per city per day, which is what the page expects.

Columns, and what each one is:

  city                the city key the page matches on
  date                the day the forecast is for, ISO, IST
  forecast            the model's AQI (US scale) for that day
  model               which model produced it, named the way the site names it
  same_as_yesterday   the persistence baseline: this city's trailing 24 h mean, i.e. the
                      number you get by assuming today is yesterday. The page shows it
                      beside the forecast so a reader can see what the model added.
"""
import argparse
import csv
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
FEED = DATA / "forecast_today.csv"
LOG = DATA / "forecast_log.csv"
V3_LOG = DATA / "validation_log.csv"
V4_LOG = DATA / "v4_log.csv"
IST = timezone(timedelta(hours=5, minutes=30))

FEED_COLUMNS = ["city", "date", "forecast", "model", "same_as_yesterday"]
LOG_COLUMNS = ["target_date", "city", "forecast", "model", "generated_at"]
ORDER = ["karnal", "panipat", "delhi", "gurgaon", "noida", "greater-noida", "ghaziabad", "faridabad"]
MODEL = {
    "karnal": "v3.1 0.7k+0.3ue+0.2mom",
    "panipat": "v4 panipat 0.8k+0.2ue+0.2mom",
    "delhi": "v4 NCR ridge",
    "noida": "v4 NCR ridge",
    "greater-noida": "v4 NCR ridge",
    "ghaziabad": "v4 NCR ridge",
    "gurgaon": "v4 0.9k+0.1ue",
    "faridabad": "v4 0.9k+0.1ue",
}


# The model scripts write these two logs without a header row, so the columns are
# named here, once, in the order daily_forecast.py and daily_forecast_v4.py write them.
V3_COLUMNS = ["date", "pred", "mix", "ridge", "k", "u", "fpun", "nblh", "vent", "fp_y", "fk_y", "actual"]
V4_COLUMNS = ["date", "city", "k", "u4", "u5", "ue", "mom", "pred", "actual"]


def read_log(path, columns):
    """Rows of a headerless model log, as dicts, skipping short or blank lines."""
    if not path.exists():
        return []
    out = []
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.reader(fh):
            if not row or not row[0].strip():
                continue
            out.append(dict(zip(columns, row)))
    return out


def read_csv(path):
    """Rows of a file that does have a header (the committed feed and log)."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def refused_today(day):
    """Cities whose row for this date carries the 'refused' marker the model writes.

    A refusal is a declared outcome: the model printed a GUARD line naming the city and its
    numbers, wrote the row marked refused, and published nothing for it. The feed leaves that
    city out, and check() accepts the gap only when it is declared here.
    """
    out = set()
    for row in read_log(V3_LOG, V3_COLUMNS):
        if (row.get("date") or "").strip() == day and (row.get("actual") or "").strip() == "refused":
            out.add("karnal")
    for row in read_log(V4_LOG, V4_COLUMNS):
        if (row.get("date") or "").strip() == day and (row.get("actual") or "").strip() == "refused":
            city = (row.get("city") or "").strip()
            if city:
                out.add(city)
    return out


def predictions(day):
    """{city: (forecast, persistence)} from the two run logs, for one date."""
    out = {}
    for row in read_log(V3_LOG, V3_COLUMNS):
        if (row.get("date") or "").strip() != day:
            continue
        if (row.get("actual") or "").strip() == "refused":
            continue  # declared refusal: the city stays out of the feed, not filled in
        try:
            out["karnal"] = (int(round(float(row["pred"]))), int(round(float(row["k"]))))
        except (KeyError, TypeError, ValueError):
            raise SystemExit(f"make_feed: the {day} row in {V3_LOG.name} has no usable pred/k: {row}")
    for row in read_log(V4_LOG, V4_COLUMNS):
        if (row.get("date") or "").strip() != day:
            continue
        city = (row.get("city") or "").strip()
        if city not in MODEL or city == "karnal":
            continue
        try:
            out[city] = (int(round(float(row["pred"]))), int(round(float(row["k"]))))
        except (KeyError, TypeError, ValueError):
            raise SystemExit(f"make_feed: the {day} {city} row in {V4_LOG.name} has no usable pred/k: {row}")
    return out


def check(preds, day):
    """Refuse to write a feed that would look fine on the page and be wrong."""
    declared = refused_today(day)
    for c in ORDER:
        if c not in preds and c in declared:
            print(f"make_feed: {c} is out today, refused by the model and named in the run log")
    missing = [c for c in ORDER if c not in preds and c not in declared]
    if missing:
        raise SystemExit(f"make_feed: no forecast for {', '.join(missing)} on {day}. "
                         f"Run the model first (python3 run_daily.py), or check that "
                         f"{V3_LOG.name} and {V4_LOG.name} carry that date.")
    problems = []
    for city, (forecast, persistence) in preds.items():
        if not 0 < forecast < 900:
            problems.append(f"{city}: forecast {forecast} is outside 1..899")
        if not 0 < persistence < 900:
            problems.append(f"{city}: persistence {persistence} is outside 1..899")
        if abs(forecast - persistence) > 400:
            problems.append(f"{city}: forecast {forecast} is {abs(forecast - persistence)} points from "
                            f"persistence {persistence}, which no input should produce")
    if problems:
        raise SystemExit("make_feed: " + "; ".join(problems))


def write_feed(preds, day, generated_at):
    rows = [[c, day, preds[c][0], MODEL[c], preds[c][1]] for c in ORDER if c in preds]
    with FEED.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(FEED_COLUMNS)
        w.writerows(rows)

    kept = [r for r in read_csv(LOG)
            if not ((r.get("target_date") or "").strip() == day and (r.get("city") or "").strip() in ORDER)]
    for r in kept:
        for col in LOG_COLUMNS:
            r.setdefault(col, "")
    added = [{"target_date": day, "city": c, "forecast": str(preds[c][0]), "model": MODEL[c],
              "generated_at": generated_at} for c in ORDER if c in preds]
    kept.extend(added)
    kept.sort(key=lambda r: (r["target_date"], ORDER.index(r["city"]) if r["city"] in ORDER else 99))
    with LOG.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(kept)
    return rows, len(kept)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the forecast feed the site reads.")
    ap.add_argument("--date", default=datetime.now(IST).strftime("%Y-%m-%d"),
                    help="the forecast date to publish (default: today, IST)")
    ap.add_argument("--dry-run", action="store_true", help="print the rows and write nothing")
    args = ap.parse_args(argv)

    preds = predictions(args.date)
    check(preds, args.date)
    if args.dry_run:
        for c in ORDER:
            print(f"  {c:<14} {preds[c][0]:>4}  {MODEL[c]:<34} persistence {preds[c][1]}")
        return 0
    generated_at = datetime.now(IST).replace(microsecond=0).isoformat()
    rows, total = write_feed(preds, args.date, generated_at)
    print(f"make_feed: wrote {FEED.relative_to(HERE)} ({len(rows)} cities for {args.date}) "
          f"and {LOG.relative_to(HERE)} ({total} rows in the log)")
    for r in rows:
        print(f"  {r[0]:<14} {r[2]:>4}  {r[3]:<34} persistence {r[4]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
