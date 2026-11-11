"""Fit and test every model with one command:  python -m src.models.run  [--sample 0.1]

1. The 8 models (fit on 2023, checked on 2024):
       models 1-7: LateArrival ~ one predictor;   model 8: LateArrival ~ all 7 predictors
   -> models/logistic_regression/summary.csv, model_<k>_<name>.csv, alone_vs_combined.csv
2. Extra check: does adding the scheduled departure hour to model 8 help? (likelihood-ratio test)
   -> models/departure_hour_test.json
3. The final model: model 8 fitted on all of 2023-2024, tested once on 2025 against a baseline
   (every flight gets the 2023-2024 late rate). High-risk threshold = best F1 on 2024 in step 1.
   -> models/model_metrics.json, final_model_coefficients.csv, calibration.csv,
      results_by_group.csv, delay_model.joblib (used by src/models/predict.py)

LateArrival = 15+ minutes late, or 7.7%+ of the scheduled flight time on flights of 3+ hours
(see src/config.py and src/features/build_features.py).
"""

# Owner: Noach

import argparse
import json

import joblib
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             log_loss, precision_recall_curve, precision_score, recall_score, roc_auc_score)

from src import config
from src.models.logit import Logit
from src.utils import ensure_dir, get_logger, require_file

log = get_logger(__name__)

FIT_YEAR, CHECK_YEAR = config.TRAIN_YEARS[0], config.TRAIN_YEARS[-1]   # 2023, 2024
OUT = config.MODELS_DIR
REGRESSIONS = OUT / "logistic_regression"
GROUPS = ["Reporting_Airline", "Month", "DayOfWeek", "DepHour"]


def load(sample=None):
    """The 2023-2024 and 2025 model tables (optionally a random sample of each)."""
    tables = [pd.read_parquet(require_file(f)) for f in (config.TRAIN_FILE, config.TEST_FILE)]
    if sample:
        tables = [t.sample(frac=sample, random_state=config.RANDOM_STATE).reset_index(drop=True) for t in tables]
    return tables


def scores(y, p, threshold=None):
    """Ranking and probability accuracy; plus precision/recall/F1 at a threshold if given."""
    y = np.asarray(y)
    out = {"roc_auc": 0.5 if np.ptp(p) == 0 else float(roc_auc_score(y, p)),
           "pr_auc": float(average_precision_score(y, p)),
           "brier": float(brier_score_loss(y, p)),
           "log_loss": float(log_loss(y, p, labels=[0, 1]))}
    if threshold is not None:
        flagged = (p >= threshold).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, flagged, labels=[0, 1]).ravel()
        out.update({"threshold": float(threshold),
                    "precision": float(precision_score(y, flagged, zero_division=0)),
                    "recall": float(recall_score(y, flagged, zero_division=0)),
                    "f1": float(f1_score(y, flagged, zero_division=0)),
                    "flagged_share": float(flagged.mean()),
                    "confusion_matrix": {"true_negative": int(tn), "false_positive": int(fp),
                                         "false_negative": int(fn), "true_positive": int(tp)}})
    return out


def best_f1_threshold(y, p):
    precision, recall, thresholds = precision_recall_curve(y, p)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
    return float(thresholds[int(np.nanargmax(f1[:-1]))])


def compare_models(fit, check):
    """Step 1: models 1-7 (one predictor each) and model 8 (all combined), fit 2023 -> check 2024."""
    ensure_dir(REGRESSIONS)
    rows, tables = [], {}
    names = config.PREDICTORS + ["All 7 combined"]
    for k, name in enumerate(names, start=1):
        predictors = config.PREDICTORS if k == len(names) else [name]
        model = Logit(predictors).fit(fit)
        p_check = model.predict_proba(check)
        rows.append({"model": k, "name": name,
                     "variable_type": config.VARIABLE_TYPES.get(name, "Mixed"), **model.stats(),
                     "auc_fit": float(roc_auc_score(fit[config.TARGET], model.predict_proba(fit))),
                     "auc_check": float(roc_auc_score(check[config.TARGET], p_check)),
                     "brier_check": float(brier_score_loss(check[config.TARGET], p_check))})
        tables[name] = model.coefficients()
        tables[name].to_csv(REGRESSIONS / f"model_{k}_{name.lower().replace(' ', '_')}.csv", index=False)
        log.info("Model %d %-18s McFadden R2 %.4f  AUC %d %.4f", k, name, rows[-1]["mcfadden_r2"],
                 CHECK_YEAR, rows[-1]["auc_check"])
    baseline = np.full(len(check), fit[config.TARGET].mean())
    rows.append({"model": "-", "name": "Baseline (no predictors)", "auc_check": 0.5,
                 "brier_check": float(brier_score_loss(check[config.TARGET], baseline))})
    summary = pd.DataFrame(rows)
    summary.to_csv(REGRESSIONS / "summary.csv", index=False)

    # Each odds ratio alone (models 1-7) next to the same one in model 8
    alone = pd.concat([tables[p].iloc[1:] for p in config.PREDICTORS])
    compare = alone.merge(tables["All 7 combined"][["term", "odds_ratio", "p_value"]], on="term",
                          suffixes=("_alone", "_combined"))
    compare["combined_vs_alone"] = compare["odds_ratio_combined"] / compare["odds_ratio_alone"]
    compare.to_csv(REGRESSIONS / "alone_vs_combined.csv", index=False)

    threshold = best_f1_threshold(check[config.TARGET], p_check)  # p_check of model 8 (last in the loop)
    return summary, threshold


def departure_hour_test(fit, check):
    """Step 2: likelihood-ratio test of adding DepHour (known when the schedule is made) to model 8."""
    if "DepHour" not in fit:
        log.info("No DepHour column in the model tables: skipping the departure-hour test")
        return None
    results = {}
    for name, predictors in [("model_8", config.PREDICTORS), ("model_8_plus_dephour", config.PREDICTORS + ["DepHour"])]:
        model = Logit(predictors).fit(fit)
        p = model.predict_proba(check)
        results[name] = {**model.stats(), "auc_check": float(roc_auc_score(check[config.TARGET], p)),
                         "brier_check": float(brier_score_loss(check[config.TARGET], p))}
        if name == "model_8_plus_dephour":
            hours = model.coefficients().query("predictor == 'DepHour'")
            results["dephour_odds_ratios"] = hours[["level", "reference", "odds_ratio", "or_ci_low",
                                                    "or_ci_high", "p_value"]].to_dict("records")
    a, b = results["model_8"], results["model_8_plus_dephour"]
    lr, df = 2 * (b["log_likelihood"] - a["log_likelihood"]), b["coefficients"] - a["coefficients"]
    results.update({"lr_chi2": lr, "lr_df": df, "lr_p_value": float(chi2.sf(lr, df))})
    (OUT / "departure_hour_test.json").write_text(json.dumps(results, indent=2) + "\n")
    log.info("Departure hour: LR chi2 %.0f (df %d), AUC %d %.4f -> %.4f", lr, df, CHECK_YEAR,
             a["auc_check"], b["auc_check"])
    return results


def by_group(test, p):
    """Actual vs predicted late rate (and AUC) within each airline, month, weekday and departure hour."""
    rows = []
    for col in [c for c in GROUPS if c in test]:
        frame = pd.DataFrame({"value": test[col].astype(str).to_numpy(), "y": test[config.TARGET].to_numpy(), "p": p})
        for value, g in frame.groupby("value"):
            rows.append({"group": col, "value": value, "flights": len(g), "actual_late_rate": g.y.mean(),
                         "mean_predicted": g.p.mean(),
                         "roc_auc": roc_auc_score(g.y, g.p) if g.y.nunique() == 2 else None})
    return pd.DataFrame(rows)


def final_test(train, test, threshold):
    """Step 3: fit model 8 on all of 2023-2024, test it once on 2025, save it for the dashboard."""
    model = Logit(config.PREDICTORS).fit(train)
    p = model.predict_proba(test)
    baseline = np.full(len(test), model.late_rate)
    y = test[config.TARGET]

    calibration = pd.DataFrame({"y": y.to_numpy(), "p": p})
    calibration["risk_tenth"] = pd.qcut(calibration["p"].rank(method="first"), 10, labels=range(1, 11))
    calibration = calibration.groupby("risk_tenth", observed=True).agg(
        flights=("y", "size"), mean_predicted=("p", "mean"), actual_late_rate=("y", "mean")).reset_index()
    calibration.to_csv(OUT / "calibration.csv", index=False)
    by_group(test, p).to_csv(OUT / "results_by_group.csv", index=False)
    model.coefficients().to_csv(OUT / "final_model_coefficients.csv", index=False)

    metrics = {
        "target": config.TARGET,
        "late_rule": f"{config.DELAY_THRESHOLD_MIN}+ min late, or {config.LONG_FLIGHT_LATE_SHARE:.1%}+ of the "
                     f"scheduled flight time on flights of {config.LONG_FLIGHT_MIN}+ min",
        "training": {"years": config.TRAIN_YEARS, **model.stats(), "late_rate": model.late_rate},
        "test": {"years": config.TEST_YEARS, "flights": len(test), "late_rate": float(y.mean()),
                 "model": scores(y, p, threshold), "baseline": scores(y, baseline, threshold)},
    }
    (OUT / "model_metrics.json").write_text(json.dumps(metrics, indent=2, default=float) + "\n")
    joblib.dump({"model": model, "threshold": threshold, "info": metrics["training"]},
                OUT / "delay_model.joblib", compress=3)
    m, b = metrics["test"]["model"], metrics["test"]["baseline"]
    log.info("2025 test: ROC AUC %.4f (baseline 0.5), Brier %.4f (baseline %.4f), F1 %.3f at %.3f",
             m["roc_auc"], m["brier"], b["brier"], m["f1"], threshold)
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Fit and test every model")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    args = parser.parse_args()

    train, test = load(args.sample)
    fit, check = train[train["Year"] == FIT_YEAR], train[train["Year"] == CHECK_YEAR]
    log.info("Late rate (%s): fit %d %.1f%%, check %d %.1f%%, test 2025 %.1f%%", config.TARGET,
             FIT_YEAR, 100 * fit[config.TARGET].mean(), CHECK_YEAR, 100 * check[config.TARGET].mean(),
             100 * test[config.TARGET].mean())
    _, threshold = compare_models(fit, check)
    departure_hour_test(fit, check)
    final_test(train, test, threshold)


if __name__ == "__main__":
    main()
