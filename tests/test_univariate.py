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
    assert sorted(single["model"]) == sorted(config.PREDICTORS)
    assert (single["n_predictors"] == 1).all()
    assert single["roc_auc"].is_monotonic_decreasing  # best single variable first


def test_last_model_is_all_variables_combined(results):
    table, _ = results
    assert table["stage"].tolist() == (["0 baseline"] + ["1 one variable"] * len(config.PREDICTORS)
                                       + ["3 all variables"])
    last = table.iloc[-1]
    assert last["model"] == "All variables combined"
    assert last["n_predictors"] == len(config.PREDICTORS)
    assert sorted(last["predictors"].split(" + ")) == sorted(config.PREDICTORS)


def test_all_variables_beat_baseline_and_best_single(results):
    table, _ = results
    assert table.iloc[0]["stage"] == "0 baseline"
    last = table.iloc[-1]
    assert last["brier_improvement_over_baseline"] > 0
    assert last["roc_auc"] > 0.6
    # The synthetic delays depend on airline AND month AND duration, so combining helps
    assert last["roc_auc_vs_best_single"] > 0


def test_step_by_step_builds_up_to_all_variables(tmp_path, monkeypatch):
    monkeypatch.setattr(train_module, "MIN_CATEGORY_FLIGHTS", 10)
    df = synthetic_model_table(n=2000)
    df[df["Year"].isin(config.TRAIN_YEARS)].to_parquet(tmp_path / "train.parquet", index=False)
    table = run(train_path=tmp_path / "train.parquet", out_dir=tmp_path, step_by_step=True)
    steps = table[table["stage"] == "2 step by step"]
    assert steps["n_predictors"].tolist() == list(range(2, len(config.PREDICTORS)))
    assert table.iloc[-1]["model"] == "All variables combined"
    assert table.iloc[-1]["n_predictors"] == len(config.PREDICTORS)


def test_outputs_written(results):
    _, out = results
    for name in ("variable_by_variable.csv", "variable_by_variable.json", "univariate_odds_ratios.csv"):
        assert (out / name).exists()
    summary = json.loads((out / "variable_by_variable.json").read_text())
    assert summary["score_year"] == config.TRAIN_YEARS[-1]
    assert len(summary["single_variable_ranking"]) == len(config.PREDICTORS)
    assert summary["all_variables_combined"]["model"] == "All variables combined"


def test_variable_types_use_course_terms(results):
    table, _ = results
    types = dict(zip(table["model"], table["variable_type"]))
    assert types["Month"] == types["DayOfWeek"] == types["Reporting_Airline"] == "Qualitative"
    assert types["Distance"] == types["CRSElapsedTime"] == "Quantitative"
    assert types["All variables combined"] == "Mixed"
    assert config.VARIABLE_TYPES[config.TARGET].startswith("Qualitative (binary")


def test_eight_models(results):
    """7 simple regressions (one per predictor) + 1 with all 7 combined = 8 models."""
    table, _ = results
    fitted = table[table["stage"] != "0 baseline"]
    assert len(fitted) == 8
    assert (fitted["n_predictors"] == 1).sum() == 7
    assert fitted.iloc[-1]["n_predictors"] == 7
