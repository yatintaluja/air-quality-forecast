# Data: sources, licences, attribution, and what is deliberately not shipped

The MIT licence in [LICENSE](../LICENSE) covers the code. It does not cover the data. This page
records where every input comes from, what its licence allows, the attribution statement that
applies, and what is not in the repository at all.

## What ships, and under what terms

| File | What it is | Upstream | Terms |
|---|---|---|---|
| `configs/north-india.json` | Worked example region: anonymised site ids and coordinates | this project | MIT |
| `data/cities.csv` | City registry for the legacy map page | this project plus GeoNames `cities15000` | CC BY 4.0 (GeoNames) |
| `data/per_city_model.csv`, `data/models/*.json` | The legacy region-specific AQI model's assignments and weights | this project | MIT |
| `data/sample/dataset_sample.csv` | 24 **synthetic** rows in the legacy dataset schema, for the legacy tests | invented numbers | none needed |
| `data/waqi-config.example.js` | Placeholder for an optional WAQI token | this project | MIT |
| `data/recent_error.csv` | Recent-window error for the live Karnal blend: the eight days to 27 December 2026, scored against each day's own observed mean. The window is short by design and is meant to be re-measured every morning, so the page can show how the blend is doing now beside its season score | this project, computed from aqi.in hourly readings | MIT |

The validation dataset is not shipped (see below). If you rebuild it yourself, these are the terms
that attach to what you pull: the US rows are EPA AQS, public domain; the CAMS column is CC BY 4.0;
the Indian rows are CPCB data, and the licence position for reaching it through OpenAQ is unresolved,
which is exactly why the readings are not in this repository. The attribution statements below are
what a rebuilt dataset has to carry.

## Attribution statements

Government Open Data License - India requires an explicit statement. This is the one that applies to
the Indian rows of `data/dataset.csv`:

> Central Pollution Control Board and state pollution control boards, Government of India, 2026, Daily
> ambient PM2.5 by monitoring site (anonymised to site ids S01-S08), extracted from the public CPCB
> archive, in air-quality-forecast `data/dataset.csv`, https://github.com/yatintaluja/air-quality-forecast.
> Published under the Government Open Data License - India: https://www.data.gov.in/Godl

United States rows:

> U.S. Environmental Protection Agency, Air Quality System (AQS), daily PM2.5 (parameter 88101),
> 2026, public domain, in air-quality-forecast `data/dataset.csv`,
> https://github.com/yatintaluja/air-quality-forecast.

CAMS column:

> CAMS global atmospheric composition forecasts via the Open-Meteo air quality API, CC BY 4.0,
> https://open-meteo.com/ and https://atmosphere.copernicus.eu/.

If you reuse the dataset, keep these statements with it.

## What is not shipped, and why

- **The validation dataset** (`data/dataset.csv`, and the five parts it used to ship as). It carries
  per-station daily PM2.5 for 24 sites, eight of them Indian. The licence position for the Indian
  rows (CPCB data reached through OpenAQ) is unresolved, so the repository ships the code and the
  rebuild path instead of the readings. `validate.py` and `case_study_transport.py` run on whatever
  dataset you build yourself; `tests/test_validate.py` skips its published-number assertions when
  the file is absent, and CI does the same. The published tables in [RESULTS.md](RESULTS.md) were
  computed on that data and are not reproducible from this repository alone.

- **The earlier aqi.in-derived archive** (`data/dataset_v3.csv`, and the per-city daily histories it
  came from). aqi.in's terms do not allow redistributing an extracted archive, so it was removed from
  this repository. The legacy builders (`build_dataset.py`, `build_season_dataset.py`) rebuild it on
  your own machine, where the fetch happens under your acceptance of their terms.
- **The aqi.in station log roll** (`data/station_log-NNN.csv`). It was an append-only archive of every
  hourly station pass, in this repository from 18 to 28 December 2026, and it was removed for the reason
  above. `data/station_latest.csv` stays: one current reading per city, with its own timestamp, the scale
  its publisher uses and a link to their dashboard, rebuilt in place rather than appended to. A current
  reading shown with attribution is not an extracted archive, which is what the terms name. `.gitignore`
  and a CI check keep the roll out of this tree.

- **WAQI station readings.** WAQI's terms forbid redistributing their data as cached or archived data
  and forbid use in paid applications. Nothing from WAQI is stored here; the live page asks for a
  token and reads the API directly, which is why the token file is gitignored.
- **Run logs** (`validation_log.csv`, `v4_log.csv`, `iqair_log.csv`, `guard_log.csv`) and rebuilt
  datasets (`data/dataset_*.csv`): all gitignored. They are runtime output and belong to whoever ran
  the job. `guard_log.csv` is written by `scripts/guard_log.py` so the Karnal guard's firing rate and
  its accuracy per firing can be measured over weeks instead of argued from a fortnight.

## If a maintainer cannot confirm the basis for a series

No Indian station series is redistributed here. Build your own from a source whose terms you have
confirmed (a national open-data portal, or your own stations): `forecast.py` and `validate.py` take any daily series you supply
(`site_id,date,pm25`), and `validate.py` scores whatever you put in the dataset path. The published
tables in [RESULTS.md](RESULTS.md) then no longer apply to your copy, and that is fine.

## Keys and secrets

The repository ships no keys.

- **The WAQI token is public by design.** The legacy page is static, so any token it uses is served to
  every visitor. `data/waqi-config.js` is gitignored; only the example ships.
- **CAMS through Open-Meteo needs no key.** That is the only network dependency of the shipped model.

If you add a source that needs a key, put the key in an environment variable or a gitignored file,
document it here, and add the file to `.gitignore` in the same pull request.

## Commercial use

Check each upstream first. Open-Meteo's free API is for non-commercial use; CPCB data under GODL-India
allows commercial use with attribution; EPA AQS is public domain. The MIT licence grants you nothing
over the data.
