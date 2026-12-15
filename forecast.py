#!/usr/bin/env python3
"""Region-blind daily PM2.5 forecast.

One model for any city in the world. Inputs:
  1. the site's own previous-day PM2.5 (persistence term),
  2. the global CAMS PM2.5 forecast for the site's coordinates (Open-Meteo, open licence).
No region-specific features, no city-specific coefficients. The only fitted quantity is a
single blend weight, fitted on all sites together.

Usage:
  python3 forecast.py --config configs/north-india.json --series series.csv --out forecast.csv
  series.csv columns: site_id,date,pm25
"""
import argparse
import csv
import datetime as dt
import json
import urllib.request
from collections import defaultdict

API = ("https://air-quality-api.open-meteo.com/v1/air-quality"
       "?latitude={lat}&longitude={lon}&hourly=pm2_5&forecast_days=2&past_days=1&timezone=auto")

def cams_daily(lat, lon):
    with urllib.request.urlopen(API.format(lat=lat, lon=lon), timeout=60) as r:
        j = json.load(r)
    acc = defaultdict(list)
    for t, v in zip(j['hourly']['time'], j['hourly']['pm2_5']):
        if v is not None:
            acc[t[:10]].append(v)
    return {d: sum(v) / len(v) for d, v in acc.items() if len(v) >= 12}

def load_series(path):
    obs = defaultdict(dict)
    for r in csv.DictReader(open(path)):
        obs[r['site_id']][r['date']] = float(r['pm25'])
    return obs

def fit_weight(pairs, grid=None):
    """Single global weight on persistence. pairs: list of (persistence, cams, actual)."""
    grid = grid or [i / 20 for i in range(21)]
    best = min(grid, key=lambda w: sum(abs(w * k + (1 - w) * c - a) for k, c, a in pairs) / len(pairs))
    return best

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--series', required=True)
    ap.add_argument('--out', default='forecast.csv')
    ap.add_argument('--weight', type=float, default=None, help='override the fitted weight')
    a = ap.parse_args()
    cfg = json.load(open(a.config))
    obs = load_series(a.series)
    today = dt.date.today()
    cams = {s['id']: cams_daily(s['lat'], s['lon']) for s in cfg['sites']}
    # fit the single weight on all sites where history exists
    pairs = []
    for s in cfg['sites']:
        sid = s['id']; ser = obs.get(sid, {})
        for d in ser:
            p1 = (dt.date(*map(int, d.split('-'))) - dt.timedelta(days=1)).isoformat()
            if p1 in ser and d in cams[sid]:
                pairs.append((ser[p1], cams[sid][d], ser[d]))
    w = a.weight if a.weight is not None else fit_weight(pairs) if pairs else 0.9
    out = []
    for s in cfg['sites']:
        sid = s['id']; ser = obs.get(sid, {})
        if not ser: continue
        last_day = max(ser)
        k = ser[last_day]
        for tgt in [(today + dt.timedelta(days=i)).isoformat() for i in (0, 1)]:
            c = cams[sid].get(tgt)
            if c is None: continue
            out.append({'site_id': sid, 'date': tgt, 'persistence': round(k, 1),
                        'cams': round(c, 1), 'forecast': round(w * k + (1 - w) * c, 1), 'weight': w})
    with open(a.out, 'w', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=['site_id', 'date', 'persistence', 'cams', 'forecast', 'weight'])
        wr.writeheader(); wr.writerows(out)
    print(f"weight={w:.2f}  rows={len(out)}  -> {a.out}")

if __name__ == '__main__':
    main()
