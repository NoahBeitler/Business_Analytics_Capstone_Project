#!/usr/bin/env bash
# Run the data pipeline from a fresh clone (Git Bash on Windows works too).
#
# Owner: Noach
# TODO:
# - Add: python -m src.analysis.metrics (dashboard summary tables) once written.
#
# Windows PowerShell: run the same "python -m ..." lines one by one from the repo root.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "1/6 Download 36 monthly BTS files into data/raw/ (skips files already there)"
python -m src.data.download_bts

echo "2/6 Combine the months into data/interim/flights_combined.parquet"
python -m src.data.load

echo "3/6 Clean and add predictors -> data/processed/flights_clean.parquet"
python -m src.data.clean

echo "4/6 Build model tables -> data/processed/model_train.parquet and model_test.parquet"
python -m src.features.build_features

echo "5/6 Validate and write docs/data_validation_report.md"
python -m src.data.validate

echo "6/6 Fit and test every model -> models/ (add --sample 0.2 for a quick trial run)"
echo "    the 8 logistic regressions (2023 -> 2024), the departure-hour test, and the final model's 2025 test"
python -m src.models.run

echo "Done. Dashboard (when built): streamlit run dashboard/app.py"
