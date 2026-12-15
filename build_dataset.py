#!/usr/bin/env python3
"""Build the city AQI dataset: aqi.in November targets + meteo back-trajectory features."""
import csv
import json
import math
import os
from datetime import datetime, timedelta

DATA = os.path.join(os.path.dirname(__file__), 'data')
KARNAL = (29.69, 76.99)
PUNJAB = (29.5, 32.5, 73.8, 76.8)   # latS,latN,lonW,lonE
HARYANA = (27.6, 30.9, 74.5, 77.6)

def load_grid(path):
    d = json.load(open(path))
    locs = d if isinstance(d, list) else [d]
    times = locs[0]['hourly']['time']
    field = {}
    for L in locs:
        key = (round(L['latitude']), round(L['longitude']))
        field[key] = L['hourly']
    return times, field

def wind_uv(field, lat, lon, tidx):
    """Bilinear interp of u/v at 100m. wind_direction = where wind comes FROM."""
    lat0, lon0 = math.floor(lat), math.floor(lon)
    fy, fx = lat - lat0, lon - lon0
    u = v = 0.0
    for dy in (0, 1):
        for dx in (0, 1):
            h = field.get((lat0+dy, lon0+dx))
            if h is None: return None
            ws = h['wind_speed_100m'][tidx]; wd = math.radians(h['wind_direction_100m'][tidx])
            w = (1-fy if dy==0 else fy) * (1-fx if dx==0 else fx)
            u += w * (-ws*math.sin(wd)); v += w * (-ws*math.cos(wd))
    return u, v

def blh_at(field, tidx):
    return field[(round(KARNAL[0]), round(KARNAL[1]))]['boundary_layer_height'][tidx]

def ws_at(field, tidx):
    return field[(round(KARNAL[0]), round(KARNAL[1]))]['wind_speed_100m'][tidx]

def backtraj(field, times, arrive_str, hours=72):
    """Hourly back-trajectory arriving at the city at arrive_str. Returns fractions over regions."""
    tidx = times.index(arrive_str)
    lat, lon = KARNAL
    n_pun = n_har = n = 0
    lats = []
    for k in range(hours):
        ti = tidx - k
        if ti < 0: break
        if PUNJAB[0] <= lat <= PUNJAB[1] and PUNJAB[2] <= lon <= PUNJAB[3]: n_pun += 1
        if HARYANA[0] <= lat <= HARYANA[1] and HARYANA[2] <= lon <= HARYANA[3]: n_har += 1
        n += 1; lats.append(lat)
        uv = wind_uv(field, lat, lon, ti)
        if uv is None: break
        u, v = uv
        lat -= v*3600/110540.0
        lon -= u*3600/(111320.0*math.cos(math.radians(lat)))
    return (n_pun/max(n,1), n_har/max(n,1), sum(lats)/max(len(lats),1))

def main():
    # AQI targets/features from aqi.in tables
    aqi = {}  # (city, date) -> aqi
    for row in csv.DictReader(open(os.path.join(DATA, 'aqi_november.csv'))):
        aqi[(row['city'], f"{row['year']}-{int(row['month']):02d}-{int(row['day']):02d}")] = int(row['aqi'])

    grids = {y: load_grid(os.path.join(DATA, f'meteo_grid_{y}.json')) for y in (2022, 2023, 2024, 2025)}
    times26, field26 = load_grid(os.path.join(DATA, 'meteo_grid.json'))

    upwind = ['ludhiana', 'amritsar', 'jalandhar', 'patiala']
    local = ['ambala', 'panipat', 'chandigarh']

    out = []
    for y in (2022, 2023, 2024, 2025, 2026):
        if y == 2026:
            times, field = times26, field26
            days = [d for d in range(1, 11) if f'{y}-11-{d:02d}' in times[0][:7] + f'-{d:02d}' or True]
            days = range(1, 11)
        else:
            times, field = grids[y]
            days = range(1, 31)
        for d in days:
            date = f'{y}-11-{d:02d}'
            tgt = aqi.get(('karnal', date))
            # features must use only data knowable on the morning of `date`
            prev = (datetime(y, 11, d) - timedelta(days=1)).strftime('%Y-%m-%d')
            k_lag1 = aqi.get(('karnal', prev))
            ups = [aqi.get((c, prev)) for c in upwind]; ups = [x for x in ups if x]
            locs_ = [aqi.get((c, prev)) for c in local]; locs_ = [x for x in locs_ if x]
            arr = f'{date}T13:00'
            if arr not in times: continue
            fp, fh, mlat = backtraj(field, times, arr)
            # ventilation: mean BLH*ws 08-18h; nighttime min BLH 00-05
            vent_vals, night_blh = [], []
            for hh in range(24):
                key = f'{date}T{hh:02d}:00'
                if key not in times: continue
                i = times.index(key)
                b, w = blh_at(field, i), ws_at(field, i)
                if b is None or w is None: continue
                if 8 <= hh <= 18: vent_vals.append(b*w)
                if 0 <= hh <= 5: night_blh.append(b)
            vent = sum(vent_vals)/len(vent_vals) if vent_vals else None
            nblh = min(night_blh) if night_blh else None
            out.append(dict(date=date, karnal=tgt, karnal_lag1=k_lag1,
                            upwind_lag1=round(sum(ups)/len(ups)) if ups else None,
                            local_lag1=round(sum(locs_)/len(locs_)) if locs_ else None,
                            frac_punjab=round(fp, 3), frac_haryana=round(fh, 3), traj_mean_lat=round(mlat, 2),
                            vent=round(vent) if vent else None, night_blh=round(nblh) if nblh else None))

    with open(os.path.join(DATA, 'dataset.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print('dataset rows:', len(out))
    for r in out[-12:]:
        print(r)

if __name__ == '__main__':
    main()
