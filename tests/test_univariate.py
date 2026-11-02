"""Tests for src/models/univariate.py (one variable at a time, then combined)."""

# Owner: Noach

import json

import pytest

from src import config
from src.models import train as train_module
from src.models.train import build_pipeline
from src.models.univariate import run
from tests.test_models import synthetic_model_table


@pytest.fixture
def results(tmp_path, monkeypatch):
    monkeypatch.setattr(train_module, "MIN_CATEGORY_FLIGHTS", 10)
    df = synthetic_model_table()
    df[df["Year"].isin(config.TRAIN_YEARS)].to_parquet(tmp_path / "train.parquet", index=False)
    table = run(train_path=tmp_path / "train.parquet", out_dir=tmp_path)
    return table, tmp_path


def test_build_pipeline_with_one_predictor():
    df = synthetic_model_table(n=300)
    pipe = build_pipeline(predictors=["Distance"]).fit(df[["Distance"]], df[config.TARGET])
    assert pipe.named_steps["model"].coef_.shape == (1, 1)


def test_build_pipeline_rejects_unknown_predictor():
    with pytest.raises(ValueError, match="Not predictors"):
        build_pipeline(predictors=["DepDelay"])


def test_one_model_per_predictor(results):
    table, _ = results
    single = table[table["stage"] == "1 one variable"]
    assert sorted(single["added"]) == sorted(config.PREDICTORS)
    assert (single["n_predictors"] == 1).all()


def test_combining_ends_with_all_predictors(results):
    table, _ = results
    last = table.iloc[-1]
    assert last["stage"] == "3 all variables"
    assert last["n_predictors"] == len(config.PREDICTORS)
    combined = table[table["step"] > 0]
    assert combined["n_predictors"].tolist() == list(range(1, len(config.PREDICTORS) + 1))


def test_best_single_variable_comes_first(results):
    table, _ = results
    single = table[table["stage"] == "1 one variable"]
    first_added = table[table["step"] == 1]["added"].iloc[0]
    assert first_added == single.sort_values("roc_auc", ascending=False)["added"].iloc[0]
    # The synthetic delays depend on departure hour and airline
    assert first_added in {"DepHour", "ArrHour", "Reporting_Airline"}


def test_all_variables_beat_baseline(results):
    table, _ = results
    assert table.iloc[0]["stage"] == "0 baseline"
    assert table.iloc[-1]["brier_improvement_over_baseline"] > 0
    assert table.iloc[-1]["roc_auc"] > 0.6


def test_outputs_written(results):
    _, out = results
    for name in ("variable_by_variable.csv", "variable_by_variable.json", "univariate_odds_ratios.csv"):
        assert (out / name).exists()
    summary = json.loads((out / "variable_by_variable.json").read_text())
    assert summary["score_year"] == config.TRAIN_YEARS[-1]
    assert len(summary["single_variable_ranking"]) == len(config.PREDICTORS)
