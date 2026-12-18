# Air quality forecast: a same-day forecast for north Indian cities

[![CI](https://github.com/yatintaluja/air-quality-forecast/actions/workflows/ci.yml/badge.svg)](https://github.com/yatintaluja/air-quality-forecast/actions/workflows/ci.yml)
[![CodeQL](https://github.com/yatintaluja/air-quality-forecast/actions/workflows/codeql.yml/badge.svg)](https://github.com/yatintaluja/air-quality-forecast/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

What runs in production is not a region-blind model. For the cities downwind of the Punjab stubble
belt, the forecast is made around 8 AM for that calendar day from three things knowable at 8 AM: the
city's own trailing 24 hours, the same average upwind, and whether that upwind average is rising or
falling.

```
forecast = 0.7 * city_24h
         + 0.3 * min(upwind_24h, city_24h + 100)
         + 0.2 * (upwind_today - upwind_yesterday)
```

Every constant in that line is in [data/models/karnal.json](data/models/karnal.json), with the four
upwind cities it reads, the cap added on 27 November 2026, and the reason for each. The cap never
binds on a historical day, so it does not touch the backtest below.

Coverage, from [data/per_city_model.csv](data/per_city_model.csv): 25 cities are scored. Eight carry a
shipped model and all eight beat persistence in the season backtest. Sixteen are labelled persistence,
each with its reason in the table (source city, hills, coastal, no tracked neighbour). One has too
little history and is marked insufficient data. Today's feed,
[data/forecast_today.csv](data/forecast_today.csv), carries the eight.

Accuracy of the shipped model, in AQI points, where lower is better:

- Backtest, 258 stubble-season days from 2021 to 2026, leave-one-year-out: **25.62** against 28.43 for
  persistence (`python3 evaluate.py` on the season file; the run is recorded in
  `data/models/karnal.json` under `backtest`).
- Live, 11 to 25 November 2026: **34.73** over 15 forecast days, the right AQI band on 10 of the 14
  scored days, bias +14.2 (`live_record` in the same file). Those come from the daily log, which is
  not in this repository, so they are recorded rather than recomputable from the tree.
  [docs/MODEL_OUTPUTS_PROVENANCE.md](docs/MODEL_OUTPUTS_PROVENANCE.md) row 5 says the same.

**Live site: [aqi.yatintaluja.com](https://aqi.yatintaluja.com)** - the map this came out of, and
[how it works](https://aqi.yatintaluja.com/how-it-works).

## The region-blind study

The rest of this README is the research track: one model, any city, no regional features. It is here
because it is where the limits of the shipped model were measured, and it is the reason the shipped
model is regional rather than generic. As a product it lost: its benchmark beats persistence by 2% in
north India and 7.5% in the United States, which is not enough to run.

### The benchmark model

```
forecast(day) = w * station_pm25(day - 1) + (1 - w) * cams_pm25(day)
```

- `station_pm25(day - 1)` is the site's own last daily mean. Any series works: a regulatory station,
  a public archive, a low-cost sensor, a user's own upload.
- `cams_pm25(day)` is the global CAMS PM2.5 forecast for the site's coordinates, from Open-Meteo
  (open licence, no key, worldwide, back to 2021).
- `w` is one number for the whole world. Fitted on 24 sites in two regions it came out at 0.90, i.e.
  the model is mostly persistence with a light correction.

There is deliberately no weather term, no land-use term and no neighbour or transport term. Earlier
work on weather predictors (boundary layer, wind, humidity, temperature, inversion strength) found
nothing that survived out-of-sample testing, and the transport term is a property of one region; see
[docs/CASE_STUDY_transport.md](docs/CASE_STUDY_transport.md).

### Accuracy of the benchmark

Two regions, 24 sites, 21,415 site-days. Skill is the improvement in mean absolute error over
persistence (forecast = yesterday's value), in ug/m3. Lower is better for both error columns
(persistence MAE, model MAE); higher is better for skill.

| region | sites | days | persistence MAE | model MAE | skill |
| --- | --- | --- | --- | --- | --- |
| North India (Indo-Gangetic plain) | 8 | 4,305 | 16.50 | 16.18 | +2.0% |
| United States | 16 | 17,110 | 2.98 | 2.76 | +7.5% |
| overall | 24 | 21,415 | 5.70 | 5.46 | +4.3% |

CAMS on its own is far worse than persistence (34.66 vs 16.50 in North India, 4.60 vs 2.98 in the
United States), which is why its weight is small. One site of 24 does not beat persistence (North
India S05, -3.3%) and is reported rather than tuned away. Full tables, the cost of the single global
weight, and the caveats: [docs/RESULTS.md](docs/RESULTS.md) and [MODEL_CARD.md](MODEL_CARD.md).

The tables above were computed on a dataset that is **not** in this repository: the Indian station
readings are not redistributable, so what ships is the code and the rebuild path
([docs/DATA.md](docs/DATA.md) has the sources, the licences and the steps). `validate.py` scores any
dataset you build yourself, in the shape `dataload.py` reads:

```bash
python3 validate.py               # the headline table
python3 case_study_transport.py   # the regional comparison behind the case study
```

## Onboarding a city

1. Write a config: a region label plus sites with `id`, `lat`, `lon`. Copy
   [`configs/north-india.json`](configs/north-india.json).
2. Supply a daily PM2.5 series per site: `site_id,date,pm25` in ug/m3. Thirty days is the minimum for
   a fitted weight; ninety is comfortable. Fewer than thirty and the model should run on the default
   weight with a "warming up" label.
3. Run `python3 forecast.py --config your-region.json --series your-series.csv`.
4. Score it after the fact with `validate.py` against the same series.

CAMS needs no key. The only thing a user must bring is their own station history. Any city in, the
same treatment out.

## How accuracy is reported

- Always against persistence, per site, per region, and overall. Persistence is the number to beat,
  and on quiet sites it is hard to beat.
- Skill is a percentage improvement over persistence, not an MAE alone, because an MAE of 3 ug/m3
  means different things in a US city and in the Indo-Gangetic plain.
- Sites where the model does not beat persistence are listed, not hidden.
- Every region is reported separately. A pooled number across regions hides that this model is worth
  about 2% in one region and 7.5% in another.

## What this model is not

- Not a chemistry model. It cannot anticipate a regime change that persistence and CAMS both miss,
  and it lags the first day of a spike and the first day of a clean-out.
- Not equally good everywhere. Two regions are demonstrated; tropical, southern-hemisphere and
  high-altitude-dominant regions are untested.
- It does not know about fires, dust storms, festivals or holidays.
- Not a regulatory or health-threshold instrument. It forecasts PM2.5; any AQI shown to a user is a
  display conversion on top, and different AQI scales disagree substantially.

## What a site should show

1. The forecast as a range, not a point. Width from the site's own trailing 30-day error.
2. The persistence number next to it, so the reader can see what the model added.
3. The site's live skill over the trailing 30 days, once there are 30 days of scoring.
4. Where trailing skill is at or below zero, show persistence and label the model as not yet adding
   value at that site. Do not quietly keep showing a forecast that is worse than yesterday's number.
5. The forecast lead time and the observation it was anchored to.

## Repo layout

```
forecast.py              fetch CAMS, fit the single weight, write tomorrow's forecast
validate.py              score against persistence by site, region and overall
case_study_transport.py  the regional comparison behind the case study
configs/north-india.json worked example region (anonymised site ids)
dataload.py              load your own dataset into the shape validate.py reads (region, site_id,
                         date, persistence, cams, actual)
MODEL_CARD.md            model card: inputs, validation, where it fails, intended use
docs/RESULTS.md          the validation tables and caveats
docs/CASE_STUDY_transport.md  why the neighbour term is not shipped
RUNBOOK.md               how to run a full day yourself, and what to check
docs/RUNNING_LOCALLY.md  full local walkthrough
docs/DATA.md             every data source, its licence, and what may be redistributed
docs/DECISIONS.md        why each engineering choice was made, and what was rejected
docs/ARCHIVE.md          the archive policy: nothing is deleted, superseded files move to archive/
CHANGELOG.md             what changed, release by release
VERSION                  the current version
archive/                 superseded files, kept with a note saying what replaced them
web/                     the live air-quality map (single-file pages, no build step)
uitest/                  Playwright suite for the map: offline fixtures, accessibility gates
tests/                   regression tests, stdlib unittest
```

`web/` and the `daily_forecast*.py` scripts with their `data/` files are what runs: the shipped
three-term model, the per-city table and the daily feed. The region-blind benchmark above is the
research track, kept because it is where the limits were measured.

## Running it yourself

[RUNBOOK.md](RUNBOOK.md) is the operational page: what to install, every network dependency and what
breaks when it is down, the one command that does a full run, how to re-run a day, which numbers to
sanity-check, what to do when a source changes shape, and which parts are load-bearing.

```bash
python3 run_daily.py
```

It reads the twelve aqi.in dashboards (the one step that needs a browser, see the runbook), runs both
models, writes the forecast feed, and runs the checks below.

## Checks

```bash
python3 -m pip install -r requirements-dev.txt
ruff check .
python3 -m unittest discover -s tests -v
python3 validate.py
python3 scripts/check_links.py
```

CI runs the same on Python 3.9 and 3.12.

## Versions and history

`VERSION` holds the current version and [CHANGELOG.md](CHANGELOG.md) records what changed and when;
released states are tagged. Nothing is deleted from this repository: a superseded file moves to
`archive/<date>/` with a note naming what replaced it, and [docs/ARCHIVE.md](docs/ARCHIVE.md) keeps the
policy and the log. The one exception is station readings, which are not published at all.

## Contributing

Bug reports, data sources and model changes are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) says what
a model change has to show (out-of-sample evidence, never in-sample) and how to run the checks.
Security problems: [SECURITY.md](SECURITY.md), privately, not in an issue.

## Citation

[CITATION.cff](CITATION.cff) gives the citation GitHub's "Cite this repository" button uses.

## Licence and data

MIT for the code, see [LICENSE](LICENSE). The data files and the upstream feeds keep their own terms:
[docs/DATA.md](docs/DATA.md) lists every source, its licence, and the attribution statement that
applies. Data credits: CPCB and the state pollution control boards (GODL-India), US EPA AQS (public
domain), Open-Meteo and Copernicus CAMS (CC BY 4.0), GeoNames (CC BY 4.0), OpenStreetMap contributors
(ODbL), NASA FIRMS and GIBS.
