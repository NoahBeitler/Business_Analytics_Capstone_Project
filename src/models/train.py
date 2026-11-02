"""Train the delay-probability model (binary logistic regression on ArrDel15).

Steps (see PROJECT_PLAN.md sections 4.3 and 4.4):
1. Load data/processed/model_train.parquet (2023-2024, flights with a valid ArrDel15).
2. Model selection inside the training years only (docs/modeling_day_plan.md):
   fit each candidate on 2023 and score it on 2024, so we never learn from the
   future. Candidates compare the default model with class_weight="balanced"
   and regularization strengths C = 0.01, 0.1, 1.
3. Pick the probability threshold that maximizes F1 on 2024.
4. Refit the chosen model on all of 2023-2024 and save it with its threshold
   to models/delay_model.joblib. The 2025 test set is NOT touched here; it is
   used once in src/models/evaluate.py.

Pipeline:
    categorical predictors -> one-hot; categories with fewer than
        MIN_CATEGORY_FLIGHTS training flights (e.g. small routes) are grouped
        into one "infrequent" column ("Other"), and categories never seen in training
        (e.g. a route new in 2025) fall into that same column
    config.SCALED_PREDICTORS (Distance, CRSElapsedTime) -> standard scaling
    config.BINARY_PREDICTORS (none in the current spec) -> passed through as 0/1
The predictor lists live in src/config.py, so the final spec is changed there.

Usage (from the repo root, after src.features.build_features):
    python -m src.models.train                 # full training data
    python -m src.models.train --sample 0.1    # 10% random sample, for slower laptops
    python -m src.models.train --no-tuning     # skip model selection, use the defaults
"""

# Owner: Noach (Nadav decides the model specification)

import argparse
import json
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, precision_recall_curve, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src import config
from src.utils import ensure_dir, get_logger, require_file

log = get_logger(__name__)

# Categories with fewer training flights than this are grouped into "Other"
MIN_CATEGORY_FLIGHTS = 1000

# Model selection inside the training years: fit on the earlier year(s), validate on the last
SELECTION_FIT_YEARS = config.TRAIN_YEARS[:-1]   # 2023
SELECTION_VALIDATE_YEAR = config.TRAIN_YEARS[-1]  # 2024

# Candidates compared on 2024
CANDIDATE_C = [0.01, 0.1, 1.0]
CANDIDATE_CLASS_WEIGHT = [None, "balanced"]
DEFAULT_PARAMS = {"C": 1.0, "class_weight": None}

# If two candidates are this close on ROC AUC, prefer the unweighted model:
# its probabilities match real delay rates, which the dashboard shows to users.
AUC_TIE = 0.001


def as_categories(X):
    """Turn every categorical predictor into a category column with text labels.

    Numbers such as Month (1) and DayOfWeek (5) become the labels "1" and "5", so
    training data, test data, and dashboard inputs all use the same labels.
    Category columns keep memory low on millions of rows.
    """
    X = pd.DataFrame(X).copy()
    for col in X.columns:
        values = X[col]
        if pd.api.types.is_numeric_dtype(values) and not isinstance(values.dtype, pd.CategoricalDtype):
            values = values.astype("Int64")
        values = values.astype("category")
        X[col] = values.cat.rename_categories([str(c) for c in values.cat.categories])
    return X


def build_pipeline(C=1.0, class_weight=None, predictors=None):
    """Preprocessing + logistic regression, fitted on training data only.

    predictors: the columns to use (default: all of config.PREDICTORS). Pass a
    subset, e.g. ["Month"], to fit a model on fewer variables.
    """
    predictors = config.PREDICTORS if predictors is None else predictors
    categorical_cols = [p for p in config.CATEGORICAL_PREDICTORS if p in predictors]
    scaled_cols = [p for p in config.SCALED_PREDICTORS if p in predictors]
    binary_cols = [p for p in config.BINARY_PREDICTORS if p in predictors]
    unknown = set(predictors) - set(categorical_cols + scaled_cols + binary_cols)
    if unknown:
        raise ValueError(f"Not predictors in src/config.py: {sorted(unknown)}")

    categorical = Pipeline([
        ("labels", FunctionTransformer(as_categories, feature_names_out="one-to-one")),
        ("onehot", OneHotEncoder(
            handle_unknown="infrequent_if_exist",
            min_frequency=MIN_CATEGORY_FLIGHTS,
            sparse_output=True,
        )),
    ])
    blocks = []
    if categorical_cols:
        blocks.append(("cat", categorical, categorical_cols))
    if scaled_cols:
        blocks.append(("num", StandardScaler(), scaled_cols))
    if binary_cols:
        blocks.append(("bin", "passthrough", binary_cols))
    preprocess = ColumnTransformer(blocks)
    model = LogisticRegression(
        C=C, class_weight=class_weight, solver="lbfgs", max_iter=1000,
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def load_training_data(path=None, sample=None):
    """Load the 2023-2024 model table, optionally a random sample of it."""
    df = pd.read_parquet(require_file(path or config.TRAIN_FILE))
    if sample is not None and sample < 1:
        df = df.sample(frac=sample, random_state=config.RANDOM_STATE).reset_index(drop=True)
    df["FlightDate"] = pd.to_datetime(df["FlightDate"])
    return df


def best_f1_threshold(y_true, proba):
    """Probability cut-off that gives the highest F1 for the 'late' class."""
    precision, recall, thresholds = precision_recall_curve(y_true, proba)
    f1 = 2 * precision * recall / np.clip(precision + recall, 1e-12, None)
    best = int(np.nanargmax(f1[:-1]))  # the last point has no threshold
    return float(thresholds[best]), float(f1[best])


def select_model(df, candidates):
    """Fit each candidate on 2023 and score it on 2024."""
    fit_part = df[df["Year"].isin(SELECTION_FIT_YEARS)]
    val_part = df[df["Year"] == SELECTION_VALIDATE_YEAR]
    if fit_part.empty or val_part.empty or val_part[config.TARGET].nunique() < 2:
        raise ValueError(f"Model selection needs flights from {SELECTION_FIT_YEARS} "
                         f"and {SELECTION_VALIDATE_YEAR}")

    X_fit, y_fit = fit_part[config.PREDICTORS], fit_part[config.TARGET]
    X_val, y_val = val_part[config.PREDICTORS], val_part[config.TARGET]
    log.info("Model selection: fit on %s (%d flights), validate on %s (%d flights)",
             SELECTION_FIT_YEARS, len(fit_part), SELECTION_VALIDATE_YEAR, len(val_part))

    results = []
    for params in candidates:
        start = time.time()
        pipe = build_pipeline(**params).fit(X_fit, y_fit)
        proba = pipe.predict_proba(X_val)[:, 1]
        result = {
            **params,
            "roc_auc": float(roc_auc_score(y_val, proba)),
            "log_loss": float(log_loss(y_val, proba)),
            "seconds": round(time.time() - start, 1),
        }
        result["threshold"], result["f1"] = best_f1_threshold(y_val, proba)
        results.append(result)
        log.info("  C=%s class_weight=%s: ROC AUC %.4f, log loss %.4f, best F1 %.4f at %.3f",
                 params["C"], params["class_weight"], result["roc_auc"], result["log_loss"],
                 result["f1"], result["threshold"])

    top_auc = max(r["roc_auc"] for r in results)
    near_top = [r for r in results if r["roc_auc"] >= top_auc - AUC_TIE]
    unweighted = [r for r in near_top if r["class_weight"] is None]
    chosen = max(unweighted or near_top, key=lambda r: r["roc_auc"])
    return chosen, results, {"fit_rows": len(fit_part), "validate_rows": len(val_part)}


def coefficient_count(pipe):
    return int(pipe.named_steps["model"].coef_.shape[1])


def train(train_path=None, model_path=None, metrics_path=None, sample=None, tuning=True):
    """Select, fit, and save the model. Returns the saved bundle."""
    model_path = model_path or config.MODELS_DIR / "delay_model.joblib"
    metrics_path = metrics_path or config.MODELS_DIR / "model_metrics.json"
    ensure_dir(model_path.parent)

    df = load_training_data(train_path, sample)
    late_rate = float(df[config.TARGET].mean())
    log.info("Loaded %d training flights (%s to %s), late-arrival rate %.1f%%",
             len(df), df["FlightDate"].min().date(), df["FlightDate"].max().date(), 100 * late_rate)

    selection = None
    if tuning:
        candidates = [{"C": c, "class_weight": w}
                      for w in CANDIDATE_CLASS_WEIGHT for c in CANDIDATE_C]
        chosen, results, sizes = select_model(df, candidates)
        params = {"C": chosen["C"], "class_weight": chosen["class_weight"]}
        threshold = chosen["threshold"]
        selection = {"fit_years": SELECTION_FIT_YEARS, "validate_year": SELECTION_VALIDATE_YEAR,
                     **sizes,
                     "candidates": results, "chosen": params}
        log.info("Chosen: C=%s class_weight=%s, threshold %.3f",
                 params["C"], params["class_weight"], threshold)
    else:
        params = dict(DEFAULT_PARAMS)
        threshold = 0.5
        log.info("Skipping model selection; using %s and threshold 0.5", params)

    start = time.time()
    pipe = build_pipeline(**params).fit(df[config.PREDICTORS], df[config.TARGET])
    log.info("Fitted final model on all %d training flights in %.0f s (%d coefficients)",
             len(df), time.time() - start, coefficient_count(pipe))

    encoder = pipe.named_steps["preprocess"].named_transformers_["cat"].named_steps["onehot"]
    frequent = {}
    for col, cats, infreq in zip(config.CATEGORICAL_PREDICTORS, encoder.categories_,
                                 encoder.infrequent_categories_):
        rare = set(infreq) if infreq is not None else set()
        frequent[col] = [str(c) for c in cats if c not in rare]

    info = {
        "model": "LogisticRegression",
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "train_years": config.TRAIN_YEARS,
        "train_rows": len(df),
        "sample_fraction": sample or 1.0,
        "train_late_rate": late_rate,
        "predictors": config.PREDICTORS,
        "categorical_predictors": config.CATEGORICAL_PREDICTORS,
        "variable_types": {p: config.VARIABLE_TYPES[p] for p in config.PREDICTORS + [config.TARGET]},
        "min_category_flights": MIN_CATEGORY_FLIGHTS,
        "params": params,
        "threshold": threshold,
        "threshold_rule": f"max F1 on {SELECTION_VALIDATE_YEAR}" if tuning else "default 0.5",
        "coefficients": coefficient_count(pipe),
        "selection": selection,
    }
    bundle = {"pipeline": pipe, "threshold": threshold, "frequent_categories": frequent, "info": info}
    joblib.dump(bundle, model_path, compress=3)
    log.info("Saved model to %s", model_path)

    metrics_path.write_text(json.dumps({"training": info}, indent=2) + "\n")
    log.info("Wrote training details to %s (test results are added by src.models.evaluate)",
             metrics_path)
    return bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sample", type=float, default=None,
                        help="train on this random fraction of the training flights (e.g. 0.1)")
    parser.add_argument("--no-tuning", action="store_true",
                        help="skip model selection and use C=1, no class weights, threshold 0.5")
    args = parser.parse_args()
    train(sample=args.sample, tuning=not args.no_tuning)


if __name__ == "__main__":
    main()
