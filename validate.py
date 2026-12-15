#!/usr/bin/env python3
"""Score the region-blind forecast against persistence, by site, by region and overall.
Reads generic/data/dataset.csv: region,site_id,date,persistence,cams,actual"""
from collections import defaultdict
GRID=[i/20 for i in range(21)]
import dataload
rows=dataload.load_rows()
by=defaultdict(list)
for r in rows:
    by[(r['region'],r['site_id'])].append((float(r['persistence']),float(r['cams']),float(r['actual'])))
def mae(s,w): return sum(abs(w*k+(1-w)*c-a) for k,c,a in s)/len(s)
def persist(s): return sum(abs(k-a) for k,c,a in s)/len(s)
allpairs=[p for s in by.values() for p in s]
w_global=min(GRID,key=lambda w: mae(allpairs,w))
print(f"global weight on persistence: {w_global:.2f} (fitted on every site together)\n")
print(f"{'region':15s} {'site':6s} {'n':>5s} {'persist':>8s} {'model':>7s} {'skill':>7s}")
reg=defaultdict(lambda:[0.0,0.0,0])
worst=[]
for (r,s),v in sorted(by.items()):
    p=persist(v); m=mae(v,w_global); sk=(p-m)/p*100
    print(f"{r:15s} {s:6s} {len(v):5d} {p:8.2f} {m:7.2f} {sk:+6.1f}%")
    reg[r][0]+=p*len(v); reg[r][1]+=m*len(v); reg[r][2]+=len(v)
    if sk<0: worst.append((r,s,sk))
print()
tp=tm=tn=0
for r,(sp,sm,n) in reg.items():
    print(f"{r:15s} {'ALL':6s} {n:5d} {sp/n:8.2f} {sm/n:7.2f} {(sp-sm)/sp*100:+6.1f}%")
    tp+=sp; tm+=sm; tn+=n
print(f"{'overall':15s} {'ALL':6s} {tn:5d} {tp/tn:8.2f} {tm/tn:7.2f} {(tp-tm)/tp*100:+6.1f}%")
print("\nsites where the model does NOT beat persistence:", worst if worst else "none")
