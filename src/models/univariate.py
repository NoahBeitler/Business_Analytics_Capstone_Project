"""Logistic regression one variable at a time, then all variables combined.

All models are fitted on 2023 and scored on 2024 (the 2025 test set is never
used here; the final model is tested once in src/models/evaluate.py):

1. One variable at a time: a separate logistic regression for each of the 7
   predictors on its own (e.g. ArrDel15 ~ Month). Shows how much each predictor
   can explain by itself. Listed best first.
2. All variables combined: the 8th and last model uses all 7 predictors
   together (ArrDel15 ~ Reporting_Airline + Origin + Dest + Month + DayOfWeek
   + Distance + CRSElapsedTime), the same logistic regression src/models/train.py fits.

Optional (--step-by-step): between the two, add the variables one at a time
(best single variable first) to show how much each one adds once the others
are already in the model.

Every model uses the same settings (C=1, no class weights) and the same
preprocessing as train.py, so the numbers are comparable.

Outputs (in models/):
    variable_by_variable.csv        one row per model, ending with all variables combined
    variable_by_variable.json       the same results, plus the run settings
    univariate_odds_ratios.csv      odds ratios from each single-variable model

Usage (from the repo root, after src.features.build_features):
    python -m src.models.univariate                  # all training flights
    python -m src.models.univariate --sample 0.2     # 20% sample, much faster
    python -m src.models.univariate --step-by-step   # also show the build-up
"""

# Owner: Noach (Kobi uses the results for the predictor checks)

import argparse
import json
import time

import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

from src import config
from src.models.evaluate import odds_ratio_table
from src.models.train import SELECTION_FIT_YEARS, SELECTION_VALIDATE_YEAR, build_pipeline, load_training_data
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

ALL_COMBINED = "All variables combined"


def score(y_true, proba):
    """Metrics on the 2024 flights for one model."""
    return {
        "roc_auc": float(roc_auc_score(y_true, proba)),
        "pr_auc": float(average_precision_score(y_true, proba)),
        "brier": float(brier_score_loss(y_true, proba)),
        "log_loss": float(log_loss(y_true, proba, labels=[0, 1])),
    }


def fit_and_score(predictors, fit_part, val_part):
    """Fit a logistic regression on the given predictors and score it on 2024."""
    start = time.time()
    pipe = build_pipeline(predictors=predictors)
    pipe.fit(fit_part[predictors], fit_part[config.TARGET])
    proba = pipe.predict_proba(val_part[predictors])[:, 1]
    result = score(val_part[config.TARGET], proba)
    result["coefficients"] = int(pipe.named_steps["model"].coef_.shape[1])
    result["seconds"] = round(time.time() - start, 1)
    return pipe, result


def run(train_path=None, out_dir=None, sample=None, predictors=None, step_by_step=False):
    """Fit each variable alone, then all combined; write the result tables. Returns the table."""
    out_dir = ensure_dir(out_dir or config.MODELS_DIR)
    predictors = list(predictors or config.PREDICTORS)

    df = load_training_data(train_path, sample)
    fit_part = df[df["Year"].isin(SELECTION_FIT_YEARS)]
    val_part = df[df["Year"] == SELECTION_VALIDATE_YEAR]
    if fit_part.empty or val_part.empty:
        raise ValueError(f"Need flights from {SELECTION_FIT_YEARS} and {SELECTION_VALIDATE_YEAR}")
    y_val = val_part[config.TARGET]
    log.info("Fit on %s (%d flights), score on %s (%d flights)",
             SELECTION_FIT_YEARS, len(fit_part), SELECTION_VALIDATE_YEAR, len(val_part))

    # Baseline: the 2023 late rate for every 2024 flight (no predictors)
    base_rate = float(fit_part[config.TARGET].mean())
    baseline = score(y_val, pd.Series(base_rate, index=y_val.index))
    baseline["roc_auc"] = 0.5  # every flight gets the same probability
    baseline_row = {"stage": "0 baseline", "model": "Baseline (no variables)",
                    "variable_type": "", "predictors": "(none)", "n_predictors": 0, **baseline,
                    "coefficients": 0, "seconds": 0.0}

    # 1. One variable at a time
    log.info("One variable at a time (%d models)", len(predictors))
    single, odds_tables = {}, []
    for p in predictors:
        pipe, single[p] = fit_and_score([p], fit_part, val_part)
        odds = odds_ratio_table(pipe)
        odds.insert(0, "model_variable", p)
        odds_tables.append(odds)
        log.info("  %-18s ROC AUC %.4f  Brier %.4f", p, single[p]["roc_auc"], single[p]["brier"])

    order = sorted(predictors, key=lambda p: single[p]["roc_auc"], reverse=True)
    rows = [baseline_row] + [
        {"stage": "1 one variable", "model": p, "variable_type": config.VARIABLE_TYPES[p],
         "predictors": p, "n_predictors": 1, **single[p]}
        for p in order
    ]

    # Optional: add the variables one at a time, best single variable first
    if step_by_step:
        log.info("Step by step, in this order: %s", ", ".join(order))
        for k in range(2, len(order)):
            used = order[:k]
            _, result = fit_and_score(used, fit_part, val_part)
            rows.append({"stage": "2 step by step", "model": f"+ {order[k - 1]}",
                         "variable_type": config.VARIABLE_TYPES[order[k - 1]],
                         "predictors": " + ".join(used), "n_predictors": k, **result})
            log.info("  + %-18s (%2d variables) ROC AUC %.4f", order[k - 1], k, result["roc_auc"])

    # 2. All variables combined (the last model)
    _, combined = fit_and_score(order, fit_part, val_part)
    rows.append({"stage": "3 all variables", "model": ALL_COMBINED, "variable_type": "Mixed",
                 "predictors": " + ".join(order), "n_predictors": len(order), **combined})

    table = pd.DataFrame(rows)
    table["brier_improvement_over_baseline"] = baseline["brier"] - table["brier"]
    table["roc_auc_vs_best_single"] = table["roc_auc"] - single[order[0]]["roc_auc"]
    table.to_csv(out_dir / "variable_by_variable.csv", index=False)
    pd.concat(odds_tables, ignore_index=True).to_csv(out_dir / "univariate_odds_ratios.csv", index=False)

    summary = {
        "fit_years": SELECTION_FIT_YEARS,
        "score_year": SELECTION_VALIDATE_YEAR,
        "fit_rows": len(fit_part),
        "score_rows": len(val_part),
        "sample_fraction": sample or 1.0,
        "settings": {"C": 1.0, "class_weight": None},
        "baseline_late_rate": base_rate,
        "single_variable_ranking": [{"predictor": p, "variable_type": config.VARIABLE_TYPES[p],
                                     **single[p]} for p in order],
        "all_variables_combined": rows[-1],
        "models": rows,
    }
    (out_dir / "variable_by_variable.json").write_text(json.dumps(summary, indent=2) + "\n")
    log.info("All variables combined: ROC AUC %.4f (best single variable: %s, %.4f)",
             combined["roc_auc"], order[0], single[order[0]]["roc_auc"])
    log.info("Wrote variable_by_variable.csv, variable_by_variable.json, "
             "univariate_odds_ratios.csv to %s", out_dir)
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sample", type=float, default=None,
                        help="use this random fraction of the training flights (e.g. 0.2)")
    parser.add_argument("--step-by-step", action="store_true",
                        help="also add the variables one at a time before the all-variables model")
    args = parser.parse_args()
    run(sample=args.sample, step_by_step=args.step_by_step)


if __name__ == "__main__":
    main()
