"""Tests for src/features/build_features.py."""

# Owner: Noach

import pandas as pd

from src import config
from src.features.build_features import add_predictors, make_model_table, split_train_test
from src.utils import hhmm_to_hour


def test_hhmm_to_hour_edge_times():
    hours = hhmm_to_hour(pd.Series([5, 559, 1435, 2359, 2400, None], dtype="Int16"))
    assert hours.tolist()[:5] == [0, 5, 14, 23, 0]
    assert pd.isna(hours.iloc[5])


def test_generated_predictors(flights):
    df = add_predictors(flights)
    assert df["DepHour"].tolist()[:3] == [0, 14, 0]
    assert df["ArrHour"].tolist()[:3] == [5, 17, 0]
    assert df["IsWeekend"].tolist()[:4] == [0, 1, 1, 0]  # Mon, Sat, Sun, Mon
    assert df["Route"].astype(str).tolist()[:2] == ["JFK-LAX", "ATL-BOS"]


def test_model_table_drops_missing_response(flights):
    model = make_model_table(add_predictors(flights))
    # Cancelled (row 3) and diverted (row 4) flights have no ArrDel15
    assert len(model) == 4
    assert model[config.TARGET].notna().all()


def test_model_table_has_no_leakage_columns(flights):
    model = make_model_table(add_predictors(flights))
    assert not set(model.columns) & set(config.LEAKAGE_COLUMNS)
    assert set(config.PREDICTORS) <= set(model.columns)


def test_time_based_split(flights):
    train, test = split_train_test(make_model_table(add_predictors(flights)))
    assert set(train["Year"]) <= {2023, 2024}
    assert set(test["Year"]) == {2025}


def test_model_table_keeps_analysis_columns(flights):
    """DepHour etc. stay in the model tables for analysis, but are not predictors."""
    model = make_model_table(add_predictors(flights))
    assert {"DepHour", "ArrHour", "IsWeekend", "Route"} <= set(model.columns)
    assert not {"DepHour", "ArrHour", "IsWeekend", "Route"} & set(config.PREDICTORS)
