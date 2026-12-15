# Running this locally

Python 3.9 or newer, standard library only, and `curl` for the legacy fetchers. No pip install, no
build step, no API keys.

## 1. Run the published tables on your own dataset

The tables were computed on a dataset that is not in this repository: the Indian station readings are
not redistributable, so what ships is the code and the rebuild path ([DATA.md](DATA.md) has the
sources, the licences and the steps). Build a dataset in the shape `dataload.py` reads
(`region,site_id,date,persistence,cams,actual`), put it at `data/dataset.csv`, then:

```bash
python3 validate.py               # headline table: per site, per region, overall
python3 case_study_transport.py   # the regional comparison behind the case study
```

On a fresh clone with no dataset, `validate.py` stops with one line saying so rather than a traceback.
It prints the skill of the model against persistence for every site, then the region and overall lines
quoted in the README. `case_study_transport.py` adds the neighbour-term variant on the same days.

## 2. Forecast a city of your own

You need two things: a config with coordinates, and a daily PM2.5 series.

**Config** (`configs/north-india.json` is a worked example):

```json
{
  "region": "Your region label",
  "sites": [
    {"id": "S01", "lat": 29.69, "lon": 76.99},
    {"id": "S02", "lat": 30.90, "lon": 75.85}
  ]
}
```

**Series** (`site_id,date,pm25`, one row per site per day, ug/m3):

```
S01,2026-12-01,54.3
S01,2026-12-02,61.0
S02,2026-12-01,18.2
```

Thirty days is the minimum for the fitted weight, ninety is comfortable. Then:

```bash
python3 forecast.py --config configs/north-india.json --series series.csv --out forecast.csv
```

It fetches the CAMS PM2.5 forecast for each site's coordinates from Open-Meteo (no key), fits the one
global weight on the days where both a previous-day observation and a CAMS value exist, and writes
today's and tomorrow's forecast per site with the persistence number beside it.

Score it once the days have passed: add the actuals to a copy of the dataset
(`region,site_id,date,persistence,cams,actual`) and run `validate.py` against it.

## 3. The legacy AQI map and forecast

`web/` and the `daily_forecast*.py` scripts are the earlier region-specific model that still powers
the live site. They are kept for that reason, not as the recommended path.

```bash
python3 -m http.server 8080        # then open http://localhost:8080/web/
python3 evaluate.py                # legacy backtest, runs on the synthetic sample until you rebuild
```

- `build_dataset.py` and `build_season_dataset.py` rebuild the legacy dataset from aqi.in and
  Open-Meteo on your own machine. Do not commit the result; see [DATA.md](DATA.md).
- The map's sources card can show the nearest official monitor through the World Air Quality Index
  project. That needs a free token: copy `data/waqi-config.example.js` to `data/waqi-config.js` and put
  your token in it. Without the file the page asks each visitor for their own token, so nothing breaks.

## 4. Checks before a pull request

```bash
python3 -m pip install -r requirements-dev.txt
ruff check .
python3 -m unittest discover -s tests -v
python3 validate.py
python3 scripts/check_links.py
```
