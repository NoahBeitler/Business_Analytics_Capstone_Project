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
from src.models import explore, predict, run, subset_search
from src.models.logit import Logit


# ----------------------------------------------------------------------------- the late rule

def test_long_flight_test():
    """A long flight is scheduled for 7 hours (420 min) or more."""
    minutes = pd.Series([60, 300, 419, 420, 600])
    assert is_long_flight(minutes).tolist() == [False, False, False, True, True]


def test_late_threshold():
    """10% of the scheduled time (at least 10 minutes) under 7 hours, a fixed 45 minutes from 7 hours."""
    t = late_threshold(pd.Series([60, 120, 300, 419, 420, 600])).round(2).tolist()
    assert t == [10.0, 12.0, 30.0, 41.9, 45.0, 45.0]


def test_late_threshold_options(monkeypatch):
    minutes = pd.Series([120, 480])
    assert late_threshold(minutes, share=0.10, long_late_min=60).tolist() == [12.0, 60.0]
    assert late_threshold(minutes, share=0.10, proportional_only=True).tolist() == [12.0, 48.0]
    monkeypatch.setattr(config, "LONG_FLIGHT_LATE_MIN", None)     # config: same share for every flight
    assert late_threshold(minutes).tolist() == [12.0, 48.0]


def test_late_rule_search(monkeypatch):
    """Rule shapes are compared at BTS's late rate, and the most predictable one is recommended."""
    from src.models import late_rule_search as search
    monkeypatch.setattr(search, "CURVE_SHARES", [0.05, 0.10])
    monkeypatch.setattr(search, "FLOORS", [0, 10])
    monkeypatch.setattr(search, "LONG_FLIGHT_MINUTES", [45, None])
    monkeypatch.setattr(search, "MIN_BAND_FLIGHTS", 50)
    monkeypatch.setattr(logit_module, "MIN_CATEGORY_FLIGHTS", 10)
    flights = search.prepare(synthetic_flights(8000).drop(columns=["DepHour", "FlightLength"]))
    table, winner, bts = search.search(flights)
    same = table[table["kind"] == "same late rate as BTS"]
    assert len(table) == 2 + 2 + len(same) and 1 <= len(same) <= 4
    assert (same["late_rate"] - bts).abs().max() < 0.005             # the share was solved to match BTS
    assert winner["auc_within_length"] == same["auc_within_length"].max()
    assert {"length_gap_pts", "auc", "brier_skill"} <= set(table.columns)


def test_solve_share():
    from src.models import late_rule_search as search
    flights = pd.DataFrame({"CRSElapsedTime": [100.0] * 100, "ArrDelay": np.arange(100.0)})
    share = search.solve_share(flights, 0.30, floor=0, long_late_min=45)
    assert search.late_rate(flights, search.make_rule(share, 0, 45)) == pytest.approx(0.30)
    assert share == pytest.approx(0.70, abs=0.01)                    # 70 of 100 minutes -> delays 70-99 late


def test_late_threshold_floor(monkeypatch):
    monkeypatch.setattr(config, "MIN_LATE_MIN", 20)
    assert late_threshold(pd.Series([60, 300])).tolist() == [20.0, 30.0]
    monkeypatch.setattr(config, "MIN_LATE_MIN", 0)
    assert late_threshold(pd.Series([60, 300])).tolist() == [6.0, 30.0]


def test_late_arrival_examples():
    flights = pd.DataFrame({"CRSElapsedTime": [120, 120, 480, 480, 480],
                            "ArrDelay": [11, 12, 44, 45, None]})
    out = add_target(flights)
    assert out["IsLongFlight"].tolist() == [0, 0, 1, 1, 1]
    # 2-hour flight: bar 12 min (11 on time, 12 late); 8-hour flight: bar 45 min (44 on time, 45 late); no arrival: missing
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
            + 0.08 * (dep // 100 - 14) + 0.7 * ((df["Origin"] == "ORD") & (df["Dest"] == "LAX")))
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


def test_route_enters_as_past_late_rate():
    train, test = split_train_test(make_model_table(synthetic_flights(40000)))   # ~1,000 flights per route
    model = Logit(["Month", "Route"]).fit(train)
    route = model.coefficients().query("predictor == 'Route'")
    assert len(route) == 1 and route["odds_ratio"].iloc[0] > 1   # routes late before are late again
    test = test.copy()
    test["Route"] = test["Route"].astype(str)
    test.loc[test.index[0], "Route"] = "ZZZ-YYY"                 # unseen route gets the average
    assert np.isfinite(model.predict_proba(test)).all()


def test_interaction_columns_are_products_of_dummies(tables):
    """Each Reporting_Airline:Month column is 1 exactly for flights of that airline in that month."""
    train, _ = tables
    model = Logit(["Reporting_Airline", "Month", "Reporting_Airline:Month"], min_flights=30).fit(train)
    t = model.coefficients()
    X = model._design(train).toarray()
    terms = t.index[t["predictor"] == "Reporting_Airline:Month"]
    assert len(terms) > 0
    for i in terms:
        airline, month = t.loc[i, "level"].split(" × ")
        expected = (train["Reporting_Airline"].astype(str) == airline) & (train["Month"].astype(str) == month)
        assert (X[:, i] == expected.to_numpy()).all()
        assert t.loc[i, "cell_flights"] == expected.sum() >= 30
    assert model.references["Reporting_Airline"] not in " ".join(t.loc[terms, "level"].str.split(" × ").str[0])


def test_interaction_scores_unseen_flights_and_needs_main_effects(tables):
    train, test = tables
    model = Logit(["Reporting_Airline", "Month", "Reporting_Airline:Month"], min_flights=30).fit(train)
    test = test.copy()
    test["Reporting_Airline"] = test["Reporting_Airline"].astype(str)
    test.loc[test.index[0], "Reporting_Airline"] = "ZZ"
    assert np.isfinite(model.predict_proba(test)).all()
    with pytest.raises(ValueError, match="needs both parts"):
        Logit(["Month", "Reporting_Airline:Month"])


def test_cramers_v():
    a = pd.Series(list("xxyyxxyy") * 50)
    assert explore.cramers_v(a, a) == pytest.approx(1)
    assert explore.cramers_v(a, pd.Series(list("ppqqqqpp") * 50)) == pytest.approx(0)


def test_subset_search_and_associations(tables):
    train, _ = tables
    fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
    results = subset_search.search(fit, check)
    assert len(results) == 2 ** len(config.PREDICTORS) - 1
    assert (results["predictors"].str.count(r" \+ ") + 1 == results["size"]).all()
    best = subset_search.best_by_size(results)
    assert best["size"].tolist() == list(range(1, len(config.PREDICTORS) + 1))
    gains = subset_search.contribution(results)
    # the synthetic delays are driven by airline, month and hour: those add the most
    assert set(gains["predictor"].head(3)) == {"Reporting_Airline", "Month", "DepHour"}
    assoc = explore.predictor_association(fit)
    assert (assoc.to_numpy().diagonal() == 1).all() and (assoc.values == assoc.values.T).all()


def test_too_small_sample_gives_a_clear_message(tables):
    train, _ = tables
    with pytest.raises(ValueError, match="Use a larger sample"):
        Logit(["DepHour"], min_flights=10_000).fit(train)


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
    summary = run.compare_models(fit, check)
    predictors, threshold = run.candidate_tests(fit, check)
    trees = run.tree_comparison(fit, check, predictors)
    metrics = run.final_test(train, test, threshold, predictors)
    predict.load_model.cache_clear()
    return summary, (predictors, trees), metrics, tmp_path


def test_eight_models(outputs):
    summary, _, _, out = outputs
    models = summary[summary["model"] != "-"]
    assert len(models) == 8
    assert models["name"].tolist()[-1] == "All 7 combined"
    assert "DepHour" in models["name"].tolist() and "Distance" not in models["name"].tolist()
    assert models.iloc[-1]["mcfadden_r2"] > models.iloc[:7]["mcfadden_r2"].max()
    for name in ["summary.csv", "alone_vs_combined.csv", "model_8_all_7_combined.csv"]:
        assert (out / "logistic_regression" / name).exists()


def test_candidate_tests(outputs):
    _, (predictors, _), _, out = outputs
    table = pd.read_csv(out / "candidate_tests.csv")
    assert sorted(table["candidate"]) == sorted(config.CANDIDATE_PREDICTORS + config.INTERACTIONS)
    assert table["auc_gain_alone"].is_monotonic_decreasing
    assert predictors[:len(config.PREDICTORS)] == config.PREDICTORS
    assert set(predictors[len(config.PREDICTORS):]) == set(table.loc[table["joins_final_model"], "candidate"])
    assert json.loads((out / "candidate_tests.json").read_text())["final_predictors"] == predictors


def test_added_predictor_test(tables):
    train, _ = tables
    fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
    hour = run.added_predictor_test(fit, check, ["Reporting_Airline", "Month"], "DepHour")
    assert hour["lr_df"] == hour["with_added"]["coefficients"] - hour["base"]["coefficients"]
    assert hour["lr_p_value"] < 0.05 and hour["auc_gain"] > 0   # the synthetic delays depend on the hour


def test_tree_comparison(outputs):
    _, (_, trees), _, out = outputs
    assert 0.5 < trees["logistic_regression"]["roc_auc"] < 1 and 0.5 < trees["gradient_boosted_trees"]["roc_auc"] < 1
    assert (out / "tree_comparison.json").exists()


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
    path = out / "delay_model.joblib"
    summer_f9 = predict.predict_one("F9", "ATL", "BOS", "2025-07-10", 1900, 150, model_path=path)
    autumn_dl = predict.predict_one("DL", "ATL", "BOS", "2025-10-14", 700, 150, model_path=path)
    assert 0 < autumn_dl["delay_probability"] < summer_f9["delay_probability"] < 1
    assert summer_f9["risk_label"] in {"Low", "Medium", "High"}
    busy = predict.predict_one("DL", "ATL", "BOS", "2025-10-14", 700, 150, scheduled_departures=12, model_path=path)
    assert 0 < busy["delay_probability"] < 1
    unseen = predict.predict_one("DL", "ZZZ", "BOS", "2025-10-14", 700, 150, model_path=path)
    assert unseen["rarely_seen_in_training"] == {"Origin": "ZZZ"}


def test_predict_one_with_an_interaction(tables, tmp_path, monkeypatch):
    """A final model with an interaction term is saved and scores a planned flight."""
    monkeypatch.setattr(run, "OUT", tmp_path)
    train, test = tables
    run.final_test(train, test, 0.2, config.PREDICTORS + ["Month:DepHour"])
    predict.load_model.cache_clear()
    result = predict.predict_one("F9", "ATL", "BOS", "2025-07-10", 1900, 150, model_path=tmp_path / "delay_model.joblib")
    assert 0 < result["delay_probability"] < 1
    predict.load_model.cache_clear()


@pytest.mark.parametrize("dep_time, minutes", [(2575, 150), (1275, 150), (None, 150), ("soon", 150), (900, None), (900, 0)])
def test_predict_one_rejects_bad_input(outputs, dep_time, minutes):
    """A wrong or missing time must stop with a message, not quietly return a probability."""
    *_, out = outputs
    with pytest.raises(ValueError, match="CRSDepTime|CRSElapsedTime"):
        predict.predict_one("DL", "ATL", "BOS", "2025-10-14", dep_time, minutes, model_path=out / "delay_model.joblib")


def test_missing_data_message(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TRAIN_FILE", tmp_path / "nope.parquet")
    with pytest.raises(SystemExit, match="Missing file"):
        run.load()


# ----------------------------------------------------------------------------- 5-fold cross-validation

def test_folds_cover_every_flight_once(tables):
    from src.models import cross_validation as cv
    train, _ = tables
    for scheme in cv.SCHEMES:
        parts = cv.folds(train, scheme)
        assert len(parts) == 5
        validation = np.concatenate([val for _, val in parts])
        assert sorted(validation) == list(range(len(train)))          # each flight validated exactly once
        for fit_idx, val_idx in parts:
            assert not set(fit_idx) & set(val_idx)                    # never fitted on its own validation flights
    rates = [train[config.TARGET].iloc[val].mean() for _, val in cv.folds(train, "random")]
    assert max(rates) - min(rates) < 0.01                             # stratified: same late rate in every fold
    dates = pd.to_datetime(train["FlightDate"])
    blocks = cv.folds(train, "time")
    for (_, a), (_, b) in zip(blocks, blocks[1:]):
        assert dates.iloc[a].max() <= dates.iloc[b].min()             # time blocks follow the calendar


def test_cross_validate(tables):
    from src.models import cross_validation as cv
    train, _ = tables
    folds, summary = cv.cross_validate(train)
    assert len(folds) == 2 * 5 * 8 and len(summary) == 2 * 8
    assert folds["auc"].between(0, 1).all()
    model_8 = summary[summary["model"] == 8].set_index("scheme")["auc_mean"]
    singles = summary[summary["model"] < 8].groupby("scheme")["auc_mean"].max()
    assert (model_8 > singles).all()                                  # combining the predictors helps in every scheme
