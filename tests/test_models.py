"""Tests for src/models (train, evaluate, predict) on small synthetic data."""

# Owner: Noach

import json

import numpy as np
import pandas as pd
import pytest

from src import config
from src.features.build_features import add_predictors
from src.models import predict
from src.models.evaluate import calibration_table, classification_metrics, evaluate
from src.models import train as train_module
from src.models.train import as_categories, best_f1_threshold, build_pipeline, train

AIRLINES = ["AA", "DL", "UA", "WN"]
AIRPORTS = ["ATL", "BOS", "DEN", "JFK", "LAX", "ORD"]


def synthetic_model_table(n=4000, seed=0):
    """Fake flights shaped like model_train/model_test: 'WN', summer, and longer flights run late."""
    rng = np.random.default_rng(seed)
    dates = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 3 * 365, n), unit="D")
    origin = rng.choice(AIRPORTS, n)
    dest = rng.choice(AIRPORTS, n)
    dep = rng.integers(5, 23, n) * 100 + rng.integers(0, 60, n)
    df = pd.DataFrame({
        "FlightDate": dates,
        "Year": dates.year,
        "Month": dates.month,
        "DayOfWeek": dates.day_of_week + 1,
        "Reporting_Airline": rng.choice(AIRLINES, n),
        "Origin": origin,
        "Dest": dest,
        "CRSDepTime": dep,
        "CRSArrTime": (dep + 200) % 2400,
        "Distance": rng.integers(200, 2500, n),
        "CRSElapsedTime": rng.integers(60, 360, n),
    })
    df = add_predictors(df)
    logit = (-2.0 + 1.0 * (df["Reporting_Airline"] == "WN")
             + 1.0 * df["Month"].isin([6, 7, 8]) + 0.5 * (df["CRSElapsedTime"] - 210) / 100)
    df[config.TARGET] = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype("int8")
    return df[["FlightDate", "Year"] + config.PREDICTORS + [config.TARGET]]


@pytest.fixture
def model_files(tmp_path, monkeypatch):
    """Write synthetic train (2023-2024) and test (2025) tables, then train a model.

    The synthetic data has only ~1,300 flights per year, so the 1,000-flight
    minimum for a category is lowered to 10 here.
    """
    monkeypatch.setattr(train_module, "MIN_CATEGORY_FLIGHTS", 10)
    df = synthetic_model_table()
    train_df = df[df["Year"].isin(config.TRAIN_YEARS)]
    test_df = df[df["Year"].isin(config.TEST_YEARS)]
    paths = {
        "train": tmp_path / "model_train.parquet",
        "test": tmp_path / "model_test.parquet",
        "model": tmp_path / "delay_model.joblib",
        "metrics": tmp_path / "model_metrics.json",
        "dir": tmp_path,
    }
    train_df.to_parquet(paths["train"], index=False)
    test_df.to_parquet(paths["test"], index=False)
    train(train_path=paths["train"], model_path=paths["model"], metrics_path=paths["metrics"])
    predict.load_model.cache_clear()
    return paths


def test_as_categories_uses_text_labels():
    X = pd.DataFrame({"Month": [1, 12, 1], "Origin": ["JFK", "LAX", "JFK"]})
    out = as_categories(X)
    assert list(out["Month"].cat.categories) == ["1", "12"]
    assert out["Origin"].astype(str).tolist() == ["JFK", "LAX", "JFK"]


def test_pipeline_uses_only_predictors():
    df = synthetic_model_table(n=500)  # few flights: every category is grouped as "Other"
    pipe = build_pipeline().fit(df[config.PREDICTORS], df[config.TARGET])
    names = pipe.named_steps["preprocess"].get_feature_names_out()
    for leak in config.LEAKAGE_COLUMNS:
        assert not any(leak in name for name in names)


def test_best_f1_threshold_is_a_probability():
    y = np.array([0, 0, 1, 1, 0, 1])
    threshold, f1 = best_f1_threshold(y, np.array([0.1, 0.2, 0.8, 0.7, 0.3, 0.9]))
    assert 0 < threshold <= 0.7
    assert f1 == 1.0


def test_train_saves_model_and_selection(model_files):
    info = json.loads(model_files["metrics"].read_text())["training"]
    assert info["train_years"] == config.TRAIN_YEARS
    assert len(info["selection"]["candidates"]) == 6
    assert {"C", "class_weight"} <= set(info["selection"]["chosen"])
    assert 0 < info["threshold"] < 1


def test_evaluate_beats_baseline(model_files):
    result = evaluate(test_path=model_files["test"], model_path=model_files["model"],
                      out_dir=model_files["dir"])
    assert result["test_rows"] > 0
    assert result["baseline"]["roc_auc"] == 0.5
    assert result["model"]["roc_auc"] > 0.6  # the synthetic data has a real pattern
    assert result["brier_improvement_over_baseline"] > 0
    for name in ("calibration.csv", "odds_ratios.csv", "results_by_group.csv"):
        assert (model_files["dir"] / name).exists()
    odds = pd.read_csv(model_files["dir"] / "odds_ratios.csv")
    assert set(odds["variable_type"]) <= {"Qualitative", "Quantitative", "Qualitative (binary)"}
    metrics = json.loads(model_files["metrics"].read_text())
    assert {"training", "test"} <= set(metrics)


def test_calibration_table_has_ten_groups():
    rng = np.random.default_rng(1)
    proba = rng.random(1000)
    table = calibration_table((rng.random(1000) < proba).astype(int), proba)
    assert len(table) == 10
    assert table["flights"].sum() == 1000


def test_classification_metrics_confusion_matrix_adds_up():
    y = np.array([0, 1, 1, 0])
    m = classification_metrics(y, np.array([0.2, 0.9, 0.4, 0.6]), 0.5)
    assert sum(m["confusion_matrix"].values()) == 4
    assert m["precision"] == 0.5 and m["recall"] == 0.5


def test_predict_one_returns_probability_and_label(model_files):
    result = predict.predict_one("WN", "ATL", "BOS", "2025-07-04", crs_dep_time=2015,
                                 crs_arr_time=2215, crs_elapsed_time=120, distance=946,
                                 model_path=model_files["model"])
    assert 0 < result["delay_probability"] < 1
    assert result["risk_label"] in {"Low", "Medium", "High"}
    assert result["rarely_seen_in_training"] == {}


def test_predict_handles_unseen_airport(model_files):
    result = predict.predict_one("AA", "ZZZ", "BOS", "2025-03-02", crs_dep_time=900,
                                 crs_arr_time=1100, crs_elapsed_time=120, distance=500,
                                 model_path=model_files["model"])
    assert 0 < result["delay_probability"] < 1
    assert result["rarely_seen_in_training"]["Origin"] == ["ZZZ"]


def test_summer_flights_score_higher_than_autumn(model_files):
    flights = pd.DataFrame({
        "Reporting_Airline": ["DL", "DL"], "Origin": ["ATL", "ATL"], "Dest": ["BOS", "BOS"],
        "FlightDate": ["2025-10-07", "2025-07-08"], "CRSDepTime": [900, 900],
        "CRSArrTime": [1100, 1100], "CRSElapsedTime": [120, 120], "Distance": [946, 946],
    })
    proba = predict.predict_proba(flights, model_path=model_files["model"])
    assert proba.iloc[1] > proba.iloc[0]


def test_rare_categories_are_grouped(monkeypatch):
    monkeypatch.setattr(train_module, "MIN_CATEGORY_FLIGHTS", 125)
    df = synthetic_model_table(n=600)
    pipe = build_pipeline().fit(df[config.PREDICTORS], df[config.TARGET])
    names = list(pipe.named_steps["preprocess"].get_feature_names_out())
    assert "cat__Origin_infrequent_sklearn" in names  # 6 airports with ~100 flights each
    assert "cat__Reporting_Airline_WN" in names       # 4 airlines with ~150 flights: kept


def test_predict_rejects_bad_times(model_files):
    with pytest.raises(ValueError, match="hhmm"):
        predict.predict_one("DL", "ATL", "BOS", "2025-05-06", crs_dep_time=1275,
                            crs_arr_time=1400, crs_elapsed_time=120, distance=946,
                            model_path=model_files["model"])


def test_dropping_a_predictor_only_needs_config(monkeypatch):
    """Dropping a predictor (e.g. Distance) only needs a change in config.py."""
    monkeypatch.setattr(config, "SCALED_PREDICTORS", ["CRSElapsedTime"])
    monkeypatch.setattr(config, "PREDICTORS", [p for p in config.PREDICTORS if p != "Distance"])
    df = synthetic_model_table(n=500)
    pipe = build_pipeline().fit(df[config.PREDICTORS], df[config.TARGET])
    names = pipe.named_steps["preprocess"].get_feature_names_out()
    assert not any("Distance" in name for name in names)


def test_model_spec_is_the_seven_bts_predictors():
    assert config.PREDICTORS == ["Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek",
                                 "Distance", "CRSElapsedTime"]
    generated = {"DepHour", "ArrHour", "IsWeekend", "Route"}
    assert not generated & set(config.PREDICTORS)


def test_missing_data_gives_clear_message(tmp_path):
    with pytest.raises(SystemExit, match="(?s)Missing file.*Nadav"):
        train(train_path=tmp_path / "nope.parquet", model_path=tmp_path / "m.joblib",
              metrics_path=tmp_path / "metrics.json")
    with pytest.raises(SystemExit, match="python -m src.models.train"):
        evaluate(test_path=tmp_path / "nope.parquet", model_path=tmp_path / "m.joblib",
                 out_dir=tmp_path)


def test_saved_model_does_not_depend_on_the_running_script():
    """The model must load in evaluate/predict/dashboard, whichever script trained it."""
    func = build_pipeline().named_steps["preprocess"].transformers[0][1].named_steps["labels"].func
    assert func.__module__ == "src.models.preprocessing"
