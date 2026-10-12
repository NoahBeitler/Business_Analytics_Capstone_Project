# Project TODO

Check items off as they are finished. Add an owner in brackets, e.g. `[Kobi]`. Dates follow the course calendar (`docs/project_timeline.md`). Every file in the repo also has its own detailed TODOs at the top (or in its first cell for notebooks).

## 0. Team setup (now)
- [ ] Add all teammates as GitHub collaborators
- [ ] Turn on branch protection for `main` (PR + 1 approval required)
- [ ] Everyone clones the repo, checks out `<name>/dev`, and runs `pip install -r requirements.txt`
- [ ] Agree on notebook/file ownership to avoid merge conflicts
- [ ] Decide Python vs R (repo is set up for Python)

## 1. Problem definition (10/12 – 10/19)
- [ ] Finalize the business question: can an airline use historical flight data to find problem areas in its schedule?
- [ ] Define the client and decision-maker (airline operations/scheduling)
- [ ] Choose scope: airline(s), airports, routes, years (2021–2026)
- [ ] Define "delayed" (e.g. arrival delay ≥ 15 min) and how cancellations are treated
- [ ] Define success metrics for the dashboard and the model
- [ ] Write `docs/01_project_proposal.md`
- [ ] Individual update #1 (2–3 slides)

## 2. Data collection (10/21 – 10/26)
- [ ] Download BTS On-Time Performance data for the chosen years (`src/data/download_bts.py`)
- [ ] Store raw monthly files in `data/raw/` (gitignored)
- [ ] Fill `data/reference/` lookups (headers are already in place):
  - [ ] `airports.csv`: code, name, city, state, latitude, longitude (for maps)
  - [ ] `carriers.csv`: carrier code and airline name
  - [ ] `delay_cause_definitions.csv`: add descriptions and confirm the controllable flag
- [ ] Write `docs/02_data_dictionary.md`
- [ ] `notebooks/01_data_acquisition.ipynb`
- [ ] Individual update #2

## 3. Cleaning and preparation (10/28 – 11/02)
- [ ] Combine monthly files (`src/data/load.py`)
- [ ] Handle cancelled and diverted flights (`src/data/clean.py`)
- [ ] Handle missing values and fix data types
- [ ] Filter to the chosen scope; save `data/processed/flights_clean.parquet`
- [ ] Build features: departure hour, day of week, month/season, route, airport congestion, prior-flight delay (`src/features/build_features.py`)
- [ ] `notebooks/02_cleaning.ipynb`
- [ ] Unit tests: `tests/test_clean.py`, `tests/test_features.py`
- [ ] Document cleaning rules in `docs/03_methodology.md`

## 4. Analysis and prediction (11/04 – 11/16)
- [ ] Metrics: delay rate, average delay, cancellation rate (`src/analysis/metrics.py`, `tests/test_metrics.py`)
- [ ] Summary tables: route, airport, departure hour (`data/processed/*_summary.csv`)
- [ ] EDA: `notebooks/03_eda.ipynb`
- [ ] Delay causes (carrier, weather, NAS, security, late aircraft): `notebooks/04_delay_causes.ipynb`, `src/analysis/delay_causes.py`
- [ ] Cascade analysis: how one delay propagates later in the day: `notebooks/05_cascade_analysis.ipynb`
- [ ] Baseline model (logistic regression) and a stronger model (e.g. gradient boosting) (`src/models/train.py`)
- [ ] Evaluate with a time-based split: AUC, precision/recall, calibration (`src/models/evaluate.py`)
- [ ] Save `models/delay_model.joblib` and `models/model_metrics.json`
- [ ] `notebooks/06_modeling.ipynb`
- [ ] Check limitations: data leakage, class imbalance, scope bias
- [ ] Individual updates #3 and #4

## 5. App / pipeline (11/18 – 11/30)
- [ ] `scripts/run_pipeline.sh`: download → clean → features → train → refresh dashboard data
- [ ] `src/models/predict.py`: score a flight's delay probability
- [ ] `src/config.py`: central paths, years, airline scope, delay threshold
- [ ] Make the pipeline reproducible from a fresh clone
- [ ] Individual update #5

## 6. Dashboard (12/02 – 12/07)
- [ ] `dashboard/app.py` landing page with KPI cards (average delay, cancellation rate)
- [ ] Page 1: delay rate by route
- [ ] Page 2: delay rate by airport
- [ ] Page 3: delays by time of day
- [ ] Page 4: most common delay reasons
- [ ] Page 5: delay risk predictor (uses the model)
- [ ] Shared components: charts, filters, KPI cards; consistent styling
- [ ] Test on a clean environment
- [ ] Individual update #6

## 7. Report and presentation (12/09 – 12/23)
- [ ] Findings and scheduling recommendations: `docs/04_findings_and_recs.md`
- [ ] Written report with code appendix: `reports/final_report.ipynb` (technical, replicable); export PDF
- [ ] Export figures to `reports/figures/`
- [ ] Presentation, 15–20 min, for business decision-makers: `reports/presentation/`
- [ ] Technical Q&A appendix: `reports/presentation/appendix/`
- [ ] Rehearse presentation; assign speaking parts
- [ ] Update `docs/ai_usage_log.md` and cite all generative AI use
- [ ] Final README update (how to run, results summary)
- [ ] Final review: everything merged to `main`, notebooks run top to bottom

## Ongoing
- [ ] Individual update about every two weeks (in class, in person)
- [ ] Open small PRs often; review teammates' PRs
- [ ] Keep `docs/ai_usage_log.md` current
