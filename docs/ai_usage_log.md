# Generative AI Usage Log

**Owner:** Everyone logs their own use; Nadav compiles citations

Course policy: AI use is allowed without restriction, but any content produced with generative AI must be cited (MLA/APA). Uncited use may be treated as plagiarism.

| Date | Team member | Tool | What it was used for | Where it appears in the project |
|------|-------------|------|----------------------|----------------------------------|
| 2026-10-12 | | Claude Code | Scaffolded the repository folder structure | Repo layout |
| 2026-10-28 | Nadav | Claude Code | Drafted the project plan (objectives, data, methodology, steps, deliverables) | `PROJECT_PLAN.md` |
| 2026-10-28 | Nadav | Claude Code | Wrote the data pipeline (download, load, clean, predictors, validation), tests, and data documentation | `src/`, `tests/`, `scripts/run_pipeline.sh`, `docs/02_data_dictionary.md`, `docs/03_methodology.md`, `docs/data_validation_report.md`, `README.md` |
| 2026-10-28 | Nadav | Claude Code | Created the Excel sample of transformed flights and explained the 110 vs. 109 column count | `docs/BTS_Predictor_Sample_2023-2025.xlsx`, `src/data/export_sample_excel.py` |
| 2026-11-02 | Noach | Claude Code | Wrote the model code (training with model selection, evaluation against the baseline, prediction for the dashboard) and its tests | `src/models/train.py`, `src/models/evaluate.py`, `src/models/predict.py`, `tests/test_models.py` |
| 2026-11-02 | Noach | Claude Code | Wrote the one-variable-at-a-time and step-by-step combined logistic regression comparison and its tests | `src/models/univariate.py`, `tests/test_univariate.py` |
| 2026-11-04 | Noach | Claude Code | Drafted the group's statistical-modeling project review from our model outputs | `docs/modeling_progress_review.md` |
| 2026-11-04 | Ron | Claude Code | Wrote and ran the model interpretation (odds ratios, calibration, error analysis, departure-hour check; now sections 5 and 7–9 of the group notebook), checked the team's regressions, wrote the departure-hour likelihood-ratio test, and drafted the individual update | `notebooks/06_modeling.ipynb` (sections 5, 7–9), `reports/figures/06c_*.html`, `docs/individual_updates/ron/` |
| 2026-11-04 | Noach | Claude Code | Combined the modeling notebooks into one group notebook (shared data, split, model, and settings; every flight) and kept DepHour/ArrHour/IsWeekend/Route in the model tables for analysis | `notebooks/06_modeling.ipynb`, `src/features/build_features.py`, `tests/test_features.py` |
| 2026-11-04 | Noach | Claude Code | Wrote the full logistic regressions (coefficients, standard errors, z, p-values, confidence intervals, odds ratios, model statistics) for each predictor and all combined, checked against statsmodels | `src/models/logistic_regression.py`, `tests/test_logistic_regression.py` |
| 2026-11-04 | Noach | Claude Code | Updated the group project review with the full-data regression results | `docs/modeling_progress_review.md` |
| 2026-11-09 | Noach | Claude Code | Built the formatted results workbook and CSV tables from the model outputs | `reports/tables/` |
| 2026-11-11 | Noach | Claude Code | Researched a "longer flight" definition (IATA), rebuilt the target as LateArrival (15 min, or 7.7% of scheduled time on 3+ hour flights), and simplified the model code into logit.py, run.py, predict.py with tests and a rebuilt group notebook | `src/config.py`, `src/features/build_features.py`, `src/models/`, `tests/test_models.py`, `notebooks/06_modeling.ipynb`, `models/archive_15min/` |
| 2026-11-11 | Noach | Claude Code | Built the EDA notebook (late rate by every candidate predictor, hour x weekday, worst routes and airports, distance vs flight time correlation, new candidates: airport busyness and holidays, evidence table and predictor decisions) and the late-rate summary functions with tests | `notebooks/03_eda.ipynb`, `src/analysis/metrics.py`, `tests/test_metrics.py` |
| 2026-11-11 | Ron | Claude Code | Rewrote the business question, client, and success criteria for the new client (a travel agency that books flights for its customers), after the team agreed to change it | `README.md`, `PROJECT_PLAN.md`, `docs/01_project_proposal.md` |
| 2026-11-11 | Ron | Claude Code | Filled the BTS delay-cause definitions, wrote the delay-cause functions and their tests, and built and ran the delay-causes notebook (cause mix overall and by hour, airline, airport and month; cancellations; findings for travel agents) | `data/reference/delay_cause_definitions.csv`, `src/analysis/delay_causes.py`, `tests/test_delay_causes.py`, `notebooks/04_delay_causes.ipynb`, `reports/figures/04_*.png`, `reports/tables/delay_causes/` |
| 2026-11-11 | Noach | Claude Code | Updated the models from the EDA evidence (added departure hour, flight length bands, dropped Distance), added tests of two extra predictors (airport busyness, route past late rate), a gradient-boosted tree comparison, and static charts in the group notebook | `src/config.py`, `src/features/build_features.py`, `src/models/`, `tests/`, `notebooks/06_modeling.ipynb`, `PROJECT_PLAN.md`, `docs/02_data_dictionary.md` |
| 2026-11-12 | Noach | Claude Code | Cleanup pass (no change to model logic): archived the earlier 15-minute results, Nov 4 review, modeling-day plan and Excel export scripts; removed empty notebooks, unused templates and TODO scaffolding; rewrote README, plan, proposal, methodology, timeline and TODO list to describe the current model | `archive/`, `README.md`, `PROJECT_PLAN.md`, `docs/` |
| 2026-11-12 | Noach | Claude Code | Bug scan of the whole repo (static checks plus an end-to-end run of every script and notebook on made-up raw files with edge cases) and fixes: prediction function rejects bad times, EDA counts airport busyness before sampling, wording and labels in the notebooks, README commands, missing scipy requirement | `src/models/predict.py`, `notebooks/03_eda.ipynb`, `notebooks/06_modeling.ipynb`, `README.md`, `requirements.txt`, `tests/` |
| 2026-11-18 | Noach | Claude Code | Changed the late rule to a proportional one (5% of the scheduled time under 7 hours, 45 minutes from 7 hours); added the subset search and predictor associations (`explore.py`), interaction terms in the logistic regression, and best-first selection of extra terms; updated notebooks 03 and 06, tests and docs | `src/config.py`, `src/features/build_features.py`, `src/models/`, `notebooks/`, `tests/`, `docs/`, `README.md`, `PROJECT_PLAN.md` |

## TODO

- [ ] Add a row every time generative AI is used (tool, purpose, where it appears).
- [ ] Fill in the team member for the 2026-10-12 scaffolding entry.
- [ ] Before submission, turn this log into proper MLA/APA citations in the report and presentation.
