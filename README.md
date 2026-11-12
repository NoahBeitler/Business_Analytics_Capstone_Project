# Business Analytics Capstone Project

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Client:** A U.S. travel agency that books flights for its customers.

**Data:** U.S. Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance, January 2023 – December 2025 (36 months, all carriers, 20,928,579 flights): https://www.transtats.bts.gov/ONTIME/

**Deliverables:** a dashboard (delay rates by airline, airport, route, time of day and month; cancellations; delay causes; a delay-risk page) and a logistic regression that estimates the probability a flight arrives late.

**Plan and methods:** [PROJECT_PLAN.md](PROJECT_PLAN.md) and [docs/03_methodology.md](docs/03_methodology.md). Who does what: [docs/TODO.md](docs/TODO.md).

## The model in one paragraph

A flight is **late** (`LateArrival` = 1) if it arrives 15+ minutes late, or, on a flight scheduled for 3+ hours, 7.7%+ of its scheduled flight time late. Binary logistic regression with 7 predictors known when the flight is booked, chosen with evidence in the EDA: airline, origin, destination, month, day of week, scheduled departure hour, and flight length band. Models 1–7 use one predictor each; model 8 combines all 7. Fit on 2023, compared on 2024; the final model is fitted on 2023–2024 and tested once on 2025. Latest results (10% random sample): model 8 AUC 0.652 on 2024; final model AUC 0.647 on 2025 (baseline 0.5). Gradient-boosted trees on the same predictors score only 0.003 higher, so the limit is the data (the schedule cannot see weather or the day's events), not the method.

## Structure

| Folder | Contents |
|---|---|
| `src/data/` | Download, combine, clean, and validate the BTS files |
| `src/features/` | Outcome (`LateArrival`), generated predictors, model tables, time-based split |
| `src/analysis/` | Late-rate summaries (`metrics.py`) and delay causes (`delay_causes.py`) |
| `src/models/` | `logit.py` (the logistic regression), `run.py` (every model and test), `predict.py` (score one flight) |
| `notebooks/` | `02_cleaning`, `03_eda`, `04_delay_causes`, `06_modeling` (group notebook) |
| `models/` | Model outputs: coefficient tables, metrics, calibration, saved model |
| `reports/` | Figures and tables from the notebooks, final report, presentation |
| `dashboard/` | Streamlit app (to be built) |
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
| 6 | `src.models.run` | Every model and test, written to `models/` (add `--sample 0.1` if memory is short) |
| | `pytest` | Unit tests |

Or run all six steps with `bash scripts/run_pipeline.sh` (Git Bash). The raw zips are never modified; every step writes new files. The BTS server is slow, so the first download takes roughly 30–60 minutes.

Notebooks: open them from the repo root and use *Restart & Run All*, then commit them with their outputs so the results show on GitHub.

Data checks: [docs/data_validation_report.md](docs/data_validation_report.md). Variable definitions: [docs/02_data_dictionary.md](docs/02_data_dictionary.md). Group workflow: [CONTRIBUTING.md](CONTRIBUTING.md).

## Team

Nadav Yehuda Ohayon (project lead), Kobi Luzhanskiy (data and cleaning rules), Noach Beitler (lead developer), Ron Meir Edery (analysis and visualization).
