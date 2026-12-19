# Why v3.1 misses the morning inversion surge, and what would fix it

2026-12-19. Asked after the second occurrence in four days: 2026-12-16 (forecast 254, day mean 327,
09:30 reading 469) and today, 2026-12-19 (forecast 239, 09:30 reading 426 and still climbing).

## The diagnosis: a specification limit, not a tuning error

Every input to v3.1 is a 24-hour average. `k` is the city's trailing-24h mean, `ue` the upwind cities'
trailing-24h mean, `mom` the change in that upwind mean between runs. The surge is a three-to-four-hour
event inside the day. At 08:00 the city's trailing-24h mean still carries yesterday evening, so the
forecast is anchored near yesterday's level while the morning runs 150 to 200 points above it.

Today's shape, half-hourly: 245 at midnight, 230 at 02:00, 232 at 05:00, 267 at 07:00, 311 at 08:00,
371 at 09:00, 426 at 09:30. Nothing in a 24-hour mean can see that. No re-weighting of the same three
inputs fixes it, because the information is not in them.

## Another daily feature will not fix it either

Tested on the 19 scored days carrying the features:

- correlation of night boundary-layer height with the residual (actual minus forecast): **+0.17**
- the shallow-BLH band (under 50 m, n=11) is on average **over-called by 25**, not under-called
- correlation of ventilation with the residual: **-0.08**

A shallow-BLH or low-ventilation term would not have caught either surge. That is consistent with the
2026-11-29 rejection of a vent term on 258 season days. The record holds only two days under-called by
more than 50 (11-14 at +68, 12-16 at +73), and these features do not separate them.

## The forecast may still be right about its own target

v3.1 predicts the **daily mean**, not the morning peak. On 12-16 the surge persisted and lifted the day
mean to 327, 73 above the forecast. Today the morning is surging but the afternoon may clear, and the
day mean projects to:

- afternoon mean 170 (like 18 December): day mean **210**
- afternoon mean 230: day mean **245**
- afternoon mean 300: day mean **286**

against a forecast of 239 and a model MAE of 31. Today's forecast may land inside its own error even
though the morning is 187 points above it. Whether a surge day becomes a miss depends on whether the
surge persists past noon, and that is not decidable at 08:00 from any input the model has.

## What would fix it, and what it needs first

The signal that does exist at 08:00 is the pre-dawn ramp: the reading has already moved by the time the
forecast is issued. Today +79 from 05:00 to 08:00; on 12-16 the reading went from 250 at 07:30 to 313 at
09:30 on its way to 469. A forecast that ignores the last three hours discards the best evidence
available at issue time.

The proposed change, for his approval, is a **morning-surge overlay at the 08:00 run only**:

1. ramp = mean of the 07:00-08:00 readings minus the mean of the 04:00-05:00 readings.
2. if the ramp exceeds a threshold, raise the day-mean forecast by a factor and publish a
   **morning-peak estimate** beside it, labelled as a peak, not a mean.
3. leave the day-mean model untouched; the overlay only shifts the number when the ramp is visible.

The factor cannot be fitted on the two or three surge days in hand. Doing that would be inventing a
number, which is how yesterday's calendar-cell error happened. The prerequisite is data: **store the
half-hourly series on every run**. They are already read and currently discarded. `store_hourly.py` now
does it; today's series is the first file. In four to six weeks there will be roughly 60 days with both
a morning ramp and a scored day mean, enough to fit and validate the overlay the way the base model was
validated.

## What can be done now with no model change

1. Report the pre-dawn ramp in the 08:00 message whenever it exceeds +50, labelled as an observed
   trend. Today that line would have read "+79 since 05:00, 311 at 08:00 and rising".
2. Keep the morning peak and the day-mean forecast visibly separate, so a 426 morning is not read as a
   failed 239 forecast when the day mean may still land near 239.
3. Let the 09:05 live check carry the alert, which it did today.
