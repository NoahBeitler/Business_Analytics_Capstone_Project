# Project Plan: Airline Schedule Reliability and Flight Delay Prediction

**Owner:** Nadav (project lead) · **Last updated:** 2026-10-28

This is the single summary of what we are building, with what data, and how. Who does each task is in [docs/TODO.md](docs/TODO.md); dates are in [docs/project_timeline.md](docs/project_timeline.md); the Git workflow is in [CONTRIBUTING.md](CONTRIBUTING.md).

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
| 1 | **Streamlit dashboard**: delay rates, airport and route performance, cancellations, scheduling patterns (time of day, day of week, month), and a delay-risk page that uses the model | `dashboard/` |
| 2 | **Binary logistic regression model** predicting `LateArrival` (15+ minutes late, or 7.7%+ of the scheduled time on flights of 3+ hours) | `src/models/`, `notebooks/06_modeling.ipynb`, `models/` |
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
| Reference tables | `data/reference/airports.csv`, `carriers.csv`, `delay_cause_definitions.csv` |

**Preserving the original data**
- The downloaded monthly files go into `data/raw/` exactly as downloaded and are **never edited, renamed, or overwritten**. All cleaning writes new files to `data/interim/` and `data/processed/`.
- We keep a small download log (file name, month, download date, row count) so anyone can check that all 36 months are present and unchanged.
- `data/raw/` and `data/interim/` are gitignored. Raw data is never committed; teammates re-download it with `src/data/download_bts.py`.

## 4. Methodology

### 4.1 Target variable
- `LateArrival` = 1 if the flight arrived late, else 0, where late depends on flight length (since Nov 11, 2026; before that the target was BTS's `ArrDel15`):
  - **Short flight** (scheduled for under 3 hours): late if it arrived **15+ minutes** late, the U.S. DOT / BTS on-time standard.
  - **Longer flight** (scheduled for **3+ hours**, `CRSElapsedTime` ≥ 180): late if it arrived **7.7%+ of its scheduled flight time** late, never less than 15 minutes (e.g. 23 minutes on a 5-hour flight).
  - Why: IATA counts flights under 3 hours as short-haul (3–6 h medium-haul, 6+ h long-haul), and longer flights can make up delay in the air (OAG), so a fixed 15 minutes is a smaller share of a long trip. 7.7% equals 15 minutes at 195 minutes. Settings in `src/config.py`; the rule is tested in `tests/test_models.py`.
  - `ArrDelay` (minutes late) builds the outcome only; it is never a predictor.
- **Cancelled and diverted flights have no arrival delay**, so they are excluded from the model. They stay in the data for the dashboard's cancellation and diversion rates.

### 4.2 Predictors
Only information known when the schedule is planned. Chosen with evidence in `notebooks/03_eda.ipynb` (2023–2024 data only; see `reports/tables/eda/predictor_evidence.csv`).

| Predictor | Type | From BTS data or generated | Why |
|-----------|------|----------------------------|-----|
| `Reporting_Airline` | Categorical | BTS | late rate 13.5% (YX) to 29.3% (F9) |
| `Origin` | Categorical | BTS | strong spread between airports |
| `Dest` | Categorical | BTS | strong spread between airports |
| `Month` | Categorical (1–12) | BTS | 13.5% (Nov) to 28.3% (Jul) |
| `DayOfWeek` | Categorical (1 = Mon … 7 = Sun) | BTS | 17.1% (Tue) to 22.2% (Fri) |
| `DepHour` | Categorical (0–23) | generated from `CRSDepTime` | strongest link: 8.7% at 5:00 to 29.4% at 20:00 |
| `FlightLength` | Categorical (<1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+) | generated from `CRSElapsedTime` | late rate flat to ~3 h, then falls: bands, not a straight line |

`Distance` is **not** a predictor: correlation 0.98 with scheduled flight time (a near-duplicate).

**Models (8):** one simple logistic regression for each of the 7 predictors above, then one with all 7 combined (model 8).

**Extra candidates**, each added to model 8 on its own: `ScheduledDepartures` (airport busyness: flights scheduled to leave the same airport in the same hour of the same day) and `Route` entered as its past late rate (learned from the fitting years only). A candidate joins the final model if the likelihood-ratio test is significant and the 2024 AUC rises by at least 0.002.

**Comparison model:** gradient-boosted trees on the final model's predictors, to show whether a more flexible method finds much more than the logistic regression. Logistic regression stays the main model because it can be explained.

All of this runs with `python -m src.models.run` (model class in `src/models/logit.py`).

**Leakage rule (never use as predictors):** actual departure/arrival times, actual delay minutes, `DepDel15`, taxi and wheels times, delay-cause minutes, cancellation and diversion fields. These describe what happened *after* the schedule was made.

### 4.3 Train / test split (time-based)
- **Train:** all completed flights from 2023–2024.
- **Test:** all completed flights from 2025.
- The test set is only used once, at the end. If we need to tune anything, we use cross-validation inside the training years.
- This mimics real use: learn from the past, predict the future.

### 4.4 Model
- **Binary logistic regression**, plain maximum likelihood with full statistical output (one class, `src/models/logit.py`; matches statsmodels):
  - Dummy variables for qualitative predictors, with the most common category as the reference. Categories with fewer than 1,000 fitting flights share one "infrequent" dummy, which also scores categories first seen in 2025.
  - `ScheduledDepartures` per 10 departures; `Route` as its past late rate, per 10 percentage points (smoothed toward the average for routes with few flights, and cross-fitted so a flight's own outcome never feeds its own value).
- **Probability threshold** for "high risk": the one that maximizes F1 on 2024.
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
| 1 | Data Dictionary (January 2025), extended to all 36 months | `docs/02_data_dictionary.md` | ✅ Done |
| 2 | **Data acquisition:** download all 36 months into `data/raw/`, with a download log (checksum, row count) | `src/data/download_bts.py` | ✅ Done |
| 3 | Load and combine: read monthly files, keep needed columns, set data types, save to `data/interim/` | `src/data/load.py` | ✅ Done |
| 4 | Cleaning: handle cancelled/diverted flights, missing values, duplicates; record row counts | `src/data/clean.py` | ✅ Done (`notebooks/02_cleaning.ipynb` walkthrough still to do) |
| 5 | Feature engineering: build `DepHour`, `ArrHour`, `IsWeekend`, `Route`; train/test tables in `data/processed/` | `src/features/build_features.py` | ✅ Done |
| 5b | Validation: completeness, missing values, duplicates, response, transformations, split | `src/data/validate.py` → `docs/data_validation_report.md` | ✅ Done |
| 6 | Exploratory analysis and delay causes | `notebooks/03_eda.ipynb`, `04_delay_causes.ipynb` | ⏭️ Next |
| 7 | Modeling: baseline + logistic regression on 2023–2024, evaluate on 2025 | `src/models/`, `notebooks/06_modeling.ipynb` | Done for the 15-minute target (results in `models/archive_15min/`); rebuilt Nov 11 for `LateArrival` with simpler code (`src/models/logit.py`, `run.py`, `predict.py`): rerun with `python -m src.models.run` |
| 8 | Dashboard: KPI pages and delay-risk page | `dashboard/` | To do |
| 9 | Report, findings, recommendations, presentation | `docs/04_findings_and_recs.md`, `reports/` | To do |

Optional, only if time allows: cascade analysis of late aircraft (`notebooks/05_cascade_analysis.ipynb`) and historical delay-rate predictors.

## 6. Project Structure

The folder structure set up by Noach is kept as is:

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
│   └── reference/         airports, carriers, delay cause lookups
├── docs/                  proposal, data dictionary, methodology, findings,
│                          timeline, TODO, AI usage log, individual updates
├── notebooks/             01 acquisition → 06 modeling
├── src/                   reusable code: data/, features/, analysis/, models/
├── models/                saved model and metrics
├── dashboard/             Streamlit app and pages
├── reports/               final report, figures, presentation
├── tests/                 pytest tests
└── scripts/               run_pipeline.sh
```

## 7. Open Items to Align

These files still describe the earlier plan and should be updated by their owners to match this one:

- [x] `README.md` and `src/config.py` updated to **2023–2025**.
- [ ] `docs/project_timeline.md`, `docs/01_project_proposal.md`, `notebooks/01_data_acquisition.ipynb`, and `.env.example` still say **2021–2026**.
- [ ] `docs/TODO.md` gives an example split of train / validate / test. The new split is **train 2023–2024, test 2025**.
- [x] Data Dictionary written into `docs/02_data_dictionary.md`.
- [x] Original Excel dictionary saved as `docs/data_dictionary/Airline_Delay_Data_Dictionary.xlsx` for the record.
- [x] Predictor transformations are tested in `tests/test_features.py` and checked on the full data in `docs/data_validation_report.md`.

## 8. Risks

| Risk | How we handle it |
|------|------------------|
| Data size (~20M rows) slows laptops | Keep only needed columns, use Parquet, sample for EDA if needed |
| Missing or incomplete months | Download log with row counts per month |
| Data leakage | Leakage rule in 4.2 and a test in `tests/test_features.py` |
| Many routes make the model large | Group rare routes into "Other" |
| Weather and air-traffic events not in our predictors | State it as a limitation; the model is about schedule-level risk |
| Scope creep | Finish the core dashboard and logistic regression before any optional work |
