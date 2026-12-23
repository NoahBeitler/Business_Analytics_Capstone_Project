# Project Plan: Airline Schedule Reliability and Flight Delay Prediction

**Owner:** Nadav (project lead) · **Last updated:** 2026-12-22

This is the single summary of what we are building, with what data, and how. Who does each task is in [docs/TODO.md](docs/TODO.md); dates are in [section 5](#5-steps); the Git workflow is in [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 1. Objective

**Business question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Client:** A U.S. travel agency that books flights for its customers. (Changed on 2026-11-11 from an airline's scheduling department, by team decision.) The agency's customers benefit through the agency: fewer missed connections and disrupted trips.

**What "success" looks like:**
- A travel agent can open the dashboard and quickly see which airlines, airports, routes, times of day, and months have the worst delay and cancellation rates.
- The model ranks scheduled flights by their risk of arriving late better than a simple baseline (higher ROC AUC than guessing), so an agent can compare the flights a customer is choosing between, and its coefficients can be explained in plain language.
- We turn the findings into concrete booking recommendations for agents and their customers (which airlines, airports, departure times, and months to prefer or avoid, and when to allow extra time for connections).

## 2. Deliverables

| # | Deliverable | Where it lives |
|---|-------------|----------------|
| 1 | **Dashboard website**: Check a flight (the model's risk for one flight, a safer hour, other airlines on the route, the route's bad months, cancellations and airports) and Travel tips (time of day, airlines, cancellations by month). Simplified from five pages on Dec 21 at the professor's request | `website/` |
| 2 | **Binary logistic regression model** predicting `LateArrival` (15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower) | `src/models/`, `notebooks/06_modeling.ipynb`, `models/` |
| 3 | Written report with code appendix | `reports/final_report.ipynb` |
| 4 | Final presentation and technical Q&A appendix | `reports/presentation/` |
| 5 | Individual updates (2–3 slides, about every two weeks) | `docs/individual_updates/<name>/` |

## 3. Data

| Item | Decision |
|------|----------|
| Source | U.S. Bureau of Transportation Statistics (BTS), **Reporting Carrier On-Time Performance** table: https://www.transtats.bts.gov/ONTIME/ |
| Period | **January 2023 – December 2025, all 36 months** |
| Airlines | All reporting carriers (`Reporting_Airline` is a predictor, so we keep all of them) |
| Expected size | Roughly 6.5–7 million flights per year, about 20 million rows in total. We keep only the columns we need and save as Parquet to keep memory manageable. |
| Reference tables | `data/reference/airports.csv`, `delay_cause_definitions.csv`, `weather_daily.csv` |

**Preserving the original data**
- The downloaded monthly files go into `data/raw/` exactly as downloaded and are **never edited, renamed, or overwritten**. All cleaning writes new files to `data/interim/` and `data/processed/`.
- We keep a small download log (file name, month, download date, row count) so anyone can check that all 36 months are present and unchanged.
- `data/raw/` and `data/interim/` are gitignored. Raw data is never committed; teammates re-download it with `src/data/download_bts.py`.

## 4. Methodology

### 4.1 Target variable
- `LateArrival` = 1 if the flight arrived late, else 0 (since Nov 23, 2026):
  - **Late if it arrived 15+ minutes late, OR 10%+ of its scheduled flight time late** (Kobi's definition). Either bar is enough, so the lower one counts: 6 minutes on a 1-hour flight, 12 on a 2-hour flight, and 15 minutes from 2.5 hours on.
  - Why: on a short hop a few minutes is a large share of the trip, so short flights are held to a proportional bar; no flight needs more than BTS's 15-minute standard to count as late. Kobi's 5-fold comparison (`reports/tables/five_fold_auc_summary.csv`) shows the model results are about the same under this rule, a fixed 15 minutes, and the Nov 18 rule. The rule is tested in `tests/test_models.py`.
  - Nov 18–23 the rule was 10% of the scheduled time, at least 10 minutes, 45 minutes from 7 hours, chosen by `python -m src.models.late_rule_search`: every rule shape (a share of the scheduled time, an optional minimum, and fixed minutes from 7 hours) is tested on 2023–2024. A stricter rule always looks more predictable, because big delays follow clearer patterns, so each shape's share is solved to call exactly as many flights late as BTS's 15 minutes; the shapes then differ only in which flights count as late, and the one the schedule predicts best (AUC within flight-length bands, so flight length itself gets no credit) is recommended. Its values go into `src/config.py`.
  - Earlier still: until Nov 11, BTS's `ArrDel15` (15+ minutes for every flight); Nov 11–18, 15 minutes or 7.7% of the scheduled time on flights of 3+ hours (final AUC 0.647 on 2025, 10% sample).
  - `ArrDelay` (minutes late) builds the outcome only; it is never a predictor.
- **Cancelled and diverted flights have no arrival delay**, so they are excluded from the model. They stay in the data for the dashboard's cancellation and diversion rates.

### 4.2 Predictors
Only information known when the schedule is planned. Chosen with evidence in `notebooks/03_eda.ipynb` (2023–2024 data only; see `reports/tables/eda/predictor_evidence.csv`).

| Predictor | Type | From BTS data or generated | Why |
|-----------|------|----------------------------|-----|
| `Reporting_Airline` | Categorical | BTS | late rate 15.6% (YX) to 32.1% (HA) |
| `Origin` | Categorical | BTS | strong spread between airports |
| `Dest` | Categorical | BTS | strong spread between airports |
| `Month` | Categorical (1–12) | BTS | 16.1% (Nov) to 31.6% (Jul) |
| `DayOfWeek` | Categorical (1 = Mon … 7 = Sun) | BTS | 19.8% (Tue) to 25.4% (Fri) |
| `DepHour` | Categorical (0–23) | generated from `CRSDepTime` | strongest link: 10.2% at 5:00 to 33.0% at 20:00 |
| `FlightLength` | Categorical (<1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+) | generated from `CRSElapsedTime` | its link with being late is not a straight line, so it enters as bands |

`Distance` is **not** a predictor: correlation 0.98 with scheduled flight time (a near-duplicate).

**Weather predictors (added Dec 8, 2026, team decision):** `OriginRain`, `OriginSnow`, `OriginGusts`, `DestRain`, `DestSnow`, `DestGusts`: rain, snow and wind gusts that day at the departure and arrival airports, in bands, from Open-Meteo's historical weather archive (`src/data/weather.py` → `data/reference/weather_daily.csv`; details in `docs/03_methodology.md`). They are the weather that really happened (like a perfect forecast), so the model is for checking a flight close to departure. BTS's `WeatherDelay` is still never used (it is filled in after the flight). The free archive allows ~128 airports a day, so it was downloaded over two days; all 362 airports have weather.

**Models (14):** one simple logistic regression for each of the 13 predictors (7 schedule + 6 weather), then one with all 13 combined (model 14).

**Subsets** (`python -m src.models.subset_search`): a model for every subset of 8 blocks (the 7 schedule predictors and the 6 weather predictors as one block; 255 models) on a 10% sample, each block's average AUC gain when added, and the leaders refitted on a separate 50% sample to confirm. **Associations** (`python -m src.models.explore`): Cramér's V between every pair of predictors (the qualitative version of a correlation matrix).

**Extra terms**: `ScheduledDepartures` (airport busyness: flights scheduled to leave the same airport in the same hour of the same day), `Route` entered as its past late rate (learned from the fitting years only), and the **20 interactions** between pairs of schedule predictors (e.g. `Month:DepHour`: the evening effect may differ by month). Each is screened on its own against the combined model; then, best first, each is added to the growing model and kept only if the likelihood-ratio test is significant and the 2024 AUC still rises by at least 0.002.

**Comparison model:** gradient-boosted trees on the final model's predictors, to show whether a more flexible method finds much more than the logistic regression. Logistic regression stays the main model because it can be explained.

All of this runs with `python -m src.models.run` (model class in `src/models/logit.py`).

**Leakage rule (never use as predictors):** actual departure/arrival times, actual delay minutes, `DepDel15`, taxi and wheels times, delay-cause minutes, cancellation and diversion fields. These describe what happened *after* the schedule was made.

### 4.3 Train / test split (time-based)
- **Fit:** 2023 flights (models 1–14, candidate tests, tree comparison). **Check:** 2024 flights (compare models, choose predictors and the threshold).
- **Final model:** refitted on all of 2023–2024. **Test:** 2025 flights, used only once, at the end.
- Only flights with an arrival result are used (cancelled and diverted flights have none).
- This mimics real use: learn from the past, predict the future.
- **5-fold cross-validation** (`python -m src.models.cross_validation`): models 1–14 are each fitted 5 times on 2023–2024, each time on 4/5 of the flights and scored on the remaining 1/5, so every flight is validated once; reported as the mean and standard deviation of the 5 validation AUCs and Brier scores. Two fold schemes: stratified random folds (the standard version) and 5 consecutive time blocks (each fold validated on a period the model did not see). 2025 is not used.

### 4.4 Model
- **Binary logistic regression**, plain maximum likelihood with full statistical output (one class, `src/models/logit.py`; matches statsmodels):
  - Dummy variables for qualitative predictors, with the most common category as the reference. Categories with fewer than 1,000 fitting flights share one "infrequent" dummy, which also scores categories first seen in 2025.
  - `ScheduledDepartures` per 10 departures; `Route` as its past late rate, per 10 percentage points (smoothed toward the average for routes with few flights, and cross-fitted so a flight's own outcome never feeds its own value).
  - Interactions `A:B`: one 0/1 column per combination of a level of A and a level of B with 1,000+ fitting flights; its odds ratio multiplies the two main effects for that combination.
- **Probability threshold** for "high risk": the one that maximizes **F0.5** on 2024 (team vote, Dec 8, 2026: precision counts twice as much as recall, because a false "late" warning is the worst mistake; before, best F1). The confusion matrix at this and other cut-offs: `python -m src.models.confusion`.
- **Baseline for comparison:** predict the training-set late-arrival rate for every flight.

### 4.5 Evaluation
- ROC AUC (main metric), precision, recall, F1, confusion matrix, and a calibration check (do predicted probabilities match actual rates?).
- Interpret the largest coefficients as odds ratios in plain language (e.g. "evening departures have X times the odds of arriving late").

### 4.6 Dashboard KPIs
- **Delay rate** = late arrivals (`LateArrival` = 1) ÷ completed flights
- **Average arrival delay** (minutes) for completed flights
- **Cancellation rate** = cancelled flights ÷ scheduled flights
- Broken down by airline, airport, route, hour of day, day of week, and month; delay causes from the BTS cause fields (dashboard only, never in the model).

## 5. Steps

| Step | What | Main files | Status |
|------|------|------------|--------|
| 0 | Project setup, structure, plan | this file, `CONTRIBUTING.md` | ✅ Done |
| 1 | Data dictionary (January 2025), extended to all 36 months | `docs/02_data_dictionary.md` | ✅ Done |
| 2 | Data acquisition: all 36 months into `data/raw/`, with a download log | `src/data/download_bts.py` | ✅ Done |
| 3 | Load and combine: same columns and types for every month | `src/data/load.py` | ✅ Done |
| 4 | Cleaning: cancelled/diverted flights, duplicates, status labels | `src/data/clean.py` | ✅ Done (walkthrough in `notebooks/02_cleaning.ipynb`, executed Dec 16) |
| 5 | Features: outcome, generated predictors, model tables, split | `src/features/build_features.py` | ✅ Done |
| 5b | Validation report | `src/data/validate.py` → `docs/data_validation_report.md` | ✅ Done |
| 6 | Exploratory analysis and delay causes | `notebooks/03_eda.ipynb`, `04_delay_causes.ipynb` | ✅ Done |
| 7 | Modeling: models 1–14, subsets, extra terms and interactions, tree comparison, final 2025 test | `src/models/`, `notebooks/06_modeling.ipynb`, `models/` | ✅ Done (10% sample; final model AUC 0.675 on 2025 with weather, 0.639 without weather) |
| 8 | Results write-up: review, results tables, findings and recommendations | `docs/modeling_progress_review.md`, `docs/04_findings_and_recs.md`, `reports/tables/` | ✅ Done |
| 9 | Dashboard website: Check a flight and Travel tips | `website/` | Done (simplified from five pages to two, Dec 21) |
| 10 | Report and presentation | `reports/` | ✅ Done (final report complete; 20-slide deck in `reports/presentation/`) |

Dropped: the optional cascade analysis of late aircraft (not needed to answer the question). The results presented on Nov 4 under the earlier definition are in the Git history (last in commit `b3c9133`).

**Timeline (fall 2026, IDS 3000-241)**

| Dates | Course phase | Our work | Status |
|-------|--------------|----------|--------|
| 10/12 – 10/19 | Problem definition & solution approaches | Question, client, scope, definition of a late arrival | ✅ Done |
| 10/21 – 10/26 | Collecting data | Download BTS On-Time data, January 2023 – December 2025 (`src/data/download_bts.py`) | ✅ Done |
| 10/28 – 11/02 | Cleaning & preparation | Combine, clean, validate, model tables (`src/data/`, `src/features/`) | ✅ Done |
| 11/04 – 11/16 | Analytics / prediction | EDA, delay causes, models 1–14 (6 weather models added Dec 8), extra predictors, tree comparison, final 2025 test | ✅ Done |
| 11/18 – 11/30 | App / software | Dashboard website (`website/`) using the saved model | ✅ Done |
| 12/02 – 12/07 | Dashboards | Finalize dashboard pages and visuals | ✅ Done (simplified to two pages Dec 21) |
| 12/09 – 12/23 | Report & presentation | `reports/final_report.ipynb`, 15–20 min deck + technical Q&A appendix | ✅ Done |
| Week of 12/22 | Projects due | In-class final presentation | Scheduled |

Individual updates (2–3 slides each) are due roughly every two weeks in class.

## 6. Project Structure


```
Business_Analytics_Capstone_Project/
├── PROJECT_PLAN.md        ← this plan
├── README.md              project summary
├── CONTRIBUTING.md        Git workflow (everyone works on main; pull before you push)
├── requirements.txt
├── data/
│   ├── raw/               original BTS downloads, never modified (gitignored)
│   ├── interim/           combined / typed data (gitignored)
│   ├── processed/         clean, model-ready data
│   └── reference/         airports, delay cause lookups, daily weather
├── docs/                  proposal, data dictionary, methodology, findings,
│                          white paper, TODO, AI usage log, individual updates
├── notebooks/             02 cleaning, 03 EDA, 04 delay causes, 06 modeling
├── src/                   reusable code: data/, features/, analysis/, models/
├── models/                saved model and metrics
├── website/               dashboard website (React)
├── reports/               final report, figures, presentation
├── tests/                 pytest tests
└── scripts/               run_pipeline.sh, make_results_tables.py
```

## 7. Risks

| Risk | How we handle it |
|------|------------------|
| Data size (~20M rows) slows laptops | Keep only needed columns, use Parquet, sample for EDA if needed |
| Missing or incomplete months | Download log with row counts per month |
| Data leakage | Leakage rule in 4.2, a check that stops the build, and tests |
| Many airports make the model large | Airports with under 1,000 flights share one "infrequent" group |
| Weather and air-traffic events not in our predictors | Weather added Dec 8 (daily weather at both airports, Open-Meteo); air traffic, crews and late incoming planes remain a limitation |
| Scope creep | Finish the core dashboard and logistic regression before any optional work |
