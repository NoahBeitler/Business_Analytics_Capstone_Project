"""How the 13 predictors (7 schedule + 6 weather) relate to each other.

    python -m src.models.explore --sample 0.1

Association between predictors (fit year, 2023): Cramér's V for every pair (0 = unrelated,
1 = one decides the other). All 13 are qualitative, so this plays the role of a correlation
matrix; a high value means two predictors carry overlapping information.
-> models/exploration/predictor_association.csv

The model for every subset of the predictors is in src/models/subset_search.py.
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


def main():
    parser = argparse.ArgumentParser(description="Predictor associations")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    args = parser.parse_args()

    ensure_dir(OUT)
    train, _ = run.load(args.sample)
    fit = train[train["Year"] == run.FIT_YEAR]

    association = predictor_association(fit)
    association.to_csv(OUT / "predictor_association.csv")
    pairs = association.where(np.triu(np.ones(association.shape, dtype=bool), k=1)).stack().sort_values(ascending=False)
    log.info("Most related predictor pairs (Cramér's V): %s",
             ", ".join(f"{a}-{b} {v:.2f}" for (a, b), v in pairs.head(3).items()))

if __name__ == "__main__":
    main()
