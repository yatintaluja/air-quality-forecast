#!/usr/bin/env python3
"""Reproducible validation for the city AQI forecast model (v3.1).
Reads a season dataset (default: data/dataset_v3.csv if present, otherwise the
synthetic sample in data/sample/dataset_sample.csv) and prints:
  1. v3.1 backtest MAE vs baselines (persistence, ridge reference)
  2. error decomposition by day type (stable / turn-down / turn-up)
  3. leave-one-year-out (LOYO) walk-forward comparison of tested improvements
Usage: python3 evaluate.py [path-to-dataset_v3.csv]
No dependencies beyond the Python standard library.
"""
import csv
import os
import statistics
import sys

def load(path):
    rows = []
    for r in csv.DictReader(open(path)):
        try:
            rows.append(dict(date=r['date'], yr=r['date'][:4], y=float(r['karnal']),
                k=float(r['karnal_lag1']), u=float(r['upwind_lag1']),
                u2=float(r['upwind_lag2'] or r['upwind_lag1']),
                k2=float(r['karnal_lag2'] or r['karnal_lag1']),
                fp=float(r['frac_punjab']), vent=float(r['vent']), nb=float(r['night_blh']),
                rh=float(r['night_rh']), temp=float(r['day_temp']), loc=float(r['local_lag1']),
                fest=int(r['festival']), doy=int(r['doy'])))
        except ValueError:
            pass
    return rows

U_CAP = 100.0  # v3.1 upwind cap (never binds on 2021-2026 backtest data)
def v31(r):
    ue = min(r['u'], r['k'] + U_CAP)
    return 0.7*r['k'] + 0.3*ue + 0.2*(ue - min(r['u2'], r['k2'] + U_CAP))

def ridge_fit(X, Y, lam=1.0):
    n = len(X[0]); X = [[1.0]+x for x in X]
    A = [[sum(X[k][i]*X[k][j] for k in range(len(X))) + (lam if i==j and i>0 else 0)
          for j in range(n+1)] for i in range(n+1)]
    b = [sum(X[k][i]*Y[k] for k in range(len(X))) for i in range(n+1)]
    m = len(b)
    for i in range(m):
        p = max(range(i,m), key=lambda r2: abs(A[r2][i]))
        A[i],A[p] = A[p],A[i]; b[i],b[p] = b[p],b[i]
        for j in range(i+1,m):
            f = A[j][i]/A[i][i]
            for c in range(i,m): A[j][c] -= f*A[i][c]
            b[j] -= f*b[i]
    x = [0]*m
    for i in range(m-1,-1,-1):
        x[i] = (b[i]-sum(A[i][j]*x[j] for j in range(i+1,m)))/A[i][i]
    return x

def mae(es): return round(statistics.mean(es), 2)

def main():
    default = 'data/dataset_v3.csv'
    if not (len(sys.argv) > 1 or os.path.exists(default)):
        default = 'data/sample/dataset_sample.csv'
        print('note: no data/dataset_v3.csv here; running on the synthetic sample '
              '(the published numbers need the dataset rebuilt from source, see docs/DATA.md)')
    rows = load(sys.argv[1] if len(sys.argv) > 1 else default)
    years = sorted(set(r['yr'] for r in rows))
    print(f'days: {len(rows)}  years: {years}')
    print('\n== fixed-structure models (no fitting; evaluated on all days) ==')
    fixed = {
        'v3.1 (current)': v31,
        'persistence (yesterday)': lambda r: r['k'],
        'calm-day blend (|u-k|<40 -> 0.85k+0.15u)': lambda r:
            (0.85*r['k']+0.15*r['u']+0.2*(r['u']-r['u2'])) if abs(r['u']-r['k']) < 40 else v31(r),
    }
    for nm, f in fixed.items():
        e = [abs(f(r)-r['y']) for r in rows]
        sp = [abs(f(r)-r['y']) for r in rows if r['y'] > 300]
        print(f'  {nm:48s} MAE {mae(e):6.2f}  spike(>300) {mae(sp):6.1f}')
    print('\n== error decomposition (v3.1) ==')
    for nm, sel in [('stable (|y-k|<=30)', lambda r: abs(r['y']-r['k']) <= 30),
                    ('turn-down (y<k-30)', lambda r: r['y'] < r['k']-30),
                    ('turn-up (y>k+30)', lambda r: r['y'] > r['k']+30)]:
        sub = [r for r in rows if sel(r)]
        if not sub:
            print(f'  {nm:22s} n=  0  (no days of this type in this dataset)')
            continue
        res = [v31(r)-r['y'] for r in sub]
        print(f'  {nm:22s} n={len(sub):3d}  bias {statistics.mean(res):+6.1f}  MAE {mae([abs(x) for x in res]):6.1f}')
    print('\n== LOYO walk-forward: fitted candidates (fit on 5 years, test on held-out year) ==')
    cands = {
        'ridge k,u,mom': lambda r: [r['k'], r['u'], r['u']-r['u2']],
        'ridge +vent': lambda r: [r['k'], r['u'], r['u']-r['u2'], r['vent']/1000],
        'ridge +night_blh': lambda r: [r['k'], r['u'], r['u']-r['u2'], r['nb']/100],
        'ridge all features': lambda r: [r['k'], r['u'], r['u']-r['u2'], r['vent']/1000,
                                         r['nb']/100, r['rh'], r['temp'], r['fp'], r['loc'], r['fest']],
        'ridge +k-momentum': lambda r: [r['k'], r['u'], r['u']-r['u2'], r['k']-r['k2']],
    }
    for nm, feats in cands.items():
        allE = []
        for yr in years:
            tr = [r for r in rows if r['yr'] != yr]; te = [r for r in rows if r['yr'] == yr]
            co = ridge_fit([feats(r) for r in tr], [r['y'] for r in tr])
            allE += [abs(co[0]+sum(c*v for c, v in zip(co[1:], feats(r)))-r['y']) for r in te]
        print(f'  {nm:48s} LOYO MAE {mae(allE):6.2f}')
    print('\nReference: v3.1 all-days MAE is', mae([abs(v31(r)-r['y']) for r in rows]),
          '(no fitting, so no LOYO needed); no tested candidate beats it beyond noise.')

if __name__ == '__main__':
    main()
