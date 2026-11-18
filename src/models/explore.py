"""Explore the 7 predictors: how they relate to each other, and how well every subset of them predicts.

    python -m src.models.explore --sample 0.1            # every subset of 1-7 predictors (127 models)
    python -m src.models.explore --sample 0.1 --sizes 3 4

1. Association between predictors (fit year, 2023): Cramér's V for every pair (0 = unrelated,
   1 = one decides the other). All 7 are qualitative, so this plays the role of a correlation
   matrix; a high value means two predictors carry overlapping information.
   -> models/exploration/predictor_association.csv
2. Subset search: a logistic regression for every combination of the chosen sizes, fit on 2023
   and checked on 2024 (AUC, Brier, McFadden R², AIC, BIC).
   -> models/exploration/subsets.csv
3. Patterns: the best subset of each size, and for each predictor how much it adds on average
   (AUC of subsets with it minus the same subsets without it) and how often it is in the top 10.
   -> models/exploration/best_by_size.csv, predictor_patterns.csv
"""

# Owner: Noach

import argparse
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

from src import config
from src.models import run
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.MODELS_DIR / "exploration"


def cramers_v(a, b):
    """Strength of the link between two qualitative variables, 0 to 1 (bias not corrected)."""
    counts = pd.crosstab(a, b)
    if min(counts.shape) < 2:
        return np.nan
    chi2 = chi2_contingency(counts, correction=False)[0]
    return float(np.sqrt(chi2 / (counts.to_numpy().sum() * (min(counts.shape) - 1))))


def predictor_association(fit, predictors=None):
    """Cramér's V for every pair of predictors, as a square table."""
    predictors = predictors or config.PREDICTORS
    labels = {p: fit[p].astype(str) for p in predictors}
    table = pd.DataFrame(1.0, index=predictors, columns=predictors)
    for a, b in combinations(predictors, 2):
        table.loc[a, b] = table.loc[b, a] = cramers_v(labels[a], labels[b])
    return table


def subset_search(fit, check, sizes=range(1, len(config.PREDICTORS) + 1)):
    """One model per subset of the predictors: fit on `fit`, scored on `check`."""
    rows = []
    for size in sizes:
        for subset in combinations(config.PREDICTORS, size):
            _, _, row = run.fit_and_check(list(subset), fit, check)
            rows.append({"size": size, **{p: int(p in subset) for p in config.PREDICTORS}, **row})
            log.info("%d predictors  AUC %d %.4f  %s", size, run.CHECK_YEAR, row["auc_check"], " + ".join(subset))
    return pd.DataFrame(rows).sort_values(["size", "auc_check"], ascending=[True, False]).reset_index(drop=True)


def patterns(subsets, top=10):
    """For each predictor: average AUC gain from adding it, and its share of the top subsets per size."""
    rows = []
    for p in config.PREDICTORS:
        others = [q for q in config.PREDICTORS if q != p]
        key = subsets[others].astype(str).agg("".join, axis=1)
        with_p = subsets[subsets[p] == 1].set_index(key[subsets[p] == 1])["auc_check"]
        without = subsets[subsets[p] == 0].set_index(key[subsets[p] == 0])["auc_check"]
        paired = pd.concat([with_p.rename("with"), without.rename("without")], axis=1, join="inner")
        row = {"predictor": p, "avg_auc_gain_when_added": float((paired["with"] - paired["without"]).mean()),
               "pairs_compared": len(paired)}
        for size, group in subsets.groupby("size"):
            if len(group) > top:
                row[f"share_of_top_{top}_size_{size}"] = float(group.nlargest(top, "auc_check")[p].mean())
        rows.append(row)
    return pd.DataFrame(rows).sort_values("avg_auc_gain_when_added", ascending=False).reset_index(drop=True)


def best_by_size(subsets):
    best = subsets.loc[subsets.groupby("size")["auc_check"].idxmax()].copy()
    best["predictors_in_subset"] = best["predictors"]
    best["share_of_best_gain"] = (best["auc_check"] - 0.5) / (best["auc_check"].max() - 0.5)   # AUC above 0.5
    return best[["size", "predictors_in_subset", "coefficients", "auc_check", "brier_check", "mcfadden_r2",
                 "aic", "bic", "share_of_best_gain"]].reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Predictor associations and subset search")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    parser.add_argument("--sizes", type=int, nargs="+", default=list(range(1, len(config.PREDICTORS) + 1)),
                        help="subset sizes to fit (default: all, 127 models)")
    args = parser.parse_args()

    ensure_dir(OUT)
    train, _ = run.load(args.sample)
    fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]

    association = predictor_association(fit)
    association.to_csv(OUT / "predictor_association.csv")
    pairs = association.where(np.triu(np.ones(association.shape, dtype=bool), k=1)).stack().sort_values(ascending=False)
    log.info("Most related predictor pairs (Cramér's V): %s",
             ", ".join(f"{a}-{b} {v:.2f}" for (a, b), v in pairs.head(3).items()))

    subsets = subset_search(fit, check, args.sizes)
    subsets.to_csv(OUT / "subsets.csv", index=False)
    best = best_by_size(subsets)
    best.to_csv(OUT / "best_by_size.csv", index=False)
    patterns(subsets).to_csv(OUT / "predictor_patterns.csv", index=False)
    for r in best.itertuples():
        log.info("Best %d-predictor model: AUC %d %.4f  %s", r.size, run.CHECK_YEAR, r.auc_check, r.predictors_in_subset)


if __name__ == "__main__":
    main()
