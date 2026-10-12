"""Train delay-probability models."""

# TODO:
# - Load features from data/processed/features.parquet.
# - Time-based split using config cutoffs (e.g. train 2021-2024, validate 2025, test 2026); never random-split.
# - Baseline 1: predict the historical route/hour delay rate.
# - Baseline 2: logistic regression with scaled numeric + one-hot features.
# - Main model: gradient boosting (sklearn HistGradientBoostingClassifier, or LightGBM/XGBoost if added to requirements).
# - Handle class imbalance (class_weight or threshold tuning), not oversampling of the test set.
# - Tune a few hyperparameters on the validation set only.
# - Save the best pipeline to models/delay_model.joblib.
# - Log training data range, features used, and parameters to models/model_metrics.json.
