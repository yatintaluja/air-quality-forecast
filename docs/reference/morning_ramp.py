"""Pre-dawn ramp, for the 08:00 morning report (approved 2026-12-19).

ramp = mean of the 07:00-08:00 readings minus the mean of the 04:00-05:00 readings.

Why: v3.1 forecasts the daily mean from 24-hour averages and cannot see a morning inversion surge
(2026-12-16: forecast 254, 09:30 reading 469; 2026-12-19: forecast 239, 09:30 reading 426). The
pre-dawn readings are the one piece of evidence available at issue time that the model ignores. This
does not change the forecast; it reports the observed trend beside it, and only when it is material.

Usage from a run that has just read the dashboard (oldest value first, 49 half-hours ending at the
last completed slot):
    python3 morning_ramp.py karnal 232 233 242 ...
or from the stored series:
    python3 morning_ramp.py --file data/hourly/karnal_2026-12-19.csv
"""
import csv
import sys

THRESHOLD = 50.0

def ramp_from_slots(pairs):
    """pairs: [( 'HH:MM', aqi ), ...] on one day. Returns (ramp, early_mean, late_mean) or None."""
    def mean_between(a, b):
        v = [x for t, x in pairs if a <= t <= b]
        return sum(v) / len(v) if v else None
    early = mean_between('04:00', '05:00')
    late = mean_between('07:00', '08:00')
    if early is None or late is None:
        return None
    return late - early, early, late

def line(city, pairs, forecast=None, peak=None):
    r = ramp_from_slots(pairs)
    if r is None:
        return None
    ramp, early, late = r
    if ramp <= THRESHOLD:
        return None
    txt = ('Morning trend (observed, not a forecast): %+.0f since dawn, %.0f at 04:00-05:00 to '
           '%.0f at 07:00-08:00.' % (ramp, early, late))
    if peak is not None:
        txt += ' Morning peak so far %s, which is a peak and not the day average.' % peak
    if forecast is not None:
        txt += ' The day-average forecast stays %s.' % forecast
    return txt

def main():
    if '--file' in sys.argv:
        path = sys.argv[sys.argv.index('--file') + 1]
        rows = list(csv.DictReader(open(path)))
        city = rows[0]['city'] if rows else 'city'
        pairs = [(r['slot'], float(r['aqi'])) for r in rows]
    else:
        city = sys.argv[1]
        vals = [float(v) for v in sys.argv[2:]]
        import datetime
        end = datetime.datetime.now().replace(minute=(datetime.datetime.now().minute // 30) * 30,
                                              second=0, microsecond=0)
        pairs = [((end - datetime.timedelta(minutes=30 * (len(vals) - 1 - i))).strftime('%H:%M'), v)
                 for i, v in enumerate(vals)]
    out = line(city, pairs)
    print(out if out else 'ramp at or below +%.0f: no line' % THRESHOLD)

if __name__ == '__main__':
    main()
