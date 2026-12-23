# Business Analytics Capstone Project

**Team (Business Analytics capstone project):** Nadav Yehuda Ohayon, Kobi/Jacob Luzhanskiy, Noach Beitler, and Ron Meir Edery.

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Client:** A U.S. travel agency that books flights for its customers.

**Data:** U.S. Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance, January 2023 – December 2025 (36 months, all carriers, 20,928,579 flights): https://www.transtats.bts.gov/ONTIME/

**Live dashboard:** https://business-analytics-capstone-project.vercel.app

**Deliverables:** a dashboard website (check one flight's risk of arriving late, with a safer hour and the other airlines on the route; travel tips by time of day, airline and month) and a logistic regression that estimates the probability a flight arrives late; the [final report](reports/final_report.pdf) and the [presentation deck](reports/presentation/Flight_Delay_Guide_Business_Pitch.pdf).

**Plan and methods:** [PROJECT_PLAN.md](PROJECT_PLAN.md) and [docs/03_methodology.md](docs/03_methodology.md). To rebuild, check or fix the code: the technical white paper, [docs/white_paper.md](docs/white_paper.md) (PDF copy: [docs/white_paper.pdf](docs/white_paper.pdf)). Who does what: [docs/TODO.md](docs/TODO.md).

## The model in one paragraph

A flight is **late** (`LateArrival` = 1) if it arrives 15+ minutes late, or 10%+ of its scheduled flight time late, whichever bar is lower (6 minutes on a 1-hour flight, 12 on a 2-hour flight, 15 minutes from 2.5 hours on). Binary logistic regression with 13 predictors: 7 from the schedule, chosen with evidence in the EDA (airline, origin, destination, month, day of week, scheduled departure hour, flight length band), and 6 weather predictors added Dec 8 (rain, snow and wind gusts that day at the departure and arrival airports, from the Open-Meteo weather archive; see `src/data/weather.py`). Models 1–13 use one predictor each; model 14 combines all 13. `src.models.explore` and `src.models.subset_search` measure how the predictors relate and fit every subset of them; `src.models.run` then tests airport busyness, the route's past late rate and the 20 interactions between schedule predictors, adding those that raise the 2024 AUC (none did). Fit on 2023, compared on 2024; the final model is fitted on 2023–2024 and tested once on 2025. The high-risk cut-off is the best F0.5 on 2024 (precision counts twice as much as recall). **Results** (10% random sample): AUC 0.676 on 2024 (0.645 without weather), 0.688 ± 0.001 in 5-fold cross-validation on 2023–2024; the final model scores **AUC 0.675 on 2025** (baseline 0.5; 0.639 before weather). At the cut-off (0.320) it flags 21% of 2025 flights, and 43% of those were really late (recall 37%); the riskiest tenth of 2025 flights was late 51% of the time against 10% for the safest. The weather is the weather that really happened (like a perfect forecast), so the model is for checking a flight close to departure. Write-up: [docs/modeling_progress_review.md](docs/modeling_progress_review.md); findings and booking recommendations: [docs/04_findings_and_recs.md](docs/04_findings_and_recs.md); tables: `reports/tables/model_results.xlsx` (rebuilt by `python scripts/make_results_tables.py`).

## Structure

| Folder | Contents |
|---|---|
| `src/data/` | Download, combine, clean, and validate the BTS files; `weather.py` downloads the daily weather at each airport |
| `src/features/` | Outcome (`LateArrival`), generated predictors, model tables, time-based split |
| `src/analysis/` | Late-rate summaries (`metrics.py`) and delay causes (`delay_causes.py`) |
| `src/models/` | `logit.py` (the logistic regression), `late_rule_search.py` (which late rule), `explore.py` (predictor associations), `subset_search.py` (a model for every subset of the predictors), `cross_validation.py` (5-fold cross-validation), `run.py` (every model and test), `weather_test.py` (with vs without weather), `confusion.py` (confusion matrix and cut-offs), `predict.py` (score one flight) |
| `notebooks/` | `02_cleaning`, `03_eda`, `04_delay_causes`, `06_modeling` (group notebook) |
| `models/` | Model outputs: coefficient tables, metrics, calibration, saved model |
| `reports/` | Figures and tables from the notebooks, final report, presentation |
| `website/` | Dashboard website (see `website/README.md`) |
| `docs/` | Proposal, data dictionary, methodology, findings, timeline, AI usage log, individual updates |
| `tests/` | Automated tests (`pytest`), on small made-up tables; no real data needed |
| `archive/` | Earlier results and files kept as a record (see `archive/README.md`) |

## Setup and reproducing the results

The flight data (about 20 million rows) is **not stored in GitHub**. Everyone rebuilds it locally with the same scripts. From the repo root (Windows Command Prompt shown; on macOS/Linux activate with `source .venv/bin/activate`):

**Hardware.** Python 3.12 or newer and about 5 GB of free disk. Steps 3 and 5 (`clean`, `validate`) load all 20.9 million flights at once and need **16 GB of memory**; on a 6 GB limit the operating system stops them without an error message (Kobi's fresh-clone test, `docs/kobi_test_report.md`). The models run on a seeded **10% sample** (`--sample 0.1`), which is the team's final, published run and needs about 8 GB. Versions in `requirements.txt` are pinned to the environment that produced the results.

```
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt

python -m src.data.download_bts
python -m src.data.load
python -m src.data.clean
python -m src.features.build_features
python -m src.data.validate
python -m src.models.explore --sample 0.1
python -m src.models.subset_search --confirm-sample 0.5
python -m src.models.cross_validation --sample 0.1
python -m src.models.run --sample 0.1
python -m src.models.weather_test --sample 0.1
python -m src.models.confusion --sample 0.1
python scripts/make_results_tables.py
pytest
```

| Step | Command | What it does |
|---|---|---|
| 1 | `src.data.download_bts` | 36 monthly zips into `data/raw/` (about 1 GB; skips files you already have) |
| 2 | `src.data.load` | Combines them into `data/interim/flights_combined.parquet` |
| 3 | `src.data.clean` | Cleans and adds generated columns: `data/processed/flights_clean.parquet` |
| 3b | `src.data.weather --top 400` | Daily weather at each airport, busiest first, into `data/reference/weather_daily.csv` (free Open-Meteo archive, ~128 airports a day; run again on later days, it skips airports already there) |
| 4 | `src.features.build_features` | Model tables: `model_train.parquet` (2023–24) and `model_test.parquet` (2025) |
| 5 | `src.data.validate` | Checks, written to `docs/data_validation_report.md` |
| 5b | `src.models.late_rule_search` | Tests proportional late rules and recommends one: `models/late_rule_search/` (put its values in `src/config.py`, then rerun step 4) |
| 6 | `src.models.explore` | Predictor associations: `models/exploration/` |
| 7 | `src.models.subset_search` | A model for every subset of 8 blocks (7 schedule predictors + the weather block; 255), leaders confirmed on a separate 50% sample: `models/subset_search/` |
| 7b | `src.models.cross_validation` | 5-fold cross-validation of models 1–14 on 2023–2024: `models/cross_validation/` |
| 8 | `src.models.run --sample 0.1` | Every model and test on the 10% sample (the published run), written to `models/`; without `--sample` it uses every flight and needs much more memory |
| 9 | `src.models.weather_test`, `src.models.confusion` | With vs without weather (`models/weather_test/`); confusion matrix at each cut-off, chosen on 2024 and tested on 2025 (`models/confusion_matrix/`) |
| 10 | `python scripts/make_results_tables.py` | Results tables (`reports/tables/`). (`docs/index.html` is now only a redirect to the live dashboard, so the old calculator-model export step is retired and is not part of the pipeline.) |
| | `pytest` | Unit tests |

Or run the main data and modeling steps with `bash scripts/run_pipeline.sh` (Git Bash); it uses the same 10% sample as the published results. It does not run everything in this repo: `pytest`, the notebooks, and the dashboard website build are separate (see the commands above and `website/README.md`). The raw zips are never modified; every step writes new files. The BTS server is slow, so the first download takes roughly 30–60 minutes.

Notebooks: open them from the repo root and use *Restart & Run All*, then commit them with their outputs so the results show on GitHub.

Data checks: [docs/data_validation_report.md](docs/data_validation_report.md) (historical copy generated Oct 28, 2026, before the weather predictors; superseded by the final report and white paper numbers — see the banner in that file). Variable definitions: [docs/02_data_dictionary.md](docs/02_data_dictionary.md). Group workflow: [CONTRIBUTING.md](CONTRIBUTING.md).

## Team

Nadav Yehuda Ohayon (project lead), Kobi/Jacob Luzhanskiy (data and cleaning rules), Noach Beitler (lead developer), Ron Meir Edery (analysis and visualization).
