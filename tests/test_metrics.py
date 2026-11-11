"""Tests for src/analysis/metrics.py."""

# Owner: Ron

import pandas as pd
import pytest

from src import config
from src.analysis import metrics


@pytest.fixture
def flights():
    """Ten hand-made flights: AA 1 of 4 late, DL 3 of 4 late, UA 1 of 2 late."""
    return pd.DataFrame({
        "Reporting_Airline": ["AA"] * 4 + ["DL"] * 4 + ["UA"] * 2,
        config.TARGET: [1, 0, 0, 0, 1, 1, 1, 0, 1, 0],
    })


def test_rate_table(flights):
    t = metrics.rate_table(flights, "Reporting_Airline")
    assert t["Reporting_Airline"].tolist() == ["DL", "UA", "AA"]          # worst first
    assert t["late_rate"].tolist() == [0.75, 0.5, 0.25]
    assert t["vs_average"].round(1).tolist() == [25.0, 0.0, -25.0]       # average is 50%
    assert metrics.rate_table(flights, "Reporting_Airline", min_flights=3)["Reporting_Airline"].tolist() == ["DL", "AA"]


def test_association(flights):
    a = metrics.association(flights, "Reporting_Airline", min_flights=3)
    assert (a["worst_group"], a["best_group"], a["groups"]) == ("DL", "AA", 2)
    assert a["spread_pts"] == pytest.approx(50)
    assert a["cramers_v"] == pytest.approx(0.5)   # 2x2 table: Cramer's V = |phi| = 0.5
    assert 0 < a["p_value"] < 1


def test_year_overview():
    clean = pd.DataFrame({"Year": [2023, 2023, 2023, 2024], "Cancelled": [0, 0, 1, 0], "Diverted": [0, 0, 0, 0],
                          config.TARGET: [1, 0, None, 1], config.BTS_LATE: [1, 0, None, 0]})
    t = metrics.year_overview(clean).set_index("Year")
    assert t.loc[2023, "scheduled_flights"] == 3 and t.loc[2023, "completed_flights"] == 2
    assert t.loc[2023, "cancelled_share"] == pytest.approx(1 / 3)
    assert t.loc[2023, "late_rate"] == 0.5 and t.loc[2024, "bts_15min_late_rate"] == 0


def test_scheduled_departures():
    clean = pd.DataFrame({"Origin": ["ATL", "ATL", "ATL", "BOS"], "FlightDate": ["2024-01-01"] * 4,
                          "DepHour": [8, 8, 9, 8]})
    assert metrics.scheduled_departures(clean).tolist() == [2, 2, 1, 1]


def test_near_holiday():
    dates = ["2024-07-04", "2024-07-07", "2024-07-08", "2024-11-28", "2024-03-12"]
    assert metrics.near_holiday(dates).tolist() == [1, 1, 0, 1, 0]   # July 4 +/- 3 days, Thanksgiving
