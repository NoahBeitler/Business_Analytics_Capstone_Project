"""Fit and test every model with one command:  python -m src.models.run  [--sample 0.1]

1. The 14 models (fit on 2023, checked on 2024):
       models 1-13: LateArrival ~ one predictor;   model 14: LateArrival ~ all 13 predictors
       (7 from the schedule + 6 weather predictors, see src/config.py)
   -> models/logistic_regression/summary.csv, model_<k>_<name>.csv, alone_vs_combined.csv
2. Extra terms: airport busyness, the route's past late rate, and the 20 interactions between
   pairs of schedule predictors (e.g. Month:DepHour). Each is first added to model 14 on its own
   (likelihood-ratio test + 2024 AUC). Then, best first, each is added to the growing model and
   kept only if it still raises the 2024 AUC by at least config.MIN_AUC_GAIN (LR p < 0.05).
   -> models/candidate_tests.csv, candidate_tests.json
3. Comparison: gradient-boosted trees on the same predictors as the final model. If the trees
   are not much better, the modest AUC comes from the data, not from logistic regression.
   -> models/tree_comparison.json
4. The final model fitted on all of 2023-2024, tested once on 2025 against a baseline
   (every flight gets the 2023-2024 late rate). High-risk threshold = best F0.5 on 2024 in step 2 (config.THRESHOLD_BETA).
   -> models/model_metrics.json, final_model_coefficients.csv, calibration.csv,
      results_by_group.csv, delay_model.joblib (used by src/models/predict.py)

LateArrival = 15+ minutes late, or 10%+ of the scheduled flight time late (whichever is lower) (see src/config.py and src/features/build_features.py).
"""

# Owner: Noach

import argparse
import json

import joblib
import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix, f1_score,
                             log_loss, precision_recall_curve, precision_score, recall_score, roc_auc_score)

from src import config
from src.models.logit import NUMERIC_UNITS, Logit
from src.utils import ensure_dir, get_logger, require_file

log = get_logger(__name__)

FIT_YEAR, CHECK_YEAR = config.TRAIN_YEARS[0], config.TRAIN_YEARS[-1]   # 2023, 2024
OUT = config.MODELS_DIR
REGRESSIONS = OUT / "logistic_regression"
GROUPS = ["Reporting_Airline", "Month", "DayOfWeek", "DepHour", "FlightLength"]


def load(sample=None):
    """The 2023-2024 and 2025 model tables (optionally a random sample of each)."""
    tables = [pd.read_parquet(require_file(f)) for f in (config.TRAIN_FILE, config.TEST_FILE)]
    missing = set(config.PREDICTORS + config.CANDIDATE_PREDICTORS) - set(tables[0].columns)
    if missing:
        raise SystemExit(f"The model tables have no {sorted(missing)}: rebuild them with "
                         "python -m src.features.build_features")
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


def best_fbeta_threshold(y, p, beta=None):
    """The cut-off with the best F-beta on (y, p). beta = config.THRESHOLD_BETA (0.5: precision counts
    twice as much as recall); beta = 1 is plain F1."""
    beta = config.THRESHOLD_BETA if beta is None else beta
    precision, recall, thresholds = precision_recall_curve(y, p)
    score = (1 + beta ** 2) * precision * recall / np.clip(beta ** 2 * precision + recall, 1e-12, None)
    return float(thresholds[int(np.nanargmax(score[:-1]))])


def best_f1_threshold(y, p):
    """The cut-off with the best F1 (kept for comparison with the earlier rule)."""
    return best_fbeta_threshold(y, p, beta=1)


def fit_and_check(predictors, fit, check):
    """Fit on `fit`, score `check`: the model, its 2024 probabilities, and one summary row."""
    model = Logit(predictors).fit(fit)
    p = model.predict_proba(check)
    row = {**model.stats(), "auc_check": float(roc_auc_score(check[config.TARGET], p)),
           "brier_check": float(brier_score_loss(check[config.TARGET], p))}
    return model, p, row


def compare_models(fit, check):
    """Step 1: one model per predictor and one with all of them combined, fit 2023 -> check 2024."""
    ensure_dir(REGRESSIONS)
    rows, tables = [], {}
    names = config.PREDICTORS + [f"All {len(config.PREDICTORS)} combined"]
    for k, name in enumerate(names, start=1):
        predictors = config.PREDICTORS if k == len(names) else [name]
        model, _, row = fit_and_check(predictors, fit, check)
        row["auc_fit"] = float(roc_auc_score(fit[config.TARGET], model.predict_proba(fit)))
        rows.append({"model": k, "name": name, "variable_type": config.VARIABLE_TYPES.get(name, "Mixed"), **row})
        tables[name] = model.coefficients()
        tables[name].to_csv(REGRESSIONS / f"model_{k}_{name.lower().replace(' ', '_')}.csv", index=False)
        log.info("Model %d %-18s McFadden R2 %.4f  AUC %d %.4f", k, name, row["mcfadden_r2"], CHECK_YEAR, row["auc_check"])
    baseline = np.full(len(check), fit[config.TARGET].mean())
    rows.append({"model": "-", "name": "Baseline (no predictors)", "auc_check": 0.5,
                 "brier_check": float(brier_score_loss(check[config.TARGET], baseline))})
    summary = pd.DataFrame(rows)
    summary.to_csv(REGRESSIONS / "summary.csv", index=False)

    # Each odds ratio alone (one-predictor models) next to the same one in the combined model
    alone = pd.concat([tables[p].iloc[1:] for p in config.PREDICTORS])
    compare = alone.merge(tables[names[-1]][["term", "odds_ratio", "p_value"]], on="term",
                          suffixes=("_alone", "_combined"))
    compare["combined_vs_alone"] = compare["odds_ratio_combined"] / compare["odds_ratio_alone"]
    compare.to_csv(REGRESSIONS / "alone_vs_combined.csv", index=False)
    return summary


def lr_test(base, bigger):
    """Likelihood-ratio test: does the bigger model fit the fitting data significantly better?"""
    lr, df = 2 * (bigger["log_likelihood"] - base["log_likelihood"]), bigger["coefficients"] - base["coefficients"]
    return {"lr_chi2": lr, "lr_df": df, "lr_p_value": float(chi2.sf(lr, df))}


def added_predictor_test(fit, check, base_predictors, extra):
    """Model `base_predictors` vs the same model plus `extra`: LR test, AUC and Brier on 2024,
    and the coefficients of the extra predictor."""
    _, _, base = fit_and_check(base_predictors, fit, check)
    model, _, bigger = fit_and_check(base_predictors + [extra], fit, check)
    coefs = model.coefficients().query("predictor == @extra")
    return {"added": extra, "base": base, "with_added": bigger, **lr_test(base, bigger),
            "auc_gain": bigger["auc_check"] - base["auc_check"],
            "coefficients": coefs[["level", "reference", "coef", "odds_ratio", "or_ci_low", "or_ci_high",
                                   "p_value"]].to_dict("records")}


def candidate_tests(fit, check):
    """Step 2: screen every extra term on its own, then add them best first while they still help.

    Returns the final predictors and the high-risk threshold (best F0.5 on 2024 for that model)."""
    _, p_final, base = fit_and_check(config.PREDICTORS, fit, check)
    rows = []
    for extra in config.CANDIDATE_PREDICTORS + config.INTERACTIONS:          # a. each on its own
        _, _, bigger = fit_and_check(config.PREDICTORS + [extra], fit, check)
        test = lr_test(base, bigger)
        rows.append({"candidate": extra, "lr_chi2_alone": test["lr_chi2"], "lr_df_alone": test["lr_df"],
                     "lr_p_value_alone": test["lr_p_value"], "auc_gain_alone": bigger["auc_check"] - base["auc_check"],
                     "brier_check_alone": bigger["brier_check"]})
        log.info("Candidate %-32s alone: LR chi2 %8.0f (df %4d)  AUC %d %+.4f", extra, test["lr_chi2"],
                 test["lr_df"], CHECK_YEAR, rows[-1]["auc_gain_alone"])
    table = pd.DataFrame(rows).sort_values("auc_gain_alone", ascending=False).reset_index(drop=True)

    predictors, current = list(config.PREDICTORS), base                     # b. best first, while they help
    table["auc_gain_when_added"], table["joins_final_model"] = np.nan, False
    for i, r in table.iterrows():
        if r["lr_p_value_alone"] >= 0.05 or r["auc_gain_alone"] < config.MIN_AUC_GAIN:
            continue
        _, p, bigger = fit_and_check(predictors + [r["candidate"]], fit, check)
        gain = bigger["auc_check"] - current["auc_check"]
        table.loc[i, "auc_gain_when_added"] = gain
        if lr_test(current, bigger)["lr_p_value"] < 0.05 and gain >= config.MIN_AUC_GAIN:
            predictors.append(r["candidate"])
            current, p_final = bigger, p
            table.loc[i, "joins_final_model"] = True
            log.info("  + %s joins: AUC %d %.4f", r["candidate"], CHECK_YEAR, current["auc_check"])

    threshold = best_fbeta_threshold(check[config.TARGET], p_final)
    results = {"combined_model": base, "final_predictors": predictors, "final_model_check": current, "threshold": threshold,
               "auc_gain_over_combined_model": current["auc_check"] - base["auc_check"],
               "rule": f"screened alone; then added best first if the {CHECK_YEAR} AUC still rises by at least "
                       f"{config.MIN_AUC_GAIN} and LR p < 0.05"}
    table.to_csv(OUT / "candidate_tests.csv", index=False)
    (OUT / "candidate_tests.json").write_text(json.dumps(results, indent=2, default=float) + "\n")
    log.info("Final model: %s  (AUC %d %.4f, all predictors combined %.4f)", " + ".join(predictors), CHECK_YEAR,
             current["auc_check"], base["auc_check"])
    return predictors, threshold


def tree_inputs(fit, check, predictors):
    """Numbers a tree can split on: each category becomes its late rate on the fitting flights
    (unseen categories get the average); numeric predictors stay as they are."""
    average = fit[config.TARGET].mean()
    X_fit, X_check = pd.DataFrame(index=fit.index), pd.DataFrame(index=check.index)
    for col in [p for p in predictors if ":" not in p]:   # trees find interactions by themselves
        if col in NUMERIC_UNITS:
            X_fit[col], X_check[col] = fit[col].astype(float), check[col].astype(float)
        else:
            rates = fit.groupby(fit[col].astype(str), observed=True)[config.TARGET].mean()
            X_fit[col] = fit[col].astype(str).map(rates).astype(float)
            X_check[col] = check[col].astype(str).map(rates).fillna(average).astype(float)
    return X_fit, X_check


def tree_comparison(fit, check, predictors):
    """Step 3: gradient-boosted trees (learn curves and interactions by themselves) vs the logit."""
    _, p_logit, _ = fit_and_check(predictors, fit, check)
    X_fit, X_check = tree_inputs(fit, check, predictors)
    tree = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.1, max_leaf_nodes=63, early_stopping=True,
                                          validation_fraction=0.1, random_state=config.RANDOM_STATE)
    tree.fit(X_fit, fit[config.TARGET])
    p_tree = tree.predict_proba(X_check)[:, 1]
    y = check[config.TARGET]
    results = {"predictors": predictors, "fit_year": FIT_YEAR, "check_year": CHECK_YEAR,
               "logistic_regression": scores(y, p_logit), "gradient_boosted_trees": scores(y, p_tree),
               "trees_used": int(tree.n_iter_)}
    results["auc_difference"] = results["gradient_boosted_trees"]["roc_auc"] - results["logistic_regression"]["roc_auc"]
    (OUT / "tree_comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    log.info("AUC %d: logistic regression %.4f, gradient-boosted trees %.4f", CHECK_YEAR,
             results["logistic_regression"]["roc_auc"], results["gradient_boosted_trees"]["roc_auc"])
    return results


def by_group(test, p):
    """Actual vs predicted late rate (and AUC) within each airline, month, weekday, hour, flight length."""
    rows = []
    for col in [c for c in GROUPS if c in test]:
        frame = pd.DataFrame({"value": test[col].astype(str).to_numpy(), "y": test[config.TARGET].to_numpy(), "p": p})
        for value, g in frame.groupby("value"):
            rows.append({"group": col, "value": value, "flights": len(g), "actual_late_rate": g.y.mean(),
                         "mean_predicted": g.p.mean(),
                         "roc_auc": roc_auc_score(g.y, g.p) if g.y.nunique() == 2 else None})
    return pd.DataFrame(rows)


def busyness_lookup(train):
    """Typical scheduled departures per airport and hour, so the dashboard can fill busyness in."""
    return train.groupby(["Origin", "DepHour"], observed=True)["ScheduledDepartures"].mean().round(1)


def final_test(train, test, threshold, predictors=None):
    """Step 4: fit the final model on all of 2023-2024, test it once on 2025, save it for the dashboard."""
    predictors = predictors or config.PREDICTORS
    model = Logit(predictors).fit(train)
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
        "late_rule": f"{config.DELAY_THRESHOLD_MIN}+ min late, or {config.LATE_SHARE:.0%}+ of the scheduled "
                     "flight time late (whichever is lower)",
        "training": {"years": config.TRAIN_YEARS, **model.stats(), "late_rate": model.late_rate},
        "test": {"years": config.TEST_YEARS, "flights": len(test), "late_rate": float(y.mean()),
                 "model": scores(y, p, threshold), "baseline": scores(y, baseline, threshold)},
    }
    (OUT / "model_metrics.json").write_text(json.dumps(metrics, indent=2, default=float) + "\n")
    bundle = {"model": model, "threshold": threshold, "info": metrics["training"]}
    if "ScheduledDepartures" in predictors:
        bundle["busyness"] = busyness_lookup(train)
    joblib.dump(bundle, OUT / "delay_model.joblib", compress=3)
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
    compare_models(fit, check)
    predictors, threshold = candidate_tests(fit, check)
    tree_comparison(fit, check, predictors)
    final_test(train, test, threshold, predictors)


if __name__ == "__main__":
    main()
