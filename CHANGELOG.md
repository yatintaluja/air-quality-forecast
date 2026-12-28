# Changelog

Every change that matters to someone reading or running this project, newest first. Dates are the day
the work landed, in IST. Versions follow [Semantic Versioning](https://semver.org/): the published
accuracy numbers are part of the interface, so a change that moves them is at least a minor version.

Entries before 1.0.0 are written from the project record, not from tags: the repository was first
pushed on 2026-11-29, so the work before that arrives in its initial import. From 1.0.0 on, each
release is tagged and this file is written as the work lands.

## Unreleased

- The aqi.in station readings are out of this repository. `data/station_latest.csv` and the
  `data/station_log-NNN.csv` roll that put a station number beside the forecast on the page were
  committed here by mistake from 18 December 2026: aqi.in's terms do not allow redistributing an
  extracted archive of their readings, which is what `docs/DATA.md` already said. The files are gone,
  the hourly pass that wrote them is stopped, `.gitignore` lists the names and CI fails the build if one
  reappears, and the page no longer reads a station file. History is not rewritten: the readings stay in
  this repository's past, and the private data repository keeps the record. D20 in
  [docs/DECISIONS.md](docs/DECISIONS.md) has the reasoning.
- The forecast runs itself on a server: `Dockerfile`, `compose.yaml` and `docker/` build an image that
  carries Python, `curl` and a headless Chromium, schedules the day's job, and answers `/health` with
  whether today's run happened. One command starts it: `docker compose up -d --build`. Every
  machine-specific setting is an environment variable, and the publish step is off until
  `PUBLISH=1` and a token are set. A run that fails backs the feed out and names the step it stopped
  at, so a partial feed is never left behind.
- `.github/workflows/container.yml` builds the image and runs a day inside it on every push and on a
  daily schedule, asserting the feed's date, its cities, the run's checks and the health endpoint. It
  records whether aqi.in answered the runner; when it refuses, the day runs from invented fixture
  pages instead, so the image is proven either way. `RUNBOOK.md` section 9 says which hosts are
  likely to be refused and what to do about it.
- `run_daily.py`'s preflight now reads one byte from each endpoint instead of the whole FIRMS file,
  so checking that a source is up no longer downloads 35 MB.

- `RUNBOOK.md`: the operational page for running a day yourself. What to install, the four network
  dependencies and what breaks when each is down, the one command that does a full run, how to
  re-run a day without duplicating rows, the ranges a good run sits in, what to do when a source
  changes shape, which file the page reads and what has to be true before a push, and which parts
  are load-bearing rather than cosmetic.
- `run_daily.py`: preflight, inputs, both models, the feed and the checks, in one command. It does
  not commit or push; it prints the command that does.
- `fetch_inputs.py`: reads the aqi.in dashboards the model needs, either through a browser or from
  pages saved by hand, and fails loudly on a partial set instead of forecasting from what it has.
- `make_feed.py`: writes `data/forecast_today.csv` and `data/forecast_log.csv` from the run logs, one
  row per city per day, so a re-run replaces the day's forecast rather than adding a second one.
- No change to the model, its weights, or any published number.

## 1.0.4 - 2026-12-17

- The active-fires layer now says what it is: a fixed snapshot, with the date it was generated, rather
  than a note that reads like a live feed. The FIRMS window wording stays, so the note still says which
  24 hours the detections cover. The snapshot is refreshed by hand, so the note no longer waits for an
  age threshold before admitting it.
- The sources card no longer draws an empty API-key box for a source that is not connected. OpenAQ is
  not connected on the public page, so its row is not rendered; what OpenAQ is stays in the sources
  list and in how-it-works. The same applies to the station row if the WAQI token is ever missing.

## 1.0.3 - 2026-12-16

- The satellite and smoke-and-haze layers no longer ask for a date NASA has not published yet. GIBS
  answers an unpublished date with a valid tile that has nothing in it, so both layers drew empty for
  most of the day while the note called it today's imagery. Each layer now asks for the newest date
  that actually has pixels, steps back at most five days, and names the date it is showing; when
  today's pass is not out yet the note says so. If no day in that window has imagery the layer is not
  drawn at all, so nothing can render blank under a current date.
- The aerosol layer keeps the tile path its own catalogue entry declares: Deep Blue AOD publishes on
  `GoogleMapsCompatible_Level6` only, as PNG. A request for it on `GoogleMapsCompatible_Level9` as
  JPEG answers HTTP 400.
- The UI test fixture now answers an unpublished date with an empty tile, so the fallback and the
  date in the note are covered by the suite rather than by eye.

## 1.0.2 - 2026-12-15

- Every score now states its direction where it first appears: lower is better for error scores (MAE,
  and the points of a miss), higher is better for skill and coverage. Covered in README,
  `docs/RESULTS.md`, `MODEL_CARD.md`, `docs/CASE_STUDY_transport.md`, and the how-it-works accuracy
  table whose "Mean error" column gave no direction at all.
- What the error means to a reader, stated once where the accuracy table appears: a stable-day miss of
  about 13 AQI points keeps them in the same band, a surge-day miss of about 77 can move them two
  bands, and raw error is not comparable across regions, which is why cross-region comparison uses a
  ratio.
- `docs/MODEL_DIGEST.md` (model work v11: every test run, with numbers) and `docs/PAPER.md` (v1.4:
  the region-blind forecast and the tests that did not improve it) are now in the tree, so the
  discussion record lives with the code. Both state the direction of every metric.
- `data/models/karnal_validation.json`: every figure the site publishes for the city, with its window,
  its definition and how to reproduce it. The live record points at the model file and says the daily
  log is not published.
- Unsupported figures came off the site rather than being explained: the spike-morning multiplier, the
  eight-day upwind gap, the pooled ridge fit, the fire-correlation claim, the "two-thirds of the error"
  sentence, the IQAir comparisons and the Punjab fire percentages. The accuracy table's live row now
  carries the model file's values (34.73, 15 forecast days, right band on 10 of the 14 scored days) and
  its stable / turn-down / surge rows carry what `evaluate.py` prints from the season file (12.8 on 183
  stable days, 40.7 on 41 turn-down days, 76.3 on 34 surge days, about 71% of days stable).
- `docs/RESULTS.md` gains a section on how north India differs from the global case: skill tracks
  monitor density in the United States and is uncorrelated with it in north India, the movement there
  is secondary aerosol and biomass burning (about half the winter mass, neither an input), so a model
  tuned on dense Western networks does not transfer and the next real gain is emissions data.
- `docs/PUBLISHING.md` records what actually happened: the public repository was created from this one
  with GitHub's template flow, because no push credential was available, rather than by pushing an
  orphan branch. Both routes are documented.
- `CHANGELOG.md` gains the 1.0.1 entry it was missing.

## 1.0.1 - 2026-12-15

Two CI fixes, found by the first run on a public repository where the workflows ran for the first time.

- **Python 3.9 job.** GitHub's current `ubuntu-latest` image no longer carries Python 3.9, so
  `setup-python` failed before any step ran. The 3.9 matrix entry now runs on `ubuntu-22.04`; 3.12
  stays on `ubuntu-latest`.
- **UI and accessibility suite.** The station fixtures pinned their timestamps to 18:00, so for part of
  the day a station row was stale as well as the model row, and the stale-marker test found two
  elements where it expected one. The fixtures now use current timestamps and the assertion is scoped
  to the CAMS row.

## 1.0.0 - 2026-12-15

The first release written for someone who is not the author: one model for any city, the data it can
and cannot ship stated plainly, and the site and its tests in the repository.

### Added

- `VERSION`, this changelog, `docs/DECISIONS.md` (why each engineering choice was made) and
  `docs/ARCHIVE.md` (the archive policy and its log).
- `tests/` regression tests, and `uitest/` Playwright suite: behaviour, accessibility, keyboard order,
  contrast, tap targets, and fixtures for every external service so a run needs no network.
- `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, dependabot, a pull-request template and
  issue templates.
- `scripts/check_links.py`: every relative link in the docs and every local file reference in `web/`
  has to resolve.
- `docs/PUBLISHING.md`: the audit and the exact steps for publishing a fresh-history public copy, with
  this repository kept private as the archive of record.
- `docs/DATA.md` (source, licence and attribution for every input), `docs/RESULTS.md` (the validation
  tables), `docs/CASE_STUDY_transport.md` (the neighbour term that was tested and not shipped),
  `docs/RUNNING_LOCALLY.md` (full local walkthrough), `MODEL_CARD.md`, `CITATION.cff`, `SECURITY.md`,
  `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.
- `data/sample/dataset_sample.csv`: 24 synthetic rows in the legacy dataset schema, so the legacy
  tests run without any real readings.
- `data/cities_global.csv`: the world city list the map ranks, from GeoNames (CC BY 4.0).
- `forecast.py`, `validate.py`, `dataload.py`, `case_study_transport.py`, `configs/north-india.json`:
  the region-blind model, its scoring, its dataset loader and the transport case study.

### Changed

- README rewritten around one model for any city: the formula, the accuracy table against
  persistence, and what the model is not.
- The map pages refreshed from the deployed build, carrying that build's accessibility fixes.
- The site's own city is described the way every other city is: an ordinary row in `data/cities.csv`,
  a model file under its own name in `data/models/`, a dashboard slug in the same map as the other
  four cities, and a row in the world city list like its neighbours.

### Fixed

- Dark-mode contrast on the stale-source marker: `--bad` on the dark card measured 2.06:1, under the
  4.5:1 AA floor. It now uses the dark-mode text token `--b-bad-t` (light mode is unchanged, because
  that token is the same colour there), and a test pins the ratio at 4.5 or better.
- The UI suite's mocked clock was pinned to 18:00 while the page calls a reading stale after two
  hours, so the dark-mode accessibility test failed for most of the day. The mock clock is now current,
  and a separate test pins a six-hour-old reading to cover the stale wording.
- The suite's static server maps the repository's `data/` to the site root, which is where the pages
  fetch from; before that, the pages 404'd their own data files under test.
- `dataload.py` says what to do when the dataset is absent instead of raising a traceback.

### Not published

- `data/dataset.csv` and the five parts it shipped as, and `data/dataset_v3.csv`: per-station daily
  readings. The licence position for CPCB data reached through OpenAQ is unresolved, so the readings
  are kept in the project and out of the repository. `docs/DATA.md` says what that costs a reader and
  how to rebuild a dataset of your own; `docs/ARCHIVE.md` records where the files are.

## 0.3.0 - 2026-11-29

- v4 of the region-specific model shipped for seven downwind cities, with walk-forward-validated fixed
  blends and gains of 1-6% over the previous blend. The tracked city stays on v3.1, unchanged.
- The study behind it: ten walk-forward candidates (weather terms, ERA5 inversion, ensembles, nonlinear
  blends, more stations, more cities), none beat v3.1 beyond noise. Recorded in `MODEL_CARD.md` as
  rejected rather than quietly dropped.
- The repository was first pushed, as an import of the project's files.

## 0.2.0 - 2026-11-27

- v3.1 adopted: the city's last 24 hours at 0.7, four upwind Punjab cities at 0.3, plus upwind
  momentum, with the upwind term capped at 100 AQI.
- Satellite and camera pages for the tracked cities; a daily walk reminder at the cleanest window.

## 0.1.0 - 2026-11-21

- Live air-quality map for any city: search or tap the map for current AQI, PM2.5 and wind, with
  48-hour and 5-day charts, and world cities drawn as dots. CAMS model data, not stations, so Indian
  cities read lower than aqi.in does.

## 0.0.1 - 2026-11-10

- First forecast model: the city's last 24 hours blended with four upwind Punjab cities, adjusted by
  72-hour wind back-trajectories and NASA FIRMS fire detections, backtested on about 17,000 daily
  readings back to January 2021. Backtest MAE about 25.6, roughly 10% better than persistence on the
  same days, with a known weakness: it under-calls the first day of a spike.
