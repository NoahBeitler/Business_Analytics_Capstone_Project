"""Tests for src/data/clean.py."""

# Owner: Kobi (uses the fixture from conftest.py)
# TODO:
# - Add checks for any new cleaning rules Kobi specifies.

from src.data.clean import clean


def test_exact_duplicates_removed(flights):
    assert len(clean(flights)) == len(flights) - 1


def test_cancelled_and_diverted_are_kept_and_labelled(flights):
    df = clean(flights)
    assert (df["FlightStatus"] == "Cancelled").sum() == 1
    assert (df["FlightStatus"] == "Diverted").sum() == 1
    assert df.loc[df["FlightStatus"] == "Cancelled", "CancellationReason"].iloc[0] == "Weather"


def test_flight_date_built_from_parts(flights):
    df = clean(flights)
    assert str(df["FlightDate"].iloc[1].date()) == "2024-06-01"


def test_generated_predictors_added(flights):
    assert {"DepHour", "ArrHour", "IsWeekend", "Route"} <= set(clean(flights).columns)
