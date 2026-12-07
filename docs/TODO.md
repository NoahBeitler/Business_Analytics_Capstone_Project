# Who Is Doing What

Everyone does an equal share of the work. Noach writes most of the code; Nadav, Kobi, and Ron plan, analyze, test, write, and present. Check off your boxes as you finish them. Dates follow `docs/project_timeline.md`.

**Agreed rules:** we predict `LateArrival` (15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower) with logistic regression, on flights with an arrival result. Predictors must be known when a flight is booked; the 7 in the model were chosen in `notebooks/03_eda.ipynb`. Fit on 2023, compare on 2024, test once on 2025. Details: `PROJECT_PLAN.md` and `docs/03_methodology.md`.

## Done so far (whole team)

Data downloaded, combined, cleaned and validated (36 months, 20.9 million flights); data dictionary; EDA and predictor choice; delay-cause analysis; models 1–8, extra-predictor tests, tree comparison, and the 2025 test (10% sample); dashboard website live at https://business-analytics-capstone-project.vercel.app (deployed from Noach's Vercel on Dec 7; it updates itself on every push to `main`). Earlier work under the 15-minute definition is in `archive/`.

---

## Nadav: project lead and modeling lead

- [x] Run `notebooks/06_modeling.ipynb` top to bottom and commit it with its outputs (Noach, Nov 18)
- [x] Write the modeling results into the new project review (drafted by Noach, Nov 18: `docs/modeling_progress_review.md`; Nadav to review)
- [x] Write `docs/04_findings_and_recs.md` with Ron: key findings and booking recommendations (drafted by Noach, Nov 18; Nadav and Ron to review)
- [x] Design dashboard page 5 (delay-risk predictor): inputs, how the probability is shown, risk labels (first version built in `dashboard/pages/5_delay_risk_predictor.py`, Nov 25)
- [ ] User-test the dashboard as a travel agent would, with Ron (use the live site)
- [ ] Edit `reports/final_report.ipynb` so it reads as one document; write the executive summary, problem, modeling and recommendations sections
- [ ] Write the modeling answers in the technical Q&A appendix
- [ ] Turn `docs/ai_usage_log.md` into MLA or APA citations in the report and slides
- [ ] Individual updates

## Kobi: data and cleaning-rules lead

- [ ] Build `notebooks/02_cleaning.ipynb`: before-and-after row counts for every rule (from `docs/data_validation_report.md`), plus sanity checks
- [ ] Test the full pipeline from a fresh clone on a laptop other than Noach's and report what breaks
- [ ] Design dashboard page 4 (delay and cancellation reasons) (a draft is on the website's Delay reasons page for you to review, Nov 30; live at https://business-analytics-capstone-project.vercel.app/reasons)
- [ ] Test the dashboard in a clean environment and report bugs
- [ ] Write the data and cleaning sections of the report and the data answers in the Q&A appendix
- [ ] Export the report to PDF and check the formatting
- [ ] Individual updates

## Noach: lead developer

- [ ] Rerun `python -m src.models.run` on every flight (or confirm the 10% sample is the final run)
- [x] Rebuild the results tables (`reports/tables/`) from the current `models/` outputs (`scripts/make_results_tables.py`)
- [x] Build `dashboard/app.py` and the shared filters, KPI cards and charts (built as the website in `website/` instead: shared year/airline filters, cards and charts, Nadav, Nov 30)
- [ ] Build pages 1–3 from Ron's designs, page 4 from Kobi's, page 5 from Nadav's (on the website, Nadav, Nov 30: pages 1–3 and 5 done; page 4 is a draft until Kobi's design)
- [ ] Pin package versions in `requirements.txt`
- [ ] Write the report's code appendix, reproducibility instructions, and pipeline and dashboard sections
- [ ] Give the live dashboard demo in the presentation
- [ ] Individual updates

## Ron: analysis and visualization lead

- [x] Lead `notebooks/04_delay_causes.ipynb`: most common delay causes, and which ones the airline controls
- [ ] Review the EDA charts and findings in `notebooks/03_eda.ipynb` and add to the headline findings
- [x] Fill in `data/reference/airports.csv` (code, name, city, state, latitude, longitude) for the maps
- [x] Design dashboard pages 1–3 (routes, airports, time of day); choose chart types, colors, and text for travel agents (`docs/dashboard_design_pages_1_3.md`)
- [ ] Write the findings and recommendations with Nadav
- [ ] Write the EDA and delay-cause sections of the report
- [ ] Lead the 15–20 minute presentation and write the speaker notes
- [ ] Individual updates

## Everyone

- [ ] Pull before you start and before you push; stay on `main`
- [ ] Look over at least one teammate's pushed work each week
- [ ] Log your own AI use in `docs/ai_usage_log.md`
- [ ] Rehearse together and present your own part of the final presentation
