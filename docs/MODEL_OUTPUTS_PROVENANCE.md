# Model outputs on the public site: where each number comes from

These are model outputs, not observations. Each row names the script that produced the figure, the
input it read, the window it covered, the definition it used, and whether the figure can be
recomputed from files in this repository.

**Recomputable** means: the script and its input are both in the tree, so anyone can re-run it and get
the same number. **Recorded** means: the number is written down in the project (a decision record, a
model card or a handoff note) but the run that produced it read an input that is not in the tree, so it
cannot be reproduced without reconstructing that input. Recorded figures are not wrong; they are
unverified from the tree alone, and the site should not present them as if they were re-runnable.

| # | Figure as published | Value | Script | Input | Window / sample | Definition | Recomputable from tree |
|---|---|---|---|---|---|---|---|
| 1 | aqi.in mean, 29-day source comparison | 320.2 | `source_floor.py` | `official_vs_aqiin_30d.csv` | 2026-11-15..2026-12-14, n=29 days, one city | Mean of the aqi.in daily value converted to NAQI breakpoints | Yes: output saved at `data/source_floor.json` |
| 2 | CPCB mean, same comparison | 161.6 | `source_floor.py` | `official_vs_aqiin_30d.csv` | same 29 days | Mean of CPCB's official daily NAQI | Yes: `data/source_floor.json` |
| 3 | Ridge weight on the persistence term | 0.74 | none in tree | none in tree | 8 receptor cities, all months, about 17k city-days, leave-one-year-out | Weight on k in a pooled ridge fit of the receptor-day target | No: **recorded** in `MODEL_CARD.md`; no script in the tree fits it. The fit behind it covers 8 receptor cities and about 17,000 city-days, which is the scope the page states. |
| 4 | Ridge weight on the momentum term | 0.17 | none in tree | none in tree | as row 3 | Weight on momentum in the same fit | No: **recorded**, same caveat as row 3 |
| 5 | Live accuracy row | 34.7 | `daily_forecast.py` (writes the log) | `data/validation_log.csv` | 2026-11-11..2026-11-25, n=15 forecast days | Mean absolute error of the logged forecast against the logged observed value | Yes: 34.73 over those 15 days, bias +14.2; 36.47 over all 17 logged days 2026-11-10..11-26 |
| 6 | Confidence mapping slope | 1.17 | `conf_signal.py` | pooled fit over the scored dataset, read through `/tmp/head.py` (not in tree) | pooled n=59,982 site-days, 73 cities | Slope of expected absolute error on the gap between the box model and v0.1 | No: **recorded** in `CONFIDENCE_HANDOFF.md` and the decision record. Per-city slopes are in `generic/confidence_by_city.csv` (median 1.1916) but the pooled fit needs the missing harness |
| 7 | Median per-city correlation | 0.54 | `conf_signal.py` | `generic/confidence_by_city.csv` | 72 cities with a computable correlation | Median of the per-city Pearson correlation between gap and error | Yes: 0.544 from the CSV |
| 8 | Box model error, sparse US | 2.75 | `box_model.py` | `/tmp/transport_data.pkl` (not in tree) | weather-complete subset, expanding folds | MAE of the box model on US sites | No: **recorded** in the decision record. This is the box model's error on the sparse-US sites, which is where the page attaches it. |
| 9 | Box model error, dense New York | 2.39 | `box_model.py` | `/tmp/transport_data.pkl` (not in tree) | as row 8 | MAE of the box model on the dense NY sites | No: **recorded**. This is the box model's error on the dense New York sites, which is where the page attaches it. |
| 10 | Box model error, dense NY carried out of region | 3.99 | `box_conc_loss.py` | `/tmp/transport_data.pkl` (not in tree) | leave-one-region-out; the concentration-loss exponent chosen on the other two regions | MAE on held-out dense NY with the exponent set out of region | No: **recorded** (3.988) |
| 11 | Delhi NCR box model error | 34.47 | `delhi_ncr.py` | `data/cities/aqi_*.csv` plus `/tmp/head.py` (not in tree) | 5 cities, 6,867 city-days, year-blocked | MAE of the box model on the NCR cities | No: **recorded**; the data files are in the tree but the harness that reads them is not |
| 12 | Delhi NCR city-days | 6,867 | `delhi_ncr.py` | as row 11 | as row 11 | Count of city-days entering the NCR evaluation | No: **recorded** |

## What this means for the page

Rows 1, 2, 5 and 7 can stand as published: they are re-runnable from the tree and the numbers match.

Rows 3, 4, 6, 8, 9, 10, 11 and 12 are recorded only. They may stay on the page only if the page says
they are recorded model results rather than reproducible ones, or if the missing inputs are restored
to the tree first.

Two notes on scope, so a reader of the table does not misread the page: the ridge fit behind rows 3
and 4 covers 8 receptor cities and about 17,000 city-days, which is the scope the page gives it; and
row 9's 2.39 is the dense New York box error, the row it appears beside on the page.
