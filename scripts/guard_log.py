#!/usr/bin/env python3
"""One row a day so the Karnal guard can be measured instead of argued about.

The guard refuses to publish a forecast that sits below a reading the city has already
measured today. It fired on 29 and 30 December 2026, which raised a fair question: is the
model running low, or is a 06:00 reading simply a bad thing to compare a day forecast
against? Answering that needs numbers kept every day, not a fortnight reconstructed from
memory.

Two steps, both writing to data/guard_log.csv (gitignored: it is run output, like the other
logs):

  morning   at the daily run, after the feed is written. Records the date, the forecast,
            the 05:30 reading, and the trailing 24-hour mean the model itself used.
  evening   at about 23:00, from one Karnal dashboard read. Records that day's observed
            mean, which cannot be known in the morning.

Reading the file: one row per step per day. For a given date the morning row carries
forecast, dawn and trailing_mean; the evening row carries day_mean. Nothing is rewritten;
a column that a step cannot fill is left empty rather than guessed.

Why the trailing mean comes from the model: t24() is the model's own definition of the
24-hour mean, and measuring the guard against a second, slightly different definition would
answer a question nobody asked.

Usage:
  python3 scripts/guard_log.py morning [--city karnal] [--forecast N] [--dash DIR]
  python3 scripts/guard_log.py evening [--city karnal] [--dash DIR]
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import daily_forecast as model  # noqa: E402  (its DASH and t24 are the definitions we measure)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
LOG = os.path.join(ROOT, 'data', 'guard_log.csv')
FEED = os.path.join(ROOT, 'data', 'forecast_today.csv')
COLS = ['date', 'kind', 'forecast', 'dawn', 'trailing_mean', 'day_mean', 'logged_at']
READING = re.compile(r'^(\d+):(\d+)(am|pm)\t(\d+)\s*$')


def clock(hour, minute, ampm):
    """Minutes after midnight, so readings can be compared without parsing them twice."""
    h = int(hour) % 12
    if ampm == 'pm':
        h += 12
    return h * 60 + int(minute)


def readings(city, dash):
    """The dashboard dump as [(minutes after midnight, value)], oldest first.

    The page renders a rolling 24 hours: the first entry is the reading one hour after the
    moment of the read, a day ago, and the last entry is the read itself.
    """
    path = os.path.join(dash, '%s.txt' % city)
    out = []
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            for line in fh:
                m = READING.match(line.strip())
                if m:
                    out.append((clock(m.group(1), m.group(2), m.group(3)), int(m.group(4))))
    except FileNotFoundError:
        return None
    return out or None


def dawn_reading(rows):
    """The 05:30 reading, or the nearest earlier one, so a late dump still records dawn."""
    if not rows:
        return None
    at = [v for mins, v in rows if mins == 5 * 60 + 30]
    if at:
        return at[-1]
    earlier = [v for mins, v in rows if mins <= 5 * 60 + 30]
    return earlier[-1] if earlier else None


def observed_day_mean(rows):
    """Today's mean from a late-evening dump.

    The window at 23:00 runs from 23:00 yesterday to 23:00 today, so dropping the oldest
    entry leaves exactly today's half-hours. Refuses to answer from a dump taken before the
    day is over rather than returning a partial day as if it were the whole one.
    """
    if not rows or len(rows) < 40:
        return None
    if rows[-1][0] < 22 * 60:
        return None
    today = rows[1:]
    return sum(v for _, v in today) / len(today)


def feed_forecast(city):
    """Today's published forecast for the city, or None when it was refused and is absent."""
    if not os.path.exists(FEED):
        return None
    today = dt.datetime.now(IST).strftime('%Y-%m-%d')
    try:
        with open(FEED, encoding='utf-8', newline='') as fh:
            for row in csv.DictReader(fh):
                if (row.get('city') or '').strip().lower() != city:
                    continue
                if (row.get('date') or '').strip() != today:
                    continue
                try:
                    return int(round(float(row['forecast'])))
                except (KeyError, TypeError, ValueError):
                    return None
    except OSError:
        return None
    return None


def append(row):
    fresh = not os.path.exists(LOG)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, 'a', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS, lineterminator='\n')
        if fresh:
            w.writeheader()
        w.writerow(row)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Record one day of the guard measurement.')
    ap.add_argument('step', choices=['morning', 'evening'])
    ap.add_argument('--city', default='karnal')
    ap.add_argument('--forecast', type=int, help='the forecast to record, when the feed cannot supply it')
    ap.add_argument('--dash', default=os.environ.get('AQI_DASH_DIR', model.DASH))
    args = ap.parse_args(argv)

    now = dt.datetime.now(IST)
    date = now.strftime('%Y-%m-%d')
    rows = readings(args.city, args.dash)
    if not rows:
        print('guard_log: no dashboard dump for %s in %s, nothing written' % (args.city, args.dash))
        return 1

    if args.step == 'morning':
        forecast = args.forecast if args.forecast is not None else feed_forecast(args.city)
        dawn = dawn_reading(rows)
        trailing = model.t24(args.city)
        if trailing is None:
            print('guard_log: the dump is too short for a 24-hour mean, nothing written')
            return 1
        row = {'date': date, 'kind': 'morning',
               'forecast': '' if forecast is None else forecast,
               'dawn': '' if dawn is None else dawn,
               'trailing_mean': round(trailing, 1), 'day_mean': '',
               'logged_at': now.isoformat(timespec='seconds')}
        append(row)
        print('guard_log %s morning: forecast %s, dawn %s, trailing mean %.1f'
              % (date, 'refused/absent' if forecast is None else forecast, dawn, trailing))
        if forecast is not None and dawn is not None:
            print('guard_log: dawn %s vs forecast %s (%+d)' % (dawn, forecast, dawn - forecast))
        return 0

    day_mean = observed_day_mean(rows)
    if day_mean is None:
        print('guard_log: the dump does not cover the whole day yet, nothing written')
        return 1
    append({'date': date, 'kind': 'evening', 'forecast': '', 'dawn': '', 'trailing_mean': '',
            'day_mean': round(day_mean, 1), 'logged_at': now.isoformat(timespec='seconds')})
    print('guard_log %s evening: observed day mean %.1f' % (date, day_mean))
    return 0


if __name__ == '__main__':
    sys.exit(main())
