# Business Analytics Capstone Project

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Client:** A U.S. travel agency that books flights for its customers.

**Data:** U.S. Bureau of Transportation Statistics Reporting Carrier On-Time Performance data, January 2023 – December 2025 (36 months, all carriers): https://www.transtats.bts.gov/ONTIME/

**Deliverables:** A dashboard (delay rate by route/airport, average delay, cancellation rate, delays by time of day, delay reasons) and a simple model estimating the probability a flight is delayed.

**Plan:** See [PROJECT_PLAN.md](PROJECT_PLAN.md) for objectives, data, methodology, and steps.

## Structure
- `docs/` – proposal, data dictionary, methodology, findings, timeline, AI usage log, `individual_updates/`
- `data/` – raw, interim, processed, reference data
- `notebooks/` – acquisition, cleaning, EDA, delay causes, cascade analysis, modeling
- `src/` – reusable pipeline code (data, features, analysis, models)
- `models/` – saved model and metrics
- `dashboard/` – Streamlit app
- `reports/` – figures, `final_report.ipynb` (written report with code appendix), `presentation/` (deck + technical Q&A appendix)
- `tests/`, `scripts/`
- `CONTRIBUTING.md` – group workflow

## Setup and reproducing the data

The flight data (about 20 million rows) is **not stored in GitHub**. Everyone rebuilds it locally with the same scripts. From the repo root:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python -m src.data.download_bts       # 1. download 36 monthly zips into data/raw/ (~1 GB; skips files you already have)
python -m src.data.load               # 2. combine them -> data/interim/flights_combined.parquet
python -m src.data.clean              # 3. clean + add predictors -> data/processed/flights_clean.parquet
python -m src.features.build_features # 4. model tables -> data/processed/model_train.parquet (2023-24), model_test.parquet (2025)
python -m src.data.validate           # 5. checks -> docs/data_validation_report.md
pytest                                # unit tests (use a tiny hand-made table, no real data needed)
```

Optional: `python -m src.data.export_full_excel` writes every flight to 36 monthly Excel files in `data/excel_exports/<year>/` (about 1 GB, not in Git) for reviewing the predictors in Excel. The model uses the Parquet files.

Or run all five steps with `bash scripts/run_pipeline.sh`. The raw zips are never modified; every later step writes new files. The BTS server is slow (about 0.25 MB/s per connection), so the first download takes roughly 30–60 minutes.

Results of the checks: [docs/data_validation_report.md](docs/data_validation_report.md). Variable definitions: [docs/02_data_dictionary.md](docs/02_data_dictionary.md).

## TODO

- [x] Add setup instructions (clone, create virtual env, pip install -r requirements.txt).
- [x] Add how to run the data pipeline (scripts/run_pipeline.sh).
- [ ] Add how to run the dashboard (streamlit run dashboard/app.py) once it is built.
- [ ] Add a results summary and dashboard screenshots at the end of the project.
- [ ] List team members and roles.
- [ ] See docs/TODO.md for what each person is doing; each file also has its own TODOs.
