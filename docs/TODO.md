# Project TODO

Check items off as they are finished. Every item has an owner; `[A + B]` means A leads and B helps. Dates follow the course calendar (`docs/project_timeline.md`). Every file in the repo also has its own detailed TODOs and an `Owner:` line at the top (or in its first cell for notebooks).

## Roles

| Member | Role | Owns |
|--------|------|------|
| **Nadav** Yehuda Ohayon | Project lead, modeling lead | Organization and deadlines, proposal docs, variable selection, model specification and interpretation, `06_modeling` notebook, report editor |
| **Kobi** Luzhanskiy | Data exploration and cleaning-rules lead | Data profiling, deciding cleaning rules and variables to keep, `02_cleaning` and `05_cascade_analysis` notebooks, data dictionary, methodology |
| **Noach** Beitler | Lead developer (code-heavy) | Writes the `src/` codebase (download, load, clean, features, metrics, delay causes, model training/evaluation/prediction), all unit tests, the pipeline script, and the full dashboard code; GitHub and repo management |
| **Ron** Meir Edery | Analysis and visualization lead | EDA and delay-cause notebooks, chart and dashboard design (what each page shows), report and presentation figures |

**How the split works:** the total workload is shared evenly (roughly 25% each), but Noach does most of the building. Noach writes the reusable code in `src/`, `scripts/`, `dashboard/`, and most of `tests/`. Teammates carry an equal share through analysis notebooks, specifications (cleaning rules, features, model, page designs), data checks, QA testing, writing, and the presentation.

| Member | Building (code) | Analysis, specs, QA, writing, presenting |
|--------|-----------------|-------------------------------------------|
| Nadav | ~10% | Project lead, model spec and interpretation, `06_modeling`, proposal, findings, report editor, final review |
| Kobi | ~10% | Cleaning-rules spec, data checks, `02_cleaning`, cascade analysis, `test_clean.py`, pipeline and dashboard QA, data dictionary, methodology |
| Noach | ~70% | Repo management, dashboard demo, code appendix and architecture write-up |
| Ron | ~10% | EDA, delay causes, `test_metrics.py`, dashboard page designs and text, figures, presentation lead, README |

## Decisions already made (Phase 0 and Phase 1)

- **Target:** `ArrDel15`: 1 if a flight arrived 15+ minutes late, 0 otherwise.
- **Model:** logistic regression, trained on completed flights only. Cancelled flights are analyzed separately in the dashboard.
- **Predictors** must be known when the schedule is planned: airline, origin, destination, route, scheduled departure time and time block, day of week, weekend flag, month, season, scheduled flight duration (`CRSElapsedTime`), distance, and leakage-safe historical delay rates.
- **Never used as predictors:** actual times, actual delay minutes, taxi/wheels times, delay-cause columns. Delay causes are used in the dashboard only.
- **Validation:** train on older flights, test on a newer period. Historical rates use only flights before the predicted flight.
- **Weather:** only forecast data available beforehand, or month/season as a stand-in.

## 0. Team setup (now)
- [x] Create the GitHub repo, folder structure, member branches, and workflow docs [Noach]
- [ ] Add all teammates as GitHub collaborators [Noach]
- [ ] Turn on branch protection for `main` (PR + 1 approval required) [Noach]
- [ ] Everyone clones the repo, checks out `<name>/dev`, and runs `pip install -r requirements.txt` [Nadav, Kobi, Noach, Ron]
- [ ] Confirm file ownership below so we don't edit the same files [Nadav]
- [x] Decide Python vs R: Python [All]

## 1. Problem definition (10/12 – 10/19)
- [x] Phase 0: business question, client, data availability, success criteria [Nadav + Kobi]
- [x] Phase 1: target, predictors, leakage rules [Nadav + Kobi]
- [x] Review Phase 0/1 answers and give feedback [Ron]
- [ ] Choose scope: airline(s), airports, routes, years (2021–2026), based on data size [Nadav + Kobi]
- [ ] Write `docs/01_project_proposal.md` from the Phase 0/1 answers [Nadav]
- [ ] Define the time-based train/validation/test split (e.g. train 2021–2024, validate 2025, test 2026) [Nadav]
- [ ] Individual update #1 (2–3 slides) [Nadav, Kobi, Noach, Ron]

## 2. Data collection (10/21 – 10/26)
- [ ] Download script for BTS On-Time Performance data (`src/data/download_bts.py`) [Noach]
- [ ] Download the chosen years into `data/raw/` (gitignored) and check every month arrived [Kobi]
- [ ] `src/config.py`: paths, years, airline scope, delay threshold, split cutoffs [Noach]
- [ ] `src/utils.py`: logging, hhmm time conversion, parquet helpers [Noach]
- [ ] `notebooks/01_data_acquisition.ipynb`: inspect columns, counts by airline/airport/route to support the scope decision [Noach + Nadav]
- [ ] Fill `data/reference/` lookups (headers are already in place):
  - [ ] `airports.csv`: code, name, city, state, latitude, longitude (for maps) [Ron]
  - [ ] `carriers.csv`: carrier code and airline name [Kobi]
  - [ ] `delay_cause_definitions.csv`: add descriptions and confirm the controllable flag [Ron]
- [ ] Data-quality check on the raw files: missing months, row counts, null rates per column; share a short summary [Kobi]
- [ ] Write `docs/02_data_dictionary.md`: raw fields used, predictors vs. outcome vs. dashboard-only fields [Nadav + Kobi]
- [ ] Individual update #2 [Nadav, Kobi, Noach, Ron]

## 3. Cleaning and preparation (10/28 – 11/02)
- [ ] Cleaning-rules spec: write the exact rules (cancelled, diverted, missing values, overnight, duplicates) for Noach to implement [Kobi]
- [ ] Feature spec: table of every model feature, its definition, and why it is known before departure [Kobi + Nadav]
- [ ] Combine monthly files (`src/data/load.py`) [Noach]
- [ ] Handle cancelled and diverted flights; keep them for cancellation metrics, drop them from the model (`src/data/clean.py`) [Noach]
- [ ] Handle missing values, fix data types, handle overnight flights [Noach + Kobi]
- [ ] Filter to the chosen scope; save `data/processed/flights_clean.parquet` [Noach]
- [ ] `notebooks/02_cleaning.ipynb`: before/after row counts for every rule [Kobi]
- [ ] Build features: time block, day of week, weekend, month, season, route, scheduled duration, distance (`src/features/build_features.py`) [Noach + Kobi]
- [ ] Leakage-safe historical delay rates by route, airport, and airline (only past flights) [Noach + Nadav]
- [ ] Hand-compute expected values for the test fixture (delay rate, average delay, cancellation rate) [Kobi + Ron]
- [ ] Shared test fixtures (`tests/conftest.py`) [Noach]
- [ ] Unit tests: `tests/test_clean.py` [Kobi]
- [ ] Unit tests: `tests/test_features.py`, including a leakage test [Noach]
- [ ] Document cleaning rules in `docs/03_methodology.md` [Kobi]

## 4. Analysis and prediction (11/04 – 11/16)
- [ ] KPI functions: delay rate, average delay, cancellation rate (`src/analysis/metrics.py`) [Noach]
- [ ] Unit tests for KPIs (`tests/test_metrics.py`) [Ron]
- [ ] Summary tables for the dashboard: route, airport, departure hour (`data/processed/*_summary.csv`) [Noach + Ron]
- [ ] EDA: worst airports, routes, and departure times; basic graphs and tables (`notebooks/03_eda.ipynb`) [Ron + Kobi]
- [ ] Delay causes (carrier, weather, NAS, security, late aircraft), dashboard only (`notebooks/04_delay_causes.ipynb`, `src/analysis/delay_causes.py`) [Ron + Noach]
- [ ] Cascade analysis: how one delay spreads to later flights of the same aircraft (`notebooks/05_cascade_analysis.ipynb`) [Kobi + Noach]
- [ ] Model spec: predictors, encoding, time-based split, class-imbalance approach, metrics to report [Nadav]
- [ ] Baseline: historical route/hour delay rate (`src/models/train.py`) [Noach + Nadav]
- [ ] Logistic regression on planning-time predictors with a time-based split (`src/models/train.py`) [Noach + Nadav]
- [ ] Optional comparison model (e.g. gradient boosting) if time allows [Noach + Nadav]
- [ ] Evaluate: AUC, precision/recall, calibration, comparison to baseline (`src/models/evaluate.py`) [Noach + Nadav]
- [ ] Interpret coefficients in plain language for the scheduling team [Nadav + Ron]
- [ ] Save `models/delay_model.joblib` and `models/model_metrics.json` [Noach]
- [ ] `notebooks/06_modeling.ipynb` [Nadav + Noach]
- [ ] Check limitations: leakage, class imbalance, scope bias, weather [Nadav + Kobi]
- [ ] Individual updates #3 and #4 [Nadav, Kobi, Noach, Ron]

## 5. App / pipeline (11/18 – 11/30)
- [ ] `scripts/run_pipeline.sh`: download → clean → features → train → refresh dashboard data [Noach]
- [ ] `src/models/predict.py`: score a planned flight's delay probability [Noach]
- [ ] Make the pipeline reproducible from a fresh clone; test it on another member's laptop [Kobi]
- [ ] Pin versions in `requirements.txt` [Noach]
- [ ] Set up GitHub Actions CI to run `pytest` on every PR [Noach]
- [ ] Review Noach's code PRs on a rotating schedule; check the code matches the spec you wrote [Nadav, Kobi, Ron]
- [ ] Individual update #5 [Nadav, Kobi, Noach, Ron]

## 6. Dashboard (12/02 – 12/07)
- [ ] Page designs: sketch each page (charts, filters, key message) before it is built [Ron: pages 1–3, Kobi: page 4, Nadav: page 5]
- [ ] Write all dashboard text: titles, explanations, help text for schedulers [Ron]
- [ ] `dashboard/app.py`: app shell, data loading, sidebar, landing page [Noach]
- [ ] KPI cards: average delay, delay rate, cancellation rate (`components/kpi_cards.py`) [Noach + Ron]
- [ ] Shared chart builders and styling (`components/charts.py`, `assets/style.css`) [Noach + Ron]
- [ ] Shared filters (`components/filters.py`) [Noach]
- [ ] Page 1: delay rate by route [Noach + Ron]
- [ ] Page 2: delay rate by airport [Noach + Ron]
- [ ] Page 3: delays by time of day [Noach + Ron]
- [ ] Page 4: most common delay reasons and cancellation reasons [Noach + Kobi]
- [ ] Page 5: delay risk predictor (uses the model) [Noach + Nadav]
- [ ] Test the dashboard in a clean environment and log bugs as GitHub issues [Kobi]
- [ ] User-test the dashboard as an airline scheduler would; list what is confusing [Ron + Nadav]
- [ ] Optional: deploy the dashboard (e.g. Streamlit Community Cloud) for the presentation [Noach]
- [ ] Individual update #6 [Nadav, Kobi, Noach, Ron]

## 7. Report and presentation (12/09 – 12/23)
- [ ] Findings and scheduling recommendations: `docs/04_findings_and_recs.md` [Nadav + Ron]
- [ ] Written report: `reports/final_report.ipynb` (technical, replicable) [Nadav as editor]
  - [ ] Executive summary, problem definition, recommendations [Nadav]
  - [ ] Data and cleaning sections [Kobi]
  - [ ] EDA, delay causes, cascade results [Ron + Kobi]
  - [ ] Modeling and evaluation [Nadav]
  - [ ] Code appendix (all `src/` modules), reproducibility instructions [Noach]
  - [ ] Methods sections on the pipeline and dashboard architecture [Noach]
  - [ ] Export PDF and check formatting [Kobi]
- [ ] Export figures to `reports/figures/` [Ron]
- [ ] Presentation, 15–20 min, for business decision-makers: `reports/presentation/` [Ron + Nadav]
- [ ] Speaker notes and timing for each section [Ron]
- [ ] Dashboard live demo for the presentation [Noach]
- [ ] Technical Q&A appendix: `reports/presentation/appendix/` [Nadav + Kobi]
- [ ] Rehearse; each member presents their own part [Nadav, Kobi, Noach, Ron]
- [ ] Turn `docs/ai_usage_log.md` into MLA/APA citations in the report and slides [Nadav]
- [ ] Final README update: results summary and team roles [Ron]; how to run [Noach]
- [ ] Final review: everything merged to `main`, notebooks run top to bottom [Nadav + Kobi]

## Ongoing
- [ ] Individual update about every two weeks (in class, in person) [Nadav, Kobi, Noach, Ron]
- [ ] Keep the group on schedule; update `docs/project_timeline.md` [Nadav]
- [ ] Keep GitHub organized: review PRs, sync branches, update `.github/pull_request_template.md` [Noach]
- [ ] Review at least one teammate's PR each week [Nadav, Kobi, Noach, Ron]
- [ ] Log your own AI use in `docs/ai_usage_log.md` [Nadav, Kobi, Noach, Ron]
