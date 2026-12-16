"""Confusion matrix of the final model: how often its "high risk" warnings are right.

    python -m src.models.confusion --sample 0.1   # 10% of the flights, as the team's 2025 test (table5)
    python -m src.models.confusion                # every flight (the 2023-2024 fit needs more than 8 GB of memory)

The model gives each flight a chance of arriving late. A cut-off turns that into yes/no:
chance >= cut-off -> "high risk". The confusion matrix counts the four outcomes:
    true positive  (tp): flagged, and it was late        false positive (fp): flagged, but on time
    false negative (fn): not flagged, but it was late    true negative  (tn): not flagged, on time
From those:
    precision = tp / (tp + fp)   when we warn, how often the flight is really late
    recall    = tp / (tp + fn)   of the late flights, how many we warned about
    flagged   = (tp + fp) / all  share of flights that get a warning
    accuracy  = (tp + tn) / all  (misleading here: "always on time" scores 1 - late rate)

Same rules as src/models/run.py, so the 2025 numbers are comparable:
1. Choose the cut-offs on 2024: the final model's predictors are fitted on 2023 and scored on
   2024. Cut-offs = the team's best-F0.5 cut-off (run.best_fbeta_threshold; precision counts twice as
   much as recall, team vote Dec 8, 2026), the best-F1 cut-off for comparison, plus "flag the riskiest
   10/20/30/50% of flights" (the 2024 chance that marks that share).
2. Test once on 2025: refit on all of 2023-2024, score 2025 with the SAME cut-off values.

-> models/confusion_matrix/cutoffs_2024.csv, test_2025.csv, and
   reports/figures/confusion_matrix_2025.png (the team's best-F0.5 cut-off) and
   confusion_matrix_2025_old_vs_new.png (the old best-F1 cut-off next to it)
"""

# Owner: Ron

import argparse
import gc
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import config
from src.models import run
from src.models.logit import Logit
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.MODELS_DIR / "confusion_matrix"
FIGURE = config.FIGURES_DIR / "confusion_matrix_2025.png"
COMPARE_FIGURE = config.FIGURES_DIR / "confusion_matrix_2025_old_vs_new.png"
FLAG_SHARES = [0.10, 0.20, 0.30, 0.50]   # "flag the riskiest X% of flights"


def confusion(y, p, cutoff):
    """The four counts and the scores built from them, at one cut-off."""
    y = np.asarray(y).astype(bool)
    flagged = np.asarray(p) >= cutoff
    tp = int((flagged & y).sum())
    fp = int((flagged & ~y).sum())
    fn = int((~flagged & y).sum())
    tn = int((~flagged & ~y).sum())
    n = tp + fp + fn + tn
    return {"cutoff": float(cutoff), "flights": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "flagged_share": (tp + fp) / n,
            "accuracy": (tp + tn) / n,
            "late_rate": (tp + fn) / n}


def cutoffs(y, p):
    """Cut-off name -> value, chosen on the 2024 check year."""
    out = {"best F0.5 (team)": run.best_fbeta_threshold(y, p), "best F1": run.best_f1_threshold(y, p)}
    for share in FLAG_SHARES:
        out[f"riskiest {share:.0%}"] = float(np.quantile(p, 1 - share))
    return out


def table(y, p, chosen):
    """One row per cut-off."""
    return pd.DataFrame([{"rule": name, **confusion(y, p, value)} for name, value in chosen.items()])


def plot(row, path):
    """The 2x2 confusion matrix with counts and shares of all flights."""
    cells = np.array([[row["tp"], row["fp"]], [row["fn"], row["tn"]]])
    names = [["Warned, and late\n(true positive)", "Warned, but on time\n(false alarm)"],
             ["Not warned, but late\n(missed)", "Not warned, on time\n(true negative)"]]
    fig, ax = plt.subplots(figsize=(7, 5.2))
    ax.imshow(cells, cmap="Blues", vmin=0, vmax=cells.max() * 1.3)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{names[i][j]}\n\n{cells[i, j]:,}\n{cells[i, j] / row['flights']:.1%} of flights",
                    ha="center", va="center", fontsize=10)
    ax.set_xticks([0, 1], ["Really late", "Really on time"])
    ax.set_yticks([0, 1], ["Flagged high risk", "Not flagged"])
    ax.xaxis.tick_top()
    ax.set_title(f"2025 test, cut-off {row['cutoff']:.3f}: precision {row['precision']:.1%}, "
                 f"recall {row['recall']:.1%}, {row['flagged_share']:.0%} of flights flagged",
                 fontsize=10, pad=28)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_compare(old, new, path):
    """The old cut-off (best F1) and the team's cut-off (best F0.5) side by side, same model, same 2025 flights,
    with the same colour scale, so the drop in false alarms is visible at a glance."""
    names = [["Warned, and late\n(true positive)", "Warned, but on time\n(false alarm)"],
             ["Not warned, but late\n(missed)", "Not warned, on time\n(true negative)"]]
    old, new = ({k: (int(v) if k in ("tp", "fp", "fn", "tn", "flights") else v) for k, v in r.items()}
                for r in (old, new))                       # whole numbers, also when read back from a CSV
    top = max(old["tn"], new["tn"], old["fp"], new["fp"]) * 1.3
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    for ax, row, title in [(axes[0], old, "Old cut-off: best F1"), (axes[1], new, "Team's cut-off: best F0.5")]:
        cells = np.array([[row["tp"], row["fp"]], [row["fn"], row["tn"]]])
        ax.imshow(cells, cmap="Blues", vmin=0, vmax=top)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{names[i][j]}\n\n{cells[i, j]:,}\n{cells[i, j] / row['flights']:.1%} of flights",
                        ha="center", va="center", fontsize=9.5)
        ax.set_xticks([0, 1], ["Really late", "Really on time"])
        ax.set_yticks([0, 1], ["Flagged high risk", "Not flagged"])
        ax.xaxis.tick_top()
        ax.set_title(f"{title} (cut-off {row['cutoff']:.3f})\nwarnings right (precision) {row['precision']:.1%}, "
                     f"late flights caught (recall) {row['recall']:.1%}, {row['flagged_share']:.0%} flagged",
                     fontsize=10, pad=30)
    fig.suptitle(f"2025 test, same model and same {new['flights']:,} flights: raising the cut-off cut false alarms "
                 f"from {old['fp']:,} to {new['fp']:,}", fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Confusion matrix of the final model")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    args = parser.parse_args()
    ensure_dir(OUT)
    ensure_dir(config.FIGURES_DIR)
    final = config.MODELS_DIR / "candidate_tests.json"     # the final model's predictors (src/models/run.py)
    predictors = json.loads(final.read_text())["final_predictors"] if final.exists() else config.PREDICTORS
    keep = list(dict.fromkeys(["Year"] + [c for p in predictors for c in p.split(":")] + [config.TARGET]))           # only what the model needs, to save memory
    train, test = (t[keep] for t in run.load(args.sample))

    # 1. Choose the cut-offs on 2024 (fit 2023, check 2024)
    fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
    p_check = Logit(predictors).fit(fit).predict_proba(check)
    chosen = cutoffs(check[config.TARGET], p_check)
    table(check[config.TARGET], p_check, chosen).to_csv(OUT / "cutoffs_2024.csv", index=False)
    del fit, check, p_check
    gc.collect()

    # 2. Test once on 2025 (fit 2023-2024), same cut-off values
    p_test = Logit(predictors).fit(train).predict_proba(test)
    result = table(test[config.TARGET], p_test, chosen)
    result.to_csv(OUT / "test_2025.csv", index=False)
    plot(result.iloc[0], FIGURE)
    rows = result.set_index("rule")
    plot_compare(rows.loc["best F1"], rows.loc["best F0.5 (team)"], COMPARE_FIGURE)
    for r in result.itertuples():
        log.info("2025, %-15s cut-off %.3f: precision %.3f, recall %.3f, flagged %.3f",
                 r.rule, r.cutoff, r.precision, r.recall, r.flagged_share)


if __name__ == "__main__":
    main()
