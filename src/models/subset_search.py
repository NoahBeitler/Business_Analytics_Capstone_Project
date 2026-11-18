"""Best-subset search: every combination of the model's predictors, from 1 to all of them.

    python -m src.models.subset_search                 # search on a 10% sample, confirm leaders on every flight
    python -m src.models.subset_search --sample 0.2    # a different sample size for the search

Why: models 1-8 (src/models/run.py) compare each predictor alone with all of them together.
This asks the question in between: is there a smaller group of predictors that does as well
as model 8? With 7 predictors there are 2^7 - 1 = 127 groups.

How (same rules as models 1-8, so the numbers are comparable):
1. Search: every group is fitted on 2023 and scored on 2024, with the team's Logit and the
   same random sample as `python -m src.models.run --sample 0.1`. 2025 is never used.
   Scores: ROC AUC and Brier on 2024 (out of sample) and BIC on 2023 (fit, penalised for size).
2. Contribution of each predictor: for every group that contains it, the 2024 AUC with it minus
   the AUC of the same group without it (63 pairs per predictor).
3. Confirm: the leaders are refitted on every 2023 flight and scored on every 2024 flight,
   so the choice does not depend on the sample.
   Leaders = best group of each size from 3 up, plus the most compact group whose AUC is within
   COMPACT_TOLERANCE of the best.

-> models/subset_search/all_subsets.csv, best_by_size.csv, predictor_contribution.csv,
   confirmed_all_flights.csv (shown in section 4a of notebooks/06_modeling.ipynb)
"""

# Owner: Ron

import argparse
import itertools

import pandas as pd

from src import config
from src.models import run
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.MODELS_DIR / "subset_search"
KEEP = ["coefficients", "log_likelihood", "mcfadden_r2", "aic", "bic", "auc_check", "brier_check"]
COMPACT_TOLERANCE = 0.005   # "about as good": 2024 AUC within 0.005 of the best group


def split(train):
    """Fit on 2023, check on 2024 (the same years as models 1-8)."""
    return train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]


def score(predictors, fit, check):
    """One row of results for one group of predictors."""
    _, _, row = run.fit_and_check(list(predictors), fit, check)
    return {"size": len(predictors), "predictors": " + ".join(predictors), **{k: row[k] for k in KEEP}}


def search(fit, check, predictors=None):
    """Fit and score every non-empty group of predictors."""
    predictors = predictors or config.PREDICTORS
    rows = []
    for k in range(1, len(predictors) + 1):
        for group in itertools.combinations(predictors, k):
            rows.append(score(group, fit, check))
            log.info("%d predictors  AUC %d %.4f  %s", k, run.CHECK_YEAR, rows[-1]["auc_check"], rows[-1]["predictors"])
    return pd.DataFrame(rows).sort_values("auc_check", ascending=False).reset_index(drop=True)


def contribution(results, predictors=None):
    """Average 2024 AUC gain from adding each predictor to a group that does not have it."""
    predictors = predictors or config.PREDICTORS
    auc = dict(zip(results["predictors"], results["auc_check"]))
    rows = []
    for p in predictors:
        gains = []
        for group, value in auc.items():
            names = group.split(" + ")
            if p in names and len(names) > 1:
                gains.append(value - auc[" + ".join(n for n in predictors if n in names and n != p)])
        gains = pd.Series(gains)
        rows.append({"predictor": p, "pairs": len(gains), "mean_auc_gain": gains.mean(),
                     "min_auc_gain": gains.min(), "max_auc_gain": gains.max()})
    return pd.DataFrame(rows).sort_values("mean_auc_gain", ascending=False).reset_index(drop=True)


def best_by_size(results):
    """The best group of each size (highest 2024 AUC)."""
    best = results.loc[results.groupby("size")["auc_check"].idxmax()]
    return best.sort_values("size").reset_index(drop=True)


def leaders(results):
    """The groups to confirm on every flight."""
    best = best_by_size(results)
    best = best[best["size"] >= 3]
    close = results[results["auc_check"] >= results["auc_check"].max() - COMPACT_TOLERANCE]
    compact = close.sort_values(["coefficients", "auc_check"], ascending=[True, False]).head(1)
    return pd.concat([best, compact]).drop_duplicates("predictors")["predictors"].tolist()


def main():
    parser = argparse.ArgumentParser(description="Best-subset search over the model's predictors")
    parser.add_argument("--sample", type=float, default=0.1, help="random fraction of flights for the search")
    args = parser.parse_args()
    ensure_dir(OUT)

    fit, check = split(run.load(args.sample)[0])
    log.info("Search on a %.0f%% sample: fit %d flights (%d), check %d flights (%d)",
             100 * args.sample, len(fit), run.FIT_YEAR, len(check), run.CHECK_YEAR)
    results = search(fit, check)
    results.to_csv(OUT / "all_subsets.csv", index=False)
    best_by_size(results).to_csv(OUT / "best_by_size.csv", index=False)
    contribution(results).to_csv(OUT / "predictor_contribution.csv", index=False)

    groups = leaders(results)
    fit, check = split(run.load()[0])
    log.info("Confirm %d leaders on every flight: fit %d, check %d", len(groups), len(fit), len(check))
    confirmed = pd.DataFrame([score(g.split(" + "), fit, check) for g in groups])
    confirmed = confirmed.sort_values("auc_check", ascending=False).reset_index(drop=True)
    confirmed.to_csv(OUT / "confirmed_all_flights.csv", index=False)
    for r in confirmed.itertuples():
        log.info("All flights: AUC %.4f  Brier %.5f  BIC %.0f  %d coefficients  %s",
                 r.auc_check, r.brier_check, r.bic, r.coefficients, r.predictors)


if __name__ == "__main__":
    main()
