# Model card: region-blind daily PM2.5 forecast

## What it is

A daily PM2.5 forecast that can be pointed at any city in the world. It blends the site's own
previous-day concentration with a global chemistry-model forecast for the site's coordinates. It
carries no regional features, no city-specific coefficients and no tuned constants beyond a single
blend weight fitted on all sites together.

It is a persistence forecast with a light correction, and the validation below should be read that
way. It is not a chemistry model and it does not anticipate regime changes.

## Inputs

| input | source | licence | coverage |
| --- | --- | --- | --- |
| site previous-day PM2.5 | any daily series the user supplies (regulatory station, public archive, low-cost sensor, upload) | user's own | user's own |
| CAMS PM2.5 for the site's coordinates | Open-Meteo air quality API | CC BY 4.0 | global, hourly, back to 2021 |

No API key is needed for CAMS. The only thing a user brings is their own station history.

## The model

```
forecast(day) = w * station_pm25(day - 1) + (1 - w) * cams_pm25(day)
w = 0.90, fitted on all sites together
```

There is deliberately no weather term, no land-use term and no neighbour or transport term. Earlier
work on weather predictors (boundary layer height, wind, humidity, temperature, inversion strength)
found nothing that survived out-of-sample testing.

## Validation

Two regions, 24 sites, 21,415 site-days. Skill is the percentage improvement in mean absolute error
over persistence (forecast = yesterday's value). Lower is better for the error figures; higher is
better for skill.

| region | sites | days | persistence MAE | model MAE | skill |
| --- | --- | --- | --- | --- | --- |
| North India (Indo-Gangetic plain) | 8 | 4,305 | 16.50 | 16.18 | +2.0% |
| United States | 16 | 17,110 | 2.98 | 2.76 | +7.5% |
| overall | 24 | 21,415 | 5.70 | 5.46 | +4.3% |

Units: ug/m3. Truth is station data in each region: the public CPCB archive in India, EPA daily
PM2.5 (parameter 88101) in the United States.

CAMS on its own scores far worse than persistence: 34.66 vs 16.50 in North India, 4.60 vs 2.98 in the
United States. That is why its weight is small.

## Where it does not beat persistence

One site, North India S05, scores -3.3% (persistence 8.61, model 8.89). Its day-to-day series is
close to noise at that level, so the CAMS correction adds error rather than removing it. It is
reported rather than tuned away.

Across the other sites: North India +0.3% to +3.7%; United States +4.0% to +10.3%, none negative.

## What being region-blind costs

The single global weight is a compromise. Fitted on all 24 sites it is 0.90. The Indian sites alone
would also choose 0.90; the US sites alone would choose 0.80 and would then score +10.4% instead of
+7.5%. The one-number choice therefore costs the US region about 3 points of skill and nothing
measurable in the Indian region.

A region-specific neighbour term was also tested and is documented in `CASE_STUDY_transport.md`. It
adds about one point pooled in the Indian region, rescues one site from negative skill, and costs 1.4
points across the United States. It does not transfer, so it is not shipped.

## Caveats

- The Indian station archive has a two-year hole (2022 partial, 2023 and 2024 missing). The series is not continuous.
- The US series is regulatory daily PM2.5, a different measurement regime from a city-aggregate feed. Each region is scored against its own stations.
- Both regions are northern-hemisphere mid-latitude. Tropical, southern-hemisphere and high-altitude-dominant behaviour is untested. "Works worldwide" is a structural claim about the inputs, demonstrated on two regions, not a proven global result.
- The model predicts PM2.5 concentration. Any AQI shown to a user is a display conversion applied on top, and different AQI scales disagree substantially.
- It does not know about fires, dust storms, festivals or holidays.

## Onboarding a city

1. Config: region label plus sites with `id`, `lat`, `lon`. See `configs/north-india.json`.
2. Series: `site_id,date,pm25` in ug/m3. Thirty days minimum for a fitted weight, ninety is comfortable.
3. Run it.

## Reproduction

```
python3 forecast.py --config configs/north-india.json --series series.csv --out forecast.csv
python3 validate.py                 # headline table, from data/dataset.csv
python3 case_study_transport.py     # regional comparison
```

`data/dataset.csv` is the prepared validation set (region, site_id, date, persistence, cams, actual),
so the two scoring scripts run offline with no downloads.

## Intended use and limits

Suitable for a public air-quality display that shows a forecast alongside persistence, with the
site's own trailing error as the range. Not suitable as a regulatory or health-threshold instrument
on its own, and not suitable where the AQI conversion is unstated.

## Data attribution

- Station data, India: Central Pollution Control Board and state pollution control boards, published under the Government Open Data License - India.
- Station data, United States: US Environmental Protection Agency, Air Quality System, public domain.
- CAMS PM2.5 via Open-Meteo, CC BY 4.0.
