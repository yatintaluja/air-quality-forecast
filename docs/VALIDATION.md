# Validation: what is checked automatically, and what is not

The rule this page serves: a reader should be able to trace every published number to a file, and see
which way is better without working it out. `scripts/validate_docs.py` enforces as much of that as a
script can. It runs in CI on every push and pull request, and locally with:

```bash
python3 scripts/validate_docs.py
```

It prints one pass or fail line per check and exits non-zero if any fails. Standard library only, no
install step, no network.

## Automated

| Check | What it enforces |
|---|---|
| `numbers` | Every number on the site pages resolves to a literal in some file in the tree, or sits within 700 characters of a marker that says where it came from: external, recorded, documented in, standard, cited, or "not our own measurement". A number nobody can trace and nobody marked is a failure. |
| `direction` | Every table whose header carries MAE, RMSE, skill or bias says which way is better, in the caption, the sentence before it, or the note after it. Applies to the docs and to the site's own tables. |
| `placeholders` | No lorem, TODO, FIXME, TBD or "coming soon" anywhere in the pages, and no hidden or `display:none` element carrying more than 40 characters of prose a reader should see. |
| `links` | Every internal `href` and `src` in the pages resolves to a file, and every `#fragment` resolves to an `id` in the target. Files that are runtime-only and gitignored (`data/waqi-config.js`, `data/validation_log.csv`, `data/aq_fc_today.json`) are allowed to be absent. |
| `personal` | No email address or phone-shaped number outside the citation files (`LICENSE`, `CITATION.cff`, `docs/PAPER.md`, `README.md`, `pyproject.toml`). `git@` clone URLs and package `name@version` strings are not addresses. |
| `models` | Every row in `data/per_city_model.csv` that claims a model carries a city and a numeric `season_MAE`, and every city in the published feed is one of those rows. Rows marked `INSUFFICIENT DATA` are not model claims. |
| `fires` | `data/fires-viirs375.json` parses, carries a `generated` ISO timestamp with a sane year, a non-empty `sources` list, and a `fires` array whose length matches its `count`. |
| `feed` | `data/forecast_today.csv` exists, has the columns `city,date,forecast,model,same_as_yesterday`, and every row carries an ISO date and a numeric forecast. The page shows a visible failure without it, so a missing file is a build failure too. |

## Where the pages come from

`web/` holds the pages the site serves. An edit is made in the tree and deployed from it, so between an
edit and its deploy the tree is ahead of the CDN by exactly that change. The checks read the tree,
which means they cover what is about to be served as well as what is live now.

## What the build does

`ci.yml` runs four jobs on every push to `main` and on every pull request: the Python matrix (lint,
byte-compile, unit tests, the validation tables where the dataset is present, the synthetic-sample
smoke test), the references job, the site parse job, and the Playwright suite.

Nothing in the workflow carries `continue-on-error`, and no step is skipped on failure, so a failed step
fails its job and the run. Two conditionals exist and neither of them tolerates a failure: the
Playwright report upload runs `if: always()` so the report survives a red run, and the
validation-tables step checks whether the dataset is present first, because the station data is not
redistributed, and says so where it is absent.

The claims check is a step of the references job and it exits non-zero on any failure. It blocks: a
change that breaks the rule fails the build.

## Current state

Run against the tree as committed, with a clean checkout, all ten checks pass and the script exits 0:

```
PASS  numbers: web/index.html
PASS  numbers: web/how-it-works.html
PASS  numbers: web/what-we-tested.html
PASS  direction: every scoring table says which way is better
PASS  placeholders: no lorem, TODO or hidden prose
PASS  links: internal files and anchors resolve
PASS  personal: no email or phone outside the citation files
PASS  models: every modelled city has a usable row
PASS  feed: data/forecast_today.csv is present, dated and shaped
PASS  fires: data/fires-viirs375.json is present, parseable and dated
```

There is no known failing check and nothing in the workflow is set to tolerate one. The `models` check
blocks like the rest and carries no advisory flag. If this section ever disagrees with a run of the
script, the run is right: the document describes the workflow and the checks, never the other way
round.

## What a human still has to look at

- **Whether the copy reads as finished.** The script can see a placeholder, not a sentence that is true
  but badly put.
- **Whether a marker is honest.** It checks that a number sits near a claim of provenance. It cannot
  check that the claim is true. That is the reviewer's job, and the reason the markers are words a
  reader can argue with.
- **Whether an external source says what we say it does.** Citations are checked for presence, not for
  fidelity.
- **Whether a new number belongs in a file or in a marker.** A number that arrives with a "recorded in
  X" label and no entry in X is a failure the script cannot see, because the label satisfies it.
- **How the pages look and read on a phone, in both themes.** The Playwright suite covers contrast, tap
  targets, keyboard order and the rendered numbers; taste is not automatable.
- **Whether the deploy matches the tag.** The script reads the tree. What the CDN serves is checked by
  opening the site.
