#!/usr/bin/env python3
"""Regional comparison for the transport case study.

Both variants run at the shipped weight (0.90) on the same days, so the only
difference is the extra feature: the mean previous-day PM2.5 of the other sites
in the same region. Prints per-site and pooled skill against persistence.

This script documents a regional result. The shipped model does not use the
neighbour term.
"""
from collections import defaultdict

W = 0.90
import dataload
rows = dataload.load_rows()
by_region = defaultdict(dict)
by_site = defaultdict(list)
for r in rows:
    reg, sid, d = r['region'], r['site_id'], r['date']
    by_region[reg].setdefault(d, {})[sid] = float(r['persistence'])
    by_site[(reg, sid)].append((d, float(r['persistence']), float(r['cams']), float(r['actual'])))

for reg in sorted({r['region'] for r in rows}):
    print(f"\n{reg}")
    print(f"{'site':6s} {'n':>5s} {'persist':>8s} {'blind':>7s} {'skill':>7s} {'+neighbour':>11s} {'skill':>7s}")
    P = B = N = T = 0
    for (r2, sid), rs in sorted(by_site.items()):
        if r2 != reg:
            continue
        s = []
        for d, k, c, a in rs:
            others = [v for o, v in by_region[reg][d].items() if o != sid]
            if len(others) < 4:
                continue
            s.append((k, c, a, sum(others) / len(others)))
        if len(s) < 120:
            continue
        p = sum(abs(k - a) for k, c, a, nb in s) / len(s)
        b = sum(abs(W * k + (1 - W) * c - a) for k, c, a, nb in s) / len(s)
        n = sum(abs(W * k + (1 - W) * (0.5 * c + 0.5 * nb) - a) for k, c, a, nb in s) / len(s)
        print(f"{sid:6s} {len(s):5d} {p:8.2f} {b:7.2f} {(p-b)/p*100:+6.1f}% {n:11.2f} {(p-n)/p*100:+6.1f}%")
        P += p * len(s); B += b * len(s); N += n * len(s); T += len(s)
    print(f"{'pooled':6s} {T:5d} {P/T:8.2f} {B/T:7.2f} {(P-B)/P*100:+6.1f}% {N/T:11.2f} {(P-N)/P*100:+6.1f}%")
