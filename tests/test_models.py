"""Tests for the late-arrival rule, the Logit model, src/models/run.py and predict.py."""

# Owner: Noach

import json

import numpy as np
import pandas as pd
import pytest

from src import config
from src.features.build_features import (add_predictors, add_target, is_long_flight, late_threshold,
                                         make_model_table, split_train_test)
from src.models import logit as logit_module
from src.models import predict, run
from src.models.logit import Logit


# ----------------------------------------------------------------------------- the late rule

def test_longer_flight_test():
    """A longer flight is scheduled for 3 hours (180 min) or more (IATA: under 3 hours = short-haul)."""
    minutes = pd.Series([60, 179, 180, 240, 400])
    assert is_long_flight(minutes).tolist() == [False, False, True, True, True]


def test_late_threshold():
    """15 minutes, or 7.7% of the flight time on a longer flight (never below 15)."""
    t = late_threshold(pd.Series([90, 180, 195, 300, 600])).round(2).tolist()
    assert t == [15.0, 15.0, 15.02, 23.1, 46.2]   # 180 min: 7.7% = 13.9, so 15 still applies


def test_late_arrival_examples():
    flights = pd.DataFrame({"CRSElapsedTime": [90, 90, 300, 300, 300],
                            "ArrDelay": [14, 20, 20, 24, None]})
    out = add_target(flights)
    assert out["IsLongFlight"].tolist() == [0, 0, 1, 1, 1]
    # short: 14 min on time, 20 min late; 5-hour flight: 20 min on time, 24 min late (bar 23.1); no arrival: missing
    assert out[config.TARGET].iloc[:4].tolist() == [0, 1, 0, 1]
    assert pd.isna(out[config.TARGET].iloc[4])


# ----------------------------------------------------------------------------- synthetic flights

def synthetic_flights(n=6000, seed=0):
    """Fake clean flights, 2023-2025: Frontier (F9), summer, and evening flights run late more often."""
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 3 * 365, n), unit="D")
    airports = ["ATL", "BOS", "DEN", "JFK", "LAX", "ORD"]
    dep = rng.integers(5, 23, n) * 100 + rng.integers(0, 60, n)
    df = pd.DataFrame({
        "FlightDate": dates, "Year": dates.year, "Month": dates.month, "DayOfWeek": dates.day_of_week + 1,
        "Reporting_Airline": rng.choice(["AA", "DL", "F9", "WN"], n),
        "Origin": rng.choice(airports, n), "Dest": rng.choice(airports, n),
        "CRSDepTime": dep, "CRSArrTime": (dep + 200) % 2400,
        "Distance": rng.integers(200, 2600, n)})
    df["CRSElapsedTime"] = (df["Distance"] * 0.12 + 45).round().astype(int)
    risk = (-1.6 + 0.9 * (df["Reporting_Airline"] == "F9") + 0.8 * df["Month"].isin([6, 7])
            + 0.08 * (dep // 100 - 14))
    late = rng.random(n) < 1 / (1 + np.exp(-risk))
    df["ArrDelay"] = np.where(late, rng.integers(25, 120, n), rng.integers(-20, 10, n)).astype(float)
    df[config.BTS_LATE] = (df["ArrDelay"] >= 15).astype(float)
    return add_predictors(df)


@pytest.fixture
def tables(monkeypatch):
    monkeypatch.setattr(logit_module, "MIN_CATEGORY_FLIGHTS", 10)
    return split_train_test(make_model_table(synthetic_flights()))


def test_model_table_has_outcome_columns_but_no_leakage(tables):
    train, _ = tables
    assert {config.TARGET, "IsLongFlight", "LateThresholdMin", config.BTS_LATE} <= set(train.columns)
    assert not set(train.columns) & set(config.LEAKAGE_COLUMNS)   # ArrDelay builds the outcome, then is dropped
    assert set(config.PREDICTORS) <= set(train.columns)


# ----------------------------------------------------------------------------- the Logit model

def test_logit_matches_statsmodels(tables):
    """Coefficients, standard errors, p-values, log-likelihood equal a standard statistics package."""
    sm = pytest.importorskip("statsmodels.api")
    train, _ = tables
    model = Logit(["Reporting_Airline", "Month", "Distance"]).fit(train)
    X = pd.DataFrame(model._design(train).toarray())
    ref = sm.Logit(train[config.TARGET].astype(float).to_numpy(), X).fit(disp=0)
    t = model.coefficients()
    np.testing.assert_allclose(t["coef"], ref.params, rtol=1e-6, atol=1e-8)
    np.testing.assert_allclose(t["std_err"], ref.bse, rtol=1e-6)
    np.testing.assert_allclose(t["p_value"], ref.pvalues, rtol=1e-5, atol=1e-12)
    assert model.stats()["log_likelihood"] == pytest.approx(ref.llf, rel=1e-9)


def test_reference_is_most_common_category(tables):
    train, _ = tables
    model = Logit(["Reporting_Airline"]).fit(train)
    most_common = train["Reporting_Airline"].value_counts().index[0]
    assert model.references["Reporting_Airline"] == most_common
    assert f"Reporting_Airline_{most_common}" not in set(model.coefficients()["term"])


def test_unseen_airport_is_scored(tables):
    train, test = tables
    model = Logit(config.PREDICTORS).fit(train)
    test = test.copy()
    test.loc[test.index[0], "Origin"] = "ZZZ"
    p = model.predict_proba(test)
    assert np.isfinite(p).all() and ((p > 0) & (p < 1)).all()


# ----------------------------------------------------------------------------- run.py and predict.py

@pytest.fixture
def outputs(tables, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "OUT", tmp_path)
    monkeypatch.setattr(run, "REGRESSIONS", tmp_path / "logistic_regression")
    train, test = tables
    fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
    summary, threshold = run.compare_models(fit, check)
    hour = run.departure_hour_test(fit, check)
    metrics = run.final_test(train, test, threshold)
    predict.load_model.cache_clear()
    return summary, hour, metrics, tmp_path


def test_eight_models(outputs):
    summary, _, _, out = outputs
    models = summary[summary["model"] != "-"]
    assert len(models) == 8
    assert models["name"].tolist()[-1] == "All 7 combined"
    assert models.iloc[-1]["mcfadden_r2"] > models.iloc[:7]["mcfadden_r2"].max()
    for name in ["summary.csv", "alone_vs_combined.csv", "model_8_all_7_combined.csv"]:
        assert (out / "logistic_regression" / name).exists()


def test_departure_hour_test(outputs):
    _, hour, _, out = outputs
    assert hour["lr_df"] == hour["model_8_plus_dephour"]["coefficients"] - hour["model_8"]["coefficients"]
    assert hour["lr_p_value"] < 0.05   # the synthetic delays depend on the hour
    assert json.loads((out / "departure_hour_test.json").read_text())["lr_chi2"] > 0


def test_final_model_beats_baseline(outputs):
    _, _, metrics, out = outputs
    m, b = metrics["test"]["model"], metrics["test"]["baseline"]
    assert m["roc_auc"] > 0.6 and b["roc_auc"] == 0.5
    assert m["brier"] < b["brier"]
    assert sum(m["confusion_matrix"].values()) == metrics["test"]["flights"]
    for name in ["model_metrics.json", "calibration.csv", "results_by_group.csv",
                 "final_model_coefficients.csv", "delay_model.joblib"]:
        assert (out / name).exists()
    assert len(pd.read_csv(out / "calibration.csv")) == 10


def test_predict_one(outputs):
    *_, out = outputs
    summer_f9 = predict.predict_one("F9", "ATL", "BOS", "2025-07-10", 150, 946, model_path=out / "delay_model.joblib")
    autumn_dl = predict.predict_one("DL", "ATL", "BOS", "2025-10-14", 150, 946, model_path=out / "delay_model.joblib")
    assert 0 < autumn_dl["delay_probability"] < summer_f9["delay_probability"] < 1
    assert summer_f9["risk_label"] in {"Low", "Medium", "High"}
    unseen = predict.predict_one("DL", "ZZZ", "BOS", "2025-10-14", 150, 946, model_path=out / "delay_model.joblib")
    assert unseen["rarely_seen_in_training"] == {"Origin": "ZZZ"}


def test_missing_data_message(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TRAIN_FILE", tmp_path / "nope.parquet")
    with pytest.raises(SystemExit, match="Missing file"):
        run.load()
