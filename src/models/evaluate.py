"""Evaluate the trained model once on the held-out 2025 flights.

Compares the logistic regression with the baseline (predict the 2023-2024
late-arrival rate for every flight) and writes:

    models/model_metrics.json   training details + test metrics for both models
    models/calibration.csv      predicted vs actual late rate, by tenth of predicted risk
    models/odds_ratios.csv      every coefficient as an odds ratio, largest effects first
    models/results_by_group.csv late rate, mean prediction, and ROC AUC by airline, month, and weekday

Usage (from the repo root, after src.models.train):
    python -m src.models.evaluate
    python -m src.models.evaluate --sample 0.1   # evaluate on a 10% sample of 2025
"""

# Owner: Noach (Nadav interprets the results)

import argparse
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
    f1_score, log_loss, precision_score, recall_score, roc_auc_score,
)

from src import config
from src.utils import get_logger, require_file

log = get_logger(__name__)

GROUP_COLUMNS = ["Reporting_Airline", "Month", "DayOfWeek"]
BLOCK_TYPES = {"cat": "Qualitative", "num": "Quantitative", "bin": "Qualitative (binary)"}
CALIBRATION_BINS = 10


def classification_metrics(y_true, proba, threshold):
    """All test metrics for one set of predicted probabilities."""
    y_pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    one_class = len(np.unique(proba)) == 1
    return {
        "roc_auc": 0.5 if one_class else float(roc_auc_score(y_true, proba)),
        "pr_auc": float(average_precision_score(y_true, proba)),
        "brier": float(brier_score_loss(y_true, proba)),
        "log_loss": float(log_loss(y_true, proba, labels=[0, 1])),
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "flagged_late_share": float(y_pred.mean()),
        "confusion_matrix": {"true_negative": int(tn), "false_positive": int(fp),
                             "false_negative": int(fn), "true_positive": int(tp)},
    }


def calibration_table(y_true, proba, bins=CALIBRATION_BINS):
    """Split flights into equal-size groups by predicted risk and compare with reality."""
    df = pd.DataFrame({"actual": np.asarray(y_true), "predicted": proba})
    df["risk_group"] = pd.qcut(df["predicted"].rank(method="first"), bins, labels=range(1, bins + 1))
    table = df.groupby("risk_group", observed=True).agg(
        flights=("actual", "size"),
        mean_predicted=("predicted", "mean"),
        actual_late_rate=("actual", "mean"),
    ).reset_index()
    return table


def odds_ratio_table(pipe):
    """Every model coefficient as an odds ratio, sorted by size of effect.

    Odds ratio 1.30 means the odds of arriving late are 30% higher than for the
    model's reference point; 0.80 means 20% lower. For Distance and
    CRSElapsedTime the change is per one standard deviation.
    """
    names = pipe.named_steps["preprocess"].get_feature_names_out()
    coef = pipe.named_steps["model"].coef_[0]
    table = pd.DataFrame({"feature": names, "coefficient": coef})
    table["odds_ratio"] = np.exp(table["coefficient"])
    parts = table["feature"].str.split("__", n=1, expand=True)
    table["block"] = parts[0]
    table["predictor"] = parts[1]
    table["variable_type"] = table["block"].map(BLOCK_TYPES)
    table = table.reindex(table["coefficient"].abs().sort_values(ascending=False).index)
    return table[["predictor", "variable_type", "odds_ratio", "coefficient", "block",
                  "feature"]].reset_index(drop=True)


def results_by_group(test, proba, columns=GROUP_COLUMNS):
    """Actual vs predicted late rate (and ROC AUC) within each airline, month, and hour."""
    rows = []
    columns = [c for c in columns if c in test]  # skip any dropped from the final spec
    frame = test[columns + [config.TARGET]].copy()
    frame["predicted"] = proba
    for col in columns:
        for value, group in frame.groupby(col, observed=True):
            y = group[config.TARGET]
            rows.append({
                "group": col,
                "value": str(value),
                "flights": len(group),
                "actual_late_rate": float(y.mean()),
                "mean_predicted": float(group["predicted"].mean()),
                "roc_auc": float(roc_auc_score(y, group["predicted"])) if y.nunique() == 2 else None,
            })
    return pd.DataFrame(rows)


def evaluate(test_path=None, model_path=None, out_dir=None, sample=None):
    """Score the test set once and write all evaluation outputs. Returns the test metrics."""
    out_dir = out_dir or config.MODELS_DIR
    model_path = model_path or out_dir / "delay_model.joblib"
    metrics_path = out_dir / "model_metrics.json"

    bundle = joblib.load(require_file(model_path, "Train the model first: python -m src.models.train"))
    pipe, threshold, info = bundle["pipeline"], bundle["threshold"], bundle["info"]

    test = pd.read_parquet(require_file(test_path or config.TEST_FILE))
    if sample is not None and sample < 1:
        test = test.sample(frac=sample, random_state=config.RANDOM_STATE).reset_index(drop=True)
    y = test[config.TARGET].astype(int)
    log.info("Scoring %d test flights (%s), actual late-arrival rate %.1f%%",
             len(test), config.TEST_YEARS, 100 * y.mean())

    proba = pipe.predict_proba(test[config.PREDICTORS])[:, 1]
    baseline_proba = np.full(len(test), info["train_late_rate"])

    model_metrics = classification_metrics(y, proba, threshold)
    model_metrics["at_threshold_0.5"] = {
        k: v for k, v in classification_metrics(y, proba, 0.5).items()
        if k in ("precision", "recall", "f1", "accuracy", "flagged_late_share")
    }
    baseline_metrics = classification_metrics(y, baseline_proba, threshold)

    calibration = calibration_table(y, proba)
    odds = odds_ratio_table(pipe)
    groups = results_by_group(test, proba)
    calibration.to_csv(out_dir / "calibration.csv", index=False)
    odds.to_csv(out_dir / "odds_ratios.csv", index=False)
    groups.to_csv(out_dir / "results_by_group.csv", index=False)

    test_info = {
        "test_years": config.TEST_YEARS,
        "test_rows": len(test),
        "sample_fraction": sample or 1.0,
        "test_late_rate": float(y.mean()),
        "model": model_metrics,
        "baseline": {"description": "predict the 2023-2024 late-arrival rate for every flight",
                     **baseline_metrics},
        "roc_auc_gain_over_baseline": model_metrics["roc_auc"] - baseline_metrics["roc_auc"],
        "brier_improvement_over_baseline": baseline_metrics["brier"] - model_metrics["brier"],
        "largest_effects": odds.head(15)[["predictor", "odds_ratio"]].to_dict("records"),
    }
    metrics_path.write_text(json.dumps({"training": info, "test": test_info}, indent=2) + "\n")

    log.info("Model:    ROC AUC %.4f, PR AUC %.4f, Brier %.4f", model_metrics["roc_auc"],
             model_metrics["pr_auc"], model_metrics["brier"])
    log.info("Baseline: ROC AUC %.4f, PR AUC %.4f, Brier %.4f", baseline_metrics["roc_auc"],
             baseline_metrics["pr_auc"], baseline_metrics["brier"])
    log.info("At threshold %.3f: precision %.3f, recall %.3f, F1 %.3f", threshold,
             model_metrics["precision"], model_metrics["recall"], model_metrics["f1"])
    log.info("Wrote %s, calibration.csv, odds_ratios.csv, results_by_group.csv", metrics_path)
    return test_info


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sample", type=float, default=None,
                        help="evaluate on this random fraction of the 2025 flights (e.g. 0.1)")
    args = parser.parse_args()
    evaluate(sample=args.sample)


if __name__ == "__main__":
    main()
