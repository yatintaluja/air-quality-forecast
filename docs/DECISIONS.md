# Decisions

Why this project is built the way it is, in the order the choices were made. Each entry records what
was decided, what it cost, and what was rejected, because the rejected options are the expensive part
to reconstruct later.

New decisions are appended as they happen. A decision that is later reversed keeps its entry and gains
a line saying what replaced it. Files follow the same rule: see [ARCHIVE.md](ARCHIVE.md).

## The model

### D1 - One model for any city, with one global weight (2026-11-10, restated 2026-12-15)

**Decision.** `forecast = w * yesterday's PM2.5 + (1 - w) * CAMS PM2.5`, with a single `w` fitted on
every site together. On the 24 shipped sites it comes out at 0.90: mostly persistence, with a light
correction from a global chemistry model.

**Why.** A model whose constants are fitted to one place cannot be handed to a second place, and a
reader cannot check a number that was tuned where they do not live. One weight fitted on all sites is
checkable: run `validate.py`, read the per-site table.

**What it costs.** The US sites on their own would choose 0.80 and score +10.4% instead of +7.5%, so
being region-blind costs that region about 3 points of skill. The Indian region loses nothing
measurable. Both are in [RESULTS.md](RESULTS.md).

**Rejected.** Per-city coefficients: they need tuning per city, cannot be validated outside the fitted
sites, and would make every new city a research project.

### D2 - The neighbour (transport) term is not shipped (2026-11-29)

**Decision.** No upwind-city or transport predictor in the shipped model. It is kept as a case study.

**Why.** It is a property of one region, not of the problem. On the Indian sites it adds about one
point pooled and rescues one site from negative skill; in the United States it costs 1.4 points. It
does not transfer, so it does not belong in a model that claims to work anywhere.
[CASE_STUDY_transport.md](CASE_STUDY_transport.md) has the comparison.

### D3 - Weather terms and the other nine candidates stay rejected (2026-11-29)

**Decision.** No weather, boundary-layer, wind, humidity, inversion or land-use term, and no ensemble
or nonlinear blend, in the shipped model.

**Why.** Each was tested walk-forward and none beat the current blend beyond noise: ten candidates in
one study, plus an earlier pass over weather predictors. A predictor that cannot be shown to help is
not added on the strength of a plausible mechanism.

**Consequence.** `MODEL_CARD.md` keeps the log of what was tried and rejected, and it should keep
growing. The model's ceiling is the free data, not the search.

### D4 - The earlier region-specific model stays in the repository (2026-12-15)

**Decision.** `daily_forecast.py`, `daily_forecast_v4.py`, the builders, `evaluate.py`, `web/` and the
per-city model files stay, documented as the earlier model that still runs the live site.

**Why.** Deleting them would orphan the live site, and a reader comparing the two approaches learns
more from both than from the survivor. The README says which one is the recommended path.

**Rejected.** Rewriting the site on the generic model: that is a product change, not an open-sourcing
one, and it would hide the comparison.

## The data

### D5 - Per-station readings are not published (2026-12-15)

**Decision.** `data/dataset.csv`, the five parts it used to ship as, and `data/dataset_v3.csv` are not
in the repository. The code, the rebuild path and the published tables are.

**Why.** The Indian readings are CPCB data reached through OpenAQ, and the licence position for
redistributing that path is unresolved. Publishing first and asking later is not a choice this project
gets to make. aqi.in's terms separately do not allow redistributing an extracted archive.

**What it costs.** The published tables are not reproducible from a fresh clone. `validate.py` scores
any dataset you build yourself, `dataload.py` reads it, and the regression tests skip their
published-number assertions when it is absent. CI says so instead of failing. Stated in
[DATA.md](DATA.md), the README and [ARCHIVE.md](ARCHIVE.md) rather than left for a reader to discover.

### D6 - Results, figures and model cards do ship (2026-12-15)

**Decision.** The published tables, the figures, `MODEL_CARD.md`, the transport case study,
`per_city_model.csv` and the per-city model files stay in the repository.

**Why.** The line is redistributing someone else's station readings, not reporting what this project
computed from them. Withholding the results would make the repository unreadable while protecting
nothing.

### D7 - A synthetic sample stands in for the dataset (2026-12-15)

**Decision.** `data/sample/dataset_sample.csv` carries 24 invented rows in the legacy dataset schema.

**Why.** The legacy tests and `evaluate.py` need a file with the right columns, and real rows cannot
ship. Invented numbers keep the tests running without smuggling readings into the repository.

### D8 - The world city list comes from GeoNames (2026-12-15)

**Decision.** `data/cities_global.csv` is GeoNames `cities15000`, CC BY 4.0, with this project's own
tracked cities added as ordinary rows.

**Why.** The map draws world cities as dots; a hand-built list would be a licence question and a
maintenance cost. CC BY 4.0 is redistributable with attribution, which [DATA.md](DATA.md) carries.

## One city, no special case

### D9 - The tracked city is named like every other city (2026-12-15)

**Decision.** Its name is an ordinary value in `data/cities.csv` and `data/per_city_model.csv`, its
model file is `data/models/<city>.json` under its own name, its dashboard slug is a literal entry in
the same map as the other four cities, its dataset columns use its name, and it has a row in the world
city list like the cities beside it.

**Why.** Any bespoke mechanism, in either direction, marks one city out: an internal site id (`s01`)
and an environment-variable override for the dashboard slug both did exactly that. A reader cannot
tell whether a difference in treatment is a difference in the model. Nothing about the city needs its
own mechanism, so it does not get one.

**Rejected.** Site-id anonymisation; a configurable dashboard slug; removing the city's row from the
world city list. The first two were built, then reverted the same day; the third was a misreading of
"duplicate" and is corrected. See the [archive log](ARCHIVE.md).

## The site

### D10 - The map pages stay single files with no build step (2026-12-15)

**Decision.** `web/index.html` and `web/how-it-works.html` carry their own CSS and JavaScript.

**Why.** The page has to be readable by someone who wants to know how the number is made, and a build
step hides that behind a toolchain. It also keeps the deployed artifact identical to the file in the
repository, which is what makes a diff in the repository meaningful.

### D11 - The repository link is hidden on the deployed page until the repository is public (2026-12-15)

**Decision.** The committed pages carry the link in the footer; the deployed build does not show it
until the repository is public.

**Why.** A dead link in the footer of a live site is worse than no link: it tells every visitor the
project is abandoned. The link ships with the first deploy after the repository opens.

### D12 - Accessibility is a gate, not a nice-to-have (2026-12-15)

**Decision.** The suite fails on any axe violation of serious or critical impact, on text below AA
contrast, on tap targets under 40px, on a missing skip link or an unreachable control, in both themes,
at desktop and phone widths.

**Why.** The page is a public health tool read on a phone, often by someone worried about the air
outside. A number nobody can read is not a feature. The gates are cheap once they exist, and they
found real defects the day they were written.

### D13 - The stale-source marker uses a dark-mode text colour, not the light-mode one (2026-12-15)

**Decision.** `.srcmeta.stale` is coloured with `--b-bad-t`, the token already defined for warning text
on a dark card, instead of `--bad`, which is a light-mode colour.

**Why.** `--bad` (#8f3220) on the dark card (#1b2119) measures 2.06:1, far under the 4.5:1 AA floor.
The text appears exactly when a source has stopped reporting, which is when a reader most needs to read
it. Light mode is unchanged, because `--b-bad-t` is the same colour there. A test now pins the ratio at
4.5 or better, so the defect cannot come back quietly.

### D14 - The mocked clock stays current (2026-12-15)

**Decision.** The UI suite's fixtures give the model reading a current timestamp, and a separate test
pins a six-hour-old reading when it wants the stale wording.

**Why.** The fixtures pinned the reading to 18:00 while the page calls a reading stale after two hours.
The dark-mode accessibility test therefore failed for most of the day and passed in the evening: a
suite that depends on when it runs is worse than no suite, because it teaches people to ignore it.

## Tests and CI

### D15 - The UI suite runs offline, against fixtures (2026-12-15)

**Decision.** `uitest/` answers every external service from `mocks.js`, vendors MapLibre so a run
needs no network, and aborts and reports any host it does not recognise.

**Why.** A suite that depends on the live CAMS, WAQI or OpenAQ APIs fails for reasons that have
nothing to do with a pull request. An unknown host failing loudly is what keeps a stray dependency from
slipping in unnoticed.

**What the suite caught in its first day.** The pages 404'd their own `data/` files under the static
server (it now maps the repository's `data/` to the site root); `data/cities_global.csv` was missing
from the repository; the station cases needed a fixture WAQI token; the loading state could settle
without a number; and the two defects in D13 and D14.

### D16 - CI runs lint, tests, links, the site parse and the UI suite (2026-12-15)

**Decision.** `ci.yml` on Python 3.9 and 3.12: `ruff`, byte-compile, unit tests, the published tables
when a dataset is present, the legacy smoke test on the synthetic sample, the link check, a parse of
the site files, and the Playwright suite. `codeql.yml` and dependabot run alongside.

**Why.** Each step covers a failure that had already happened once. The dataset-dependent step skips
with a message rather than failing, because a fresh clone has no dataset by design (D5).

**Known limit.** GitHub Actions does not run on a private repository without minutes, so the workflows
can only prove themselves green once the repository is public. The local runs of every step are the
evidence until then.

## Repository practice

### D17 - Versioning, a changelog, decisions, and an archive (2026-12-15)

**Decision.** `VERSION` holds the current version, `CHANGELOG.md` records dated changes, this file
records why, released states are tagged, and nothing is deleted: a superseded file moves to
`archive/<YYYY-MM-DD>/` with a note naming what replaced it.

**Why.** The alternative is a repository where the reason for a choice exists only in someone's
memory, and where a reader who wants the old file has to know git archaeology. The archive costs a
directory; losing the reason costs the project.

**Exception.** Station readings are not published at all, so they are kept outside the repository
rather than archived in it (D5, [ARCHIVE.md](ARCHIVE.md)).

### D18 - A documentation claim has to be checkable (2026-12-15)

**Decision.** `scripts/check_links.py` runs in CI over the docs, the changelog and the local file
references in the site pages, and every statement about what ships is checked against the tree.

**Why.** The README once promised the published tables were reproducible from a shipped dataset that
had been removed for licence reasons, and `dataload.py` still described the five parts as present. A
reader who follows a false promise does not come back. Where something is not reproducible, the docs
say so and say why.

## Publishing

### D19 - The public history starts at v1.0.0, and this repository stays the archive of record (2026-12-15)

**Decision.** The public repository gets a fresh history whose first commit is the tree at v1.0.0.
This repository stays private and keeps its whole history, including the initial import that carried
the station readings.

**Why.** The readings entered this repository in its initial import, so publishing this history would
publish them, which D5 rules out. Rewriting the history is destructive, breaks every existing clone and
tag, and buys nothing a fresh history does not: the archive keeps the past, and the public copy gets
the state plus a changelog that explains how it got there.

**What a reader of the public repo gets.** The v1.0.0 tree as one commit, the tag, and
[CHANGELOG.md](../CHANGELOG.md) covering the work before it. The private archive keeps the full record.

**Steps.** [PUBLISHING.md](PUBLISHING.md) is the checklist: the audit that has to pass first, and the
order that matters, including renaming this repository so the public one can take the name every link
in the tree already uses.

### D20 - The station log roll is not shipped; the current reading is (2026-12-28)

**Decision.** `data/station_log-NNN.csv`, the append-only roll of every aqi.in station pass, was removed
from this repository on 28 December 2026, and the hourly pass that wrote it was stopped.
`data/station_latest.csv` stays, and the page keeps reading it and showing one current reading per city
with its timestamp, its scale and a link back to aqi.in. `.gitignore` and a CI check keep the roll out.

**Why.** D5 and [DATA.md](DATA.md) say aqi.in's terms do not allow redistributing an extracted archive.
The roll is that archive: 7,060 readings across 23 files, an hourly history of their pages. A single
current reading per city, credited and timestamped, is not an archive, and it is the thing the page was
built to show at his ask on 18 December 2026. Removing both would have been more than the rule requires
and would have deleted a feature for no licence reason.

**Known residual.** Committing the snapshot each pass still puts a snapshot into this repository's
history every hour, so the past accumulates into something archive-shaped even though the file itself is
not an archive. Fixing that properly means serving the reading outside git, such as a Pages Function
with a KV store; that is its own piece of work and not this change.
