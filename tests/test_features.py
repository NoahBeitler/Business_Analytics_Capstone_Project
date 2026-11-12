"""Tests for src/features/build_features.py."""

# Owner: Noach

import pandas as pd

from src import config
from src.features.build_features import add_predictors, flight_length, make_model_table, split_train_test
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
    """Candidate predictors and schedule fields stay in the model tables."""
    model = make_model_table(add_predictors(flights))
    assert {"ArrHour", "IsWeekend", "Route", "ScheduledDepartures", "CRSElapsedTime"} <= set(model.columns)
    assert {"DepHour", "FlightLength"} <= set(config.PREDICTORS)
    assert not {"ArrHour", "Distance"} & set(config.PREDICTORS)


def test_flight_length_bands():
    assert flight_length([59, 60, 179, 180, 359, 360, 700]).astype(str).tolist() == [
        "<1h", "1-2h", "2-3h", "3-4h", "4-6h", "6h+", "6h+"]


def test_scheduled_departures_counts_cancelled_flights():
    """Busyness comes from the schedule, so a cancelled flight in the same airport-hour still counts."""
    flights = pd.DataFrame({
        "FlightDate": ["2024-03-01"] * 3, "Year": 2024, "Month": 3, "DayOfWeek": 5, "Reporting_Airline": "AA",
        "Origin": ["JFK", "JFK", "BOS"], "Dest": "LAX", "CRSDepTime": [905, 950, 905], "CRSArrTime": 1200,
        "CRSElapsedTime": 300, "Distance": 2475, "ArrDelay": [5.0, None, 30.0], "ArrDel15": [0, None, 1]})
    model = make_model_table(add_predictors(flights))          # the second JFK flight was cancelled
    assert model["Origin"].tolist() == ["JFK", "BOS"]
    assert model["ScheduledDepartures"].tolist() == [2, 1]


def test_model_table_from_older_clean_file(flights):
    """A clean file built before FlightLength existed still gives a full model table."""
    model = make_model_table(add_predictors(flights).drop(columns="FlightLength"))
    assert model["FlightLength"].notna().all()
