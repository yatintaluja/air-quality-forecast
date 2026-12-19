"""Store the aqi.in half-hourly series that every run already reads, so the morning-surge question
can be answered with data instead of two anecdotes.

Today the dashboards are read, a trailing-24h mean is computed, and the series is thrown away. That is
why the inversion surge (2026-12-16 forecast 254 vs day mean 327; 2026-12-19 forecast 239 vs 426 at
09:30) cannot be studied: there is no hourly history to fit against.

Usage, from a run that has just read the dashboards, oldest value first:
    python3 store_hourly.py karnal 232 233 242 ...
Writes data/hourly/<city>_<date>.csv: city,date,slot,aqi
"""
import csv
import datetime
import os
import sys

def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    city, vals = sys.argv[1], [int(v) for v in sys.argv[2:]]
    os.makedirs('data/hourly', exist_ok=True)
    today = datetime.date.today().isoformat()
    path = f'data/hourly/{city}_{today}.csv'
    now = datetime.datetime.now()
    slot = now.replace(minute=(now.minute // 30) * 30, second=0, microsecond=0)
    rows = []
    for i, v in enumerate(reversed(vals)):
        t = slot - datetime.timedelta(minutes=30 * i)
        rows.append((city, t.date().isoformat(), t.strftime('%H:%M'), v))
    rows.reverse()
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['city', 'date', 'slot', 'aqi']); w.writerows(rows)
    print(f'wrote {path}: {len(rows)} readings, {rows[0][1]} {rows[0][2]} -> {rows[-1][1]} {rows[-1][2]}')

if __name__ == '__main__':
    main()
