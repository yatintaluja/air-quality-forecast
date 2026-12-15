# A region-blind next-day PM2.5 forecast, and the tests that did not improve it

**Author:** Yatin Taluja
**Paper version:** 1.4, 15 December 2026 (1.1 added the confidence signal of section 5 and the active-fire null in section 8; 1.2 reconciled the terrain and weather rows and stated the confidence publication rule; 1.3 separated the production model from the repository baseline this paper scores; 1.4 states the model routing and what the confidence covers)
**Model versions:** v0.1.0 repository baseline (frozen, never shipped) and v0.2.0 (research, not released). Production, which this paper does not score, is prod-3.1
**Code:** https://github.com/yatintaluja/air-quality-forecast
**Reader-facing version of this paper:** https://aqi.yatintaluja.com/what-we-tested
**Published with this paper:** the per-city confidence signal (v0.2.0 work, beside the v0.1.0 forecast)

This file is the complete record. The site page is the readable form of it. Where the two disagree on a number, this file is right and the page is corrected.

---

## Abstract

We report the full record of a next-day PM2.5 forecast built on one station series and a global chemistry model, and the tests that failed to improve it. This paper scores a repository baseline, not the model that serves forecasts today. The baseline is one line: 0.90 times the site's previous daily mean plus 0.10 times the CAMS value for the same point, with a single weight for every site in the world. It is version 0.1.0, frozen on 15 December 2026, and it reproduces exactly from a stored dataset of 69,831 site-days at 73 sites with one command that exits clean only on an exact match. It has never shipped. Production today is a different model, prod-3.1, a three-term regional blend of 0.7 yesterday, 0.3 upwind and 0.2 momentum. The site is being split so that prod-3.1 serves north India and this baseline serves every other city. Production is not scored here because its intra-day inputs were never stored. Against persistence it gains 2.0% in north India, 7.5% in the United States and 9.4% on a dense network around New York, and 7.2% pooled. Every construction tried afterwards was scored as version 0.2.0 and none of it shipped. A neighbour transport kernel was rejected. Six weather terms added as corrections produced no gain in any configuration. Seasonality made every year-blocked number worse. A rebuild on open data did not beat the baseline. A mass-balance box model earned a place as a comparator on dense networks and failed in north India, where its fitted retention coefficient of 4.05 is not physical. Its one shippable product is a confidence signal rather than a forecast. The gap between the box model and the blend predicts the blend's own error: across ten deciles it rises without reversal from 2.11 to 14.70 at a correlation of 0.67, and city by city the median correlation is 0.544, positive in every city that can be scored. In the median city the baseline forecast is 2.18 times worse on the third of days where the two models disagree most. That number is published beside the forecast, and it changes nothing about the forecast itself. We state where the work stops. No station in the data holds five continuous years, the terrain test cannot be resolved on this network, and the source apportionment literature says the north India mass is dominated by secondary aerosol and biomass burning, neither observable from a station reading and a global model.

---

## 1. Purpose and scope

This paper records every test run against the forecast, in the order it was run, with the number each produced and the reason it was kept or dropped. The rejections are the substance of it. A forecasting project that reports only what worked is not a record, and the most useful thing this project can publish is the list of plausible improvements that were measured and did not help.

There are two models in this project and they are not the same thing.

- **Production, prod-3.1**, runs the map and the walk alerts today. It is a three-term regional blend: 0.7 times the city's own trailing 24 hours, plus 0.3 times the upwind cities' 24-hour average, plus 0.2 times an upwind momentum term, with a cap on the second term that binds on no historical day. It applies where that structure is physically plausible, and cities where it is not fall back to persistence. After the site split it serves north India, and every other city moves to the baseline below.
- **The repository baseline, v0.1.0**, is what this paper scores. It is region-blind: a site's own previous daily mean PM2.5 and the CAMS value for the same coordinates, combined with a single weight fitted once for all sites. There is no weather term, no land-use term, no neighbour term and no per-city coefficient. It is documented, frozen and reproducible, and it has never shipped.

This paper does not score production, and the reason is a data limitation rather than a choice. Production is built in the morning from a dashboard's hourly table and from upwind city readings. Those intra-day inputs were never stored, so production cannot be replayed on the archived record. It is being replayed separately, and until that replay exists this paper can say what the baseline does and cannot say what production does.

Everything below is therefore a statement about the repository baseline and about candidates scored against it. None of it is a statement about the accuracy of the forecast the site is serving today.

Two versions of the baseline are in play and they are not interchangeable.

The baseline is frozen and never changes. If a defect is found in it, a v0.1.1 is added beside it and both are kept, because a baseline that has been quietly improved is not a baseline. Everything scored after it was pinned is v0.2.0 research, and none of that has shipped either.

The digest that governs this paper (v10, 15 December 2026) assigns results to versions as follows: section 1 rows 1, 8, 9 and 10, and the baseline table, belong to v0.1.0; section 1 rows 2 to 7, the rolling series, the static-data assessment and the literature review belong to v0.2.0. Every experiment below carries that label.

The one result here that is published rather than merely recorded is the confidence signal of section 5. It comes from v0.2.0 work, it is computed against the baseline's own error, and it does not alter the baseline. It is validated against the model that serves the city: the generic model, which is this baseline, serves every city outside north India, so there the confidence describes the model in use. The north India cities run the regional model, and there it is untested until the replay lands. Section 5.3 gives the counts.

---

## 2. Data and study period

### 2.1 Inputs

Two inputs feed the baseline. The first is a station series: a daily mean PM2.5 reading per site, in the frame the source publishes. The second is CAMS PM2.5 for the same coordinates, retrieved through Open-Meteo, which is open licensed, requires no key, covers the world and reaches back to 2021. The station series can be anything a user has; in this work it is the aqi.in daily series for the sites in each region.

Later experiments add weather from the Open-Meteo archive: boundary layer height, precipitation, shortwave radiation, temperature, dewpoint, relative humidity and 10 m wind, stored as JSON per site in `data/wx/`. Six United States files were first pulled at the wrong coordinates and refetched on 15 December 2026. Every weather file is now checked against the station table by latitude and longitude before it is used.

### 2.2 The three scored sets

Three sets are used, and each experiment below names the one it was scored on.

- **Sparse:** 24 stations, 8 in north India and 16 in the United States, September 2022 to November 2026.
- **Dense:** 49 to 54 stations around New York, January 2023 to May 2026. This is the only set with a genuinely dense network.
- **Weather-complete subset:** 73 sites and 59,982 site-days, the subset for which every weather variable is available.

The sparse set is 21,415 site-days. The two pooled skill figures in this paper, +4.3% and +7.2%, are both correct and belong to different sets: +4.3% is the sparse 24-station set and +7.2% is the frozen baseline set of 69,831 site-days. The sets differ slightly from test to test, which is why a baseline figure appears more than once with different values. A number in this paper belongs to the set named beside it and should not be compared across sets.

### 2.3 The frozen scoring dataset for v0.1.0

The baseline needs no fitting, so it can be scored on every available site-day rather than on out-of-sample months. `baseline_v0_1.py` writes that dataset to `data/scored_dataset.csv`: 69,831 site-days at 73 sites, spanning 2023-01-02 to 2026-02-01, sha256 `214559b81a8e3932c65accf3f277bddfd861fee9344985f9990d25afcff051f8`. The frozen numbers live in `baseline/v0.1.json`.

### 2.4 The measurement frame

Every accuracy figure in this paper is scored against the aqi.in daily series. Read it as how well the forecast tracks a station app of that kind, not as a claim about absolute pollution. Section 5.10 shows why that distinction is load-bearing: a 29-day comparison against the CPCB bulletin puts aqi.in about 159 NAQI above the official bulletin on average, with eight days above 500 and a maximum of 690. That series is not an official-scale number for a daily mean, and nothing in this project labels it official.

---

## 3. The repository baseline: v0.1.0 (never shipped)

### 3.1 Definition

```
forecast(t+1) = 0.90 * observed(t) + 0.10 * CAMS(t)
```

One weight, fitted once on all sites together, and it came out at 0.90. Inputs are the site's previous daily mean PM2.5 and the CAMS daily mean PM2.5 for the site's coordinates. Nothing else.

### 3.2 Frozen baseline numbers

Scored on the 69,831 site-days of section 2.3. MAE and RMSE in µg/m³. Bias is the mean of forecast minus observed.

**Reading the numbers.** Lower is better for every error score (MAE, RMSE, and the magnitude of
bias); higher is better for skill, coverage and correlation. Raw error is not comparable across
regions, which is why skill is reported as a ratio.

*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Region | Sites | Site-days | MAE | RMSE | Bias | Mean observed | Persistence MAE | Skill over persistence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| North India | 8 | 4,305 | 16.1759 | 111.0950 | -1.7382 | 53.0853 | 16.4993 | +2.0% |
| United States | 16 | 17,110 | 2.7585 | 5.1406 | -0.2889 | 9.0027 | 2.9822 | +7.5% |
| Dense New York | 49 | 48,416 | 2.9911 | 5.9067 | -0.6354 | 7.9144 | 3.3018 | +9.4% |
| All pooled | 73 | 69,831 | 3.7469 | 28.1343 | -0.6185 | 10.9658 | 4.0371 | +7.2% |

The asymmetry in that table is the whole story of the model. It is a real gain in the United States and on a dense network, and a thin gain in north India, where it is barely ahead of same as yesterday.

### 3.3 Reproduction

```
python3 reproduce_v0_1.py
```

The script reads `data/scored_dataset.csv` only. It needs no network and no temporary files. It recomputes MAE and RMSE per region, compares them with `baseline/v0.1.json` at a tolerance of 0.0006, prints one line per region and exits 0 only on an exact match. The verified output is:

```
dataset rows 69831 (frozen says 69831), span 2023-01-02 to 2026-02-01
region              n       MAE    frozen      RMSE    frozen  MAE_persist  skill  result
north-india      4305   16.1759   16.1759  111.0950  111.0950      16.4993  +2.0%  OK
united-states   17110    2.7585    2.7585    5.1406    5.1406       2.9822  +7.5%  OK
dense-ny        48416    2.9911    2.9911    5.9067    5.9067       3.3018  +9.4%  OK
ALL             69831    3.7469    3.7469   28.1343   28.1343       4.0371  +7.2%  OK

PASS: baseline v0.1 reproduces exactly.
```

### 3.4 What runs, and what this paper measures

Production is prod-3.1: 0.7 times the city's own trailing 24 hours, plus 0.3 times the upwind cities' 24-hour average, plus 0.2 times upwind momentum. It serves the map at aqi.yatintaluja.com and the walk alerts. The baseline in this paper, v0.1.0, is a single-weight blend of 0.90 yesterday and 0.10 CAMS and has never shipped. Migrating production to it is a change nobody has authorised.

The site is being split by region: north India runs the regional model, prod-3.1, and every other city runs the generic model, which is v0.1.0. Where the generic model serves, the numbers in this paper are the accuracy of what a reader sees. Where the regional model serves, they are not, and no figure here should be read as its accuracy.

### 3.5 Versioning rules

`VERSION` records the model version, the work-in-progress version and the harness version. The harness version increments on any change that can move a scored number, and every scoring script stamps itself before it runs. `CHANGELOG.md` takes one dated entry per change with what changed and why. `DECISIONS.md` takes one entry per test in the order it was run, with the number, the verdict and the reason, and it is append-only. `ARCHIVE/` holds superseded digests, scripts and result files under dated names, each with a one-line note on what replaced it. Nothing is deleted.

One defect in that discipline is already on record. Six revisions of the project digest were sent on 15 December 2026 and written to one file that was overwritten in place, so revisions v1 to v5 are not preserved as bytes. What moved in each is recorded in `ARCHIVE/README.md` from the run log. From that point the digest is copied into `ARCHIVE/` before every revision.

---

## 4. Evaluation protocol

### 4.1 Metric and baselines

The metric is mean absolute error (MAE) in µg/m³ of daily mean PM2.5 for a next-day forecast, except where a row says RMSE. Two baselines are used throughout: persistence (same as yesterday) and the repository baseline of 0.90 persistence plus 0.10 CAMS. Persistence is the external reference, because it needs no model and any reader can compute it. The 0.90 blend is the project's own reference, because it is the model this paper documents.

### 4.2 Splits

Weather and seasonal terms are fitted with whole years held out, so the fit never sees the year it is scoring. The rolling series in section 7 refits the weight only on years before the month being tested. Random splits are not used for any reported number. The literature gives the reason: a model whose true r² is 0.09 can appear to reach 0.73 once a split fails to account for how the data are structured, and an improper split can push it to 0.82 [12]. A random forest scored on a random split and on a temporal split reached r² 0.85 and 0.37 respectively, with opposing optimal hyperparameters, and a diagnostic model built from date and coordinates alone reached r² 0.95 on a spatial split [14]. Our reported numbers are therefore stricter than most published figures they will be compared with.

### 4.3 Fitting the weight

The weight is fitted on MAE, not on least squares. This is not a stylistic choice. Fitting by least squares instead gives 0.21 in India, which is wrong and wrecks the error. Fit on the measure you are judged by.

### 4.4 What counts as a result

A construction earns a place only if it beats both baselines on data it was not fitted on, in a region where the model is claimed to work. A gain that appears only on a kinder split is reported as a rejection, not as a gain. A construction that cannot be tested on this network is recorded as untestable rather than as failed, and the difference is stated.

---

## 5. The confidence signal (v0.2.0, published beside the forecast)

This is the one output of the whole line of work that changes what a reader does with the forecast, and it does not change the forecast itself. It is a v0.2.0 result, published beside the v0.1.0 number.

### 5.1 What it means

The forecast is one number. Beside it we publish how far to trust that number. It comes from the disagreement between two models run on the same day: the repository baseline and the box model of section 6.4. The gap between them, the absolute difference between the box forecast and the blend forecast, is mapped to the absolute error the baseline forecast is likely to make. Where a city has at least 200 scored days, that mapping is fitted on the city itself. Otherwise the pooled mapping is used, and the file marks which was applied.

For a reader the rule is short. When the two models sit close together, the published number is about as good as this data allows. When they sit far apart, the published number is a guess between two stories, and the station reading beside it is the thing to check.

### 5.2 How it was validated

Scored on the weather-complete subset, 59,982 site-days at 73 sites, which is the set both models can run on. Another 9,849 site-days were dropped for missing weather.

- Pooled, across all 59,982 site-days: the gap-to-error slope through the origin is 1.1684 and the Pearson correlation between the gap and the absolute error of the baseline forecast is 0.670.
- Per city: 73 cities, of which 71 have at least 200 days and get their own fit, and 2 fall back to the pooled mapping. The median per-city correlation is 0.544, with a minimum of 0.175 and a maximum of 0.732. Every city with a computable correlation is positive, 72 of 72; the seventy-third has two scored days and no computable value.
- Tercile test, which is the number a reader can act on: split each city's days into thirds by the size of the gap, and compare the error in the top third with the error in the bottom third. At the median city the error in the top third is 2.18 times the error in the bottom third. The range across cities is 0.26 to 6.79.
- The pooled decile result of section 6.6 is the same finding at coarser resolution: 2.11 at the bottom tenth rising to 14.70 at the top, monotone across all ten groups, correlation 0.67.

### 5.3 What it does not claim

It is not a new model. It does not change the forecast number and it does not improve the mean absolute error by a single point. It is a warning attached to the baseline forecast this paper documents.

It is not a probability, and it is not a health threshold. It says how much the published forecast is likely to miss by, in the same units as the error table, and nothing more.

It is not evidence that the box model is the better model. The box loses in north India and wins only on a dense network, and the gap remains informative even where the box is worse, because two models that disagree are informative about how difficult the day is. That is the whole reason this section exists rather than a section announcing a better forecast.

It is validated against the model that serves the city, and that depends on where the city is. The site is being split so that north India runs the regional model, prod-3.1, and every other city runs the generic model, which is v0.1.0 and is the model the confidence was fitted on. Outside north India the confidence therefore describes the model that produces the number: 61 of the 66 publishing cities are in that group, and for them the validation above carries directly. In north India it does not carry: 5 publishing cities will run the regional model with a confidence fitted on the generic one, and that transfer is untested until the production replay lands. For those five the confidence is a hypothesis about the regional model rather than a validated statement about it.

It is not a two-model design either. We tested whether a single global choice between the two models survives a held-out region, and it does not. Leaving one region out and choosing on the other two: holding out north India, the box is chosen and the regret is +15.56%; holding out the United States, the blend is chosen and the regret is 0.00%; holding out the dense network, the blend is chosen and the regret is +12.00%. Mean regret is +9.18%. The boundary between the two is not identified, because monitor density and concentration are confounded in this sample. So the disagreement is published as confidence, not as a second forecast.

### 5.4 Where no confidence is published

A city publishes a confidence only if it passes both thresholds: a correlation of at least 0.30 between the gap and the error, and a tercile ratio of at least 1.30. Under that rule 66 of 73 cities publish and 7 do not.

The seven are S05 (correlation 0.175, ratio 1.04, fails both), S04 (0.27, 1.13, fails both), S08 (0.225, 1.58, correlation only), U05 (0.245, 1.53, correlation only), U07 (0.28, 1.75, correlation only), U15 (0.21, 1.41, correlation only), and N36-061-0079, which has two scored days and cannot be fitted at all.

Three of the seven, S08, U05 and U07, have respectable tercile ratios and fail on correlation alone. Publishing on the ratio alone would release confidences for cities whose correlation sits near 0.2, which is a weaker signal than the one this section claims, so the rule requires both thresholds and those three cities publish nothing.

Of the seven that withhold, three are in north India (S05, S04, S08) and four are elsewhere (U05, U07, U15 and N36-061-0079).

Two other counts appear in the validation above and neither is a publication count. The 71 is how many cities have at least 200 days and get a per-city fit rather than the pooled mapping. The 72 is how many cities with a computable correlation are positive. Neither says how many cities publish.

Source: `generic/confidence_by_city.csv`, with the decisions recorded as D-024 and D-025 in `DECISIONS.md`, both dated 15 December 2026.

---

## 6. Experiments, in the order they were run

Ten tests were scored. Rows 1, 8, 9 and 10 are recorded under v0.1.0 because what they measure is the baseline; rows 2 to 7 are v0.2.0 work in progress. Percentages are quoted as the project digest records them. Where a percentage and the two MAEs it relates differ by a rounding step, the MAEs are the primary record.

### 6.1 Test 1: neighbour transport (v0.1.0 record, candidate rejected)

**Method.** Carry each site's pollution to its neighbours with a kernel that decays as exp(-d/75 km), undamped, and let that term feed the forecast. Every other station is weighted by that kernel and by whether it sits upwind on the day's wind field.

**Result.**

| Set | Persistence | Repository baseline | With transport | Plain region mean |
| --- | --- | --- | --- | --- |
| Sparse | 5.70 | 5.46 (+4.3%) | +4.5% | +4.5% |
| Dense | 3.30 | +9.4% | +6.1% | +6.1% |

Three United States sites that have neighbours lost 4.1 to 4.8%.

**Verdict: rejected.** The term is no better than the plain blend and worse than it in the dense network. The reason is that the neighbourhood is already inside the forecast: a site's previous reading and CAMS at its coordinates already carry what its neighbours did, so the kernel counts the same information twice, and in a tight network the double counting does more harm than the extra detail does good.

### 6.2 Test 2: terrain-damped transport (v0.2.0)

**Method.** Damp the neighbour transport term where a ridge sits between two stations, using the elevation difference as a proxy for the barrier, with a land and sea mask. The damping factor is D = exp(-dh/scale), scored at scales of 200, 500 and 1,000 m.

**Result.** MAE was identical to the undamped term at four decimal places in every case. Of the station pairs within 300 km, there are 28, the largest elevation difference between any two is 103 m and the median is 18 m.

**Verdict: no-op on this network.** There is no barrier for the term to damp, so it cannot earn a place here. That says nothing about a network with real ridges.

The digest records this as a measured result rather than an open item. The limit it states is the one that matters: the conclusion is about this network, where no pair of stations has a ridge between them, and it is not a verdict on terrain damping on a network that does.

### 6.3 Test 3: the weather block as linear corrections (v0.2.0)

**Method.** Add six weather terms to the repository baseline as linear corrections: log boundary layer height, precipitation, shortwave radiation, relative humidity, dewpoint depression and wind. Each term alone, all six together, and each one dropped in turn, with every configuration fitted year-blocked.

**Result.** Nothing beat the blend in any configuration.

| Set | Best single term | Worst single term | All six | Blend on the same subset |
| --- | --- | --- | --- | --- |
| North India | relative humidity, +0.5% | wind, -1.8% | 16.99 | 16.87 |
| Dense | boundary layer height, +0.6% | wind, -1.6% | 2.74 | 2.67 |

Boundary layer height was the most informative of the six: dropping it cost 4.5% on the dense set and 0.4% in the United States. Wind was the least useful.

**Verdict: no gain.** Weather as extra regressors does not add skill. The comparison that matters is with test 4: the same six variables, placed inside a ventilation term where they multiply yesterday's concentration as a loss factor, are part of a construction that beats both baselines on a dense network. The difference is not the data. It is where the data sits.

The block was fitted in full: each term alone, all six together, and each one dropped in turn, with whole years held out. That is the per-term table the digest now records as built.

### 6.4 Test 4: the mass-balance box model (v0.2.0)

**Method.** Put a box around a site. Yesterday's concentration decays as clean air is mixed in and blown through, the region's background air flows in at the rate the box flushes, and local emissions add a share that dilutes with the depth of the mixed layer.

```
C(t+1) = a * C(t) * exp(-86400 * (Vd/H + u/L)) + E * (500/H) + d * (u/L) * Cin * 86400
```

Term 1 is retention after ventilation (u) and deposition (Vd = 0.002 m/s, taken from the literature rather than fitted). Term 2 is local emissions scaled by how shallow the mixing layer is, against a 500 m reference depth. Term 3 is inflow of the regional background Cin, weighted by how fast air is flushed through the box. The fitted quantities are a, E, d and L, with L chosen on a grid from 50 to 600 km. H and u come from reanalysis.

**Result.**

| Set | Persistence | Repository baseline | Box, free a | Box, a fixed at 1 |
| --- | --- | --- | --- | --- |
| North India | 16.50 | 16.18 | 19.31 (-17.0%) | 20.52 (-24.4%) |
| United States | 3.02 | 2.79 | 2.82 (+6.7%) | 3.08 (-2.0%) |
| Dense New York | 3.38 | 3.07 | 2.64 (+22.0%) | 2.82 (+16.6%) |

**Verdict: kept as a comparator, not published as the model.** It wins clearly on the dense network, sits 0.03 MAE behind the blend on the sparse United States set (2.82 against 2.79, which the digest records as a tie), and loses in north India. In north India its fitted coefficients are not physical, with retention coming out at 4.05. That is the plain way of saying the box does not describe the place: the fit is using the free coefficient to undo an over-aggressive exponential loss when the reanalysis boundary layer collapses in winter.

**Test 4a: pure physics.** Fix retention at 1, so nothing is fitted and the physics carries it. The dense network still gains 16.6% (2.82), the United States loses 2.0% (3.08) and India loses 24.4% (20.52). The dense win does not depend on the free coefficient.

**Test 4b: ablation, drop advection.** RMSE against the full model: United States 6.42 against 4.91, dense 6.54 against 5.34, India 87.32 against 85.57. The inflow term carries the box.

**Test 4c: ablation, drop emission.** RMSE against the full model: United States 5.14 against 4.91, dense 5.38 against 5.34, India 86.35 against 85.57. The emission term adds almost nothing. Once yesterday's reading is in the model, the 500/H scaling is not doing work.

### 6.5 Test 5: seasonality (v0.2.0)

**Method.** Monthly offsets plus a two-harmonic day-of-year curve, fitted per station with whole years held out, so the fit could not see the year it was scoring.

**Result.** India went from 16.51 to 16.53. The United States went from 2.64 to 2.66. The dense set went from 2.65 to 2.66. Every year-blocked number came out worse, and a random 70/30 split, which is kinder to a seasonal fit, gave no gain either. The harmonics were unstable on the Indian series.

**Verdict: rejected.** The seasonal signal in these series is real, but a per-station seasonal curve fitted on a few years of daily data does not survive a split that holds out whole years. With this much history it fits noise.

### 6.6 Test 6: does the gap between two models predict the error? (v0.2.0)

**Method.** Run the box model and the blend on the same site-day. Split every site-day into ten equal groups by how far apart the two forecasts were, and measure the blend's error in each group.

**Result.** The bottom decile, where the models agree most, has an error of 2.11. The top decile, where they disagree most, has an error of 14.70. The dense set repeats the pattern, 2.11 to 15.51. Pearson r is 0.67 and the rise is monotone across all ten deciles, a spread of about seven times.

**Verdict: holds.** The disagreement between two models is usable information about the forecast rather than noise. When the two are close, the forecast is about as good as this data allows. When they are far apart, the published number is a guess between two stories and the station reading beside it is the thing to check. It is now published, as the per-city confidence signal of section 5, which maps the same gap to the error the baseline forecast is likely to make. Showing it live means running the box model for every modelled city each morning beside the blend and publishing the gap next to the number.

### 6.7 Test 7: is monitor density the explanation? (v0.2.0)

**Method.** Correlate per-site skill against persistence with the number of monitors within 100 km, the number within 300 km, and the distance to the nearest monitor.

**Result.**

*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Scope | r(skill, monitors within 100 km) | r(skill, monitors within 300 km) | r(skill, distance to nearest) |
| --- | --- | --- | --- |
| Pooled, 73 sites | +0.62 | +0.66 | -0.21 |
| Dense New York | +0.29 | not applicable | -0.45 |
| United States | +0.51 | +0.65 (neighbourhood coverage) | not applicable |
| North India, 8 sites | -0.32 | not applicable | not applicable |

**Verdict: mixed, region-dependent.** Coverage explains the United States result and does not explain the Indian one. North India still holds about 2% skill with eight stations inside 200 km, and the sign of the correlation there is the wrong way round. Adding stations would not close that gap on its own.

### 6.8 Test 8: one weight for every city (v0.1.0 record)

**Method.** Fit the blend's persistence weight per site and per region, and compare with the single global weight the baseline uses.

**Result.** One global weight of 0.90 gives a 4.3% gain pooled on the sparse set. North India gets 2.0% and the United States gets 7.5%. The United States on its own would pick 0.80 and gain 10.4%; India on its own would pick 0.90. The worst single site, S05, loses 3.3%.

**Verdict: the generic weight is kept as a direction, not as a result.** The single weight is a compromise between regions, and in north India it is barely ahead. That is the reason the Indian result is thin, not a defect in the blend. A region-blind model was the design constraint, so the compromise is the point.

### 6.9 Test 9: rebuild on open data only (v0.1.0 record)

**Method.** Drop every paid or private input and rebuild the model on open sources alone, so the whole thing could be published and rerun by anyone.

**Result.** Every open-data variant scored worse than the baseline, or the same, on every set.

**Verdict: do not switch.** There is no number in that study that would justify switching, so the baseline stays. The licence position is discussed in section 13.

### 6.10 Test 10: source check, aqi.in against the CPCB bulletin (v0.1.0 record)

**Method.** Compare the aqi.in dashboard series with the CPCB official bulletin over 29 days.

**Result.** aqi.in runs 159 NAQI above the bulletin on average. Its daily series has eight days above 500, with a maximum of 690.

**Verdict: the aqi.in series is not usable as a US-AQI of a daily mean, and its "official" label must not be repeated.** Nothing in this project labels that series official. Every accuracy figure here is a statement about how the forecast tracks that series, not about absolute pollution.

---

## 7. Rolling series and the out-of-sample weight (v0.2.0)

Month by month, with the weight refitted only on years before the month being tested, so every number is out of sample. Source: `generic/monthly_skill.csv`, 112 region-month rows, with columns region, month, n, mae_persist, mae_blend_fixed090, mae_blend_expand_maeopt, skill_expand_pct and worse_than_persistence.

| Region | Persistence | Blend fixed 0.90 | Blend, expanding window | Months worse than persistence |
| --- | --- | --- | --- | --- |
| North India | 16.82 | 16.51 | 16.58 | 8 of 22 region-months. Worst: September 2025, 15.9% worse; August 2025, 14.3%; January 2026, 8.4% |
| United States | 2.87 | 2.66 | 2.58 | 1 of 24 |
| Dense New York | 2.97 | 2.67 | 2.62 | 1 of 24, September 2024 at 6.4% |
| All pooled | 4.20 | 3.91 | 3.89 | 18 of 112 rows: 10 region rows (8 India, 1 United States, 1 dense) and 8 of the 42 pooled rows |

In north India the model is worse than same as yesterday in 8 of 22 region-months. In the United States and on the dense network it is worse in 1 month of 24. The months where it loses are the episode-onset months, September and January, which is exactly where the EPA guidance says persistence breaks down [1].

**The weight.** The in-sample MAE-optimal weight is 0.85 pooled, 0.925 in India, 0.78 in the United States and 0.83 on the dense set. Shipping 0.90 costs 0.03 MAE pooled (3.944 against 3.911), which is 0.8%. Chosen year by year on the years before it, the weight comes out 0.84, 0.82, 0.83 and 0.84. The published figure is the expanding-window one, 3.89, which is effectively identical to a fixed 0.90, so nothing in this paper depends on the in-sample fit.

---

## 8. Static data: usable at station level, and does it earn a place (v0.2.0)

The test applied to every candidate is this. Static variables barely change from day to day, so they set the level of a city rather than the movement of it, and that level is already absorbed by the city's own recent history in persistence. A variable earns a place only if it varies daily, or if it can be reduced to a barrier or flow modifier between two stations. This was a placement decision, not a hunch.

*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Dataset | Public data at station level or within a few km? | Adds skill on top of yesterday's reading? | Reduces to a barrier or flow modifier? | Outcome |
| --- | --- | --- | --- | --- |
| Terrain (elevation) | Yes. Copernicus DEM 30 m global; station elevations already pulled and used | No as a daily feature, since it is static. Measured: weather block as regressors gave no gain | Yes, and it is the cleanest case: elevation difference between stations. Measured: 28 pairs within 300 km, maximum difference 103 m, median 18 m | The only static input that survives the placement test, and a measured no-op on this network |
| Forest cover | Yes. ESA WorldCover, 10 m, annual (2020, 2021) | No. Static, and absorbed by the site's own history | No. Canopy roughness affects deposition and dispersion in principle, but no station-level product turns it into a barrier between two monitors, and approximating it would be invention | Stop here |
| Construction activity | No. Permits are municipal, not geocoded, not published as a time series at global scale | Cannot be tested | No | Stop here |
| Public transport | No station-level ridership series globally. GTFS gives supply, not activity, and only where an agency publishes it | Cannot be tested | No | Stop here |
| Agriculture and residue burning | Yes for burning: VIIRS active fire, 375 m, daily, global (NASA FIRMS) | Tested after the digest was written, and a null. See the paragraph below the table | No, it is an emission term | The digest records fire as not established as the driver: counts were at their lowest since 2020 while concentrations stayed poor. It was still the only daily-varying candidate, so it was tested region-blind, one fixed radius of 50 km, no tuning |
| Urban extent | Yes. GHSL built-up surface, 100 m and 10 m, epochs every five years (EU-JRC, Copernicus) | No. Static, absorbed | Partly in principle (roughness, heat island) but not reducible to a station-pair modifier | Stop here |
| Population density | Yes. GHSL population, 100 m and 1 km, five-year epochs (EU-JRC) | No. Static, absorbed. Also the weakest proxy for emissions per person | No | Stop here |
| Vehicle counts | No. Only sparse manual counts, city by city, no consistent global series | Cannot be tested | No | Stop here |

Of the eight, only elevation difference and a land and sea mask reduce to a barrier or flow modifier between stations, and elevation is measured to be a no-op on this network.

The one daily-varying candidate, active fire, has since been tested and closed. Written region-blind, with one fixed radius of 50 km and no tuning, VIIRS detections were added to the repository baseline as a correction and scored in all three regions: north India 16.8679 to 16.8713 (-0.02%), United States 2.6360 to 2.6375 (-0.06%), dense New York 2.6453 to 2.6438 (+0.06%), pooled 3.7380 to 3.7375 (+0.01%). Coverage was real rather than nominal: 48.5% of north India station-days carry a detection within 50 km, against 53.2% in the United States and 47.0% on the dense network. Inside the box model's emission term the same input gives +2.56% in north India, and the box remains below the baseline there. The test is closed as a null on the same year-blocked set used for the weather block in section 6.3. It post-dates the digest and is recorded as D-023 in DECISIONS.md.

---

## 9. What could not be tested, and why

These are open, not settled. Each is here because a reader should know where the record stops.

| Item | Blocker | What the data says |
| --- | --- | --- |
| A five-year seasonal claim | No station has five continuous years in what we hold | India: the longest continuous run is 80 to 274 days over a 4.2-year span. United States: 6 to 1,246 days over 3.4 to 3.9 years. Dense New York: median 515 days, maximum 1,185. No station clears 1,826 days. The United States gap is our extract window, and EPA AQS daily files exist from 2016 and were verified. The India gap may be the source itself |
| The CPCB licence position | No open licence found for CPCB direct | OpenAQ's terms require upstream compliance and give no assurance. data.gov.in's GODL covers NDSAP datasets, and CPCB's real-time AQI is published there (catalogue dated 2016, updated 2025). Whether a station-level series with history sits under it is unchecked |
| Static data | Placement decision taken, assessment now done | Reported in section 8. Of eight datasets, only elevation difference and a land and sea mask reduce to a barrier or flow modifier, and elevation is a measured no-op here |
| The literature review | Was not written when this table was drawn | Written since, and it is section 10 |
| Scoring production | Its intra-day inputs were never stored | prod-3.1 is built each morning from a dashboard's hourly table and upwind city readings. Neither is in the archive, so production cannot be replayed on the stored record. A separate replay is in progress, and until it lands this paper cannot state production's accuracy |

Two items that sat in this table have since been completed and are reported as measured results: terrain-damped transport in section 6.2 and the per-term weather block in section 6.3.

---

## 10. Literature review

Every entry was read in this project. Where only the abstract was read, it says so. Each entry is mapped onto our own results, because a summary of what others found is less useful than a statement of whether we confirmed it, contradicted it, or have not tested it.

### 10.1 Baselines, and what counts as skill

*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Source | Region, timescale | Method | Reported skill | Baseline stated? | Maps to our results as |
| --- | --- | --- | --- | --- | --- |
| US EPA, Guidelines for Developing an Air Quality (Ozone and PM2.5) Forecasting Program, EPA-456/R-03-002 [1] | United States, next-day operational | Guidance document | States that persistence is "perhaps the easiest and quickest of all air quality forecasting techniques, yet its accuracy is the poorest", that it should be used as a reference against which other forecasts are compared, and that it does not correctly predict the beginning or end of an episode. A site needs at least four years of data to characterise it | Yes, persistence is the named baseline | Confirms our framing, and confirms our failure mode: our months worse than persistence are the episode-onset months, September and January, which is where the guidance says persistence breaks |
| Ventilation coefficient and boundary layer height over Hyderabad, Cogent Environmental Science, 2015 [2] | India, 2009 to 2011, seasonal | LIDAR against GPS-RO boundary layer heights; ventilation coefficient as boundary layer height times wind | r² 0.51 between LIDAR and GPS-RO boundary layer height, 0.68 for the ventilation coefficient. Low boundary layer height and low wind coincide with high black carbon | No forecast, no baseline | Supports the ventilation term's physical form, and warns that reanalysis boundary layer height carries real error, which is consistent with our fitted retention coefficient going non-physical in north India |
| Regression of ventilation coefficient, semi-arid Indo-Gangetic Plain, Mausam, 2022 [3] | India, Indo-Gangetic Plain, diurnal and seasonal | Forward selection over nine predictors | Wind speed, relative humidity, temperature and CO are the influential variables; the coefficient is height times wind | No | Same functional form we use, and wind and humidity carry the signal, which is what our drop-one test found for boundary layer height |
| Boundary layer height and PM2.5 from AOD, Beijing, Atmosphere 8(6):104, 2017 [4] | Beijing, 2014 to 2015 | Stepwise regression, stable against convective boundary layer height | r² 0.50 to 0.68 (stable), 0.65 to 0.70 (convective) once boundary layer height is added | No forecast baseline; it is an AOD to PM2.5 regression, not a forecast | Untested by us: we never separated stable from convective boundary layer height. A candidate refinement |
| Vertical meteorological factors, Bangkok, Atmosphere 14(3):589, 2023 [5] | Bangkok, one to seven days | Multiple linear regression against a multilayer perceptron, on meteorology at five heights | r 0.69 to 0.86 for the regression, 0.64 to 0.82 for the network, at one to three days | No persistence baseline reported | Cannot be compared with our numbers. This is the common case in this literature, not the exception |
| WRF with a BP neural network, Yangtze River Delta, AAQR 2019 [6] | East China, 25 cities, 72 hours | WRF meteorological drivers with a BP network | Index of agreement 74 to 77%, RMSE 15.2 to 33.0 µg/m³; a heavy-haze-specific model improves RMSE by 44.1% | No persistence baseline | Their RMSE range brackets our north India numbers, but with no baseline it says nothing about skill over persistence |
| WRF-Chem with MODIS AOD assimilation, Delhi burning season, UCAR OpenSky PDF [7] | Delhi, October and November 2017, 72 hours | Chemical data assimilation | Mean bias reduced 70 to 86%, RMSE reduced 20 to 36%; aerosol-radiation feedback contributes about 21 to 25% of the bias reduction | Yes, against its own unassimilated run, not against persistence | Confirms the mechanism the box model encodes, that a shallower boundary layer concentrates the same emissions, and shows the value of an emission constraint we do not have |
*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Sao Paulo boundary layer height, ventilation and inversions against PM2.5, Atmospheric Pollution Research, 2024 [8] | Sao Paulo, long term | Observational analysis | Abstract only read; no forecast skill reported | No | Identified, not yet read in full |

The operational literature treats persistence as the reference baseline, and the EPA says so explicitly. Most published PM2.5 forecasting papers report fit statistics or RMSE with no persistence baseline at all, which makes their numbers incomparable with ours. Reporting skill against persistence, and reporting the months where we lose to it, is the stricter standard, not the looser one.

### 10.2 Source apportionment, transport, and validation splits

| Source | Region, timescale | Method | Reported result | Maps to our results as |
| --- | --- | --- | --- | --- |
| TERI, Source Apportionment of PM2.5 and PM10 of Delhi NCR, CMB-8.2, samples 2016 and 2017 [9] | Delhi NCR, summer and winter | Chemical mass balance receptor model on 24-hour filter samples | Winter PM2.5: vehicles 22 ± 4%, dust and construction 15 ± 7%, biomass burning 22 ± 4%, industry 12 ± 7%, secondary 26 ± 7%. Summer: dust 31 to 34%, biomass 15%. The authors note the October burning period fell outside their sampling window, so agricultural burning is understated | The day-to-day movement in north India is dominated by terms we do not observe: secondary aerosol and biomass burning together are about half the mass in winter. This is the emission gap the box model hit |
| Sharma et al., Source Apportionment of PM2.5 in Delhi using PMF, Bull Environ Contam Toxicol, 2016 [10] | Delhi, January 2013 to December 2014 | Positive matrix factorisation | Annual mean PM2.5 122 ± 94 µg/m³. Secondary aerosols 21.3%, soil dust 20.5%, vehicles 19.7%, biomass burning 14.3%, fossil fuel 13.7%, industry 6.2%, sea salt 4.3% | Same conclusion by an independent method: no single observable source dominates, and the largest single term is secondary formation, which is chemistry rather than transport |
| Decision Support System v1.0 for air quality management in Delhi, Geoscientific Model Development, 2024 [11] | Delhi, post-monsoon and winter 2021 and 2022 | WRF-Chem with tagged tracers and a full emission inventory | Delhi's own sources 34.4% (post-monsoon) and 33.4% (winter), NCR districts 33% and 40.2%, biomass burning 7.3% and 0.1%, other regions 27.3% and 26.4%; during peak events the dominant source reaches 65 to 69%; daily biomass contribution up to 37% in the first week of November. AQI forecast accuracy up to 80% with a false alarm ratio near 20% for days one to five, best when AQI is above 300 | This is the achievable ceiling with an emission inventory and a chemistry transport model. Our inputs are a monitor reading plus CAMS, with no inventory. The gap between their 80% and our 2% skill in the same region is the value of the data we do not have. It is not a like-for-like comparison and should not be presented as one |
| Validating spatio-temporal environmental machine learning models: Simpson's paradox and data splits, Environmental Research Communications, 2024 [12] | Methodological, air quality example | Split design | A model whose true r² is 0.09 can appear to reach 0.73 by failing to account for Simpson's paradox, and 0.82 with an improper split | Direct support for our year-blocked and expanding-window evaluation, and for treating published r² values with suspicion |
| XGBoost PM2.5 from satellite AOD, northeastern United States, PMC7591135 [13] | 13 US states, 2000 to 2015, daily at 1 km | XGBoost under spatial against random cross-validation | RMSE 2.10 random, 2.63 site-wise, 3.12 spatial; r² 0.87, 0.79 and 0.70 | Quantifies how much a random split inflates skill. Our dense-network numbers sit in the range of their spatial cross-validation, not their random one |
| Random forest PM2.5, 157 stations in northern China, Environmental Research Letters [14] | Northern China, daily | Random forest under random, spatial and temporal cross-validation | Spatial r² 0.85 against temporal 0.37, with opposing optimal hyperparameters; a diagnostic model built from date and coordinates alone, with no physical predictors, reached spatial r² 0.95 | The strongest single warning in the set: a model can score well by learning where and when it is, not what the air is doing. Our region-blind requirement is the right response |
| AI and explainable AI in air-quality analysis: six pitfalls, 2026 [15] | Methodological | Review of pitfalls | Random cross-validation distributes correlated observations across train and test and produces inflated metrics | Confirms the same point independently |
*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Temporal validation practices in PM10 and air quality machine learning forecasting: systematic audit 2000 to 2026, OSF preprint [16] | Audit of 2,425 papers | Systematic review | A 26 to 1 ratio between multi-step forecasting claims and rigorous temporal validation; 0% of audited studies used rolling-origin validation with train-only preprocessing. Provisional: preprint, not peer reviewed | If it holds, most published forecasting skill claims are not out of sample in any operational sense, which is why we report against persistence with a year-blocked split |

The source apportionment literature says the north India mass is dominated by secondary aerosol and biomass burning, neither observable from our inputs, and the one operational system that scores well there does so with a full emission inventory and a chemistry transport model. The validation literature says published r² values are routinely inflated by 0.1 to 0.7 depending on split design, which is why our numbers are quoted against persistence under a year-blocked split and nothing else.

### 10.3 ENSO and seasonal predictability

*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Source | Region, timescale | Method | Reported skill | Maps to our results as |
| --- | --- | --- | --- | --- |
| Seasonal predictability of winter PM2.5 severity in India through a pollution-extratropical storm connection, Science Advances, 2026 [17] | Northern India, one season ahead, winters 2015 to 2024 | Western disturbance tracking plus multiple linear regression on the preceding autumn's sea surface temperature anomalies | About 70% of interannual winter PM2.5 variation is explained by western disturbances through ventilation and wet removal; 74% (northern India) and 69% (New Delhi) of detrended interannual variability is explained by western disturbance precipitation; drier winters run about 30 µg/m³ (20%) higher. Seasonal regression predicts winter PM2.5 a season ahead with r² 0.69 (10-fold cross-validated r² 0.63) and western disturbance precipitation r² 0.52 (0.45 cross-validated); RMSE 5.9 µg/m³ against an interannual standard deviation of 11.3; hit rate 83% for above-normal winters, false alarm ratio 0 | This is predictability of the seasonal mean level, not of day-to-day movement, and it is the cleanest statement of the distinction we work with. It also names the mechanism behind our worst months: dry winters with few strong western disturbances are exactly when persistence and our model both fail |
| Seasonal prediction of Indian wintertime aerosol pollution using the ocean memory effect, Science Advances, 2019 [18] | Northern India, seasonal | El Nino sea surface temperature plus the Antarctic Oscillation | Interannual variability of winter aerosol pollution is regulated mainly by a combination of El Nino and the Antarctic Oscillation | Same conclusion by an earlier route: the predictable signal is the seasonal mean, driven by large-scale ocean state |
| CEEW analysis of El Nino, La Nina and neutral winters, RONI classification, ERA5 and IMD data, 1979-80 to 2024-25 [19] | Indo-Gangetic Plain, January; 15 El Nino, 18 La Nina and 12 neutral winters | Composite difference of meteorological drivers | An El Nino January runs 3 to 6% lower wind speed, boundary layer height 1 to 6% lower, rainfall 8 to 51% lower than neutral depending on state, and 5 to 19 more hours below 10 C | Quantifies how much of the winter level is set a season ahead by a large-scale mode. The magnitudes are small per day, which is consistent with our finding that weather terms add nothing to a next-day forecast |
*Direction: lower is better for MAE, RMSE and bias magnitude; higher is better for skill and coverage.*

| Triple-dip La Nina, unorthodox circulation and unusual spin in air quality of India, PubMed 38367732, 2024 [20] | India, winter 2022-23 | Observation plus chemistry transport model | PM2.5 deviated by up to about ±30% from earlier years, with worse air in south-west India and cleaner air in the north, traced to large-scale wind patterns | A caution against reading a single winter's skill as a property of the model |

Seasonal-mean severity in northern India is genuinely predictable a season ahead, at r² around 0.6 to 0.7, through large-scale ocean state and western disturbances. That is a different quantity from a next-day forecast and it does not rescue the day-to-day problem. If a seasonal prior is ever wanted, it belongs as a level adjustment on top of the daily model, not as a daily feature.

---

## 11. Discussion

Three findings carry the weight of this record.

The first is that the neighbourhood is already in the forecast. A site's previous daily mean and CAMS at its coordinates carry what its neighbours did, so a transport kernel over other stations counts the same information twice. That is why the kernel was rejected, and it is also why the box model's inflow term works where the kernel fails: the box does not copy neighbours, it pulls a regional background into one site at the rate the box flushes, which is a different construction and a different quantity.

The second is that where weather sits in the model matters more than whether weather is in it. The same six variables, added as corrections on the blend, produce no gain in any configuration. Placed inside the ventilation term, where they multiply yesterday's concentration as a loss factor, they are part of a construction that beats both baselines on a dense network. That result is the reason the box model is kept at all, and it is the most useful thing this project learned about model structure.

The third is that north India fails for a reason outside the model. The box model's retention coefficient comes out at 4.05 there, which is not physical. The apportionment literature says secondary aerosol and biomass burning together are about half the winter mass, and neither is observable from a station reading and a global model. The operational system that reaches 80% AQI accuracy in the same region does so with a gridded emission inventory and WRF-Chem. Our 2% is what a two-input model can do against that. Adding monitors does not close it either: the correlation between skill and coverage is negative in north India.

The comparator result is the one piece of new usable information. The gap between two models predicts the blend's own error, monotonically across ten deciles, with a correlation of 0.67 and a spread of about seven times. It is not a better forecast. It is a warning attached to the existing one, and it is now published beside it without changing the baseline.

---

## 12. Limitations

The largest limitation is that this paper does not score the regional model. Every number here belongs to the repository baseline. The site is being split so that the baseline serves every city outside north India and the regional model serves north India, so the paper describes what most readers will see and leaves one region unmeasured. The regional model's accuracy is an open question rather than a settled one.

The coverage limit is the second. No station in this data holds five continuous years. India's longest continuous run is 80 to 274 days over a 4.2-year span, and the United States set runs 6 to 1,246 days over 3.4 to 3.9 years. Any seasonal claim stronger than the year-blocked tests in section 6.5 would be built on gaps.

The measurement frame is the third. Every number here is against the aqi.in daily series, which runs 159 NAQI above the CPCB bulletin on average and carries days above 500. These are statements about tracking a station app, not about absolute pollution, and they should not be compared with a figure computed in an official frame.

The fourth is that the confidence rule costs seven cities their confidence. Three of them, S08, U05 and U07, clear the tercile ratio and fail only on correlation, so they carry some usable signal and still publish nothing. The rule is deliberately strict, and the cost is that a reader in one of those cities gets the forecast with no warning attached to it.

The fifth is that the box model's coefficients are not interpretable outside the dense network. A retention coefficient of 4.05 in north India is a sign that the fit is compensating for something the physics does not contain, and no physical reading should be attached to the fitted values there.

The sixth is that the confidence signal is validated only where the weather files are complete, 59,982 of the 69,831 site-days. Its per-city spread is wide, with tercile ratios from 0.26 to 6.79, so the confidence a given city gets is only as good as that city's own history allows, and seven of the 73 cities publish no confidence at all.

The seventh is that the v0.1.0 baseline is scored on every available site-day, while the rolling series in section 7 is scored only on out-of-sample months. The two pooled figures, 3.75 and 3.89, answer different questions and should not be read as a discrepancy. The baseline figures say how v0.1.0 performs on all the data it has; the rolling series says how it performs on months it was not fitted on.

---

## 13. Data, code, provenance and licences

| What | Where |
| --- | --- |
| The transport, box, ceiling, weight and season tests | `transport_data.pkl` (78 sites), `box_model2.py`, `ceiling.py`, `wscan.py`, `season.py` |
| The monthly series and the expanding window | `generic/monthly_skill.csv`, `wscan.py` |
| The frozen baseline | `baseline_v0_1.py`, `baseline/v0.1.json`, `data/scored_dataset.csv`, `reproduce_v0_1.py` |
| The confidence signal | `conf_signal.py`, `generic/confidence_by_city.csv`, decisions D-024 and D-025 in `DECISIONS.md` |
| The active-fire test | VIIRS active fire (NASA FIRMS), one 50 km radius, region-blind; decision D-023 in `DECISIONS.md` |
| The open-data retrain | Open-data retrain study, delivered 15 December 2026 |
| The source check | aqi.in dashboard against CPCB bulletin PDFs, 29-day comparison, delivered 15 December 2026 |
| The coverage numbers | Per-site longest-run audit on `transport_data.pkl` |
| The weather block table | `wxblock.py`, `/tmp/wxblock.json` |
| Weather inputs | `data/wx/*.json`, Open-Meteo archive for boundary layer height, precipitation, shortwave, temperature, dewpoint, relative humidity and 10 m wind. Six United States files were first pulled at the wrong coordinates and refetched on 15 December 2026. Every file is checked against the station table by latitude and longitude before use |

Licences, as recorded: Open-Meteo data is CC BY 4.0 under open-meteo.com/en/license [26]. EPA AQS data is public domain [27]. data.gov.in's GODL is the gazette of 10 February 2017 [28]. OpenAQ's terms are at docs.openaq.org/about/terms and require upstream compliance without giving assurance of their own [29]. GHSL and TROPOMI are Copernicus products, free to reuse with attribution [21][23]. WorldCover and EDGAR are CC BY 4.0 [22][24]. NASA FIRMS is open NASA data [25].

The repository ships code and a rebuild path, not redistributed readings. That distinction is what keeps the licence position clean: a cached archive of station readings is what the terms forbid, and it was removed. It becomes live again the moment derived datasets or generated figures from Indian station data are published.

Status: production was unchanged throughout. Everything in this paper is offline scoring of the repository baseline and of candidates scored against it.

---

## 14. References

1. US Environmental Protection Agency. Guidelines for Developing an Air Quality (Ozone and PM2.5) Forecasting Program. EPA-456/R-03-002. airnow.gov
2. Ventilation coefficient and boundary layer height over Hyderabad. Cogent Environmental Science, 2015. doi 10.1080/23311843.2015.1125284
3. Regression of ventilation coefficient, semi-arid Indo-Gangetic Plain. Mausam, 2022. doi 10.54302/mausam.v73i3.5933
4. Boundary layer height and PM2.5 from AOD, Beijing. Atmosphere 8(6):104, 2017
5. Vertical meteorological factors, Bangkok. Atmosphere 14(3):589, 2023
6. WRF with a BP neural network, Yangtze River Delta. AAQR, 2019. doi 10.4209/aaqr.2019.05.0275
7. WRF-Chem with MODIS AOD assimilation, Delhi burning season. UCAR OpenSky PDF
8. Boundary layer height, ventilation and inversions against PM2.5, Sao Paulo. Atmospheric Pollution Research, 2024. doi 10.1016/j.apr.2024.102179
9. TERI. Source Apportionment of PM2.5 and PM10 of Delhi NCR. teriin.org, CMB-8.2
10. Sharma et al. Source Apportionment of PM2.5 in Delhi using PMF. Bulletin of Environmental Contamination and Toxicology, 2016. npl.csircentral.net/2356
11. Decision Support System version 1.0 (DSS v1.0) for air quality management in Delhi, India. Geoscientific Model Development, 2024. gmd.copernicus.org/articles/17/2617/2024
12. Validating spatio-temporal environmental machine learning models: Simpson's paradox and data splits. Environmental Research Communications, 2024. doi 10.1088/2515-7620/ad2e44
13. XGBoost PM2.5 from satellite AOD, northeastern United States. PMC7591135
14. Random forest PM2.5, 157 stations in northern China. Environmental Research Letters. doi 10.1088/1748-9326/aea2af
15. AI and explainable AI in air-quality analysis: six pitfalls. 2026. doi 10.1093/inteam/vjaf189
16. Temporal validation practices in PM10 and air quality machine learning forecasting: systematic audit 2000 to 2026. OSF preprint. doi 10.17605/osf.io/53jt2. Provisional, not peer reviewed
17. Seasonal predictability of winter PM2.5 severity in India through a pollution-extratropical storm connection. Science Advances, 2026. doi 10.1126/sciadv.aee4549
18. Seasonal prediction of Indian wintertime aerosol pollution using the ocean memory effect. Science Advances, 2019. doi 10.1126/sciadv.aav4157
19. CEEW. Analysis of El Nino, La Nina and neutral winters, RONI classification, ERA5 and IMD data, 1979-80 to 2024-25. ceew.in
20. Triple-dip La Nina, unorthodox circulation and unusual spin in air quality of India. PubMed 38367732, 2024
21. GHSL Data Package 2023. human-settlement.emergency.copernicus.eu/documents/GHSL_Data_Package_2023.pdf
22. ESA WorldCover. esa-worldcover.org
23. TROPOMI NO2 at 3.5 x 5.5 km daily. essd.copernicus.org/articles/17/3329/2025/
24. EDGAR v8.1 air pollutants at 0.1 degree, CC BY 4.0. edgar.jrc.ec.europa.eu/emissions_data_and_maps
25. NASA FIRMS active fire. 375 m, daily, global
26. Open-Meteo licence, CC BY 4.0. open-meteo.com/en/license
27. US EPA Air Quality System (AQS). Public domain
28. data.gov.in, Government Open Data Licence (GODL). Gazette of 10 February 2017
29. OpenAQ terms of use. docs.openaq.org/about/terms
