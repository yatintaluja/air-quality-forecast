# Model outputs on the public site: where each number comes from

These are model outputs, not observations. Each row names the script that produced the figure, the
input it read, the window it covered, the definition it used, and whether the figure can be
recomputed from files in this repository.

**Recomputable** means: the script and its input are both in the tree, so anyone can re-run it and get
the same number. **Recorded** means: the number is written down in the project (a page, a decision
record, a model card or a handoff note) but the run that produced it read an input that is not in the
tree, so it cannot be reproduced without reconstructing that input. Recorded figures are not wrong;
they are unverified from the tree alone, and the site should not present them as if they were
re-runnable.

| # | Figure as published | Value | Script | Input | Window / sample | Definition | Recomputable from tree |
|---|---|---|---|---|---|---|---|
| 1 | aqi.in mean, 29-day source comparison | 320.2 | `source_floor.py` (not in tree) | `official_vs_aqiin_30d.csv` (not in tree) | 2026-11-15..2026-12-14, n=29 days, one city | Mean of the aqi.in daily value converted to NAQI breakpoints | No: **recorded**. The script, the input and the saved output (`data/source_floor.json`) are all absent from this repository. The figure is published on `web/how-it-works.html`. |
| 2 | CPCB mean, same comparison | 161.6 | `source_floor.py` (not in tree) | `official_vs_aqiin_30d.csv` (not in tree) | same 29 days | Mean of CPCB's official daily NAQI | No: **recorded**, same missing files as row 1; published on `web/how-it-works.html`. |
| 3 | Ridge weight on the persistence term | 0.74 | none in tree | none in tree | 8 receptor cities, all months, about 17k city-days, leave-one-year-out | Weight on k in a pooled ridge fit of the receptor-day target | No: **recorded**, and not in this repository. `MODEL_CARD.md` describes the region-blind model, whose single weight is w = 0.90; no file here records 0.74. The production weights the site publishes are 0.7 on yesterday, 0.3 on upwind and 0.2 on momentum (`data/models/karnal.json`), and the pooled ridge fit was taken off the site on 15 December as an unsupported figure (`CHANGELOG.md`, 1.0.2). |
| 4 | Ridge weight on the momentum term | 0.17 | none in tree | none in tree | as row 3 | Weight on momentum in the same fit | No: **recorded**, same caveat as row 3: no file in this repository records 0.17. |
| 5 | Live accuracy row | 34.7 | `daily_forecast.py` (writes the log) | `data/validation_log.csv` (not in tree) | 2026-11-11..2026-11-25, n=15 forecast days | Mean absolute error of the logged forecast against the logged observed value | No: **recorded**. The script is here; the log it wrote is not. `data/models/karnal.json` carries 34.73 for the same window and says the daily log is held outside this repository. The same figure is in `data/models/karnal_validation.json` and `README.md`. |
| 6 | Confidence mapping slope | 1.17 | `conf_signal.py` (not in tree) | pooled fit over the scored dataset, read through `/tmp/head.py` (not in tree) | pooled n=59,982 site-days, 73 cities | Slope of expected absolute error on the gap between the box model and v0.1 | No: **recorded**. `docs/PAPER.md` records the pooled slope as 1.1684 and the correlation as 0.670 over the same 59,982 site-days; the site publishes 1.17 on `web/what-we-tested.html`. There is no `conf_signal.py` and no `CONFIDENCE_HANDOFF.md` in this repository. |
| 7 | Median per-city correlation | 0.54 | `conf_signal.py` (not in tree) | `generic/confidence_by_city.csv` (not in tree) | 72 cities with a computable correlation | Median of the per-city Pearson correlation between gap and error | No: **recorded**. `docs/PAPER.md` records the median as 0.544, positive in 72 of 72 cities that can be scored; the site publishes 0.54 on `web/what-we-tested.html`. |
| 8 | Box model error, sparse US | 2.75 | `box_model.py` (not in tree) | `/tmp/transport_data.pkl` (not in tree) | weather-complete subset, expanding folds | MAE of the box model on US sites | No: **recorded**. Published in the box-model table on `web/what-we-tested.html`; no script or input for it is in this repository. |
| 9 | Box model error, dense New York | 2.39 | `box_model.py` (not in tree) | `/tmp/transport_data.pkl` (not in tree) | as row 8 | MAE of the box model on the dense NY sites | No: **recorded**, published in the same table, which also states that the length scale is fitted on the network it is scored on. |
| 10 | Box model error, dense NY carried out of region | 3.99 | `box_conc_loss.py` (not in tree) | `/tmp/transport_data.pkl` (not in tree) | leave-one-region-out; the concentration-loss exponent chosen on the other two regions | MAE on held-out dense NY with the exponent set out of region | No: **recorded** (3.988), published on `web/what-we-tested.html`. |
| 11 | Delhi NCR box model error | 34.47 | `delhi_ncr.py` (not in tree) | `data/cities/aqi_*.csv` plus `/tmp/head.py` (neither in tree) | 5 cities, 6,867 city-days, year-blocked | MAE of the box model on the NCR cities | No: **recorded**, published on `web/what-we-tested.html`; neither the data files nor the harness are in this repository. |
| 12 | Delhi NCR city-days | 6,867 | `delhi_ncr.py` (not in tree) | as row 11 | as row 11 | Count of city-days entering the NCR evaluation | No: **recorded**, published on `web/what-we-tested.html`. |

## What this means for the page

No row in this table can be re-run from this repository as it stands. Rows 1, 2 and 5 to 12 are
recorded: the page that publishes each one is named in its row, and `docs/PAPER.md`,
`docs/MODEL_DIGEST.md`, `data/models/karnal.json` and `data/models/karnal_validation.json` carry the
written record where one exists. The scripts and inputs that produced the figures are not in the tree.
Rows 3 and 4 are not recorded anywhere in this repository, and the figure they describe is no longer
on the site.

Rows 1, 2, 5 and 7 were described here as re-runnable from the tree. They are not: `source_floor.py`,
`official_vs_aqiin_30d.csv`, `data/source_floor.json`, `data/validation_log.csv`, `conf_signal.py` and
`generic/confidence_by_city.csv` are all absent. The figures themselves are unaffected; what changes is
that a reader cannot check them here.

Rows 3 and 4 describe a figure the site no longer carries. The pooled ridge fit was taken off the site
on 15 December as an unsupported figure (`CHANGELOG.md`, 1.0.2), and no file in this repository records
its 0.74 or 0.17. What the site publishes for production is 0.7 on yesterday, 0.3 on upwind and 0.2 on
momentum, in `data/models/karnal.json`.

Two notes on scope, so a reader of the table does not misread it: the ridge fit behind rows 3 and 4
covers 8 receptor cities and about 17,000 city-days, which is the scope stated above; and row 9's 2.39
is the dense New York box error, the row it appears beside on the page.
