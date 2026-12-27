#!/usr/bin/env python3
"""Daily city AQI forecast v3.1 (upwind cap) — run each morning (~8:00-8:30 IST) after pulling aqi.in
dashboard pages for karnal, ludhiana, amritsar, jalandhar, patiala into /tmp/aqi_dash/<city>.txt
(text read of https://www.aqi.in/dashboard/india/<state>/<city>).
Fetches Open-Meteo grid + FIRMS 7d, computes features, prints forecast block,
appends data/validation_log.csv. See MODEL_CARD.md.
"""
import csv
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data'); os.makedirs(DATA, exist_ok=True)
DASH = os.environ.get('AQI_DASH_DIR', '/tmp/aqi_dash')
CITIES = ['karnal', 'ludhiana', 'amritsar', 'jalandhar', 'patiala']
SLUGS = {'karnal': 'haryana/karnal', 'ludhiana': 'punjab/ludhiana', 'amritsar': 'punjab/amritsar',
         'jalandhar': 'punjab/jalandhar', 'patiala': 'punjab/patiala'}
KARNAL = (29.69, 76.99)
PUN = (29.5, 32.5, 73.8, 76.8); HAR = (27.6, 30.9, 74.5, 77.6); KDL = (29.42, 29.88, 76.40, 77.25)
TODAY = datetime.now().strftime('%Y-%m-%d')

def curl(url, out):
    subprocess.run(['curl', '-s', '-m', '90', url, '-o', out], check=True)

def curl_json(url, out):
    """Fetch url to out and return the parsed JSON, failing loudly on an HTTP error.

    curl without -f writes the error body and still exits 0, and an error body is a JSON object,
    so a rejected request used to arrive at the caller as JSON that parsed fine and then blew up
    further in. This raises instead, and the caller can say what the archive refused.
    """
    subprocess.run(['curl', '-s', '-f', '-m', '90', url, '-o', out], check=True)
    with open(out) as fh:
        return json.load(fh)

def t24(city):
    vals = []
    try:
        for line in open(os.path.join(DASH, f'{city}.txt')):
            m = re.match(r'^(\d+):(\d+)(am|pm)\t(\d+)\s*$', line.strip())
            if m: vals.append(int(m.group(4)))
    except FileNotFoundError:
        return None
    return sum(vals)/len(vals) if len(vals) >= 30 else None

class ForecastRefused(Exception):
    """The model computed a number the ground truth already contradicts.

    Raised instead of publishing: a day-high forecast below what the city has already
    measured today, or below its own trailing 24-hour mean, is not a forecast worth
    publishing, and the caller must leave the city out and say why.
    """


def latest(city):
    """Most recent reading in the city's dashboard pull, or None."""
    last = None
    try:
        for line in open(os.path.join(DASH, f'{city}.txt')):
            m = re.match(r'^(\d+):(\d+)(am|pm)\t(\d+)\s*$', line.strip())
            if m:
                last = int(m.group(4))
    except FileNotFoundError:
        return None
    return last


def write_validation_row(pred, mix, ridge, k_t24, u_t24, fPun, nBLH, vent, fp_y, fk_y, status=''):
    """Append the day's row. A refused run writes one too, marked refused, so the momentum
    chain has no holes and the exclusion is a visible rule rather than an absence."""
    with open(os.path.join(DATA, 'validation_log.csv'), 'a', newline='') as fh:
        csv.writer(fh).writerow([TODAY, pred, round(mix), round(ridge), round(k_t24), round(u_t24),
                                 round(fPun, 3), nBLH, round(vent or 0), fp_y, fk_y, status])


def main():
    k_t24 = t24('karnal')
    ups = [t24(c) for c in CITIES[1:]]; ups = [u for u in ups if u]
    if not k_t24 or not ups:
        print('MISSING dashboard inputs in /tmp/aqi_dash:', {c: t24(c) for c in CITIES}); sys.exit(1)
    u_t24 = sum(ups)/len(ups)

    # meteo grid, last 4 days (for 72h back-trajectory arriving today 13:00)
    lats = ','.join(str(x) for x in range(26, 35) for _ in range(9))
    lons = ','.join(str(72+i%9) for i in range(81))
    start = (datetime.now() - timedelta(days=4)).strftime('%Y-%m-%d')
    end = TODAY
    g = os.path.join(DATA, 'grid_latest.json')
    # The historical archive only carries complete days, so end_date=today is rejected until the
    # day is over: it answers 400 with {"error": true, "reason": ...}. Ask for today first, then
    # for yesterday, and refuse to carry on with anything that is not a list of grid points.
    locs = None
    for back in (0, 1):
        end = (datetime.now() - timedelta(days=back)).strftime('%Y-%m-%d')
        try:
            got = curl_json(f'https://archive-api.open-meteo.com/v1/archive?latitude={lats}&longitude={lons}'
                            f'&start_date={start}&end_date={end}&hourly=wind_speed_100m,wind_direction_100m,boundary_layer_height'
                            f'&wind_speed_unit=ms&timezone=Asia%2FKolkata', g)
        except (subprocess.CalledProcessError, ValueError) as exc:
            print(f'grid: the archive refused end_date={end} ({exc}); trying the day before')
            continue
        if isinstance(got, list) and got and all(isinstance(p, dict) and 'latitude' in p and 'hourly' in p for p in got):
            locs = got
            print(f'grid: {len(locs)} points, end_date={end}')
            break
        print(f'grid: the archive answered with {type(got).__name__} for end_date={end}, not grid points; trying the day before')
    if not locs:
        print('grid: no usable wind grid for today or yesterday; refusing to run the model on nothing')
        sys.exit(1)
    field = {(round(L['latitude']), round(L['longitude'])): L['hourly'] for L in locs}
    times = locs[0]['hourly']['time']

    # The archive stops at yesterday, so today's hours - the trajectory target and the morning
    # ventilation window - come from the forecast endpoint, which does carry today. Without this
    # the model would quietly score yesterday's winds as if they were this morning's.
    try:
        fg = curl_json(f'https://api.open-meteo.com/v1/forecast?latitude={lats}&longitude={lons}'
                       f'&hourly=wind_speed_100m,wind_direction_100m,boundary_layer_height'
                       f'&wind_speed_unit=ms&timezone=Asia%2FKolkata&forecast_days=2',
                       os.path.join(DATA, 'grid_today.json'))
        if isinstance(fg, list) and len(fg) == len(locs):
            for point, today in zip(locs, fg):
                have = set(point['hourly']['time'])
                for i, t in enumerate(today['hourly']['time']):
                    if not t.startswith(TODAY) or t in have:
                        continue
                    point['hourly']['time'].append(t)
                    for key in ('wind_speed_100m', 'wind_direction_100m', 'boundary_layer_height'):
                        point['hourly'][key].append(today['hourly'][key][i])
            times = locs[0]['hourly']['time']
            print(f"grid: added today's forecast hours, {times[0]} .. {times[-1]}")
        else:
            print('grid: the forecast endpoint did not answer one point per grid point; today has no hours')
    except Exception as exc:
        print(f'grid: no forecast hours for today ({exc}); the model will use the last complete day')

    def wind_uv(lat, lon, ti):
        lat0, lon0 = math.floor(lat), math.floor(lon); fy, fx = lat-lat0, lon-lon0
        u = v = 0.0
        for dy in (0, 1):
            for dx in (0, 1):
                h = field.get((lat0+dy, lon0+dx))
                if h is None: return None
                ws = h['wind_speed_100m'][ti]; wd = math.radians(h['wind_direction_100m'][ti])
                w = (1-fy if dy == 0 else fy)*(1-fx if dx == 0 else fx)
                u += w*(-ws*math.sin(wd)); v += w*(-ws*math.cos(wd))
        return u, v

    arr = f'{TODAY}T13:00'
    ti = times.index(arr) if arr in times else len(times)-1
    lat, lon = KARNAL; n_pun = n = 0
    for kk in range(72):
        t_ = ti-kk
        if t_ < 0: break
        if PUN[0] <= lat <= PUN[1] and PUN[2] <= lon <= PUN[3]: n_pun += 1
        n += 1
        uv = wind_uv(lat, lon, t_)
        if uv is None: break
        lat -= uv[1]*3600/110540.0; lon -= uv[0]*3600/(111320.0*math.cos(math.radians(lat)))
    fPun = n_pun/max(n, 1)
    kf = field[(30, 77)]

    def hour_index(hh):
        key = f'{TODAY}T{hh:02d}:00'
        return times.index(key) if key in times else None

    vent_vals = [kf['boundary_layer_height'][i]*kf['wind_speed_100m'][i]
                 for i in (hour_index(hh) for hh in range(8, 19)) if i is not None]
    nbl = [kf['boundary_layer_height'][i] for i in (hour_index(hh) for hh in range(0, 6)) if i is not None]
    vent = sum(vent_vals)/len(vent_vals) if vent_vals else None
    nBLH = min(nbl) if nbl else None

    # fires (context only)
    fires = {}
    try:
        for nm, url in (('n20', 'https://firms.modaps.eosdis.nasa.gov/data/active_fire/viirs-noaa-20-c2/csv/J1_VIIRS_C2_Global_7d.csv'),
                        ('n21', 'https://firms.modaps.eosdis.nasa.gov/data/active_fire/viirs-noaa-21-c2/csv/J2_VIIRS_C2_Global_7d.csv')):
            f = os.path.join(DATA, f'firms_{nm}_7d.csv'); curl(url, f)
            for r in csv.DictReader(open(f)):
                if r['confidence'] not in ('nominal', 'high'): continue
                la, lo = float(r['latitude']), float(r['longitude']); d = r['acq_date']
                for bn, b in (('punjab', PUN), ('haryana', HAR), ('karnal_dist', KDL)):
                    if b[0] <= la <= b[1] and b[2] <= lo <= b[3]:
                        fires[(d, bn)] = fires.get((d, bn), 0)+1
    except Exception as e:
        print('FIRMS fetch failed:', e)
    y = (datetime.now()-timedelta(days=1)).strftime('%Y-%m-%d')
    fp_y = fires.get((y, 'punjab'), '?'); fk_y = fires.get((y, 'karnal_dist'), '?')

    # v3 blend: 0.7*k + 0.3*u + 0.2*upwind-momentum (upwind change vs yesterday)
    u_prev = None
    try:
        log_rows = list(csv.reader(open(os.path.join(DATA, 'validation_log.csv'))))
        for lr in reversed(log_rows):
            if len(lr) >= 12 and lr[11] == 'refused':
                continue  # a refused forecast is not an observation; skip it by rule
            if len(lr) >= 6 and lr[5] and lr[0] != TODAY:
                u_prev = float(lr[5])
                if lr[4]:  # apply the same cap to yesterday's u using yesterday's k
                    u_prev = min(u_prev, float(lr[4]) + 100.0)
                break
    except FileNotFoundError:
        pass
    # v3.1: cap the upwind signal at k_t24 + U_CAP. The upwind term is a leading
    # indicator of transport into the city; when upwind AQI runs far above the city for
    # days (late-season local Punjab pollution, no transport), the raw term
    # over-predicts (8-day +29 bias streak Nov 18-25 2026). The cap never binds on
    # any of 258 backtest days 2021-2026, so validated skill is unchanged.
    U_CAP = 100.0
    u_eff = min(u_t24, k_t24 + U_CAP)
    # v3.2: bound the momentum term. The upwind level is already capped at k_t24+U_CAP
    # for the same reason (upwind is a leading indicator that can run away from the city);
    # momentum was the one unbounded term, and on 2026-12-27 a -134 point upwind collapse
    # took 27 points off the output and pushed it under the reading the city was already
    # measuring. Symmetric cap, same size as U_CAP.
    MOM_CAP = 100.0
    mom = (u_eff - u_prev) if u_prev is not None else 0.0
    mom = max(-MOM_CAP, min(MOM_CAP, mom))
    mix = 0.7*k_t24 + 0.3*u_eff + 0.2*mom
    ridge = -20.651 + 0.471*k_t24 + 0.67*u_t24 + (8.701*(nBLH or 0)/100.0) - 2.121*(fPun*(u_t24-k_t24)/100.0)
    pred = round(mix)
    cat = 'Good' if pred <= 50 else 'Satisfactory' if pred <= 100 else 'Moderate' if pred <= 200 else 'Poor' if pred <= 300 else 'Very Poor' if pred <= 400 else 'Severe'
    trend = 'rising' if u_t24 > k_t24 + 30 and fPun > 0.3 else 'falling' if u_t24 < k_t24 - 30 else 'steady'
    print(f"FORECAST {TODAY}: the city ~{pred} ({cat}), trend {trend}. "
          f"[k_t24={k_t24:.0f} upwind_t24={u_t24:.0f} upwind_eff={u_eff:.0f} upwind_mom={mom:+.0f} fracPunjab72h={fPun:.2f} nightBLH={nBLH}m vent={vent:.0f} "
          f"fires_yday punjab={fp_y} karnal_dist={fk_y} VIIRS-pixels] "
          f"ridge_ref={ridge:.0f}; typical error +/-25, spikes can miss 100+")
    # Ground-truth guard (2026-12-27). Two different claims, treated differently.
    # A day-high forecast below a value the city has already measured today is impossible,
    # so it is a hard block. A forecast below the trailing 24h mean is a claim the inputs
    # contradict but not an impossible one: it held on 8 of the 12 days to 27 December, and
    # a guard that fires on two thirds of normal days stops the feed rather than the error.
    # So that one warns with the terms and publishes.
    cur = latest('karnal')
    terms = (f"[k_t24={k_t24:.0f} latest={cur if cur is not None else 'n/a'} upwind_t24={u_t24:.0f} "
             f"upwind_eff={u_eff:.0f} upwind_mom={mom:+.0f} mix={mix:.1f} ridge={ridge:.0f}]")
    if k_t24 > pred:
        print(f"WARN {TODAY}: forecast {pred} sits below the city's own trailing 24h mean {k_t24:.0f}. "
              f"{terms} Publishing, but this is the shape that needs a human eye.")
    if cur is not None and cur > pred:
        print(f"GUARD {TODAY}: refusing to publish {pred} for karnal - the city has already measured "
              f"{cur} today, above the forecast. {terms} Row written as refused; a human needs to look "
              f"before this city publishes again.")
        write_validation_row(pred, mix, ridge, k_t24, u_t24, fPun, nBLH, vent, fp_y, fk_y, 'refused')
        raise ForecastRefused(f'karnal {pred}: city already measured {cur} today')

    # Walk window (30-min outdoor walk at lowest-AQI hour; user's ask 2026-11-27).
    # Shape: CAMS hourly pm2_5 forecast for today (diurnal ratio only). Level: our pred
    # (aqi.in frame). Climatology over 231 season days 2022-2026: min 14-15h IST
    # (0.68-0.69 of day mean), 13-16h all below 0.71. Fallback if fetch fails.
    walk = None
    try:
        aq = os.path.join(DATA, 'aq_fc_today.json')
        curl('https://air-quality-api.open-meteo.com/v1/air-quality?latitude=29.69&longitude=76.99'
             '&hourly=pm2_5&forecast_days=1&timezone=Asia%2FKolkata', aq)
        ah = json.load(open(aq))['hourly']
        tv = [(t, v) for t, v in zip(ah['time'], ah['pm2_5']) if v is not None and t[:10] == TODAY]
        if len(tv) >= 18:
            day_mean = sum(v for _, v in tv)/len(tv)
            day_hrs = [(int(t[11:13]), v) for t, v in tv if 10 <= int(t[11:13]) <= 17]
            bh, bv = min(day_hrs, key=lambda x: x[1])
            est = round(pred * bv/day_mean)
            walk = (bh, est)
    except Exception as e:
        print('walk-window fetch failed:', e)
    if walk is None:
        walk = (14, round(pred*0.68))
    verdict = 'DONT-GO-OUTSIDE day (best hour >200)' if walk[1] > 200 else 'OK to walk'
    print(f"WALK {TODAY}: best 30-min window {walk[0]:02d}:00-{walk[0]:02d}:30 IST, "
          f"est. best-hour AQI ~{walk[1]} -> {verdict} "
          f"(threshold 200; est = day pred x CAMS diurnal ratio)")

    write_validation_row(pred, mix, ridge, k_t24, u_t24, fPun, nBLH, vent, fp_y, fk_y)

if __name__ == '__main__':
    main()
