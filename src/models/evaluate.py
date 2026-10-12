"""Evaluate trained models on the held-out test period."""

# TODO:
# - Metrics: ROC AUC, PR AUC, Brier score, precision/recall/F1 at the chosen threshold.
# - Calibration curve: predicted probability vs actual delay rate (important for a 'chance of delay' tool).
# - Compare against both baselines; report the lift.
# - Feature importance (permutation importance) and partial dependence for key features.
# - Error analysis by route, airport, hour, and month.
# - Save metrics to models/model_metrics.json and plots to reports/figures/.
