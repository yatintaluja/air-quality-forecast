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
| `Dockerfile`, `compose.yaml`, `.dockerignore` | the image and the one command that starts it |
| `docker/job.sh` | one day's work, with the backup and rollback that stop a partial feed |
| `docker/serve.py` | the scheduler and the health endpoint |
| `docker/health.py`, `docker/state.py` | the health verdict and the run record it reads |
| `docker/publish.sh` | the publish step, from the container's own checkout |
| `docker/fixtures/` | invented dashboard pages, for proving the container when aqi.in refuses a runner |
| `.github/workflows/container.yml` | builds the image and runs a day inside it, on every push and daily |
| `.github/scripts/assert_feed.py` | the assertions that workflow makes about the feed |

The model scripts, the weights and the published numbers are untouched by all four.

## 9. Running it on a server

A laptop run needs someone at the laptop. This is the same job as a container that runs itself.

Two ways to run it. They differ in one thing: where the image comes from.

**Pull the published image.** This is the one for a server, and for any machine that should not need
the checkout. Nothing is built; the image is the one CI built and ran a full day inside before it
published.

```bash
docker run -d --name aqi-forecast --restart unless-stopped \
  -e TZ=Asia/Kolkata -e MODE=schedule -p 8080:8080 \
  ghcr.io/yatintaluja/air-quality-forecast:latest
```

With the checkout, the same thing through compose, which pulls rather than builds:
`docker compose up -d`.

**Build from the source in front of you.** Use this when you have changed something and the image has
to carry that change, which is every time you are working on the project itself.

```bash
git clone https://github.com/yatintaluja/air-quality-forecast
cd air-quality-forecast
docker compose -f compose.yaml -f compose.build.yaml up -d --build
```

Which to use where: pull on a server, in a container host, or anywhere the point is to run the
forecast; build on the machine where you are editing the code, and in CI. A local build is tagged
`air-quality-forecast:local`, so it never overwrites the published image on your machine.

Either way the image carries Python, `curl` and a headless Chromium, so the aqi.in reads work without
anything installed on the host. The container starts a scheduler and runs the day's job at 08:15 IST;
nothing else has to happen. It does not publish until you tell it to.

The same image runs one day and exits, which is what CI uses and what you use to test a change:

```bash
docker run --rm -e MODE=once -e PUBLISH=0 ghcr.io/yatintaluja/air-quality-forecast:latest run daily
```

Tags: `latest` follows main, and every published build also carries its commit SHA, so
`ghcr.io/yatintaluja/air-quality-forecast:<sha>` pins exactly the image that built that commit. Only a
build whose day ran green is published at all.

### What each environment variable does

| Variable | Default | What it changes |
|---|---|---|
| `RUN_TIMES` | `08:15:daily` | when the scheduler runs, `HH:MM:label`, local time. Comma-separated for more than one |
| `TZ` | `Asia/Kolkata` | the zone those times and the feed's date are read in. Set it, or 08:15 means something else |
| `MODE` | `schedule` | `schedule` runs the scheduler and the health endpoint; `once` runs the day's job and exits |
| `PUBLISH` | `0` | `1` commits and pushes the feed. `0` writes it inside the container and stops there |
| `GIT_REPO_URL`, `GIT_TOKEN`, `GIT_BRANCH` | none, none, `main` | where a publish goes. The container keeps its own checkout in the state directory, so no checkout on the host is needed |
| `FROM_DIR` | unset | read dashboards saved by hand from this directory instead of using the browser |
| `HEALTH_PORT` | `8080` | the port `/health` and `/status` answer on |
| `GRACE_MINUTES` | `90` | how long after the scheduled time a missing run still counts as healthy |
| `STATE_DIR` | `/state` | where the run state, the job logs, the feed backup and the publish checkout live. Mount it, or a redeploy forgets everything |

### The health signal

`GET /health` answers the question the rest of this runbook asks a human: did today's run happen?

- `200` when today's run succeeded. Before the scheduled time, a success from yesterday still counts,
  for `GRACE_MINUTES` after it.
- `503` with the reason otherwise: no run yet, a run still going, or the last run failed and at which
  step. The body names the step, for example `failed at step 'inputs'`.

`GET /status` returns the last run's record and the next scheduled time as JSON. Both read the same
file the job writes, so a monitor does not have to parse logs. Point Prometheus, Uptime Kuma, or a
`curl -f` in cron at `/health`.

The scheduler also catches up: if the container starts at 10:00 and the day's run has not succeeded,
it runs immediately rather than waiting for tomorrow. A restart in the middle of the day therefore
still produces the day's feed.

### What a failure looks like from outside

The container never writes a feed it is not sure of. Before the model runs it backs up
`data/forecast_today.csv` and `data/forecast_log.csv`; if any later step fails it puts them back and
records the failing step. So:

- the job exits non-zero, and the log ends with `JOB FAILED at <step>: <reason>`;
- `/health` answers `503` naming that step;
- the feed is byte-identical to what it was before the run.

The three steps it can fail at are `inputs` (aqi.in could not be read), `model` (the model, the feed
or the checks failed) and `publish` (the push failed). A publish failure leaves the feed written and
unpushed, and says so.

### The honest limitation: aqi.in and datacenter addresses

aqi.in sits behind Cloudflare's bot check. Whether it lets the container read the dashboards depends
on where the container runs from, and this is the one part of a run that cannot be guaranteed:

- **A home connection or a small VPS with a residential-looking address** is the case the browser path
  is built for, and is more likely to be allowed. This is the setup to use if you want the live feed
  to update by itself every day.
- **A large datacenter range, which is what GitHub's runners and most cloud instances are,** is likely
  to be refused. The browser gets "Just a moment...", the job stops at the `inputs` step, and it says
  so: `aqi.in could not be read with the browser from this address`.

When you are refused, three options, in order of how much they cost you:

1. **Run it where it is allowed.** A machine on a home connection, a small VPS with a clean address.
   Nothing changes but the host.
2. **Save the twelve pages yourself and feed them in.** Open each dashboard in your own browser, save
   the page, put them in one directory, and set `FROM_DIR` to it. The container parses them exactly as
   it would a live read. The feed stays current as long as someone saves the pages once a day, and
   this is the path the CI job uses when the runner is refused.
3. **Accept that the feed will be stale.** The site says so itself: the page compares the feed's date
   with today's and shows a visible staleness banner. A feed a reader can see is dated is better than
   a plausible one built from a refused read.

The image's fixture pages at `/app/docker/fixtures/dashboards` are invented, not aqi.in data, and
exist only so CI can prove the container works when the runner is refused. A feed built from them is
never published: with `PUBLISH=1` and `FROM_DIR` set, the job fails at the `publish` step rather than
push it.

### How this is proven

`.github/workflows/container.yml` builds the image on every push and on a daily schedule, and runs a
day inside it. It asserts the things that would matter to a reader, not that a command exited zero:

- the feed exists, carries today's date, and has a row for all eight cities;
- the run log reports `JOB OK` and the ten docs checks passed;
- `/health` answers `200` after a good run, and the day's summary is printed into the log;
- a run with no inputs exits non-zero, names `inputs`, and leaves the feed byte-identical.

It also tries a live fetch first and records whether aqi.in answered that runner. When it is refused,
the job runs the day from the fixture pages and the refusal goes into the run summary, so the
limitation is recorded rather than discovered later.

What is not proven by that workflow: nothing about the host it runs on, which is the limitation above.
What is not proven at all: the image build on the machine that wrote this runbook, which has no
container runtime. The build, the browser inside the image and the health endpoint are proven by CI.
