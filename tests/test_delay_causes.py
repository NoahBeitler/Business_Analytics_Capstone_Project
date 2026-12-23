"""Tests for src/analysis/delay_causes.py, with answers worked out by hand."""

# Owner: Ron

import numpy as np
import pandas as pd
import pytest

from src import config
from src.analysis import delay_causes as dc

N = np.nan


@pytest.fixture
def flights():
    """Seven hand-made flights.

    F1 AA late:      carrier 20, nas 10, late aircraft 30  (60 min, main cause late aircraft)
    F2 AA late:      weather 40                            (40 min, main cause weather)
    F3 DL on time:   no cause minutes
    F4 DL late:      carrier 15, nas 15                    (30 min, tie -> carrier, first in BTS order)
    F5 AA cancelled: reason Weather
    F6 DL diverted:  no result
    F7 DL cancelled: reason Carrier
    """
    return pd.DataFrame({
        "Reporting_Airline": ["AA", "AA", "DL", "DL", "AA", "DL", "DL"],
        "Cancelled":         [0, 0, 0, 0, 1, 0, 1],
        "Diverted":          [0, 0, 0, 0, 0, 1, 0],
        "CancellationReason": [None, None, None, None, "Weather", None, "Carrier"],
        "CarrierDelay":      [20, 0, N, 15, N, N, N],
        "WeatherDelay":      [0, 40, N, 0, N, N, N],
        "NASDelay":          [10, 0, N, 15, N, N, N],
        "SecurityDelay":     [0, 0, N, 0, N, N, N],
        "LateAircraftDelay": [30, 0, N, 0, N, N, N],
    })


def test_late_flights_keeps_only_flights_with_causes(flights):
    assert dc.late_flights(flights).index.tolist() == [0, 1, 3]


def test_cause_minutes_and_share(flights):
    late = dc.late_flights(flights)
    m = dc.cause_minutes(late).iloc[0]
    assert m["late_flights"] == 3
    assert [m[c] for c in dc.CAUSE_NAMES] == [35, 40, 25, 0, 30]
    assert m["total_minutes"] == 130
    s = dc.cause_share(late).iloc[0]
    assert s[dc.CAUSE_NAMES].sum() == pytest.approx(1)
    assert s["weather"] == pytest.approx(40 / 130)


def test_cause_share_by_group(flights):
    s = dc.cause_share(dc.late_flights(flights), by="Reporting_Airline").set_index("Reporting_Airline")
    assert s.loc["AA", "total_minutes"] == 100
    assert s.loc["AA", ["carrier", "weather", "nas", "late_aircraft"]].tolist() == pytest.approx([0.2, 0.4, 0.1, 0.3])
    assert s.loc["DL", ["carrier", "nas"]].tolist() == pytest.approx([0.5, 0.5])


def test_main_cause(flights):
    assert dc.main_cause(dc.late_flights(flights)).tolist() == ["late_aircraft", "weather", "carrier"]


def test_group_share(flights):
    g = dc.group_share(dc.cause_share(dc.late_flights(flights), by="Reporting_Airline")).set_index("Reporting_Airline")
    assert g.loc["AA", ["Airline's own", "Knock-on from earlier flight", "Outside the airline"]].tolist() == \
        pytest.approx([0.2, 0.3, 0.5])


def test_minutes_per_flight_counts_on_time_flights_as_zero(flights):
    m = dc.minutes_per_flight(flights, "Reporting_Airline").set_index("Reporting_Airline")
    assert m.loc["AA", "arrived_flights"] == 2 and m.loc["DL", "arrived_flights"] == 2   # F3 counts, F6 does not
    assert m.loc["AA", "all_causes"] == pytest.approx(50)    # (60 + 40) / 2
    assert m.loc["DL", "all_causes"] == pytest.approx(15)    # (0 + 30) / 2
    assert m.loc["DL", "carrier"] == pytest.approx(7.5)


def test_cancellations(flights):
    c = dc.cancellations(flights).iloc[0]
    assert (c["scheduled_flights"], c["cancelled_flights"]) == (7, 2)
    assert c["cancellation_rate"] == pytest.approx(2 / 7)
    assert (c["Weather"], c["Carrier"], c["Security"]) == pytest.approx((0.5, 0.5, 0))
    by = dc.cancellations(flights, by="Reporting_Airline").set_index("Reporting_Airline")
    assert by.loc["AA", "cancellation_rate"] == pytest.approx(1 / 3)
    assert by.loc["AA", "Weather"] == 1 and by.loc["DL", "Carrier"] == 1


def test_definitions_file_matches_the_code():
    d = pd.read_csv(config.DATA_REFERENCE / "delay_cause_definitions.csv")
    assert d["column"].tolist() == dc.CAUSE_COLUMNS
    assert d["cause"].tolist() == dc.CAUSE_NAMES
    assert d["description"].notna().all()
