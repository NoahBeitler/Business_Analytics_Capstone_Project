"""The team's logistic regression: one class used by every model in the project.

    model = Logit(["Month", "Distance"]).fit(flights)
    model.coefficients()        # coef, std. error, z, p-value, 95% CI, odds ratio (+ CI)
    model.stats()               # N, log-likelihood, LR test, McFadden R², AIC, BIC
    model.predict_proba(other_flights)

How predictors enter:
    qualitative (anything not listed below) -> 0/1 dummies; the most common
        category is the reference (left out); categories with fewer than
        MIN_CATEGORY_FLIGHTS fitting flights share one "infrequent" dummy, which
        also scores categories never seen when fitting
    numeric (NUMERIC_UNITS), e.g. ScheduledDepartures -> per 10 departures in the hour
    interactions, written "A:B" (e.g. "Month:DepHour") -> one 0/1 column per combination of a
        level of A and a level of B (neither the reference) with at least MIN_CATEGORY_FLIGHTS
        fitting flights; its odds ratio multiplies the two main effects (A and B must also be
        predictors). Rarer combinations get no extra term and use the main effects alone.
    Route (TARGET_ENCODED) -> one number: the route's past late rate, learned from the
        fitting flights only (smoothed toward the average for routes with few flights, and
        cross-fitted, so a flight's own outcome never feeds its own value). New flights use
        the rates learned when fitting; unseen routes get the average.

Estimation is plain maximum likelihood (no penalty) by Newton's method on a sparse
design matrix, so millions of flights fit in memory. Standard errors come from the
inverse information matrix X'WX, exactly as in statsmodels' Logit (tested).

This file is a library and never run as a script, so saved models load anywhere.
"""

# Owner: Noach

import warnings

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.special import expit
from scipy.stats import chi2, norm
from sklearn.preprocessing import OneHotEncoder, TargetEncoder

from src import config

MIN_CATEGORY_FLIGHTS = 1000
NUMERIC_UNITS = {"ScheduledDepartures": (10.0, "per 10 scheduled departures in the hour"),
                 "Distance": (100.0, "per 100 miles"), "CRSElapsedTime": (60.0, "per hour")}
TARGET_ENCODED = {"Route": (0.1, "per 10 points of past route late rate")}


def as_categories(X):
    """Text labels for qualitative predictors, e.g. Month 7 -> "7" (the same in every data set)."""
    X = pd.DataFrame(X).copy()
    for col in X.columns:
        values = X[col]
        if pd.api.types.is_numeric_dtype(values) and not isinstance(values.dtype, pd.CategoricalDtype):
            values = values.astype("Int64")
        values = values.astype("category")
        X[col] = values.cat.rename_categories([str(c) for c in values.cat.categories])
    return X


class Logit:
    """Logistic regression of config.TARGET on the given predictors."""

    def __init__(self, predictors, min_flights=None):
        self.predictors = list(predictors)
        self.numeric = [p for p in self.predictors if p in NUMERIC_UNITS]
        self.encoded = [p for p in self.predictors if p in TARGET_ENCODED]
        self.interactions = [tuple(p.split(":")) for p in self.predictors if ":" in p]
        self.categorical = [p for p in self.predictors
                            if p not in NUMERIC_UNITS and p not in TARGET_ENCODED and ":" not in p]
        for pair in self.interactions:
            missing = [p for p in pair if p not in self.categorical]
            if len(pair) != 2 or missing:
                raise ValueError(f"Interaction {':'.join(pair)} needs both parts as qualitative predictors")
        self.min_flights = MIN_CATEGORY_FLIGHTS if min_flights is None else min_flights

    # ---- design matrix: intercept + dummies + numeric columns + past late rates + interactions
    def _dummies(self, df):
        """The 0/1 dummy columns of the qualitative predictors (unseen categories -> "infrequent")."""
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Found unknown categories")
            return self.encoder.transform(as_categories(df[self.categorical])).tocsr()

    def _design(self, df, encoded_values=None, dummies=None):
        blocks = [sparse.csr_matrix(np.ones((len(df), 1)))]
        if self.categorical:
            dummies = self._dummies(df) if dummies is None else dummies
            blocks.append(dummies)
        for col in self.numeric:
            values = df[col].astype(float).to_numpy().reshape(-1, 1) / NUMERIC_UNITS[col][0]
            blocks.append(sparse.csr_matrix(values))
        if self.encoded:
            if encoded_values is None:
                encoded_values = self.target_encoder.transform(df[self.encoded].astype(str))
            units = np.array([TARGET_ENCODED[c][0] for c in self.encoded])
            blocks.append(sparse.csr_matrix(encoded_values / units))
        for pair in self.interactions:
            cells = pd.Series(self._cell_codes(dummies, pair)).map(self._interaction_cells[pair]).to_numpy()
            rows = np.flatnonzero(~np.isnan(cells))
            blocks.append(sparse.csr_matrix((np.ones(len(rows)), (rows, cells[rows].astype(int))),
                                            shape=(len(df), len(self._interaction_cells[pair]))))
        return sparse.hstack(blocks, format="csr")

    def _cell_codes(self, dummies, pair):
        """Each flight's cell number for an interaction A:B: which (A dummy, B dummy) pair it has,
        or -1 when A or B is at its reference (then the interaction does not apply)."""
        codes = []
        for col in pair:
            start, stop = self._columns[col]
            part = dummies[:, start:stop].tocsr()      # one-hot: at most one 1 per row
            has = np.diff(part.indptr) > 0
            code = np.full(part.shape[0], -1)
            code[has] = part.indices[part.indptr[:-1][has]]
            codes.append(code)
        width = self._columns[pair[1]][1] - self._columns[pair[1]][0]
        return np.where((codes[0] >= 0) & (codes[1] >= 0), codes[0] * width + codes[1], -1)

    def fit(self, df, max_iter=50, tol=1e-8):
        y = df[config.TARGET].to_numpy(dtype=float)
        labels = as_categories(df[self.categorical]) if self.categorical else None
        self.references = {c: str(labels[c].value_counts().index[0]) for c in self.categorical}
        too_small = [c for c in self.categorical if labels[c].value_counts().iloc[0] < self.min_flights]
        if too_small:
            raise ValueError(f"Too few flights to fit: even the most common category of {too_small} has fewer "
                             f"than {self.min_flights} flights. Use a larger sample.")
        dummies = None
        self._columns, start = {}, 0                            # each qualitative predictor's dummy columns
        if self.categorical:
            self.encoder = OneHotEncoder(drop=[self.references[c] for c in self.categorical],
                                         min_frequency=self.min_flights, handle_unknown="infrequent_if_exist",
                                         sparse_output=True).fit(labels)
            dummies = self._dummies(df)
            for col, width in zip(self.categorical, self._dummies_per_predictor(), strict=True):
                self._columns[col] = (start, start + width)
                start += width
        self._interaction_cells, self._interaction_names = {}, {}
        for pair in self.interactions:                          # keep cells with enough fitting flights
            names = {c: self._dummy_names(c) for c in pair}
            cells = pd.Series(self._cell_codes(dummies, pair))
            counts = cells[cells >= 0].value_counts()
            width = len(names[pair[1]])
            usable = [c for c in sorted(counts.index) if counts[c] >= self.min_flights
                      and "infrequent" not in names[pair[0]][c // width] + names[pair[1]][c % width]]
            self._interaction_cells[pair] = {c: i for i, c in enumerate(usable)}
            self._interaction_names[pair] = [(names[pair[0]][c // width], names[pair[1]][c % width], int(counts[c]))
                                             for c in usable]
        encoded_values = None
        if self.encoded:
            with warnings.catch_warnings():  # newer scikit-learn prefers a CV object; same result
                warnings.simplefilter("ignore", FutureWarning)
                self.target_encoder = TargetEncoder(target_type="binary", cv=5, shuffle=True,
                                                    random_state=config.RANDOM_STATE)
                encoded_values = self.target_encoder.fit_transform(df[self.encoded].astype(str), y)
        X = self._design(df, encoded_values, dummies)

        beta = np.zeros(X.shape[1])
        beta[0] = np.log(y.mean() / (1 - y.mean()))  # start at the intercept-only model
        for self.iterations in range(1, max_iter + 1):
            p = expit(X @ beta)
            info = (X.T @ X.multiply((p * (1 - p))[:, None])).toarray()  # information matrix X'WX
            step = np.linalg.solve(info, X.T @ (y - p))
            beta += step
            if np.max(np.abs(step)) < tol:
                break
        p = expit(X @ beta)
        self.beta = beta
        self.cov = np.linalg.inv((X.T @ X.multiply((p * (1 - p))[:, None])).toarray())

        self.n = len(y)
        self.late_rate = float(y.mean())
        self.log_likelihood = _log_likelihood(y, p)
        self.null_log_likelihood = _log_likelihood(y, np.full(len(y), y.mean()))
        self.counts = {c: (labels[c].astype(str).value_counts(),
                           df[config.TARGET].groupby(labels[c].astype(str), observed=True).mean())
                       for c in self.categorical}
        return self

    def predict_proba(self, df):
        """Probability that each flight is late."""
        return expit(self._design(df) @ self.beta)

    def coefficients(self):
        """One row per coefficient: what it compares, estimate, std. error, z, p, 95% CI, odds ratio."""
        rows = [{"term": "Intercept", "predictor": "Intercept", "level": "", "reference": "all references"}]
        if self.categorical:
            for name in self.encoder.get_feature_names_out(self.categorical):
                predictor = next(c for c in self.categorical if name.startswith(c + "_"))
                level = name[len(predictor) + 1:].replace("infrequent_sklearn", "(all infrequent)")
                rows.append({"term": name, "predictor": predictor, "level": level,
                             "reference": self.references[predictor]})
        for col in self.numeric:
            rows.append({"term": col, "predictor": col, "level": NUMERIC_UNITS[col][1], "reference": ""})
        for col in self.encoded:
            rows.append({"term": col, "predictor": col, "level": TARGET_ENCODED[col][1], "reference": ""})
        for pair in self.interactions:
            for level_a, level_b, flights in self._interaction_names[pair]:
                rows.append({"term": f"{pair[0]}:{pair[1]}_{level_a}:{level_b}", "predictor": ":".join(pair),
                             "level": f"{level_a} × {level_b}", "reference": "main effects only",
                             "cell_flights": flights})
        t = pd.DataFrame(rows)

        se = np.sqrt(np.diag(self.cov))
        z95 = norm.ppf(0.975)
        t["coef"], t["std_err"], t["z"] = self.beta, se, self.beta / se
        t["p_value"] = 2 * norm.sf(np.abs(t["z"]))
        t["ci_low"], t["ci_high"] = self.beta - z95 * se, self.beta + z95 * se
        t["odds_ratio"], t["or_ci_low"], t["or_ci_high"] = np.exp(t["coef"]), np.exp(t["ci_low"]), np.exp(t["ci_high"])
        t.loc[0,["odds_ratio", "or_ci_low", "or_ci_high"]] = np.nan  # the intercept is not an odds ratio

        for predictor, (flights, late) in self.counts.items():  # flights and late rate behind each dummy
            rows = t["predictor"] == predictor
            t.loc[rows, "flights"] = t.loc[rows, "level"].map(flights)
            t.loc[rows, "late_rate"] = t.loc[rows, "level"].map(late)
        return t

    def stats(self):
        """Model fit: N, coefficients, log-likelihood, LR test vs the intercept-only model, R², AIC, BIC."""
        k = len(self.beta) - 1
        lr = 2 * (self.log_likelihood - self.null_log_likelihood)
        return {
            "predictors": " + ".join(self.predictors), "n_flights": self.n, "coefficients": k,
            "log_likelihood": self.log_likelihood, "null_log_likelihood": self.null_log_likelihood,
            "lr_chi2": lr, "lr_p_value": float(chi2.sf(lr, k)),
            "mcfadden_r2": 1 - self.log_likelihood / self.null_log_likelihood,
            "aic": 2 * (k + 1) - 2 * self.log_likelihood,
            "bic": np.log(self.n) * (k + 1) - 2 * self.log_likelihood,
            "newton_iterations": self.iterations,
        }

    def _dummies_per_predictor(self):
        """How many dummy columns each qualitative predictor has (after dropping its reference)."""
        names = self.encoder.get_feature_names_out(self.categorical)
        owner = [max((c for c in self.categorical if n.startswith(c + "_")), key=len) for n in names]
        return [owner.count(c) for c in self.categorical]

    def _dummy_names(self, predictor):
        """The levels behind a predictor's dummy columns, in column order."""
        start, stop = self._columns[predictor]
        names = self.encoder.get_feature_names_out(self.categorical)[start:stop]
        return [n[len(predictor) + 1:].replace("infrequent_sklearn", "(all infrequent)") for n in names]

    def known_levels(self, predictor):
        """Categories with their own dummy (plus the reference); others are scored as "infrequent"."""
        infrequent = self.encoder.infrequent_categories_[self.categorical.index(predictor)]
        rare = set(infrequent) if infrequent is not None else set()
        categories = self.encoder.categories_[self.categorical.index(predictor)]
        return sorted(str(c) for c in categories if c not in rare)


def _log_likelihood(y, p):
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))
