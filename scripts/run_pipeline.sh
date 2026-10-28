#!/usr/bin/env bash
# Run the data pipeline from a fresh clone (Git Bash on Windows works too).
#
# Owner: Noach
# TODO:
# - Add: python -m src.analysis.metrics (dashboard summary tables) once written.
# - Add: python -m src.models.train && python -m src.models.evaluate once written.
#
# Windows PowerShell: run the same "python -m ..." lines one by one from the repo root.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "1/5 Download 36 monthly BTS files into data/raw/ (skips files already there)"
python -m src.data.download_bts

echo "2/5 Combine the months into data/interim/flights_combined.parquet"
python -m src.data.load

echo "3/5 Clean and add predictors -> data/processed/flights_clean.parquet"
python -m src.data.clean

echo "4/5 Build model tables -> data/processed/model_train.parquet and model_test.parquet"
python -m src.features.build_features

echo "5/5 Validate and write docs/data_validation_report.md"
python -m src.data.validate

echo "Done. Dashboard (when built): streamlit run dashboard/app.py"
