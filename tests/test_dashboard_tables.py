"""Tests for src/analysis/dashboard_tables.py, with answers worked out by hand."""

# Owner: Ron

import pandas as pd
import pytest

from src.analysis import dashboard_tables as dt


@pytest.fixture
def flights():
    """Five made-up flights, all 2-hour (120-minute) trips, so late = 12+ minutes late (10% of 120).

    1. JFK-LAX 8am   arrived 20 min late   -> late (and 15+, so BTS cause minutes)
    2. JFK-LAX 8am   arrived 5 min late    -> not late
    3. JFK-LAX 18h   arrived 12 min late   -> late (exactly 10%), but under BTS's 15 minutes
    4. JFK-LAX 18h   cancelled             -> no arrival
    5. LAX-JFK 8am   arrived 30 min late   -> late (and 15+)
    """
    return pd.DataFrame({
        "Year": [2024] * 5, "Reporting_Airline": ["AA"] * 5,
        "Origin": ["JFK", "JFK", "JFK", "JFK", "LAX"], "Dest": ["LAX", "LAX", "LAX", "LAX", "JFK"],
        "Month": [7, 7, 7, 8, 8], "DayOfWeek": [1, 1, 1, 2, 2],
        "DepHour": [8, 8, 18, 18, 8], "ArrHour": [11, 11, 21, 21, 16],
        "Cancelled": [0, 0, 0, 1, 0], "Diverted": [0, 0, 0, 0, 0],
        "ArrDelay": [20, 5, 12, None, 30], "ArrDel15": [1, 0, 0, None, 1],
        "CRSElapsedTime": [120] * 5,
        "CarrierDelay": [20, None, None, None, 10], "WeatherDelay": [0, None, None, None, 0],
        "NASDelay": [0, None, None, None, 0], "SecurityDelay": [0, None, None, None, 0],
        "LateAircraftDelay": [0, None, None, None, 20],
    })


def test_route_counts(flights):
    route = dt.tables_for(flights)["route"].set_index(["Origin", "Dest"])
    # JFK-LAX: 4 scheduled, 1 cancelled, 3 arrived, 2 late (flights 1 and 3)
    assert route.loc[("JFK", "LAX"), dt.COUNTS].tolist() == [4, 1, 0, 3, 2]
    assert route.loc[("LAX", "JFK"), dt.COUNTS].tolist() == [1, 0, 0, 1, 1]


def test_summarise(flights):
    route = dt.tables_for(flights)["route"]
    s = dt.summarise(route, ["Origin", "Dest"]).set_index(["Origin", "Dest"])
    assert s.loc[("JFK", "LAX"), "late_rate"] == pytest.approx(2 / 3)
    assert s.loc[("JFK", "LAX"), "cancelled_share"] == pytest.approx(1 / 4)
    # average over all 4 arrived flights: 3 late of 4 = 0.75 -> JFK-LAX is 2/3 - 3/4 = -8.33 points
    assert s.loc[("JFK", "LAX"), "vs_average"] == pytest.approx(100 * (2 / 3 - 0.75))
    assert s.index[0] == ("LAX", "JFK")       # worst first
    assert dt.summarise(route, ["Origin", "Dest"], min_flights=2).shape[0] == 1


def test_airports_both_directions(flights):
    a = dt.tables_for(flights)["airport_hour"].set_index(["Direction", "Airport", "Hour"])
    # departing JFK at 8am: flights 1 and 2; arriving JFK at 16h: flight 5
    assert a.loc[("Departing", "JFK", 8), "completed"] == 2
    assert a.loc[("Arriving", "JFK", 16), "late"] == 1


def test_causes_use_bts_15_minutes(flights):
    c = dt.tables_for(flights)["hour_causes"].set_index(["Origin", "DepHour"])
    # flight 3 is late by the team's rule but not 15+, so it has no cause minutes
    assert (("JFK", 18) in c.index) is False
    assert c.loc[("JFK", 8), "late_15min_flights"] == 1
    share = dt.cause_share(dt.tables_for(flights)["airport_causes"], "Direction").set_index("Direction")
    # 50 minutes in all: carrier 20 + 10, late aircraft 20
    assert share.loc["Departing", "carrier"] == pytest.approx(30 / 50)
    assert share.loc["Departing", "late_aircraft"] == pytest.approx(20 / 50)


def test_combine_adds_months(flights):
    one = dt.tables_for(flights)["route"]
    both = dt.combine([one, one])
    assert both[dt.COUNTS].sum().tolist() == [10, 2, 0, 8, 6]


def test_airports_renamed_code():
    flights = pd.DataFrame({"Origin": ["PBI"], "OriginCityName": ["West Palm Beach/Palm Beach, FL"],
                            "OriginState": ["FL"], "Dest": ["JFK"], "DestCityName": ["New York, NY"],
                            "DestState": ["NY"]})
    source = pd.DataFrame({"iso_country": ["US", "US"], "iata_code": ["DJT", "JFK"],
                           "keywords": ["PBI, KPBI", ""], "name": ["Palm Beach Airport", "JFK Airport"],
                           "latitude_deg": [26.7, 40.6], "longitude_deg": [-80.1, -73.8]})
    a = dt.airports(flights, source).set_index("code")
    assert a.loc["PBI", "latitude"] == 26.7          # found through its keywords
    assert a.loc["JFK", "city"] == "New York"
    assert a.loc["PBI", "city"] == "West Palm Beach/Palm Beach"
