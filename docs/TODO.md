# Who Is Doing What

Everyone does an equal share of the work. Noach writes most of the code (about 70%); Nadav, Kobi, and Ron plan, analyze, test, write, and present. Check off your boxes as you finish them. Dates follow the course calendar in `docs/project_timeline.md`, and every file also has detailed TODOs and an `Owner:` line at the top.

**Rules we already agreed on (Phase 0 and Phase 1):** we predict `ArrDel15` (arrived 15+ minutes late) with logistic regression, trained on completed flights only. Predictors must be known when the schedule is planned: airline, origin, destination, route, scheduled departure time and time block, day of week, weekend, month, season, scheduled duration, distance, and historical delay rates built only from earlier flights. Never use actual times, actual delay minutes, taxi or wheels times, or delay causes as predictors. Train on older flights, test on newer ones.

---

## Nadav: project lead and modeling lead

### This week (10/12 – 10/19)
- [ ] Confirm who owns which files so nobody edits the same thing
- [ ] Work with Kobi to choose the scope: which airline(s), airports, routes, and years (2021–2026) based on data size
- [ ] Write `docs/01_project_proposal.md` from the Phase 0 and Phase 1 answers (question, client, data, scope, deliverables, success criteria, risks)
- [ ] Set the time-based split (for example: train 2021–2024, validate 2025, test 2026)
- [ ] Individual update #1 (2–3 slides)

### Data collection (10/21 – 10/26)
- [ ] Use the counts in `notebooks/01_data_acquisition.ipynb` to finalize the scope
- [ ] Write `docs/02_data_dictionary.md`: every field we use, its type and meaning, and whether it is a predictor, the outcome, or dashboard-only (Kobi supplies the column details)
- [ ] Individual update #2

### Cleaning (10/28 – 11/02)
- [ ] Write the rules for leakage-safe historical delay rates (route, airport, airline; only earlier flights)
- [ ] Fill in the model half of the feature spec: each predictor and why it is known before departure

### Modeling (11/04 – 11/16)
- [ ] Write the model spec: predictors, encoding, split, class-imbalance approach, metrics to report
- [ ] Run and tune the baseline and logistic regression in `notebooks/06_modeling.ipynb` using Noach's code
- [ ] Check results: AUC, precision/recall, calibration, comparison to the baseline
- [ ] Interpret the coefficients in plain language (which airlines, routes, times, and months raise delay risk)
- [ ] Write up limitations: leakage risks, class imbalance, scope bias, weather
- [ ] Individual updates #3 and #4

### App (11/18 – 11/30)
- [ ] Review Noach's model and pipeline code on `main` against the model spec
- [ ] Individual update #5

### Dashboard (12/02 – 12/07)
- [ ] Design page 5 (delay risk predictor): inputs, how the probability is shown, risk labels
- [ ] User-test the dashboard as an airline scheduler would and list what is confusing (with Ron)
- [ ] Individual update #6

### Report and presentation (12/09 – 12/23)
- [ ] Write `docs/04_findings_and_recs.md` with Ron: key findings and scheduling recommendations
- [ ] Edit `reports/final_report.ipynb` so it reads as one document
- [ ] Write the report's executive summary, problem definition, modeling, and recommendations sections
- [ ] Co-present the business story with Ron
- [ ] Write the modeling answers in the technical Q&A appendix
- [ ] Turn `docs/ai_usage_log.md` into MLA or APA citations in the report and slides
- [ ] Final review with Kobi: everything merged to `main`, notebooks run top to bottom

### Ongoing
- [ ] Keep the team on schedule and update `docs/project_timeline.md`

---

## Kobi: data and cleaning-rules lead

### This week (10/12 – 10/19)
- [ ] Help Nadav choose the scope by checking how much data each airline and airport brings in
- [ ] Individual update #1 (2–3 slides)

### Data collection (10/21 – 10/26)
- [ ] Run Noach's download script for the chosen years and confirm every month arrived in `data/raw/`
- [ ] Data-quality check on the raw files: missing months, row counts, null rates per column; share a short summary
- [ ] Fill in `data/reference/carriers.csv` (carrier code and airline name)
- [ ] Give Nadav the column details for the data dictionary
- [ ] Individual update #2

### Cleaning (10/28 – 11/02)
- [ ] Write the cleaning-rules spec for Noach: cancelled flights, diverted flights, missing values, overnight flights, duplicates
- [ ] Fill in the data half of the feature spec: how each feature is built from the raw columns
- [ ] Build `notebooks/02_cleaning.ipynb`: before-and-after row counts for every rule, plus sanity checks
- [ ] Hand-compute the expected test values (delay rate, average delay, cancellation rate) with Ron
- [ ] Write `tests/test_clean.py`
- [ ] Document every cleaning rule in `docs/03_methodology.md`

### Analysis (11/04 – 11/16)
- [ ] Help Ron spot patterns in the EDA
- [ ] Lead `notebooks/05_cascade_analysis.ipynb` using Noach's aircraft-rotation code: how one delay spreads to later flights of the same aircraft
- [ ] Find the turnaround buffer that reduces knock-on delays
- [ ] Review the model's limitations with Nadav
- [ ] Individual updates #3 and #4

### App (11/18 – 11/30)
- [ ] Test the full pipeline from a fresh clone on a laptop other than Noach's and report what breaks
- [ ] Review Noach's cleaning and feature code on `main` against the cleaning spec
- [ ] Individual update #5

### Dashboard (12/02 – 12/07)
- [ ] Design page 4 (delay reasons and cancellation reasons)
- [ ] Test the dashboard in a clean environment and log bugs as GitHub issues
- [ ] Individual update #6

### Report and presentation (12/09 – 12/23)
- [ ] Write the data and cleaning sections of the report
- [ ] Write the cascade results section with Ron
- [ ] Write the data answers in the technical Q&A appendix
- [ ] Export the report to PDF and check the formatting
- [ ] Final review with Nadav

---

## Noach: lead developer

### This week (10/12 – 10/19)
- [x] Set up the GitHub repo, folder structure, and workflow docs (everyone works on `main`)
- [ ] Add everyone as GitHub collaborators
- [ ] Individual update #1 (2–3 slides)

### Data collection (10/21 – 10/26)
- [ ] Write `src/data/download_bts.py`: download, unzip, retry, skip months already downloaded
- [ ] Write `src/config.py`: paths, years, scope, delay threshold, split cutoffs
- [ ] Write `src/utils.py`: logging, hhmm time conversion, parquet helpers
- [ ] Build `notebooks/01_data_acquisition.ipynb`: columns, row counts, counts by airline, airport, and route for the scope decision
- [ ] Individual update #2

### Cleaning (10/28 – 11/02)
- [ ] Write `src/data/load.py`: read and combine the monthly files with the right data types
- [ ] Write `src/data/clean.py` from Kobi's spec; save `data/processed/flights_clean.parquet`
- [ ] Write `src/features/build_features.py` from the feature spec, including the leakage-safe historical rates
- [ ] Add a check that blocks after-the-fact columns from ever being used as predictors
- [ ] Write the shared test data in `tests/conftest.py`
- [ ] Write `tests/test_features.py`, including a leakage test

### Analysis (11/04 – 11/16)
- [ ] Write `src/analysis/metrics.py`: delay rate, average delay, cancellation rate
- [ ] Write `src/analysis/delay_causes.py`: delay minutes by cause
- [ ] Produce the route, airport, and hourly summary tables for the dashboard
- [ ] Write the aircraft-rotation code for Kobi's cascade notebook
- [x] Write `src/models/train.py` from Nadav's spec: baseline, logistic regression, optional comparison model
- [x] Write `src/models/evaluate.py`: AUC, precision/recall, calibration, comparison to baseline
- [ ] Save `models/delay_model.joblib` and `models/model_metrics.json`
- [ ] Individual updates #3 and #4

### App (11/18 – 11/30)
- [x] Write `src/models/predict.py`: delay probability for a planned flight
- [ ] Write `scripts/run_pipeline.sh` so the whole project runs from a fresh clone
- [ ] Pin package versions in `requirements.txt`
- [ ] Set up GitHub Actions to run the tests on every push to `main`
- [ ] Individual update #5

### Dashboard (12/02 – 12/07)
- [ ] Build `dashboard/app.py`: app shell, data loading, sidebar, landing page
- [ ] Build the shared filters, KPI cards, chart builders, and styling
- [ ] Build pages 1–3 from Ron's designs (routes, airports, time of day)
- [ ] Build page 4 from Kobi's design (delay and cancellation reasons)
- [ ] Build page 5 from Nadav's design (delay risk predictor)
- [ ] Optional: deploy the dashboard online for the presentation
- [ ] Individual update #6

### Report and presentation (12/09 – 12/23)
- [ ] Write the report's code appendix and reproducibility instructions
- [ ] Write the sections on the pipeline and dashboard architecture
- [ ] Write the "how to run" part of the README
- [ ] Give the live dashboard demo in the presentation

### Ongoing
- [ ] Keep GitHub organized: check that `main` stays working after each push and help teammates with pull conflicts

---

## Rone: analysis and visualization lead

### This week (10/12 – 10/19)
- [ ] List the airport, route, and departure-time questions the EDA should answer
- [ ] Individual update #1 (2–3 slides)

### Data collection (10/21 – 10/26)
- [ ] Fill in `data/reference/airports.csv` (code, name, city, state, latitude, longitude) for the maps
- [ ] Fill in `data/reference/delay_cause_definitions.csv` (description and controllable flag for each cause)
- [ ] Individual update #2

### Cleaning (10/28 – 11/02)
- [ ] Hand-compute the expected test values with Kobi

### Analysis (11/04 – 11/16)
- [ ] Lead `notebooks/03_eda.ipynb`: worst airports, routes, and departure times; trends by month; first graphs and tables
- [ ] Lead `notebooks/04_delay_causes.ipynb`: most common delay causes, and which ones the airline can control
- [ ] Decide which KPIs and groupings the dashboard summary tables need
- [ ] Write `tests/test_metrics.py`
- [ ] Help Nadav explain the model results in plain language
- [ ] Individual updates #3 and #4

### App (11/18 – 11/30)
- [ ] Review Noach's metrics code on `main` against the KPIs you chose
- [ ] Individual update #5

### Dashboard (12/02 – 12/07)
- [ ] Design pages 1–3 (routes, airports, time of day) before Noach builds them
- [ ] Choose chart types, colors, and the overall look
- [ ] Write all dashboard text: titles, explanations, help for schedulers
- [ ] User-test the dashboard with Nadav
- [ ] Individual update #6

### Report and presentation (12/09 – 12/23)
- [ ] Write the findings and recommendations with Nadav
- [ ] Write the EDA, delay-cause, and cascade results sections of the report (cascade with Kobi)
- [ ] Export all figures to `reports/figures/`
- [ ] Lead the 15–20 minute presentation for business decision-makers
- [ ] Write the speaker notes and timing
- [ ] Write the results summary and team roles in the README

---

## Everyone

- [ ] Clone the repo, stay on `main`, and run `pip install -r requirements.txt`
- [ ] Give a 2–3 slide individual update in class about every two weeks
- [ ] Look over at least one teammate's pushed work each week
- [ ] Log your own AI use in `docs/ai_usage_log.md`
- [ ] Rehearse together and present your own part of the final presentation
