# Validation results (region-blind model)

Dataset: 24 sites, 21,415 site-days, two regions.
- North India (Indo-Gangetic plain): 8 sites, 4,305 days, station PM2.5 from the public CPCB archive.
- United States: 16 sites, 17,110 days, EPA daily PM2.5 (parameter 88101).

Model: `forecast = w * previous-day PM2.5 + (1 - w) * CAMS PM2.5 for the site's coordinates`.
One weight, fitted on every site together: **w = 0.90**.

## Headline

| region | sites | days | persistence MAE | model MAE | skill |
| --- | --- | --- | --- | --- | --- |
| North India | 8 | 4,305 | 16.50 | 16.18 | +2.0% |
| United States | 16 | 17,110 | 2.98 | 2.76 | +7.5% |
| overall | 24 | 21,415 | 5.70 | 5.46 | +4.3% |

Units: ug/m3. Skill = (persistence MAE - model MAE) / persistence MAE.

CAMS alone is far worse than persistence: 34.66 vs 16.50 in North India, 4.60 vs 2.98 in the United
States. The global model earns only a small weight. That is the honest shape of this model: a
persistence forecast with a light correction from a global chemistry model.

## Where it does not beat persistence

One site, North India S05: -3.3% (persistence 8.61, model 8.89). Its series is close to noise at that
level, so the CAMS correction adds error rather than removing it. The other seven Indian sites range
from +0.3% to +3.7%; all sixteen US sites are positive, +4.0% to +10.3%.

## What being region-blind costs

The single global weight is a compromise. Fitted on all 24 sites it is 0.90, which is also what the
Indian sites alone would choose, but the US sites alone would choose 0.80 and would then score +10.4%
instead of +7.5%. So the one-number-for-the-world choice costs the US region about 3 points of skill,
and costs nothing measurable in the Indian region.

Adding a region-specific neighbour term is documented in CASE_STUDY_transport.md. Short version: it
adds about one point pooled in the Indian region, rescues one site from negative skill, and costs 1.4
points in the United States. It does not transfer, which is why it is not shipped.

## Caveats

- The Indian series comes from a public station archive with a two-year hole (2022 partial, 2023 and 2024 missing), so it is not continuous.
- The US series is regulatory daily PM2.5, a different measurement regime from a city-aggregate feed. Each region is scored against its own stations; agreement between them is not the point.
- Both regions are northern-hemisphere mid-latitude. Tropical, southern-hemisphere and high-altitude-dominant behaviour is untested, so "works worldwide" is a structural claim (the inputs exist everywhere) demonstrated on two regions, not a proven global result.
- The model predicts PM2.5 concentration. Any AQI shown to a user is a display conversion on top.

## Reproducing

```
python3 validate.py          # the headline table
python3 case_study_transport.py   # the regional comparison
```
