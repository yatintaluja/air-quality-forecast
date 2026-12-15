---
id: model-digest
type: digest
version: v11
revision_date: 2026-12-15
status: canonical
canonical_copy: MODEL_DIGEST.md
revision_note: v11 removes three stale lines that contradicted later sections and adds the concentration-loss and routing-reconstruction rows. v10 corrects the model identity - production is prod-3.1, the 0.90/0.10 blend is a repository baseline that never shipped. v9 reconciles two rows that had gone stale against completed work (terrain, weather block) and adds the frozen v0.1 baseline
supersedes: [v1, v2, v3, v4, v5, v6, v7, v8, v9, v10]
model_version_scored: v0.1.0 (baseline, frozen) - sections 1 rows 1/8/9/10 and the baseline table
wip_version: v0.2.0 (research, not shipped) - sections 1 rows 2-7, 2-5, 6-8
audience: internal. Not written for publication.
---

# Model work: every test run, with numbers

Metric: mean absolute error (MAE) in ug/m3, daily mean PM2.5, next-day forecast, unless a row says RMSE.
Baselines: persistence = same as yesterday; repository blend (v0.1.0, never shipped) = 0.90 x persistence + 0.10 x CAMS.
Sets: sparse = 24 stations (8 north India, 16 US, 2022-09 to 2026-11); dense = 49-54 NY-area stations (2023-01 to 2026-05); weather-complete subset = 73 sites / 59,982 site-days.
MODELS: two different models, and this document is about the second one.
  PRODUCTION (what runs today, map and walk alerts): 0.7 x yesterday + 0.3 x upwind + 0.2 x momentum. Pinned as prod-3.1.
  REPOSITORY BASELINE (this document, pinned as v0.1.0): 0.90 x yesterday + 0.10 x CAMS. Scored and documented here; NEVER SHIPPED.
Nothing below describes the production model. Migrating production to the repository baseline is a future change nobody has authorised.

Status: the production model is unchanged throughout. Everything below is offline scoring of repository candidates.

Two pooled skill figures appear in this document and both are correct because they are on different sets: +4.3% pooled is the generic package on the sparse 24-station set (21,415 site-days, row 8), and +7.2% pooled is the v0.1 baseline on the weather-complete 73-site set (69,831 site-days). Every figure below names its set.

Where a stated percentage and its two MAEs differ by a rounding step, the MAEs are primary.

## 1. Scored tests

| # | Term / change | Measured against | Sparse: persist -> model | Dense: persist -> model | Verdict | One-line reason |
|---|---|---|---|---|---|---|
| 1 | Neighbour transport term (undamped, kernel exp(-d/75 km)) | persistence, repository blend, region mean | 5.70 -> 5.46 repository blend (+4.3%); transport +4.5%; region mean +4.5% | 3.30 -> repository blend +9.4%; transport +6.1%; region mean +6.1% | REJECTED | No better than the plain blend, and worse than it in the dense network; three US sites with neighbours lost 4.1-4.8% |
| 2 | Terrain-damped transport (elevation difference as ridge proxy, land/sea mask) | same | terrain damping factor D=exp(-dh/scale), scale 200/500/1000 m: MAE identical to undamped at 4 decimal places in every case | not applicable (dense NY is flat, one weather point) | NO-OP ON THIS NETWORK | 28 station pairs within 300 km, elevation difference max 103 m, median 18 m. There is no barrier for the term to damp, so it cannot earn a place here; this says nothing about a network with real ridges |
| 3 | Weather block as linear corrections on the blend: log BLH, precipitation, shortwave, RH, dewpoint depression, wind. Each alone, all six, and drop-one, all fitted year-blocked | repository blend | alone: best term RH +0.5%, wind -1.8%; all six 16.99 vs 16.87 baseline | alone: BLH +0.6%, wind -1.6%; all six 2.74 vs 2.67 baseline | NO GAIN | Nothing beats the blend in any configuration. BLH is the most informative of the six (dropping it costs 4.5% in dense, 0.4% in US), wind the least. The box model's edge comes from the multiplicative ventilation structure, not from weather as extra regressors |
| 4 | Box model: C(t+1) = a*C(t)*exp(-86400*(Vd/H + u/L)) + E*(500/H) + d*(u/L)*Cin*86400 | persistence, repository blend | India 16.50 -> 16.18 repository blend, box 19.31 (-17.0%); US 3.02 -> 2.79 repository blend, box 2.82 (+6.7%) | 3.38 -> 3.07 repository blend; box 2.64 (+22.0%) | KEPT AS COMPARATOR, not published as the model | Wins clearly on the dense network, ties on sparse US, loses in north India; coefficients not physical there (a=4.05) |
| 4a | Box, a fixed at 1 (pure physics, no free retention) | persistence, shipped | India 20.52 (-24.4%), US 3.08 (-2.0%) | dense 2.82 (+16.6%) | Physics alone still beats the blend on dense | The dense win does not depend on the free coefficient |
| 4b | Box ablation: drop advection term (RMSE) | box with all terms | US 6.42 vs 4.91; dense 6.54 vs 5.34; India 87.32 vs 85.57 | | Advection carries the box | Removing the inflow term hurts most everywhere |
| 4c | Box ablation: drop emission term (RMSE) | box with all terms | US 5.14 vs 4.91; dense 5.38 vs 5.34; India 86.35 vs 85.57 | | Emission term adds almost nothing | The (500/H) scaling is not doing work once persistence is in the model |
| 5 | Seasonality, monthly offsets and 2-harmonic day-of-year, per station, year-blocked | repository blend | India 16.51 -> 16.53; US 2.64 -> 2.66 | dense 2.65 -> 2.66 | REJECTED | Every year-blocked number is worse; harmonics unstable on the Indian series (6023). Random 70/30 split gives no gain either |
| 6 | Comparator: does |box - blend| predict error? | per site-day, deciles of disagreement | bottom decile 2.11 (blend) vs top decile 14.70 | same pattern, 2.11 -> 15.51 | HOLDS | Pearson r = 0.67, monotone across all ten deciles (7x spread) |
| 7 | Network ceiling: skill vs monitor density | per-site skill vs persistence | pooled 73 sites: r(skill, monitors within 100 km) = +0.62; r(skill, within 300 km) = +0.66; r(skill, distance to nearest) = -0.21 | within dense-ny: r(n100) = +0.29, r(nearest) = -0.45 | MIXED, region-dependent | Tracks coverage in the US (r(n100)=+0.51, r(neighbourhood coverage)=+0.65) but not in north India (n=8, r=-0.32, skill still ~2% with 8 stations inside 200 km) |
| 8 | Generic vs regional weight | persistence, per-site optimum | one global w=0.90 gives +4.3%; north India +2.0%, US +7.5%; best single site S05 -3.3% | not applicable | GENERIC KEPT AS DIRECTION | One global weight is a compromise: US alone would pick 0.80 (+10.4%), India alone 0.90 |
| 9 | Open-data retrain (drop paid/private inputs, rebuild on open sources) | shipped model | all open-data variants scored worse or equal | | DO NOT SWITCH | Rebuilt model did not beat the shipped one on any set |
| 10 | Source check: aqi.in vs CPCB official bulletin | CPCB NAQI | aqi.in runs +159 NAQI above the bulletin (mean, 29 days); its daily series has 8 days >500, max 690 | | AQI.IN SERIES NOT USABLE AS A US-AQI OF A DAILY MEAN | Not an official-scale number; do not repeat its "official" label |
| 11 | Box model with concentration-dependent ventilation loss, gamma fitted (the over-ventilation hypothesis) | persistence, v0.1 | gamma chosen 0.0 in every fold; north-india box 18.935 vs v0.1 16.868 | gamma 0.0 in every fold; dense box 2.386 vs v0.1 2.673 | REJECTED BY THE FIT | The concentration term never earns its place, so retention does not come back near one and the inflated a was not compensating for over-ventilation. Holdout: held-out north-india -12.78%, held-out dense -29.84% vs v0.1 |
| 12 | Routing reconstruction: regional prod-3.1 vs generic v0.1 on the same rows | persistence | north-india 16.499 persist / 16.176 generic / 18.802 regional - generic wins by 13.97% | US 2.982 / 2.759 / 24.977; dense 3.302 / 2.991 / 3.740 | NOT DECISIVE, and its out-of-region numbers are not a model result | The reconstruction is not production: momentum was zeroed and the k+100 fallback drives the US figure, so out-of-region it measures the fallback, not the model |

## 2. Rolling series and out-of-sample weight

Month-by-month, model error vs persistence, out-of-sample (weight refit on years before each test year): file `generic/monthly_skill.csv`, 112 region-month rows, columns region, month, n, mae_persist, mae_blend_fixed090, mae_blend_expand_maeopt, skill_expand_pct, worse_than_persistence.

| Region | persist | blend fixed 0.90 | blend expanding | months worse than persistence |
|---|---|---|---|---|
| north-india | 16.82 | 16.51 | 16.58 | 8 of 22 region-months worse; worst 2025-09 -15.9%, 2025-08 -14.3%, 2026-01 -8.4% |
| united-states | 2.87 | 2.66 | 2.58 | 1 of 24 region-months worse |
| dense-ny | 2.97 | 2.67 | 2.62 | 1 of 24 worse (2024-09 -6.4%) |
| all | 4.20 | 3.91 | 3.89 | 18 of 112 rows flagged worse: 10 region rows (8 India, 1 US, 1 dense) plus 8 of the 42 ALL roll-up rows |

Fitted weight: in-sample MAE-optimal w = 0.85 pooled (India 0.925, US 0.78, dense 0.83). Using the shipped 0.90 costs 0.03 MAE pooled (3.944 vs 3.911), i.e. 0.8%. Expanding-window chosen w by year: 0.84, 0.82, 0.83, 0.84. Published number should be the expanding-window one (3.89); it is effectively identical to fixed 0.90, so nothing depends on the in-sample fit. Note: fitting w by least squares instead of MAE gives 0.21 in India, which is wrong and wrecks the MAE - use MAE.

### Frozen baseline v0.1.0

The repository baseline, pinned and frozen. This is NOT the production model; production is prod-3.1 (three-term blend, section 1 note). Numbers in `baseline/v0.1.json`, dataset in `data/scored_dataset.csv` (69,831 site-days, 73 sites, 2023-01-02 to 2026-02-01, sha256 214559b8...).
Reproduce with one command: `python3 reproduce_v0_1.py` (no network, no /tmp dependency; exits 0 on exact match).

**Reading the numbers.** Lower is better for every error score (MAE, RMSE, bias magnitude);
higher is better for skill, coverage and correlation. Skill is always a ratio against persistence,
because raw error is not comparable across regions.

*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Region | n | MAE | RMSE | persistence MAE | skill vs persistence |
|---|---|---|---|---|---|
| north-india | 4,305 | 16.1759 | 111.0950 | 16.4993 | +2.0% |
| united-states | 17,110 | 2.7585 | 5.1406 | 2.9822 | +7.5% |
| dense-ny | 48,416 | 2.9911 | 5.9067 | 3.3018 | +9.4% |
| all | 69,831 | 3.7469 | 28.1343 | 4.0371 | +7.2% |

Every later version states its delta against these numbers per region, and against persistence, which is the external reference.

## 3. Could not test, and why

| Item | Blocker | Numbers |
|---|---|---|
| Five-year seasonal claim (his floor) | No station has five continuous years in what we hold | India: longest continuous run 80-274 days over a 4.2-year span. US: 6-1,246 days over 3.4-3.9 years. Dense NY: median 515 days, max 1,185. Zero stations clear 1,826 days. US gap is our extract window (EPA AQS daily files exist for 2016+, verified); India gap may be source |
| CPCB licence position | No open licence found for CPCB direct | OpenAQ terms require upstream compliance and give no assurance; data.gov.in GODL covers NDSAP datasets (CPCB "Real time AQI" is published there, catalogue dated 2016, updated 2025) - needs checking whether a station-level series with history is under it |

Terrain-damped transport and the per-term weather table were both built after this table was first drafted. They are no longer in this list; see rows 2 and 3 of section 1. Nothing is left in this section that has since been completed.

## 4. Provenance

| Number | Source |
|---|---|
| Rows 1, 4-4c, 6-8 | `transport_data.pkl` (78 sites), `box_model2.py`, `ceiling.py`, `wscan.py`, `season.py` |
| Monthly series, expanding window | `generic/monthly_skill.csv`, `wscan.py` |
| Row 9 | open-data retrain study (delivered 15 Dec) |
| Row 10 | aqi.in dashboard vs CPCB bulletin PDFs, 29-day comparison (delivered 15 Dec) |
| Coverage numbers | per-site longest-run audit on `transport_data.pkl` |
| Weather block table | `wxblock.py`, `/tmp/wxblock.json` |
| Weather inputs | `data/wx/*.json` (Open-Meteo archive, boundary layer height, precipitation, shortwave, temperature, dewpoint, RH, 10 m wind). Six US files were first pulled at wrong coordinates and refetched 15 Dec; every file is now checked against the station table by latitude/longitude before use |
| Licences | open-meteo.com/en/license (CC BY 4.0), EPA AQS (public domain), data.gov.in GODL gazette 10 Feb 2017, OpenAQ docs.openaq.org/about/terms |

Genuinely provisional, and this is the complete list: the Delhi NCR result (five city aggregates, not a station network), the holdout's row-weighting approximation, Beijing and Seoul (blocked, no data), and all five-year seasonal statements (coverage fails). Rows 2 and 3 are measured and are not provisional.

## 5. Static data: usable at station level, and does it earn a place

Test applied to every row: static variables barely change day to day, so they set the level of a city rather than the movement of it, and that level is already absorbed by the city's own recent history in persistence. A variable only earns a place if it varies daily, or if it can be reduced to a barrier or flow modifier between two stations (his placement decision).

*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Dataset | Public data at station level or within a few km? | Adds skill on top of yesterday's reading? | Reduces to barrier / flow modifier? | Note |
|---|---|---|---|---|
| Terrain (elevation) | Yes. Copernicus DEM 30 m global; station elevations already pulled and used | No as a daily feature (static). Measured: weather block as regressors gave no gain | Yes, and it is the cleanest case: elevation difference between stations. Measured: 28 pairs within 300 km, max difference 103 m, median 18 m, so it is a no-op on this network | Only static input that survives the placement test |
| Forest cover | Yes. ESA WorldCover, 10 m, annual (2020, 2021) | No. Static, and absorbed by the site's own history | No. Canopy roughness affects deposition and dispersion in principle, but there is no station-level product that turns it into a barrier between two monitors, and approximating it would be invention | Stop here |
| Construction activity | No. Permits are municipal, not geocoded, not published as a time series at global scale | Cannot be tested | No | Stop here |
| Public transport | No station-level ridership series globally. GTFS gives supply, not activity, and only where an agency publishes it | Cannot be tested | No | Stop here |
| Agriculture / residue burning | Yes, for burning: VIIRS active fire, 375 m, daily, global (NASA FIRMS) | TESTED AND CLOSED: as a correction on the repository blend it is a null in all three regions (-0.02% north-india, -0.06% US, +0.06% dense), with real coverage (48.5% / 53.2% / 47.0% of station-days). It is an emission input, not a barrier | No, it is an emission term | Would have to be written region-blind (fire radiative power within X km of the station, any region) to satisfy the no-region-feature rule. Fire is one contributor in the post-monsoon period, but the project's own record shows fire counts at their lowest since 2020 while concentrations stayed poor, so fire is not established as the driver. It remains the only daily-varying candidate worth testing |
| Urban extent | Yes. GHSL built-up surface, 100 m and 10 m, epochs every 5 years (EU-JRC, Copernicus) | No. Static, absorbed | Partly in principle (roughness, heat island) but not reducible to a station-pair modifier | Stop here |
| Population density | Yes. GHSL population, 100 m / 1 km, 5-year epochs (EU-JRC) | No. Static, absorbed. Also the weakest proxy for emissions per person | No | Stop here |
| Vehicle counts | No. Only sparse manual counts, city by city, no consistent global series | Cannot be tested | No | Stop here |

One-line conclusion: of the eight, only elevation difference and a land/sea mask reduce to a barrier or flow modifier between stations, and elevation is measured to be a no-op on this network. Of the daily-varying candidates, only active fire is worth a test, and it is an emission input rather than a geographic one.

Sources for the datasets named above: GHSL Data Package 2023 (human-settlement.emergency.copernicus.eu/documents/GHSL_Data_Package_2023.pdf), ESA WorldCover (esa-worldcover.org), TROPOMI NO2 at 3.5 x 5.5 km daily (essd.copernicus.org/articles/17/3329/2025/), EDGAR v8.1 air pollutants at 0.1 deg, CC BY 4.0 (edgar.jrc.ec.europa.eu/emissions_data_and_maps), NASA FIRMS active fire. Licences: GHSL and TROPOMI are Copernicus products (free reuse, attribution); WorldCover and EDGAR are CC BY 4.0; FIRMS is open NASA data.

## 6. Literature, part 1: baselines, and what counts as skill

Scope of part 1: the persistence/climatology baseline question, and the boundary layer / ventilation literature. Part 2 (transport and source apportionment, seasonal and ENSO predictability, ML papers with large claimed gains) is not written yet. Every entry below was read in this project; where only the abstract was read, it says so.

*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Source | Region, timescale | Method | Reported skill | Baseline stated? | Maps to our results as |
|---|---|---|---|---|---|
| US EPA, Guidelines for Developing an Air Quality (Ozone and PM2.5) Forecasting Program, EPA-456/R-03-002 (airnow.gov) | US, next-day operational | Guidance document | States that persistence is "perhaps the easiest and quickest of all air quality forecasting techniques, yet its accuracy is the poorest", that it should be used "as a reference (or baseline) against which to compare forecasts generated from other methods", that it "does not correctly predict the beginning or end of an episode", and that a site needs at least four years of data to characterise it | Yes - persistence is the named baseline | Confirms our framing. Also confirms our failure mode: our months worse than persistence are the episode-onset months (Sep, Jan), which is exactly where the guidance says persistence breaks |
| Ventilation coefficient and BLH over Hyderabad (Cogent Environmental Science, 2015, doi 10.1080/23311843.2015.1125284) | India, 2009-2011, seasonal | LIDAR vs GPS-RO boundary layer heights, VC = BLH x wind | R2 0.51 between LIDAR and GPS-RO BLH, 0.68 for VC; low BLH and low wind coincide with high black carbon | No forecast, no baseline | Supports the ventilation term's physical form, and warns that reanalysis BLH carries real error - consistent with the box model's fitted retention coefficient going non-physical in north India |
| Regression of ventilation coefficient, semi-arid Indo-Gangetic Plain (Mausam, 2022, doi 10.54302/mausam.v73i3.5933) | India, IGP, diurnal/seasonal | Forward selection over 9 predictors | Wind speed, RH, temperature and CO are the influential variables for VC; VC = H x V | No | Same functional form we use; says wind and humidity carry the signal, which is what our drop-one test found for BLH |
| Boundary layer height and PM2.5 from AOD, Beijing (Atmosphere 8(6):104, 2017) | Beijing, 2014-2015 | Stepwise regression, stable vs convective BLH | R2 0.50 to 0.68 (stable), 0.65 to 0.70 (convective) when BLH added | No forecast baseline (it is an AOD-to-PM2.5 regression, not a forecast) | Untested by us: we never separated stable from convective BLH. Candidate refinement |
| Vertical meteorological factors, Bangkok (Atmosphere 14(3):589, 2023) | Bangkok, 1-7 day | MLR vs MLP on met at 5 heights | r 0.69-0.86 (MLR), 0.64-0.82 (MLP) at 1-3 days | No persistence baseline reported | Cannot be compared with our numbers. This is the common case, not the exception |
| WRF + BP neural network, Yangtze River Delta (AAQR 2019, doi 10.4209/aaqr.2019.05.0275) | East China, 25 cities, 72 h | WRF met drivers + BP net | Index of agreement 74-77%, RMSE 15.2-33.0 ug/m3; heavy-haze-specific model improves RMSE 44.1% | No persistence baseline | Their RMSE range brackets our north India numbers, but with no baseline it says nothing about skill over persistence |
| WRF-Chem with MODIS AOD assimilation, Delhi burning season (UCAR OpenSky PDF) | Delhi, Oct-Nov 2017, 72 h | Chemical data assimilation | Mean bias reduced 70-86%, RMSE reduced 20-36%; aerosol-radiation feedback contributes ~21-25% of the bias reduction | Yes, against its own unassimilated run, not against persistence | Confirms the mechanism our box model encodes (shallower BLH concentrates the same emissions) and shows the value of an emission constraint we do not have |
*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Sao Paulo BLH, VC, inversions, AOD vs PM2.5 (Atmospheric Pollution Research, 2024, doi 10.1016/j.apr.2024.102179) | Sao Paulo, long term | Observational analysis | Abstract only read; no forecast skill reported | No | Identified, not yet read in full |

One-line conclusion from part 1: the operational literature treats persistence as the reference baseline (EPA says so explicitly), while most published PM2.5 forecasting papers report fit statistics or RMSE with no persistence baseline at all, which makes their numbers incomparable with ours. Our decision to report skill against persistence, and to report the months where we lose to it, is the stricter standard, not the looser one.

## 7. Literature, part 2: source apportionment, transport, and ML validation splits

| Source | Region, timescale | Method | Reported result | Maps to our results as |
|---|---|---|---|---|
| TERI, Source Apportionment of PM2.5 and PM10 of Delhi NCR (teriin.org, CMB-8.2, samples 2016/17) | Delhi NCR, summer and winter | Chemical mass balance receptor model on 24 h filter samples | Winter PM2.5: vehicles 22 +/- 4%, dust and construction 15 +/- 7%, biomass burning 22 +/- 4%, industry 12 +/- 7%, secondary 26 +/- 7%. Summer: dust 31-34%, biomass 15%. The authors note the October burning period was outside their sampling window, so agricultural burning is understated | The day-to-day movement in north India is dominated by terms we do not observe: secondary aerosol and biomass burning together are about half the mass in winter. This is the emission gap the box model hit |
| Sharma et al., Source Apportionment of PM2.5 in Delhi using PMF (Bull Environ Contam Toxicol, 2016, doi via npl.csircentral.net/2356) | Delhi, Jan 2013 - Dec 2014 | Positive matrix factorization | Annual mean PM2.5 122 +/- 94 ug/m3. Secondary aerosols 21.3%, soil dust 20.5%, vehicles 19.7%, biomass burning 14.3%, fossil fuel 13.7%, industry 6.2%, sea salt 4.3% | Same conclusion with an independent method: no single observable source dominates, and the largest single term is secondary formation, which is chemistry, not transport |
| GMD, Decision Support System v1.0 for air quality management in Delhi (gmd.copernicus.org/articles/17/2617/2024) | Delhi, post-monsoon and winter 2021-22 | WRF-Chem with tagged tracers and a full emission inventory | Delhi's own sources 34.4% (post-monsoon) / 33.4% (winter), NCR districts 33% / 40.2%, biomass burning 7.3% / 0.1%, other regions 27.3% / 26.4%; during peak events the dominant source reaches 65-69%; daily biomass contribution up to 37% in the first week of November. AQI forecast accuracy up to 80% with a false alarm ratio near 20% for days 1-5, best when AQI is above 300 | This is the achievable ceiling with an emission inventory and a chemistry transport model. Our inputs are a monitor reading plus CAMS, with no inventory. The gap between their 80% and our 2% skill in the same region is the value of the data we do not have |
| Validating spatio-temporal environmental ML: Simpson's paradox and data splits (Environmental Research Communications, 2024, doi 10.1088/2515-7620/ad2e44) | Methodological, air quality example | Split design | A model whose true r2 is 0.09 can appear to reach 0.73 by failing to account for Simpson's paradox, and 0.82 with an improper split | Direct support for our choice of year-blocked and expanding-window evaluation, and for treating published r2 values with suspicion |
| XGBoost PM2.5 from satellite AOD, northeastern USA (PMC7591135) | 13 US states, 2000-2015, daily 1 km | XGBoost with spatial vs random cross-validation | RMSE 2.10 random CV, 2.63 site-wise CV, 3.12 spatial CV; r2 0.87 / 0.79 / 0.70 | Quantifies how much a random split inflates skill. Our dense-network numbers are in the same range as their spatial CV, not their random CV |
| Random forest PM2.5, 157 stations in northern China (Environmental Research Letters, doi 10.1088/1748-9326/aea2af) | Northern China, daily | RF under random, spatial and temporal CV | Spatial CV r2 0.85 vs temporal CV 0.37, with opposing optimal hyperparameters; a diagnostic model built from date and coordinates alone, with no physical predictors, reached spatial CV r2 0.95 | The strongest single warning in the set: a model can score well by learning where and when it is, not what the air is doing. Our region-blind requirement is the right response |
| AI and explainable AI in air-quality analysis: six pitfalls (2026, doi 10.1093/inteam/vjaf189) | Methodological | Review of pitfalls | Random CV distributes correlated observations across train and test and produces inflated metrics | Confirms the same point independently |
*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Temporal validation practices in PM10 and air quality ML forecasting: systematic audit 2000-2026 (OSF preprint, doi 10.17605/osf.io/53jt2) | Audit of 2,425 papers | Systematic review | 26:1 ratio between multi-step forecasting claims and rigorous temporal validation; 0% of audited studies used rolling-origin validation with train-only preprocessing. PROVISIONAL: preprint, not peer reviewed | If it holds, most published forecasting skill claims are not out-of-sample in any operational sense, which is why we report against persistence with a year-blocked split |

One-line conclusion from part 2: the source apportionment literature says the north India mass is dominated by secondary aerosol and biomass burning, neither observable from our inputs, and the one operational system that scores well there (80% AQI accuracy) does so with a full emission inventory and a chemistry transport model. The ML validation literature says published r2 values are routinely inflated by 0.1 to 0.7 depending on split design, which is why our numbers are quoted against persistence under a year-blocked split and nothing else.

Still missing from the review: ENSO and seasonal predictability. That is the one named topic not yet covered.

## 8. Literature, part 3: ENSO and seasonal predictability

*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Source | Region, timescale | Method | Reported skill | Maps to our results as |
|---|---|---|---|---|
| Seasonal predictability of winter PM2.5 severity in India through a pollution-extratropical storm connection (Science Advances, 2026, doi 10.1126/sciadv.aee4549) | Northern India, one season ahead, winters 2015-2024 | Western disturbance tracking plus multiple linear regression on preceding autumn SST anomalies | About 70% of interannual winter PM2.5 variation is explained by western disturbances through ventilation and wet removal; 74% (northern India) and 69% (New Delhi) of detrended interannual variability is explained by WD precipitation; drier winters run about 30 ug/m3 (20%) higher. Seasonal MLR predicts winter PM2.5 a season ahead with r2 = 0.69 (10-fold CV r2 = 0.63) and WD precipitation r2 = 0.52 (CV 0.45); RMSE 5.9 ug/m3 against an interannual SD of 11.3; hit rate 83% for above-normal winters, false alarm ratio 0 | This is predictability of the seasonal mean level, not of day-to-day movement, and it is the cleanest statement of the distinction we work with. It also names the mechanism behind our worst months: dry winters with few strong western disturbances are exactly when persistence and our model both fail |
| Seasonal prediction of Indian wintertime aerosol pollution using the ocean memory effect (Science Advances, 2019, doi 10.1126/sciadv.aav4157) | Northern India, seasonal | El Nino SST plus Antarctic Oscillation | Interannual variability of winter aerosol pollution regulated mainly by a combination of El Nino and the AAO | Same conclusion by an earlier route: the predictable signal is seasonal-mean, driven by large-scale ocean state |
| CEEW analysis of El Nino, La Nina and neutral winters, RONI classification, ERA5 and IMD data, 1979-80 to 2024-25 (ceew.in blog) | Indo-Gangetic Plain, January, 15 El Nino / 18 La Nina / 12 neutral winters | Composite difference of meteorological drivers | An El Nino January runs 3-6% lower wind speed, boundary layer height 1-6% lower, rainfall 8-51% lower than neutral depending on state, and 5-19 more hours below 10 C | Quantifies how much of the winter level is set a season ahead by a large-scale mode. The magnitudes are small per day, which is consistent with our finding that weather terms add nothing to a next-day forecast |
*Direction: lower is better for error scores; higher is better for skill, coverage and correlation.*

| Triple-dip La Nina, unorthodox circulation and unusual spin in air quality of India (PubMed 38367732, 2024) | India, winter 2022-23 | Observation plus chemistry transport model | PM2.5 deviated by up to about +/-30% from earlier years, with worse air in south-west India and cleaner air in the north, traced to large-scale wind patterns | A caution against reading a single winter's skill as a property of the model |

One-line conclusion from part 3: seasonal-mean severity in northern India is genuinely predictable a season ahead (r2 around 0.6 to 0.7) through large-scale ocean state and western disturbances, but that is a different quantity from a next-day forecast. It does not rescue the day-to-day problem, and the mechanism it names - dry winters with weak western disturbances - is exactly where our model loses to persistence. If a seasonal prior is ever wanted, it belongs as a level adjustment on top of the daily model, not as a daily feature.
