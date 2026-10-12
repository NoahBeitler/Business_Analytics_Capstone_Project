"""Train delay-probability models."""

# Owner: Noach (Nadav decides the model specification)
# TODO:
# - Load features from data/processed/features.parquet (completed flights only).
# - Time-based split using config cutoffs (e.g. train 2021-2024, validate 2025, test 2026); never random-split.
# - Baseline: predict the historical route/hour delay rate.
# - Main model (Phase 1): logistic regression pipeline: one-hot categoricals + scaled numerics (scheduled duration, distance, historical rates).
# - Handle class imbalance with class_weight or threshold tuning; never resample the test set.
# - Tune regularization (C) on the validation set only.
# - Optional comparison model (e.g. HistGradientBoostingClassifier) if time allows; report it but keep logistic regression as the explainable main model.
# - Save the final pipeline to models/delay_model.joblib.
# - Log training data range, features used, and parameters to models/model_metrics.json.
