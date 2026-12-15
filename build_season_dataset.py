#!/usr/bin/env python3
"""Rebuild dataset on full stubble seasons (Oct 15 - Nov 30) 2021-2026 using aqi.in calendar API daily data."""
import csv
import json
import math
import os
from datetime import datetime, timedelta

DATA = os.path.join(os.path.dirname(__file__), 'data')
KARNAL = (29.69, 76.99)
PUNJAB = (29.5, 32.5, 73.8, 76.8)
HARYANA = (27.6, 30.9, 74.5, 77.6)
UPWIND = ['ludhiana', 'amritsar', 'jalandhar', 'patiala']
LOCAL = ['ambala', 'panipat', 'chandigarh']

def load_grid(path):
    d = json.load(open(path))
    locs = d if isinstance(d, list) else [d]
    return locs[0]['hourly']['time'], {(round(L['latitude']), round(L['longitude'])): L['hourly'] for L in locs}

def wind_uv(field, lat, lon, tidx):
    lat0, lon0 = math.floor(lat), math.floor(lon); fy, fx = lat-lat0, lon-lon0
    u = v = 0.0
    for dy in (0,1):
        for dx in (0,1):
            h = field.get((lat0+dy, lon0+dx))
            if h is None: return None
            ws = h['wind_speed_100m'][tidx]; wd = math.radians(h['wind_direction_100m'][tidx])
            w = (1-fy if dy==0 else fy)*(1-fx if dx==0 else fx)
            u += w*(-ws*math.sin(wd)); v += w*(-ws*math.cos(wd))
    return u, v

def backtraj(field, times, tidx, hours=72):
    lat, lon = KARNAL; n_pun = n = 0
    for k in range(hours):
        ti = tidx-k
        if ti < 0: break
        if PUNJAB[0]<=lat<=PUNJAB[1] and PUNJAB[2]<=lon<=PUNJAB[3]: n_pun += 1
        n += 1
        uv = wind_uv(field, lat, lon, ti)
        if uv is None: break
        lat -= uv[1]*3600/110540.0; lon -= uv[0]*3600/(111320.0*math.cos(math.radians(lat)))
    return n_pun/max(n,1)

aqi = {}
for row in csv.DictReader(open(os.path.join(DATA,'aqi_daily.csv'))):
    aqi[(row['city'], row['date'])] = int(row['aqi'])

out=[]
for y in range(2021, 2027):
    g = os.path.join(DATA, f'meteo_season_{y}.json') if y < 2026 else os.path.join(DATA,'meteo_grid.json')
    times, field = load_grid(g)
    d0, d1 = datetime(y,10,15), datetime(y,11,30) if y<2026 else datetime(2026,11,10)
    d = d0
    while d <= d1:
        date = d.strftime('%Y-%m-%d'); prev = (d-timedelta(days=1)).strftime('%Y-%m-%d')
        tgt = aqi.get(('karnal', date)); k1 = aqi.get(('karnal', prev))
        ups = [aqi.get((c,prev)) for c in UPWIND]; ups=[x for x in ups if x]
        loc = [aqi.get((c,prev)) for c in LOCAL]; loc=[x for x in loc if x]
        arr = f'{date}T13:00'
        if arr in times and ups and loc:
            ti = times.index(arr)
            fp = backtraj(field, times, ti)
            kf = field[(30,77)]
            vent, nbl = [], []
            for hh in range(24):
                key=f'{date}T{hh:02d}:00'
                if key not in times: continue
                i=times.index(key); b=kf['boundary_layer_height'][i]; w=kf['wind_speed_100m'][i]
                if b is None or w is None: continue
                if 8<=hh<=18: vent.append(b*w)
                if 0<=hh<=5: nbl.append(b)
            out.append(dict(date=date, karnal=tgt, karnal_lag1=k1,
                upwind_lag1=round(sum(ups)/len(ups)), local_lag1=round(sum(loc)/len(loc)),
                frac_punjab=round(fp,3), vent=round(sum(vent)/len(vent)) if vent else '',
                night_blh=round(min(nbl)) if nbl else ''))
        d += timedelta(days=1)
with open(os.path.join(DATA,'dataset_season.csv'),'w',newline='') as fh:
    w=csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
print('season dataset rows:', len(out))
have_tgt=[r for r in out if r['karnal']]
print('with target:', len(have_tgt))
EOF_MARKER = None
