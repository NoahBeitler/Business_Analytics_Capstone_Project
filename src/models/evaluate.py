"""Evaluate trained models on the held-out test period."""

# Owner: Noach (Nadav interprets the results)
# TODO:
# - Metrics: ROC AUC, PR AUC, Brier score, precision/recall/F1 at the chosen threshold.
# - Calibration curve: predicted probability vs actual delay rate (important for a 'chance of delay' tool).
# - Compare against both baselines; report the lift.
# - Interpret logistic regression coefficients (odds ratios) in plain language: which airlines, routes, times, and months raise delay risk.
# - Error analysis by route, airport, hour, and month.
# - Save metrics to models/model_metrics.json and plots to reports/figures/.
