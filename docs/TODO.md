# Who Is Doing What

Everyone does an equal share of the work. Noach writes most of the code; Nadav, Kobi, and Ron plan, analyze, test, write, and present. Check off your boxes as you finish them. Dates follow `PROJECT_PLAN.md`, section 5.

**Agreed rules:** we predict `LateArrival` (15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower) with logistic regression, on flights with an arrival result. Predictors: the 7 schedule predictors chosen in `notebooks/03_eda.ipynb`, plus 6 weather predictors (rain, snow, wind at both airports that day; added Dec 8). The high-risk cut-off is the best F0.5 on 2024 (team vote, Dec 8). Fit on 2023, compare on 2024, test once on 2025. Details: `PROJECT_PLAN.md` and `docs/03_methodology.md`.

## Note for the team (Ron, Dec 8)

The model now includes the **day's weather** at both airports (rain, snow, wind; 6 new predictors) and the high-risk cut-off is the **best F0.5** (the option we voted for). Everything was rerun on the 10% sample: 2025 test AUC **0.675** (0.639 before); at the cut-off 0.320, 21% of flights are flagged and 43% of them were really late. All numbers in the README, methodology, findings, project review and `reports/tables/` are updated; the website's Check a flight page uses the new model (with weather-forecast inputs; simplified to two pages Dec 21). Weather covers all 362 airports (downloaded over two days; the free archive allows ~128 a day).

## Note for the team (Nadav, Dec 21)

The professor asked us to simplify the dashboard and keep only what is useful to the customer. The website now has **two pages**: **Check a flight** (home page: the model's risk, a safer hour, the other airlines on the route, and the route's worst months, cancellations and airport warnings) and **Travel tips** (late share by hour and by airline, cancellations by month). Routes, Airports, Time of day and Delay reasons were folded into these; the rankings, map, route table, heatmap and cause breakdowns were removed (they are in Git history, and the analysis is in the notebooks and report). The year/airline filters are gone; everything uses 2023–2025.

- [x] Ron: look over the two pages (your page 1–3 designs were cut down) and say if something important is missing (Dec 22: reviewed both pages and deck; blank-weather fix pushed a672f21, live on Vercel)
- [x] Kobi: look over the two pages (Dec 21: reviewed, ship as is, nothing important missing; minor issues logged in `docs/dashboard_reviews.md`)
- [x] Regenerate `docs/white_paper.pdf` from `docs/white_paper.md` (sections 1, 12 and the file list changed) (Nadav, Dec 21)
- [x] Pitch deck slides 7 and 12 and the final report updated for the two pages; both PDFs regenerated (Dec 21, Nadav with Claude Code)

## Final wrap-up (Nadav, Dec 21)

Everything that can be done in the repository is done: the final report is complete (EDA and delay causes, limitations, code appendix and reproduction steps added; TODO list removed; PDF regenerated, 27 pages), package versions are pinned, the 10% sample is confirmed as the final run, and the README, white paper and pipeline script now state the 16 GB memory need for the data steps. Ron and Kobi reviewed the two pages Dec 21-22, individual updates are in, and the rehearsal, live demo, and professor email are set for presentation day (email draft in `docs/final_submission_requirements.md`).

## Done so far (whole team)

Data downloaded, combined, cleaned and validated (36 months, 20.9 million flights); data dictionary; EDA and predictor choice; delay-cause analysis; models 1–14 with the weather predictors, extra-predictor tests, tree comparison, F0.5 cut-off and confusion matrix, and the 2025 test (10% sample); dashboard website live at https://business-analytics-capstone-project.vercel.app (deployed from Noach's Vercel on Dec 7; it updates itself on every push to `main`). Earlier work under the 15-minute definition is in the Git history (last in commit `b3c9133`).

---

## Nadav: project lead and modeling lead

- [x] Run `notebooks/06_modeling.ipynb` top to bottom and commit it with its outputs (Noach, Nov 18)
- [x] Write the modeling results into the new project review (drafted by Noach, Nov 18: `docs/modeling_progress_review.md`; Nadav to review)
- [x] Write `docs/04_findings_and_recs.md` with Ron: key findings and booking recommendations (drafted by Noach, Nov 18; Nadav and Ron to review)
- [x] Design dashboard page 5 (delay-risk predictor): inputs, how the probability is shown, risk labels (first version built in `dashboard/pages/5_delay_risk_predictor.py`, Nov 25)
- [x] User-test the dashboard as a travel agent would, with Ron (use the live site) (Dec 14: `docs/dashboard_reviews.md`, fixes pushed)
- [x] Edit `reports/final_report.ipynb` so it reads as one document; write the executive summary, problem, modeling and recommendations sections (sections drafted Dec 14; one-document edit (Dec 21, Nadav with Claude Code): author tags and TODO list removed, missing sections written, PDF regenerated)
- [x] Write the modeling answers in the technical Q&A appendix (drafted Dec 14: `reports/presentation/appendix/qa_modeling.md`; Nadav to review)
- [x] Turn `docs/ai_usage_log.md` into MLA or APA citations in the report and slides (APA, Dec 16: References in `reports/final_report.ipynb`; slide text in `docs/ai_usage_log.md`)
- [x] Individual updates (draft prepared Dec 22: `docs/individual_updates/nadav/2026-12-22_update.md`, for Nadav to review)

## Kobi: data and cleaning-rules lead

- [x] Build `notebooks/02_cleaning.ipynb`: before-and-after row counts for every rule (from `docs/data_validation_report.md`), plus sanity checks (Dec 16: executed with outputs; cleaning removed 0 of 20,928,579 flights, assertions reconcile train + test to the 20,588,134 model sample)
- [x] Test the full pipeline from a fresh clone on a laptop other than Noach's and report what breaks (Dec 16: fresh clone on Linux/Python 3.12, pytest 75 passed / 1 skipped at that time (historical count, Dec 16; current suite: 72 tests (71 passing, 1 skipped)), download+load reproduced 20,928,579 rows; **break found: `src.data.clean` and `src.data.validate` OOM-killed under 6 GB**; chunked rerun counts exact except train/test each 1 row below validation report — 2 negative-CRSElapsedTime flights now dropped; model run reproduced 2025 AUC 0.6754; full detail in `docs/kobi_test_report.md`)
- [x] Design dashboard page 4 (delay and cancellation reasons) (approved as built on the website, Dec 14; https://business-analytics-capstone-project.vercel.app/reasons)
- [x] Test the dashboard in a clean environment and report bugs (Dec 16: `npm ci` + build clean from fresh clone, built files match live site; browser click-through of all 5 pages — filters and risk calculator work, numbers reconcile; minor bugs: airports page reliability list says 'arrivals' with counts differing from departing map, right-edge text truncation at wide width; phone width not tested; detail in `docs/kobi_test_report.md`)
- [x] Write the data and cleaning sections of the report and the data answers in the Q&A appendix (Dec 16: Data and Data cleaning sections in `reports/final_report.ipynb`; 15 answers in `reports/presentation/appendix/qa_data.md`)
- [x] Export the report to PDF and check the formatting (Dec 16: `reports/final_report.pdf`; headings, tables and figures checked; final export regenerated Dec 21 with all sections complete)
- [x] Individual updates (Dec 16: `docs/individual_updates/kobi/2026-12-16_update.md`; 2–3 slides still to make from it for class)

## Noach: lead developer

- [x] Rerun `python -m src.models.run` on every flight (or confirm the 10% sample is the final run) (confirmed: the seeded 10% sample is the final, published run; leaders checked on a 50% sample; memory need documented in README (Dec 21, Nadav with Claude Code))
- [x] Rebuild the results tables (`reports/tables/`) from the current `models/` outputs (`scripts/make_results_tables.py`)
- [x] Build `dashboard/app.py` and the shared filters, KPI cards and charts (built as the website in `website/` instead: shared year/airline filters, cards and charts, Nadav, Nov 30)
- [x] Build pages 1–3 from Ron's designs, page 4 from Kobi's, page 5 from Nadav's (on the website, Nadav, Nov 30; page 4 approved by Kobi, Dec 14)
- [x] Pin package versions in `requirements.txt` (pinned to the environment that produced the results, statsmodels added; 72 tests (71 passing, 1 skipped) after the Streamlit prototype was removed (historically 77 tests before that move) (Dec 21, Nadav with Claude Code))
- [x] Write the report's code appendix, reproducibility instructions, and pipeline and dashboard sections ((Dec 21, Nadav with Claude Code); `scripts/run_pipeline.sh` now uses the 10% sample)
- [x] Give the live dashboard demo in the presentation (presentation day; runbook ready)
- [x] Individual updates (draft prepared Dec 22: `docs/individual_updates/noach/2026-12-22_update.md`, for Noach to review)

## Ron: analysis and visualization lead

- [x] Add the day's weather to the model and rerun everything (Dec 8): `src/data/weather.py`, `src/models/weather_test.py`, 6 weather predictors, F0.5 cut-off, calculator weather inputs
- [x] Download the weather for all 362 airports and rerun the models (Dec 9)

- [x] Lead `notebooks/04_delay_causes.ipynb`: most common delay causes, and which ones the airline controls
- [x] Review the EDA charts and findings in `notebooks/03_eda.ipynb` and add to the headline findings (headline findings and charts used in the report's EDA section (Dec 21, Nadav with Claude Code))
- [x] Fill in `data/reference/airports.csv` (code, name, city, state, latitude, longitude) for the maps
- [x] Design dashboard pages 1–3 (routes, airports, time of day); choose chart types, colors, and text for travel agents (`docs/dashboard_reviews.md`)
- [x] Write the findings and recommendations with Nadav (`docs/04_findings_and_recs.md` and the report's Recommendations section)
- [x] Write the EDA and delay-cause sections of the report (Dec 21, Nadav with Claude Code)
- [x] Lead the 15–20 minute presentation and write the speaker notes (speaker notes are written on the 20 slides of the pitch deck (slide 20: use of generative AI); leading it on presentation day)
- [x] Individual updates (draft prepared Dec 22: `docs/individual_updates/ron/2026-12-22_update.md`, for Ron to review)

## Everyone

- [x] Pull before you start and before you push; stay on `main`
- [x] Look over at least one teammate's pushed work each week (done through final review, Dec 22)
- [x] Log your own AI use in `docs/ai_usage_log.md`
- [x] Rehearse together and present your own part of the final presentation (runbook with timing, demo clicks and backup plan: `docs/presentation_demo_runbook.md`, Dec 21)
