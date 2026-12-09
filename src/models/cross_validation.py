"""5-fold cross-validation of models 1-14:  python -m src.models.cross_validation --sample 0.1

Data: the training years 2023-2024 only (2025 stays untouched for the one final test).
Each model is fitted 5 times, each time on 4/5 of the flights, and scored on the 1/5 it did not see,
so every flight is used for validation exactly once. Reported per model: the mean and standard
deviation of the 5 validation scores (ROC AUC, Brier score, log loss).

Two ways to make the 5 folds:
  random      stratified 5-fold: flights shuffled at random, each fold with the same late rate.
              The standard k-fold cross-validation.
  time        5 consecutive blocks of the calendar (about 5 months each). Each fold is validated on
              a period the model did not see, closer to real use (predicting future flights).
If the two agree, the model's score does not depend on how the flights are split; the random folds
usually score slightly higher, because flights from the same days share weather and outages.

-> models/cross_validation/folds.csv (one row per model, scheme and fold), summary.csv (mean, sd)
"""

# Owner: Noach

import argparse

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from src import config
from src.models import run
from src.models.logit import Logit
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.MODELS_DIR / "cross_validation"
K = 5
SCHEMES = ["random", "time"]


def models():
    """One model per predictor (models 1-13) and all of them combined (model 14), as in src/models/run.py."""
    names = config.PREDICTORS + [f"All {len(config.PREDICTORS)} combined"]
    return [(k, name, config.PREDICTORS if k == len(names) else [name]) for k, name in enumerate(names, start=1)]


def folds(train, scheme, k=K):
    """A list of (fit positions, validation positions) for each of the k folds."""
    if scheme == "random":
        splitter = StratifiedKFold(n_splits=k, shuffle=True, random_state=config.RANDOM_STATE)
        return list(splitter.split(np.zeros(len(train)), train[config.TARGET]))
    if scheme == "time":
        order = np.argsort(pd.to_datetime(train["FlightDate"]).to_numpy(), kind="stable")
        blocks = np.array_split(order, k)
        return [(np.sort(np.concatenate(blocks[:i] + blocks[i + 1:])), np.sort(blocks[i])) for i in range(k)]
    raise ValueError(f"Unknown scheme {scheme!r}: use 'random' or 'time'")


def cross_validate(train, schemes=SCHEMES, k=K):
    """Fit and score every model on every fold. Returns (folds table, summary table)."""
    rows = []
    for scheme in schemes:
        for fold, (fit_idx, val_idx) in enumerate(folds(train, scheme, k), start=1):
            fit, val = train.iloc[fit_idx], train.iloc[val_idx]
            dates = pd.to_datetime(val["FlightDate"])
            for number, name, predictors in models():
                p = Logit(predictors).fit(fit).predict_proba(val)
                y = val[config.TARGET].to_numpy()
                rows.append({"scheme": scheme, "fold": fold, "model": number, "name": name,
                             "fit_flights": len(fit), "validation_flights": len(val),
                             "validation_from": dates.min().date().isoformat(),
                             "validation_to": dates.max().date().isoformat(),
                             "validation_late_rate": float(y.mean()),
                             "auc": float(roc_auc_score(y, p)), "brier": float(brier_score_loss(y, p)),
                             "log_loss": float(log_loss(y, p, labels=[0, 1]))})
            log.info("%s fold %d: combined model AUC %.4f (validation %s to %s)", scheme, fold, rows[-1]["auc"],
                     rows[-1]["validation_from"], rows[-1]["validation_to"])
    table = pd.DataFrame(rows)
    summary = (table.groupby(["scheme", "model", "name"], sort=False)
               .agg(auc_mean=("auc", "mean"), auc_sd=("auc", "std"), auc_min=("auc", "min"), auc_max=("auc", "max"),
                    brier_mean=("brier", "mean"), brier_sd=("brier", "std"),
                    log_loss_mean=("log_loss", "mean"), log_loss_sd=("log_loss", "std"))
               .reset_index())
    return table, summary


def main():
    parser = argparse.ArgumentParser(description="5-fold cross-validation of models 1-14 on 2023-2024")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    parser.add_argument("--schemes", nargs="+", default=SCHEMES, choices=SCHEMES)
    args = parser.parse_args()
    ensure_dir(OUT)
    train, _ = run.load(args.sample)
    table, summary = cross_validate(train, args.schemes)
    table.to_csv(OUT / "folds.csv", index=False)
    summary.to_csv(OUT / "summary.csv", index=False)
    for r in summary.itertuples():
        log.info("%-6s model %d %-18s AUC %.4f ± %.4f   Brier %.4f ± %.4f", r.scheme, r.model, r.name,
                 r.auc_mean, r.auc_sd, r.brier_mean, r.brier_sd)


if __name__ == "__main__":
    main()
