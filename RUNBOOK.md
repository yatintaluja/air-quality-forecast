# Runbook: running the air quality forecast yourself

Everything here runs on your own machine with no account, no key and no service of ours in the
loop. One command does a full run; this page says what it needs, what it does, what to check, and
what to do when something upstream changes.

Read the section on aqi.in before your first run. It is the one input that needs a browser, and it
is the one that stops people.

## What a run is

A run reads the aqi.in dashboard series for twelve cities, forecasts today's AQI (US scale) for
Karnal and seven other north Indian cities, and writes the two files the site's forecast feed reads:

| File | What it is | Committed |
|---|---|---|
| `data/forecast_today.csv` | today's forecast for the eight cities, one row each | yes, this is the publish |
| `data/forecast_log.csv` | every day's forecast, one row per city per day | yes, this is the record |
| `data/validation_log.csv` | Karnal's run log with every input and intermediate value | no, gitignored |
| `data/v4_log.csv` | the other seven cities' run log | no, gitignored |
| `inputs/<city>.txt` | the dashboard readings this run used | no, gitignored |

The model itself is unchanged by any of this: `daily_forecast.py` (Karnal, v3.1) and
`daily_forecast_v4.py` (the seven other cities) hold the maths and are described in
[MODEL_CARD.md](MODEL_CARD.md). `run_daily.py` calls them in the order the production run does.

## 1. What to install

| Need | Version | Why |
|---|---|---|
| Python | 3.9 or newer | the model is standard library only; CI runs 3.9 and 3.12 |
| `curl` | any | `daily_forecast.py` shells out to it for Open-Meteo and FIRMS |
| Playwright + Chromium | `playwright==1.66.0` | only for reading aqi.in with a browser. Skip it if you save the pages by hand |

```bash
python3 --version                     # 3.9 or newer
curl --version | head -1
python3 -m pip install playwright==1.66.0
python3 -m playwright install chromium
```

Nothing else. There is no virtualenv to build, no requirements file to install for the model
itself, and no key to configure. `requirements-dev.txt` (ruff) is for linting only.

If you would rather not install a browser, you can skip Playwright entirely and save the twelve
dashboard pages by hand: see "Reading aqi.in" below.

## 2. Network dependencies

Four upstreams, in order of how much the run needs them.

| Source | What it provides | If it is down | If it changes shape |
|---|---|---|---|
| aqi.in dashboards | the twelve cities' half-hourly AQI (US) series, the model's only observation input | the run stops at the input step with a message naming the city. No forecast is made and nothing is written | `fetch_inputs.py` finds the series by the table whose header is `Time`. If that header or table disappears, the run reports `0 readings` for every city. See section 5 |
| Open-Meteo archive API | wind at 100 m and boundary-layer height on a 9x9 grid, for the 72 h back-trajectory and the night boundary layer | the run stops at the model step, because this fetch has no fallback. The forecast formula does not use it, but the script fetches it before printing a forecast | a renamed hourly variable (`wind_speed_100m`, `wind_direction_100m`, `boundary_layer_height`) raises `KeyError` at the grid step. Check the API docs and update the `hourly=` query in `daily_forecast.py` |
| Open-Meteo air quality API | CAMS PM2.5 for today, used only for the walk window's diurnal shape | the walk line falls back to `pred * 0.68` and the run continues | same as above: `hourly=pm2_5`. The forecast number is unaffected either way |
| NASA FIRMS (VIIRS 7-day CSV) | fire counts for Punjab, Haryana and Karnal district, printed as context | the run continues and prints `FIRMS fetch failed`; the fire counts show `?` | the CSV is filtered on the `confidence`, `latitude`, `longitude` and `acq_date` columns. A rename there makes the fire counts read `0` rather than fail |

The FIRMS file is 35 MB. On a slow connection the run waits for it; it is downloaded to
`data/firms_n20_7d.csv` and `data/firms_n21_7d.csv`, both gitignored, and re-downloaded every run.

`run_daily.py` starts with a preflight that reports each of these as `ok`, `browser` (aqi.in: up,
but needs a browser) or `BLOCKED`/`degraded`, so you see the state of the world before the run
rather than as a traceback in the middle of it.

## 3. The commands

### A normal run

```bash
git clone https://github.com/yatintaluja/air-quality-forecast
cd air-quality-forecast
python3 run_daily.py
```

That is the whole thing. It reads the dashboards, runs both models, writes the feed, runs the
docs checks and prints the numbers with the git command that publishes them. About 25 seconds on a
normal connection, most of it FIRMS.

The parts, if you want to run them one at a time:

```bash
python3 fetch_inputs.py                  # read the twelve dashboards into inputs/
AQI_DASH_DIR=inputs python3 daily_forecast_v4.py   # the city (v3.1) and the seven v4 cities
python3 make_feed.py                     # write data/forecast_today.csv and data/forecast_log.csv
python3 scripts/validate_docs.py         # the checks CI runs
```

`daily_forecast_v4.py` reads its inputs from `/tmp/aqi_dash` unless `AQI_DASH_DIR` says otherwise,
which is the directory the production run used. `run_daily.py` sets it for you.

Useful variations:

```bash
python3 run_daily.py --inputs-only        # just read the dashboards, check they look sane
python3 run_daily.py --no-fetch           # use the reads already in inputs/
python3 run_daily.py --from-dir saved/    # parse pages you saved by hand
python3 run_daily.py --no-checks          # skip the docs checks
python3 make_feed.py --dry-run            # print the feed rows, write nothing
```

### Reading aqi.in

aqi.in answers a plain HTTP request with Cloudflare's bot check: HTTP 403, a page titled "Just a
moment...". `curl` and `urllib` cannot get the dashboard. Two ways round it, both supported:

**With a browser (default).** `run_daily.py` drives a real Chromium through Playwright, one page
per city, and reads the hourly table out of the rendered page. It opens a visible window on
purpose: the headless browser is blocked more often.

This is the one step that can still fail on your machine, and whether it does depends on how
aqi.in's bot check treats your address that day. It has not been verified from a home connection,
only from a datacenter address, where Cloudflare blocked both the headed and the headless browser.
When it blocks you the run says so, names the city, and points at the second way, which always
works.

```bash
python3 fetch_inputs.py                  # visible window
python3 fetch_inputs.py --headless       # no window, if your connection is not blocked
```

**By hand.** Open each dashboard in your own browser, save the page (`Ctrl+S`, "Webpage, complete",
or DevTools > Elements > right-click `<html>` > Copy outerHTML into a file), and put them in one
directory named after the city:

```
saved/karnal.html  saved/ludhiana.html  saved/amritsar.html  saved/jalandhar.html
saved/patiala.html saved/panipat.html   saved/delhi.html     saved/gurgaon.html
saved/noida.html   saved/greater-noida.html saved/ghaziabad.html saved/faridabad.html
```

```bash
python3 run_daily.py --from-dir saved
```

A plain-text dump of the page works too, as `<city>.txt`, as long as it carries lines like
`9:30am	313`. The twelve URLs are in `data/cities.csv` under `aqi_in_dashboard`, and in `CITIES` at
the top of `fetch_inputs.py`.

Either way you end up with `inputs/<city>.txt`, and that is what the model reads.

### Re-running a day

Run the same command again. It is safe:

- `make_feed.py` keys both files on the date and the city, so a second run replaces today's rows
  instead of adding a second forecast for the same day. The site's history keeps one forecast per
  city per day, the latest run.
- `data/validation_log.csv` and `data/v4_log.csv` are append-only by design. A re-run adds a second
  row for the date, and `make_feed.py` reads the last one. The run prints a note when that happens,
  so a duplicate is visible rather than silent. Nothing downstream double-counts.
- `data/forecast_log.csv` does not grow a duplicate row for the same day.

There is no backfill. The scripts forecast for today: the date is taken from the clock when they
start, and the Open-Meteo grid window is built around today. To reconstruct a past day, use the
logged inputs in `data/validation_log.csv` rather than re-running the script.

## 4. A good run, and a broken one

A good run prints, in order: a preflight with four `ok`/`browser` lines, twelve input lines, a
`FORECAST` line, a `WALK` line, seven `V4` lines, eight feed rows, ten `PASS` lines, and a summary.
Check these five things.

| Check | Where | Good | Broken |
|---|---|---|---|
| Every city was read | the twelve `fetch_inputs` lines | twelve lines, each with a timestamp | fewer than twelve, or `0 readings`. Do not run on a partial set: `fetch_inputs` exits non-zero and `run_daily` stops |
| The inputs are the right size | `k_t24=` and `upwind_t24=` on the `FORECAST` line | 40 to 500. Winter in this region sits between about 100 and 400 | under 40 or over 500 is a bad read (a stale page, or the wrong city's page), not a clean day |
| The forecast tracks persistence | the summary table | within about 100 points of `persistence` on a normal day. The model's own error is about 25 points, and 60+ on a spike day | a forecast hundreds of points from persistence means an input is wrong |
| The band matches the number | the `FORECAST` and `V4` lines | Good <= 50, Satisfactory <= 100, Moderate <= 200, Poor <= 300, Very Poor <= 400, Severe above | a label that disagrees with its number is a code change, not a data problem |
| The checks pass | the ten `PASS`/`FAIL` lines | ten `PASS` | any `FAIL`: do not publish. `run_daily` exits non-zero and says so |

Two numbers that look wrong and are not:

- `upwind_mom=+0` on the first run of a fresh clone. The momentum term reads yesterday's upwind
  average from `data/validation_log.csv`, which is not in the repository, so a new machine starts
  with no momentum. Expect the first day's forecast to differ from the published one by up to
  about 20 points, and every run after it to be complete. Do not "fix" it by inventing yesterday's
  value.
- A city whose page is hours behind the others (`fetch_inputs` flags one more than 4 hours behind
  the newest). Karnal's dashboard in particular updates late. The model uses what the page shows;
  a stale page is a stale forecast, and the flag is there so you notice before publishing.

## 5. When a source changes shape

Written for someone who has not read the code.

**aqi.in stops being readable.** Symptom: `fetch_inputs: N readings for karnal, expected 30+`, or
`0 readings`. The script finds the series by looking for the table whose first header cell is
`Time`; the page renders it as a hidden accessibility table beside the chart. Open one dashboard in
your browser and check, in order:

1. Does the page still show the "Historical Air Quality Data" chart with half-hourly values? If the
   page itself is gone or the city has moved, update the slug for that city in `CITIES` at the top
   of `fetch_inputs.py`. The slugs are `india/<state>/<city>` and are also in `data/cities.csv`.
2. Is the table still there? In DevTools, search the Elements panel for `>Time<`. If the header has
   been renamed, change the `head[0].strip().lower() != "time"` test in `readings_from_html`.
3. If the values are only in the chart's script data and no longer in a table, the fallback is the
   text dump: save the page, check that `inputs/<city>.txt` would carry lines like `9:30am	313`, and
   run with `--from-dir`.

If none of that works, stop. Do not publish a feed built from guessed inputs: a plausible wrong
forecast on the page is worse than yesterday's dated one, because the page's staleness banner is
what tells a reader not to trust it.

**Open-Meteo changes a variable name.** Symptom: `KeyError: 'boundary_layer_height'` (or
`wind_speed_100m`, `wind_direction_100m`) at the grid step, before any forecast is printed. The
query is the `hourly=` parameter in `daily_forecast.py`. Check the current variable names in
Open-Meteo's docs, change them there, and re-run. Nothing else reads those fields except the
`ridge_ref` and `trend` output, which are printed for reference and do not enter the forecast.

**Open-Meteo is down.** Symptom: `json.decoder.JSONDecodeError` at the grid step, because `curl`
wrote an empty file. The forecast formula does not use the grid, but the script fetches it before
printing, so the run stops. Wait and retry; `run_daily.py`'s preflight says which endpoint is down
before it starts.

**FIRMS changes its CSV.** Symptom: the fire counts print `0` for Punjab and Karnal district on a
day you know there are fires, or `FIRMS fetch failed`. The script reads `confidence`, `latitude`,
`longitude`, `acq_date`. If NASA renames a column, update the filter in `daily_forecast.py`. Fire
counts are context only: they do not enter the forecast, so this never blocks a run.

**A city's numbers look wrong while the others look right.** Usually the wrong page: check the slug
in `data/cities.csv`. Karnal's dashboard updates later than the rest, which is normal.

## 6. How the publish works

The page reads **`data/forecast_today.csv` from this repository's `main` branch**, over
`raw.githubusercontent.com`, not from the deployed site's own copy:

```js
const FEED_REMOTE = 'https://raw.githubusercontent.com/yatintaluja/air-quality-forecast/main/data/forecast_today.csv';
```

It also reads `data/forecast_log.csv`, `data/cities.csv`, `data/per_city_model.csv` and
`data/fires-viirs375.json` from its own `/data/`, which the deploy copies from this repository.
Both routes end at the same commit, so a push updates the feed.

What has to be true before a push:

1. `python3 scripts/validate_docs.py` prints ten `PASS` lines and exits 0. It fails the build
   otherwise, and it is the gate that catches a feed with the wrong columns or a missing date.
2. `data/forecast_today.csv` carries today's date, IST. The page compares the feed's date with
   today's and shows a visible staleness banner when they differ; a feed dated yesterday is not a
   small mistake, it is the site saying "do not trust this".
3. All eight cities are in the feed. `make_feed.py` refuses to write a partial one.
4. `data/forecast_log.csv` carries the same day's rows, in the same commit. The history section of
   the page reads it, and the two files disagreeing is a question a reader cannot answer.
5. Nothing in `inputs/`, `data/validation_log.csv`, `data/v4_log.csv` or `data/dataset*.csv` is
   staged. They are gitignored; check `git status` before committing anyway.

The publish itself:

```bash
git add data/forecast_today.csv data/forecast_log.csv
git commit -m "Daily forecast feed for 2026-12-18"
git push
```

After the push, Cloudflare Pages rebuilds the site from `web/` with `data/` beside it, which is
what makes `/data/forecast_log.csv` current. The feed itself is already live through
raw.githubusercontent, so the forecast can update a minute or two before the rest of the page.

To confirm what is live matches what you committed:

```bash
curl -s https://raw.githubusercontent.com/yatintaluja/air-quality-forecast/main/data/forecast_today.csv | head -3
curl -s https://aqi.yatintaluja.com/data/forecast_log.csv | tail -2
python3 .github/scripts/verify-live.py https://aqi.yatintaluja.com web
```

The third one is what the scheduled `verify-live` workflow runs daily: it compares the bytes the
site serves with the committed files and prints every difference.

## 7. Load-bearing and cosmetic

**Load-bearing** (a wrong value here is a wrong forecast on a public page):

- The twelve `inputs/<city>.txt` reads. Everything downstream is arithmetic on these.
- `data/forecast_today.csv`: the eight forecasts and their dates.
- `data/forecast_log.csv`: the same day's rows, and the `generated_at` stamp, which decides whether
  a forecast counts as published before or during the day.
- `daily_forecast.py`'s three weights (0.7 / 0.3 / 0.2), `U_CAP = 100`, and the v4 city weights.
  These are the model, recorded in `data/models/karnal.json` and `data/per_city_model.csv`.
- `data/forecast_today.csv`'s header. A renamed column makes the "Same as yesterday" row disappear
  from every city's card without an error, which is a quiet loss of context rather than a wrong
  number.

**Cosmetic** (safe to lose, and the run says when it has):

- The `WALK` line: falls back to `pred * 0.68` if the air-quality endpoint is down.
- The fire counts: `?` or `0` when FIRMS is unavailable.
- `fracPunjab72h`, `nightBLH`, `vent` and `ridge_ref` on the `FORECAST` line: printed for
  reference, logged, and not used by the shipped formula.
- `trend rising/falling/steady`: derived from the same inputs, printed, not used in the number.

## 8. If something goes wrong

| Symptom | Cause | What to do |
|---|---|---|
| `MISSING dashboard inputs in /tmp/aqi_dash` | the model ran without `run_daily.py`, so it looked in the old default directory | run `python3 run_daily.py`, which sets the directory for you |
| `fetch_inputs: --browser needs Playwright` | Playwright is not installed | `python3 -m pip install playwright==1.66.0 && python3 -m playwright install chromium`, or use `--from-dir` |
| `Cloudflare's bot check did not clear` | the browser was blocked from this network | save the twelve pages by hand and use `--from-dir` |
| `no forecast for ... on <date>` from `make_feed` | the model step did not write the logs for today, usually because it failed earlier | read the output above the error; the model prints why it stopped |
| The feed looks right but the page shows the old numbers | the CDN in front of raw.githubusercontent caches for minutes | wait five minutes, then check the `curl` above |
| `validate_docs.py` fails on `feed:` | the feed's columns or dates are wrong | do not publish; run `make_feed.py` again and read its output |

## Files this runbook added

| File | What it is |
|---|---|
| `run_daily.py` | the one command: preflight, inputs, model, feed, checks, summary |
| `fetch_inputs.py` | reads the twelve aqi.in dashboards, with a browser or from saved pages |
| `make_feed.py` | writes `data/forecast_today.csv` and `data/forecast_log.csv` |
| `RUNBOOK.md` | this page |

The model scripts, the weights and the published numbers are untouched by all four.
