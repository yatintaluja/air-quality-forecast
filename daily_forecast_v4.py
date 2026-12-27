#!/usr/bin/env python3
"""Daily forecast v4 (user-approved 2026-11-29): multi-city receptor forecasts.
the city runs v3.1 UNCHANGED via daily_forecast.main() (forecast + walk window + validation_log).
Adds the 7 other receptor cities with fixed, walk-forward-validated blends (U_CAP=100):

  panipat                          0.8k + 0.2*ue4 + 0.2*mom     LOYO 25.4 vs persistence 26.6
  delhi, noida, greater-noida,
    ghaziabad                      pooled NCR ridge: 31.1682 + 0.72087*k + 0.20316*ue5 + 0.00592*mom
                                   LOYO 34.6-37.3 vs persistence 36.5-38.4 (+3.4%..+6.0%)
  gurgaon, faridabad               0.9k + 0.1*ue5               LOYO 27.6/28.4 vs persistence 28.4/29.4

ue4 = min(mean(ludhiana,amritsar,jalandhar,patiala t24), k+100)
ue5 = min(mean(punjab4 + karnal t24), k+100)
mom = ue - previous day's ue (per city, from data/v4_log.csv; 0 on first day)

Inputs: /tmp/aqi_dash/<city>.txt (aqi.in dashboard text reads) for the 7 cities above;
Punjab/the city files are already read by the v3.1 part. Log: data/v4_log.csv
(date, city, k, u4, u5, ue, mom, pred, actual).

ROLLBACK: run daily_forecast.py instead of this script (the city-only v3.1).
RETRAIN: annually before the season - refit the NCR ridge on pooled season days
(Oct 15-Nov 30, all years, the 4 NCR cities); keep hand blends for the rest.
"""
import csv
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import daily_forecast as v31

V4_CITIES = ['panipat', 'delhi', 'gurgaon', 'noida', 'greater-noida', 'ghaziabad', 'faridabad']
NCR = ('delhi', 'noida', 'greater-noida', 'ghaziabad')
NCR_RIDGE = (31.1682, 0.72087, 0.20316, 0.00592)
U_CAP = 100.0
UP4 = ['ludhiana', 'amritsar', 'jalandhar', 'patiala']
LOG = os.path.join(v31.DATA, 'v4_log.csv')

def cat(a):
    return ('Good' if a <= 50 else 'Satisfactory' if a <= 100 else 'Moderate' if a <= 200
            else 'Poor' if a <= 300 else 'Very Poor' if a <= 400 else 'Severe')

def city_pred(city, k, ue, mom):
    if city == 'panipat':
        return 0.8*k + 0.2*ue + 0.2*mom
    if city in NCR:
        b, wk, wu, wm = NCR_RIDGE
        return b + wk*k + wu*ue + wm*mom
    return 0.9*k + 0.1*ue  # gurgaon, faridabad

def v4_block(t24_func, log_path=LOG, verbose=True):
    t = {c: t24_func(c) for c in UP4 + ['karnal'] + V4_CITIES}
    u4v = [t[c] for c in UP4 if t[c]]
    u5v = u4v + ([t['karnal']] if t['karnal'] else [])
    if not u4v or not u5v:
        print('V4: missing upwind inputs:', {c: t[c] for c in UP4}); return []
    u4, u5 = sum(u4v)/len(u4v), sum(u5v)/len(u5v)
    prev = {}
    if os.path.exists(log_path):
        for r in csv.reader(open(log_path)):
            if len(r) >= 8 and r[0] != v31.TODAY:
                prev[r[1]] = r
    out = []
    for c in V4_CITIES:
        k = t[c]
        if not k:
            print(f'V4: {c} dashboard missing, skipped'); continue
        ue = min(u4 if c == 'panipat' else u5, k + U_CAP)
        mom = ue - float(prev[c][5]) if c in prev else 0.0
        pred = round(city_pred(c, k, ue, mom))
        line = (f'V4 {v31.TODAY}: {c} ~{pred} ({cat(pred)}) '
                f'[k={k:.0f} ue={ue:.0f} mom={mom:+.0f}; typical error +/-30, spikes can miss 100+]')
        if verbose: print(line)
        out.append([v31.TODAY, c, round(k), round(u4), round(u5), round(ue), round(mom), pred, ''])
    if out:
        with open(log_path, 'a', newline='') as fh:
            csv.writer(fh).writerows(out)
    return out

def main():
    # The city can refuse to publish a number the ground truth contradicts. That is a declared
    # outcome, not a crash: the GUARD line names the city and its numbers in the run log, the
    # seven receptor cities still run, and make_feed leaves the refused city out of the feed.
    try:
        v31.main()      # the city v3.1, unchanged
    except v31.ForecastRefused as exc:
        print(f'v4: the city refused today ({exc}); running the seven receptor cities')
    v4_block(v31.t24)   # the 7 other receptor cities

if __name__ == '__main__':
    main()
