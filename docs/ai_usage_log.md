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
| 2026-11-18 | Noach | Claude Code | Built the late-rule search: tests proportional rules (share, minimum, minutes from 7 hours) at the same late rate as BTS's 15 minutes and recommends the one the schedule predicts best within flight-length bands; added it to the group notebook | `src/models/late_rule_search.py`, `src/features/build_features.py`, `notebooks/06_modeling.ipynb`, `tests/test_models.py` |
| 2026-11-18 | Noach | Claude Code | Read the late-rule search results and set the rule to 10% of the scheduled time (at least 10 minutes), 45 minutes from 7 hours; updated tests, notebooks and docs | `src/config.py`, `tests/test_models.py`, `notebooks/`, `docs/` |
| 2026-11-18 | Ron | Claude Code | Wrote and ran the best-subset search: a model for every subset of the 7 predictors (127), each predictor's average AUC gain, and the leaders confirmed on every flight; with its tests | `src/models/subset_search.py`, `tests/test_subset_search.py`, `models/subset_search/` |
| 2026-11-18 | Noach | Claude Code | Drafted the findings and recommendations, the new project review (results with the 10% late rule), and a script that builds the results workbook and tables from the model outputs | `docs/04_findings_and_recs.md`, `docs/modeling_progress_review.md`, `scripts/make_results_tables.py`, `reports/tables/` |
| 2026-11-23 | Noach | Claude Code | Added 5-fold cross-validation of models 1–8 on 2023–2024 (stratified random folds and 5 time blocks), with tests, a notebook section and a results-table sheet | `src/models/cross_validation.py`, `tests/test_models.py`, `notebooks/06_modeling.ipynb`, `scripts/make_results_tables.py`, docs |
| 2026-11-23 | Noach | Claude Code | Read the 5-fold cross-validation results, added them to the project review and the results tables, and checked Kobi's cross-validation and delay calculator against the final model | `docs/modeling_progress_review.md`, `reports/tables/` |
| 2026-11-23 | Noach | Claude Code | Switched the late rule to Kobi's definition (15+ minutes or 10%+ of the scheduled time); kept the earlier proportional rule for the rule search and Kobi's comparison; updated tests, notebooks 03 and 06 and the docs | `src/config.py`, `src/features/build_features.py`, `src/models/`, `tests/`, `notebooks/`, `docs/` |
| 2026-11-25 | Nadav | Claude Code | Built dashboard page 5 (delay-risk predictor), its history tables and tests | `dashboard/pages/5_delay_risk_predictor.py`, `dashboard/components/risk.py`, `src/data/dashboard_tables.py`, `tests/test_dashboard_risk.py` |
| 2026-11-25 | Nadav | Claude Code | Built the website and its page 1 (Routes) from Ron's design and tables | `website/` |
| 2026-11-25 | Noach | Claude Code | Read the rerun under Kobi's late rule and updated the findings, project review, README, methodology and results tables with the new numbers; checked the 5-fold results against Kobi's and his calculator against the final model | `docs/04_findings_and_recs.md`, `docs/modeling_progress_review.md`, `README.md`, `docs/03_methodology.md`, `PROJECT_PLAN.md`, `scripts/make_results_tables.py`, `reports/tables/` |
| 2026-12-08 | Ron | Claude Code | Added the day's weather to the model (Open-Meteo archive download, 6 weather predictors, with-vs-without test), switched the high-risk cut-off to best F0.5 after the team vote, reran every model, and updated the docs, results tables, notebook text, calculator page and website page 5 with the new numbers | `src/data/weather.py`, `src/models/weather_test.py`, `src/config.py`, `src/features/build_features.py`, `src/models/`, `docs/`, `reports/tables/`, `website/src/` |
| 2026-12-09 | Ron | Claude Code | Downloaded the weather for the remaining 251 airports (all 362 now), reran every model and updated the numbers in the docs, results tables and notebook | `data/reference/weather_daily.csv`, `models/`, `docs/`, `reports/tables/`, `notebooks/06_modeling.ipynb` |
| 2026-12-14 | Noach | Claude Code | Drafted the technical white paper (how to reproduce the project, how each step and the regression engine work, expected results, recipes for changes, troubleshooting, known issues) from the repository's code and outputs, and checked its numbers against them | `docs/white_paper.md`, `README.md` |
| 2026-12-14 | Noach | Claude Code | Made a PDF copy of the white paper (pandoc to HTML, printed with Chromium; title page, contents, page numbers) | `docs/white_paper.pdf`, `README.md` |
| 2026-11-30 | Nadav | Claude Code | Built dashboard website pages 2 (Airports), 3 (Time of day) and 5 (Delay risk), and a draft of page 4 (Delay reasons) for Kobi's review | `website/src/pages/` |
| 2026-12-14 | Nadav | Claude Code | Wrote up the professor's final submission requirements as a checklist | `docs/final_submission_requirements.md` |
| 2026-12-14 | Nadav | Claude Code | Drafted Nadav's report sections (executive summary, problem definition, modeling, model performance, recommendations) from the findings and methodology docs | `reports/final_report.ipynb` |
| 2026-12-14 | Nadav | Claude Code | Drafted the modeling answers for the technical Q&A appendix | `reports/presentation/appendix/qa_modeling.md` |
| 2026-12-14 | Nadav | Claude Code | Wrote up the dashboard user test notes and fixed the issues it found; removed the page 4 draft badge after Kobi approved it | `docs/dashboard_user_test.md`, `website/src/` |
| 2026-12-16 | Nadav | Claude Code | Turned this log into APA citations and a generative AI statement for the report and slides | `reports/final_report.ipynb` (References), this file |
| 2026-12-16 | Kobi | Muse (Meta AI) | Wrote the cleaning audit notebook from the validation report, drafted the Data and Data cleaning report sections, the data Q&A appendix answers and Kobi's individual update, and exported the report to PDF with a formatting check; every number checked against `docs/data_validation_report.md` and the current code | `notebooks/02_cleaning.ipynb`, `reports/final_report.ipynb` (Data, Data cleaning), `reports/final_report.pdf`, `reports/presentation/appendix/qa_data.md`, `docs/individual_updates/kobi/2026-12-16_update.md` |
| 2026-12-21 | Nadav | Claude Code | Reviewed the five dashboard pages against the professor's request to keep only what helps the customer, then rebuilt the website as two pages (Check a flight, with a new other-airlines comparison; Travel tips) and updated the docs | `website/`, `docs/white_paper.md`, `README.md`, `PROJECT_PLAN.md`, `docs/TODO.md` |
| 2026-12-21 | Nadav | Claude Code | Regenerated the white paper PDF from the updated markdown (HTML printed with Edge, same layout as Kobi's Dec 21 PDF: title page, contents, page numbers) | `docs/white_paper.pdf` |
| 2026-12-21 | Nadav | Claude Code | Updated the pitch deck for the two-page dashboard: slide 7 text and notes, slide 12 page list, tagline, caption, demo notes, and a live-site screenshot in place of the heatmap; re-exported the PDF | `reports/presentation/Flight_Delay_Guide_Business_Pitch.pptx`, `.pdf` |
| 2026-12-21 | Nadav | Claude Code | Fixed four report sentences left over from the five-page dashboard (page name, delay-cause analysis, descriptive questions, diversion rates) and regenerated the report PDF (notebook run to HTML without code, printed with Edge) | `reports/final_report.ipynb`, `reports/final_report.pdf` |

## TODO

- [ ] Add a row every time generative AI is used (tool, purpose, where it appears).
- [ ] Fill in the team member for the 2026-10-12 scaffolding entry.
- [x] Before submission, turn this log into proper MLA/APA citations in the report and presentation (APA, see below; Dec 16).

## Citations (APA 7)

The full reference list and the generative AI statement are in the References section of `reports/final_report.ipynb`. If the log gets new rows, update the statement there too.

**Reference entry (report and slides):**

> Anthropic. (2026). *Claude Code* [Large language model coding assistant]. https://claude.com/claude-code

**In-text citation:** (Anthropic, 2026)

**For the last slide of the deck:**

> *Use of generative AI.* We used Claude Code (Anthropic, 2026) to help write the project's code, tests, notebooks, documentation, dashboard website and report drafts. Each use is logged by date, team member and file in `docs/ai_usage_log.md`. The team chose the questions, rules and models, reviewed and ran all the code, and checked every number against the outputs.
>
> Anthropic. (2026). *Claude Code* [Large language model coding assistant]. https://claude.com/claude-code
