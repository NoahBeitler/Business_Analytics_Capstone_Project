#!/usr/bin/env bash
# Run the data pipeline from a fresh clone (Git Bash on Windows works too).
#
# Owner: Noach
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

echo "    5-fold cross-validation of models 1-8 on 2023-2024 -> models/cross_validation/"
python -m src.models.cross_validation

echo "    Which proportional late rule? -> models/late_rule_search/ (values go into src/config.py)"
python -m src.models.late_rule_search

echo "6/8 Predictor associations -> models/exploration/"
python -m src.models.explore

echo "7/8 A model for every subset of the predictors -> models/subset_search/"
python -m src.models.subset_search

echo "8/8 Fit and test every model -> models/ (add --sample 0.1 if memory is short)"
echo "    the 8 logistic regressions (2023 -> 2024), extra terms and interactions, tree comparison, final 2025 test"
python -m src.models.run

echo "Done. Dashboard (when built): streamlit run dashboard/app.py"
