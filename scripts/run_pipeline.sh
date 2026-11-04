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

echo "1/8 Download 36 monthly BTS files into data/raw/ (skips files already there)"
python -m src.data.download_bts

echo "2/8 Combine the months into data/interim/flights_combined.parquet"
python -m src.data.load

echo "3/8 Clean and add predictors -> data/processed/flights_clean.parquet"
python -m src.data.clean

echo "4/8 Build model tables -> data/processed/model_train.parquet and model_test.parquet"
python -m src.features.build_features

echo "5/8 Validate and write docs/data_validation_report.md"
python -m src.data.validate

echo "6/8 Logistic regression on each variable alone, then all variables combined (2023 -> 2024)"
echo "    -> models/variable_by_variable.csv (add --sample 0.2 to run faster)"
python -m src.models.univariate

echo "    Full regression tables (standard errors, p-values, confidence intervals):"
echo "    python -m src.models.logistic_regression -> models/logistic_regression/"
python -m src.models.logistic_regression

echo "7/8 Train the logistic regression on 2023-2024 -> models/delay_model.joblib"
echo "    (add --sample 0.25 on laptops with less than 16 GB of RAM)"
python -m src.models.train

echo "8/8 Evaluate once on 2025 -> models/model_metrics.json, calibration.csv, odds_ratios.csv"
python -m src.models.evaluate

echo "Done. Dashboard (when built): streamlit run dashboard/app.py"
