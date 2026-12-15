# Contributing

Thanks for looking. This is a small project with one maintainer, so the most useful contributions are focused: a bug with a reproducible case, a data source worth adding, or a model change that survives walk-forward testing.

## What is welcome

- **Bugs in the map or the site** (`web/`): wrong numbers, a broken layout on a phone, a layer that fails silently. Include the URL, the browser, and a screenshot if you can.
- **Bugs in the pipeline** (`daily_forecast.py`, `daily_forecast_v4.py`, `build_*.py`, `evaluate.py`): the exact command, the output, and the Python version.
- **Data sources**: a free, citable source that improves the inputs. Say what it adds and what its licence allows.
- **Model changes**: a new predictor, a different blend, a retrain. These need evidence, see below.
- **A new region**: add a config under `configs/` with your own site ids and coordinates, and say which
  daily series you scored it on. A region is a config, not a change to the model.
- **Documentation**: anything that made you read the code twice.

## What needs evidence

Accuracy claims are the whole point of this project, so a change to the model has to show its gain the way the existing ones were tested:

```bash
python3 validate.py            # the published tables: per site, per region, overall
python3 case_study_transport.py   # the regional comparison
python3 evaluate.py            # the legacy AQI model's backtest, on the synthetic sample
```

- Gains must be **out-of-sample**, never in-sample: leave-one-year-out for a time series, held-out
  sites for a multi-city one.
- A change that does not beat the current blend beyond noise is still worth discussing, but it will be recorded as rejected rather than merged. `MODEL_CARD.md` keeps that log and it should keep growing.
- Never change the dataset and the model weights in the same pull request. One or the other, so the effect is visible.
- Do not commit a rebuilt dataset. The upstream readings are not redistributable, so `data/dataset_*.csv` is gitignored; see [docs/DATA.md](docs/DATA.md).

## Nothing is deleted

A superseded file is not deleted: it moves to `archive/<YYYY-MM-DD>/` at its original path, with a note
naming what replaced it, in the same pull request. [docs/ARCHIVE.md](docs/ARCHIVE.md) has the policy and
the log. Station readings are the exception: they are not published at all, so nothing that carries
them belongs in this repository, archived or otherwise.

## Every pull request updates the record

- Add a dated line to [CHANGELOG.md](CHANGELOG.md) saying what changed.
- If the change is a choice a reader would ask about (a model change, a data source, a test gate, a
  tool that was tried and dropped), add it to [docs/DECISIONS.md](docs/DECISIONS.md) with the reason
  and what was rejected. The reason is the part that is expensive to reconstruct later.

## Local setup

Requirements: Python 3.9+ (standard library only for the project itself), `curl`, and `git`.

```bash
git clone https://github.com/yatintaluja/air-quality-forecast
cd air-quality-forecast
python3 evaluate.py                        # works immediately, no network
python3 -m http.server 8080                # then open http://localhost:8080/web/
```

`docs/RUNNING_LOCALLY.md` covers the daily forecast run, the map, and how the validation log works.

## Checks to run before opening a pull request

CI runs these on every push and pull request (Python 3.9 and 3.12), so run them locally first:

```bash
python3 -m pip install -r requirements-dev.txt
ruff check .
python3 -m unittest discover -s tests -v
python3 evaluate.py
python3 scripts/check_links.py
```

`scripts/check_links.py` checks that relative links in the docs and the local file references in `web/` resolve. Both are cheap and catch the most common breakage.

## Style

- Python: standard library only, no new runtime dependencies. Keep the scripts readable top to bottom; the point of this repo is that a reader can follow the model.
- `ruff` is configured in `pyproject.toml` with a deliberately small rule set (syntax and real errors). Do not reformat the whole file to satisfy a style rule.
- Site: `web/index.html` and `web/how-it-works.html` are single files with no build step. Keep them that way. If you change anything visual, check it at phone width and in both themes before sending it.

## Secrets and personal data

- No API keys, tokens or personal logs in the repository. `data/waqi-config.js` is gitignored; copy `data/waqi-config.example.js` if you need one locally.
- Do not commit `data/validation_log.csv`, `data/v4_log.csv` or `data/iqair_log.csv`. They are runtime output and belong to whoever ran the forecast.
- If you think a secret has been committed, stop and read [SECURITY.md](SECURITY.md).

## Pull requests

- One topic per pull request, small enough to review in one sitting.
- Say what changed, why, and how you checked it. A screenshot for anything visual.
- Link the issue it closes, if there is one.
- By contributing you agree that your contribution is licensed under the MIT licence in [LICENSE](LICENSE).

## Code of conduct

Be decent to each other. [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) applies to every issue, pull request and discussion here.
