#!/usr/bin/env python3
"""One command for a full daily run: read the inputs, forecast, write the feed, check it.

This is the command the runbook points at. It does, in order:

  1. preflight   check every network dependency and say which are up
  2. inputs      read the aqi.in dashboard series into inputs/<city>.txt
  3. model       daily_forecast_v4.main(): the city (v3.1) and the seven v4 cities
  4. feed        write data/forecast_today.csv and data/forecast_log.csv
  5. checks      scripts/validate_docs.py, the same gate CI runs
  6. summary     the numbers to sanity-check, and the git command that publishes them

It does not publish. Nothing here commits or pushes; the last step prints what to run,
and that is a decision for the person running it.

Usage:
  python3 run_daily.py                    # read the dashboards with a browser, then run
  python3 run_daily.py --from-dir saved   # use pages you saved by hand instead
  python3 run_daily.py --inputs-only      # steps 1 and 2 only
  python3 run_daily.py --no-fetch         # use the inputs already in inputs/
  python3 run_daily.py --no-checks        # skip the docs checks at the end

A full run needs, in this order of importance: the aqi.in dashboard reads (see
fetch_inputs.py), Open-Meteo's archive endpoint (the wind and boundary-layer grid), and
nothing else to produce the forecast itself. Open-Meteo's air-quality endpoint (the walk
window) and NASA FIRMS (fire counts) are context: the run continues without them and says
so. The forecast number does not depend on either.
"""
import argparse
import csv
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))
DEPENDENCIES = [
    ("aqi.in dashboards", "https://www.aqi.in/dashboard/india/haryana/karnal", "required"),
    ("Open-Meteo archive (wind, boundary layer)", "https://archive-api.open-meteo.com/v1/archive"
     "?latitude=30&longitude=77&start_date=2026-01-01&end_date=2026-01-01&hourly=wind_speed_100m",
     "required"),
    ("Open-Meteo air quality (walk window)", "https://air-quality-api.open-meteo.com/v1/air-quality"
     "?latitude=29.69&longitude=76.99&hourly=pm2_5&forecast_days=1", "context"),
    ("NASA FIRMS fires (context)", "https://firms.modaps.eosdis.nasa.gov/data/active_fire/"
     "viirs-noaa-20-c2/csv/J1_VIIRS_C2_Global_7d.csv", "context"),
]


def preflight():
    """Print one line per network dependency: up, blocked, or down."""
    print(f"preflight {datetime.now(IST):%Y-%m-%d %H:%M} IST")
    blocked = []
    for name, url, need in DEPENDENCIES:
        code, note = _probe(url)
        if code == 200:
            print(f"  ok        {name}")
        elif code == 403 and "aqi.in" in name:
            print(f"  browser   {name}  (403 to plain HTTP: Cloudflare bot check, needs a browser)")
        else:
            print(f"  {('BLOCKED ' if need == 'required' else 'degraded')} {name}  ({note})")
            blocked.append((name, need, note))
    return blocked


def _probe(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            r.read(1)                      # one byte: the FIRMS file is 35 MB and the probe only
            return r.status, ""            # needs to know the endpoint answers
    except urllib.error.HTTPError as e:
        return e.code, f"HTTP {e.code}"
    except Exception as e:                                     # noqa: BLE001 - reported
        return 0, f"{type(e).__name__}: {e}"


def run_fetch(args, day):
    cmd = [sys.executable, str(HERE / "fetch_inputs.py"), "--out", args.out]
    if args.from_dir:
        cmd += ["--from-dir", args.from_dir]
    if args.headless:
        cmd += ["--headless"]
    print(f"\ninputs: {' '.join(cmd[1:])}")
    return subprocess.call(cmd, cwd=HERE) == 0


def run_model(day, out_dir):
    sys.path.insert(0, str(HERE))
    import daily_forecast as v31
    import daily_forecast_v4 as v4

    v31.DASH = str(out_dir)
    v31.TODAY = day
    print(f"\nmodel: {day}, dashboards from {v31.DASH}")
    v4.main()
    return v31


def duplicate_note(day):
    """Say so when the append-only logs hold more than one row for a city on this date.

    validation_log.csv gets one row per run of the city model; v4_log.csv gets one row per city
    per run, so a healthy run of seven cities is seven rows, not a duplicate.
    """
    notes = []
    v3 = [r for r in csv.reader((HERE / "data" / "validation_log.csv").open(encoding="utf-8"))
          if r and r[0] == day] if (HERE / "data" / "validation_log.csv").exists() else []
    if len(v3) > 1:
        notes.append(f"validation_log.csv holds {len(v3)} rows for {day} (append-only; "
                     f"the last one is the forecast that was used)")
    v4 = [r for r in csv.reader((HERE / "data" / "v4_log.csv").open(encoding="utf-8"))
          if len(r) > 1 and r[0] == day] if (HERE / "data" / "v4_log.csv").exists() else []
    per_city = {}
    for r in v4:
        per_city[r[1]] = per_city.get(r[1], 0) + 1
    repeated = sorted(c for c, n in per_city.items() if n > 1)
    if repeated:
        notes.append(f"v4_log.csv holds more than one row for {', '.join(repeated)} on {day} "
                     f"(append-only; the last row for each city is the one used)")
    return notes


def checks():
    print("\nchecks: scripts/validate_docs.py")
    proc = subprocess.run([sys.executable, "scripts/validate_docs.py"], cwd=HERE,
                          capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.startswith(("FAIL", "PASS")):
            print("  " + line)
    return proc.returncode == 0


def summary(day):
    import make_feed
    feed = list(csv.DictReader((HERE / "data" / "forecast_today.csv").open(encoding="utf-8")))
    v3 = [r for r in make_feed.read_log(HERE / "data" / "validation_log.csv", make_feed.V3_COLUMNS)
          if r["date"] == day]
    print(f"\nsummary {day}")
    if v3:
        r = v3[-1]
        print(f"  Karnal inputs     trailing 24 h {r['k']}, upwind {r['u']}, forecast {r['pred']}")
        print("  (a 24 h mean under 40 or over 500 is a bad read, not a bad day; check the dashboards)")
    for row in feed:
        print(f"  {row['city']:<14} {row['forecast']:>4}  persistence {row['same_as_yesterday']:>4}"
              f"  {row['model']}")
    print("\n  What to check before publishing: the eight forecasts are within ~100 points of their")
    print("  persistence number on a normal day, the feed date is today, and the checks above all pass.")
    print("\n  Publish (this is the step that makes it live):")
    print("    git add data/forecast_today.csv data/forecast_log.csv")
    print(f"    git commit -m \"Daily forecast feed for {day}\"")
    print("    git push")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Full daily run: inputs, model, feed, checks.")
    ap.add_argument("--out", default="inputs", help="where the dashboard reads live (default: inputs)")
    ap.add_argument("--from-dir", metavar="DIR", help="parse pages saved by hand instead of using a browser")
    ap.add_argument("--headless", action="store_true", help="browser without a window")
    ap.add_argument("--no-fetch", action="store_true", help="use the reads already in --out")
    ap.add_argument("--inputs-only", action="store_true", help="stop after reading the inputs")
    ap.add_argument("--no-checks", action="store_true", help="skip scripts/validate_docs.py")
    args = ap.parse_args(argv)

    day = datetime.now(IST).strftime("%Y-%m-%d")
    started = time.time()
    blocked = preflight()
    fatal = [b for b in blocked if b[1] == "required" and "aqi.in" not in b[0]]
    if fatal:
        for name, _, note in fatal:
            print(f"run_daily: {name} is down ({note}). The run would stop at that fetch; "
                  f"retry when it is back. Nothing has been written.", file=sys.stderr)
        return 1

    if not args.no_fetch and not run_fetch(args, day):
        return 1
    if args.inputs_only:
        return 0

    out_dir = Path(args.out) if Path(args.out).is_absolute() else HERE / args.out
    run_model(day, out_dir)

    print("\nfeed: make_feed.py")
    import make_feed
    make_feed.main([])

    for note in duplicate_note(day):
        print(f"  note: {note}")

    ok = True if args.no_checks else checks()
    summary(day)
    print(f"\nrun_daily: done in {time.time() - started:.0f}s"
          + ("" if ok else "  -- THE CHECKS FAILED, do not publish until they pass"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
