# Business Analytics Capstone Project

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Client:** A U.S. travel agency that books flights for its customers.

**Data:** U.S. Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance, January 2023 – December 2025 (36 months, all carriers, 20,928,579 flights): https://www.transtats.bts.gov/ONTIME/

**Deliverables:** a dashboard (delay rates by airline, airport, route, time of day and month; cancellations; delay causes; a delay-risk page) and a logistic regression that estimates the probability a flight arrives late.

**Plan and methods:** [PROJECT_PLAN.md](PROJECT_PLAN.md) and [docs/03_methodology.md](docs/03_methodology.md). Who does what: [docs/TODO.md](docs/TODO.md).

## The model in one paragraph

A flight is **late** (`LateArrival` = 1) if it arrives 15+ minutes late, or 10%+ of its scheduled flight time late, whichever bar is lower (6 minutes on a 1-hour flight, 12 on a 2-hour flight, 15 minutes from 2.5 hours on). Binary logistic regression with 7 predictors known when the flight is booked, chosen with evidence in the EDA: airline, origin, destination, month, day of week, scheduled departure hour, and flight length band. Models 1–7 use one predictor each; model 8 combines all 7. `src.models.explore` also fits every subset of the predictors and measures how they relate to each other; `src.models.run` then tests airport busyness, the route's past late rate and the 20 interactions between predictors, adding those that raise the 2024 AUC. Fit on 2023, compared on 2024; the final model is fitted on 2023–2024 and tested once on 2025. **Results** (10% random sample): model 8 AUC 0.645 on 2024, and 0.663 ± 0.001 in 5-fold cross-validation on 2023–2024; the final model scores **AUC 0.639 on 2025** (baseline 0.5), and the riskiest tenth of 2025 flights was late 43% of the time against 12% for the safest. No subset, interaction or tree model beats it by more than 0.004. Write-up: [docs/modeling_progress_review.md](docs/modeling_progress_review.md); findings and booking recommendations: [docs/04_findings_and_recs.md](docs/04_findings_and_recs.md); tables: `reports/tables/model_results.xlsx` (rebuilt by `python scripts/make_results_tables.py`).

## Structure

| Folder | Contents |
|---|---|
| `src/data/` | Download, combine, clean, and validate the BTS files |
| `src/features/` | Outcome (`LateArrival`), generated predictors, model tables, time-based split |
| `src/analysis/` | Late-rate summaries (`metrics.py`) and delay causes (`delay_causes.py`) |
| `src/models/` | `logit.py` (the logistic regression), `late_rule_search.py` (which late rule), `explore.py` (predictor associations), `subset_search.py` (a model for every subset of the predictors), `cross_validation.py` (5-fold cross-validation), `run.py` (every model and test), `predict.py` (score one flight) |
| `notebooks/` | `02_cleaning`, `03_eda`, `04_delay_causes`, `06_modeling` (group notebook) |
| `models/` | Model outputs: coefficient tables, metrics, calibration, saved model |
| `reports/` | Figures and tables from the notebooks, final report, presentation |
| `website/` | Dashboard website (see `website/README.md`) |
| `dashboard/` | Streamlit page 5 prototype |
| `docs/` | Proposal, data dictionary, methodology, findings, timeline, AI usage log, individual updates |
| `tests/` | Automated tests (`pytest`), on small made-up tables; no real data needed |
| `archive/` | Earlier results and files kept as a record (see `archive/README.md`) |

## Setup and reproducing the results

The flight data (about 20 million rows) is **not stored in GitHub**. Everyone rebuilds it locally with the same scripts. From the repo root (Windows Command Prompt shown):

```
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt

python -m src.data.download_bts
python -m src.data.load
python -m src.data.clean
python -m src.features.build_features
python -m src.data.validate
python -m src.models.late_rule_search
python -m src.models.explore
python -m src.models.subset_search
python -m src.models.cross_validation
python -m src.models.run
pytest
```

| Step | Command | What it does |
|---|---|---|
| 1 | `src.data.download_bts` | 36 monthly zips into `data/raw/` (about 1 GB; skips files you already have) |
| 2 | `src.data.load` | Combines them into `data/interim/flights_combined.parquet` |
| 3 | `src.data.clean` | Cleans and adds generated columns: `data/processed/flights_clean.parquet` |
| 4 | `src.features.build_features` | Model tables: `model_train.parquet` (2023–24) and `model_test.parquet` (2025) |
| 5 | `src.data.validate` | Checks, written to `docs/data_validation_report.md` |
| 5b | `src.models.late_rule_search` | Tests proportional late rules and recommends one: `models/late_rule_search/` (put its values in `src/config.py`, then rerun step 4) |
| 6 | `src.models.explore` | Predictor associations: `models/exploration/` |
| 7 | `src.models.subset_search` | A model for every subset of the predictors (127), leaders confirmed on every flight: `models/subset_search/` |
| 7b | `src.models.cross_validation` | 5-fold cross-validation of models 1–8 on 2023–2024: `models/cross_validation/` |
| 8 | `src.models.run` | Every model and test, written to `models/` (add `--sample 0.1` to steps 5b–8 if memory is short) |
| | `pytest` | Unit tests |

Or run all seven steps with `bash scripts/run_pipeline.sh` (Git Bash). The raw zips are never modified; every step writes new files. The BTS server is slow, so the first download takes roughly 30–60 minutes.

Notebooks: open them from the repo root and use *Restart & Run All*, then commit them with their outputs so the results show on GitHub.

Data checks: [docs/data_validation_report.md](docs/data_validation_report.md). Variable definitions: [docs/02_data_dictionary.md](docs/02_data_dictionary.md). Group workflow: [CONTRIBUTING.md](CONTRIBUTING.md).

## Team

Nadav Yehuda Ohayon (project lead), Kobi Luzhanskiy (data and cleaning rules), Noach Beitler (lead developer), Ron Meir Edery (analysis and visualization).
