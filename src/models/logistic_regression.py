"""Full logistic regressions: one per predictor, then all predictors combined.

For each model this gives the complete "textbook" output, like a statistics
package: every coefficient with its standard error, z statistic, p-value, 95%
confidence interval, and odds ratio (with its 95% interval), plus model
statistics (log-likelihood, likelihood-ratio test, McFadden R², AIC, BIC) and
ROC AUC / Brier score on the next year.

Models (fitted on 2023, checked on 2024, the same split as the group notebook):
    1-7. ArrDel15 ~ one predictor            (one simple regression per predictor)
    8.   ArrDel15 ~ all 7 predictors          (multiple regression combining them)

How the predictors enter (the same in every model, so the regressions can be compared):
    qualitative predictors -> 0/1 dummies, with the most common category in the
        fit data as the reference (left out); categories with fewer than
        MIN_CATEGORY_FLIGHTS fit flights are grouped into one "infrequent" dummy
    Distance -> per 100 miles, CRSElapsedTime -> per hour (60 minutes)

The estimates are plain maximum likelihood (no penalty), fitted with Newton's
method (iteratively reweighted least squares) on a sparse design matrix, so
millions of flights fit in memory. Standard errors come from the inverse of the
information matrix X'WX, exactly as in statsmodels' Logit.

Outputs (in models/logistic_regression/):
    summary.csv                     one row per model: N, log-likelihood, LR test, R², AIC, BIC, AUC
    model_<k>_<name>.csv            full coefficient table for each model
    alone_vs_combined.csv           each coefficient alone (models 1-7) next to model 8

Usage (from the repo root):
    python -m src.models.logistic_regression                 # every flight
    python -m src.models.logistic_regression --sample 0.1    # 10% sample, quick trial
"""

# Owner: Noach

import argparse
import json
import time

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.special import expit
from scipy.stats import chi2, norm
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import OneHotEncoder

from src import config
from src.models.preprocessing import as_categories
from src.models.train import MIN_CATEGORY_FLIGHTS, load_training_data
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT_DIR = config.MODELS_DIR / "logistic_regression"
FIT_YEAR, CHECK_YEAR = config.TRAIN_YEARS[0], config.TRAIN_YEARS[-1]

# Quantitative predictors are divided by these, so each coefficient is "per unit"
NUMERIC_UNITS = {"Distance": (100.0, "per 100 miles"), "CRSElapsedTime": (60.0, "per hour")}


class Design:
    """Turns flights into the regression's design matrix (intercept + dummies + numeric columns)."""

    def __init__(self, predictors, min_flights=None):
        self.predictors = list(predictors)
        self.categorical = [p for p in self.predictors if p in config.CATEGORICAL_PREDICTORS]
        self.numeric = [p for p in self.predictors if p not in config.CATEGORICAL_PREDICTORS]
        self.min_flights = MIN_CATEGORY_FLIGHTS if min_flights is None else min_flights

    def fit(self, df):
        self.encoder, self.references = None, {}
        if self.categorical:
            labels = as_categories(df[self.categorical])
            self.references = {c: str(labels[c].value_counts().index[0]) for c in self.categorical}
            self.encoder = OneHotEncoder(
                drop=[self.references[c] for c in self.categorical],
                min_frequency=self.min_flights,
                handle_unknown="infrequent_if_exist",
                sparse_output=True,
            ).fit(labels)
        return self

    def transform(self, df):
        blocks = [sparse.csr_matrix(np.ones((len(df), 1)))]
        if self.encoder is not None:
            blocks.append(self.encoder.transform(as_categories(df[self.categorical])).tocsr())
        for col in self.numeric:
            scale = NUMERIC_UNITS.get(col, (1.0, ""))[0]
            blocks.append(sparse.csr_matrix(df[col].astype(float).to_numpy().reshape(-1, 1) / scale))
        return sparse.hstack(blocks, format="csr")

    def terms(self):
        """One row per column of the design matrix: what the coefficient means."""
        rows = [{"term": "Intercept", "predictor": "Intercept", "level": "",
                 "compared_with": "reference flight (every reference category; 0 miles / 0 hours)"}]
        if self.encoder is not None:
            for name in self.encoder.get_feature_names_out(self.categorical):
                predictor = next(c for c in self.categorical if name.startswith(c + "_"))
                level = name[len(predictor) + 1:].replace("infrequent_sklearn", "(all infrequent)")
                rows.append({"term": name, "predictor": predictor, "level": level,
                             "compared_with": self.references[predictor]})
        for col in self.numeric:
            rows.append({"term": col, "predictor": col, "level": NUMERIC_UNITS.get(col, (1, "per unit"))[1],
                         "compared_with": ""})
        return pd.DataFrame(rows)


def fit_logit(X, y, max_iter=50, tol=1e-8):
    """Maximum-likelihood logistic regression by Newton's method. Returns (beta, covariance, iterations)."""
    y = np.asarray(y, dtype=float)
    beta = np.zeros(X.shape[1])
    beta[0] = np.log(y.mean() / (1 - y.mean()))  # start at the intercept-only model
    for iteration in range(1, max_iter + 1):
        p = expit(X @ beta)
        w = p * (1 - p)
        info = (X.T @ X.multiply(w[:, None])).toarray()      # information matrix X'WX
        step = np.linalg.solve(info, X.T @ (y - p))
        beta += step
        if np.max(np.abs(step)) < tol:
            break
    else:
        log.warning("Newton's method did not converge in %d iterations", max_iter)
    p = expit(X @ beta)
    info = (X.T @ X.multiply((p * (1 - p))[:, None])).toarray()
    return beta, np.linalg.inv(info), iteration


def log_likelihood(y, p):
    p = np.clip(p, 1e-15, 1 - 1e-15)
    y = np.asarray(y, dtype=float)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def logistic_regression(predictors, fit_df, check_df=None, min_flights=None):
    """Fit one full logistic regression. Returns (summary dict, coefficient table, fitted design, beta)."""
    start = time.time()
    design = Design(predictors, min_flights).fit(fit_df)
    X, y = design.transform(fit_df), fit_df[config.TARGET].to_numpy()
    beta, cov, iterations = fit_logit(X, y)

    se = np.sqrt(np.diag(cov))
    z = beta / se
    zcrit = norm.ppf(0.975)
    table = design.terms()
    table["coef"] = beta
    table["std_err"] = se
    table["z"] = z
    table["p_value"] = 2 * norm.sf(np.abs(z))
    table["ci_low"], table["ci_high"] = beta - zcrit * se, beta + zcrit * se
    table["odds_ratio"] = np.exp(beta)
    table["or_ci_low"], table["or_ci_high"] = np.exp(table["ci_low"]), np.exp(table["ci_high"])
    table.loc[0, ["odds_ratio", "or_ci_low", "or_ci_high"]] = np.nan  # the intercept is not an odds ratio

    # Flights and actual late rate behind each dummy (fit data)
    if design.categorical:
        labels = as_categories(fit_df[design.categorical])
        for predictor in design.categorical:
            rows = table["predictor"] == predictor
            counts = labels[predictor].astype(str).value_counts()
            late = fit_df[config.TARGET].groupby(labels[predictor].astype(str), observed=True).mean()
            table.loc[rows, "flights"] = table.loc[rows, "level"].map(counts)
            table.loc[rows, "late_rate"] = table.loc[rows, "level"].map(late)

    p_fit = expit(X @ beta)
    ll = log_likelihood(y, p_fit)
    ll_null = log_likelihood(y, np.full(len(y), y.mean()))
    k = X.shape[1] - 1  # coefficients besides the intercept
    lr = 2 * (ll - ll_null)
    summary = {
        "predictors": " + ".join(design.predictors),
        "n_predictors": len(design.predictors),
        "variable_type": (config.VARIABLE_TYPES.get(design.predictors[0], "")
                          if len(design.predictors) == 1 else "Mixed"),
        "fit_year": FIT_YEAR,
        "n_flights": int(len(y)),
        "coefficients": int(k),
        "log_likelihood": ll,
        "null_log_likelihood": ll_null,
        "lr_chi2": lr,
        "lr_df": int(k),
        "lr_p_value": float(chi2.sf(lr, k)),
        "mcfadden_r2": 1 - ll / ll_null,
        "aic": 2 * (k + 1) - 2 * ll,
        "bic": np.log(len(y)) * (k + 1) - 2 * ll,
        "auc_fit": float(roc_auc_score(y, p_fit)),
        "newton_iterations": iterations,
    }
    if check_df is not None and len(check_df):
        p_check = expit(design.transform(check_df) @ beta)
        y_check = check_df[config.TARGET]
        summary.update({"check_year": CHECK_YEAR, "n_check_flights": int(len(check_df)),
                        "auc_check": float(roc_auc_score(y_check, p_check)),
                        "brier_check": float(brier_score_loss(y_check, p_check))})
    summary["seconds"] = round(time.time() - start, 1)
    return summary, table, design, beta


def format_summary(name, summary, table, max_rows=40):
    """Text summary in the style of a statistics package."""
    lines = [
        "=" * 100,
        f"{name}:  Logit  ArrDel15 ~ {summary['predictors']}",
        "=" * 100,
        f"Flights (fit {summary['fit_year']}): {summary['n_flights']:>12,}    Coefficients: {summary['coefficients']:>6}"
        f"    Newton iterations: {summary['newton_iterations']}",
        f"Log-likelihood: {summary['log_likelihood']:>16,.1f}    Null log-likelihood: {summary['null_log_likelihood']:>16,.1f}",
        f"LR chi2({summary['lr_df']}): {summary['lr_chi2']:>14,.1f}    p-value: {summary['lr_p_value']:.3g}"
        f"    McFadden R2: {summary['mcfadden_r2']:.4f}",
        f"AIC: {summary['aic']:,.0f}    BIC: {summary['bic']:,.0f}    AUC fit: {summary['auc_fit']:.4f}"
        + (f"    AUC check ({summary['check_year']}): {summary['auc_check']:.4f}"
           f"    Brier check: {summary['brier_check']:.4f}" if "auc_check" in summary else ""),
        "-" * 100,
    ]
    shown = table if len(table) <= max_rows else pd.concat(
        [table.iloc[:1], table.iloc[1:].reindex(table.iloc[1:]["z"].abs().sort_values(ascending=False).index)
         .head(max_rows - 1)])
    cols = ["term", "coef", "std_err", "z", "p_value", "ci_low", "ci_high", "odds_ratio"]
    lines.append(shown[cols].to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    if len(table) > max_rows:
        lines.append(f"... {len(table) - max_rows} more coefficients (largest |z| shown); all in the CSV file")
    refs = table.dropna(subset=["compared_with"])
    refs = refs[refs["compared_with"].astype(bool) & (refs["predictor"] != "Intercept")]
    if len(refs):
        pairs = refs.drop_duplicates("predictor")[["predictor", "compared_with"]]
        lines.append("Reference categories: " + ", ".join(f"{r.predictor} = {r.compared_with}"
                                                           for r in pairs.itertuples()))
    return "\n".join(lines)


def run(train_path=None, out_dir=None, sample=None, predictors=None, min_flights=None, print_tables=True):
    """Fit models 1-7 (one predictor each) and model 8 (all combined); write all tables."""
    out_dir = ensure_dir(out_dir or OUT_DIR)
    predictors = list(predictors or config.PREDICTORS)
    df = load_training_data(train_path, sample)
    fit_df = df[df["Year"] == FIT_YEAR].reset_index(drop=True)
    check_df = df[df["Year"] == CHECK_YEAR].reset_index(drop=True)
    log.info("Fit on %d flights from %s, check on %d flights from %s",
             len(fit_df), FIT_YEAR, len(check_df), CHECK_YEAR)

    models = [(p, [p]) for p in predictors] + [("All variables combined", predictors)]
    summaries, tables = [], {}
    for number, (name, preds) in enumerate(models, start=1):
        summary, table, _, _ = logistic_regression(preds, fit_df, check_df, min_flights)
        summary = {"model": number, "name": name, **summary}
        summaries.append(summary)
        tables[name] = table
        slug = name.lower().replace(" ", "_")
        table.to_csv(out_dir / f"model_{number}_{slug}.csv", index=False)
        log.info("Model %d (%s): %d coefficients, McFadden R2 %.4f, AUC check %.4f, %.0f s",
                 number, name, summary["coefficients"], summary["mcfadden_r2"],
                 summary.get("auc_check", float("nan")), summary["seconds"])
        if print_tables:
            print(format_summary(f"Model {number}", summary, table))

    summary_table = pd.DataFrame(summaries)
    summary_table.to_csv(out_dir / "summary.csv", index=False)

    # Each coefficient alone (models 1-7) next to the same coefficient in model 8
    alone = pd.concat([tables[p].iloc[1:] for p in predictors], ignore_index=True)
    combined = tables["All variables combined"].iloc[1:]
    keep = ["term", "predictor", "level", "compared_with", "coef", "std_err", "p_value", "odds_ratio"]
    compare = alone[keep + ["flights", "late_rate"]].merge(
        combined[["term", "coef", "std_err", "p_value", "odds_ratio"]], on="term", how="outer",
        suffixes=("_alone", "_combined"))
    compare["or_change_combined_vs_alone"] = compare["odds_ratio_combined"] / compare["odds_ratio_alone"]
    compare.to_csv(out_dir / "alone_vs_combined.csv", index=False)

    (out_dir / "summary.json").write_text(json.dumps(
        {"fit_year": FIT_YEAR, "check_year": CHECK_YEAR, "sample_fraction": sample or 1.0,
         "min_category_flights": min_flights or MIN_CATEGORY_FLIGHTS, "models": summaries},
        indent=2, default=float) + "\n")
    log.info("Wrote summary.csv, model_*.csv, alone_vs_combined.csv to %s", out_dir)
    return summary_table, tables


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sample", type=float, default=None,
                        help="use this random fraction of the 2023-2024 flights (e.g. 0.1)")
    args = parser.parse_args()
    run(sample=args.sample)


if __name__ == "__main__":
    main()
