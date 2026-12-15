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
| `models` | Every city that `data/per_city_model.csv` gives a model has a card in `data/models/`, and each card's `city` matches a row after normalisation (case, spaces and punctuation ignored). |

## Known failure, and why it is not switched off

`models` fails on the tree as it stands: 25 cities carry a model in `data/per_city_model.csv`, and only
one, the tracked city, has a card in `data/models/`. The site shows all 25 as modelled, with their own
error figures. Either those 24 cities get cards, or the site stops implying a card exists for them.
Until that is settled the check stays failing and the CI step runs with `continue-on-error: true`, so it
reports without blocking. Nothing else fails.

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
