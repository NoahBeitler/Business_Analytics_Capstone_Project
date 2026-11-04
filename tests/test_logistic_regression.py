"""Tests for src/models/logistic_regression.py (full regressions with standard errors)."""

# Owner: Noach

import numpy as np
import pandas as pd
import pytest

from src import config
from src.models.logistic_regression import Design, logistic_regression, run
from tests.test_models import synthetic_model_table


@pytest.fixture
def flights():
    return synthetic_model_table(n=6000)


def test_matches_statsmodels(flights):
    """Coefficients, standard errors, and p-values equal a standard statistics package."""
    sm = pytest.importorskip("statsmodels.api")
    fit_df = flights[flights["Year"] == 2023].reset_index(drop=True)
    predictors = ["Reporting_Airline", "Month", "Distance"]
    summary, table, design, _ = logistic_regression(predictors, fit_df, min_flights=10)

    X = pd.DataFrame(design.transform(fit_df).toarray(), columns=table["term"])
    ref = sm.Logit(fit_df[config.TARGET].astype(float).to_numpy(), X).fit(disp=0)
    np.testing.assert_allclose(table["coef"], ref.params.to_numpy(), rtol=1e-6, atol=1e-8)
    np.testing.assert_allclose(table["std_err"], ref.bse.to_numpy(), rtol=1e-6)
    np.testing.assert_allclose(table["p_value"], ref.pvalues.to_numpy(), rtol=1e-5, atol=1e-12)
    assert summary["log_likelihood"] == pytest.approx(ref.llf, rel=1e-9)
    assert summary["mcfadden_r2"] == pytest.approx(ref.prsquared, rel=1e-6)


def test_reference_category_is_most_common_and_left_out(flights):
    fit_df = flights[flights["Year"] == 2023]
    design = Design(["Reporting_Airline"], min_flights=10).fit(fit_df)
    most_common = fit_df["Reporting_Airline"].value_counts().index[0]
    terms = design.terms()
    assert design.references["Reporting_Airline"] == most_common
    assert f"Reporting_Airline_{most_common}" not in set(terms["term"])
    assert len(terms) == fit_df["Reporting_Airline"].nunique()  # intercept + (categories - 1)


def test_numeric_units(flights):
    fit_df = flights[flights["Year"] == 2023]
    X = Design(["Distance", "CRSElapsedTime"]).fit(fit_df).transform(fit_df).toarray()
    np.testing.assert_allclose(X[:, 1], fit_df["Distance"] / 100)
    np.testing.assert_allclose(X[:, 2], fit_df["CRSElapsedTime"] / 60)


def test_run_writes_eight_models_and_comparison(tmp_path, flights):
    flights[flights["Year"].isin(config.TRAIN_YEARS)].to_parquet(tmp_path / "train.parquet", index=False)
    summary, tables = run(train_path=tmp_path / "train.parquet", out_dir=tmp_path, min_flights=10,
                          print_tables=False)
    assert len(summary) == 8
    assert summary["n_predictors"].tolist() == [1] * 7 + [7]
    assert summary.iloc[-1]["name"] == "All variables combined"
    # The synthetic delays depend on airline, month, and duration: combining fits better than any one
    assert summary.iloc[-1]["mcfadden_r2"] > summary.iloc[:7]["mcfadden_r2"].max()
    assert summary.iloc[-1]["auc_check"] > 0.6
    for name in ["summary.csv", "summary.json", "alone_vs_combined.csv", "model_8_all_variables_combined.csv"]:
        assert (tmp_path / name).exists()
    table = tables["All variables combined"]
    assert {"coef", "std_err", "z", "p_value", "ci_low", "ci_high", "odds_ratio", "or_ci_low", "or_ci_high"} \
        <= set(table.columns)
    assert (table["ci_low"] < table["coef"]).all() and (table["coef"] < table["ci_high"]).all()
