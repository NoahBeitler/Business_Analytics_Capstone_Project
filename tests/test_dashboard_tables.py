"""Tests for src/analysis/dashboard_tables.py, with answers worked out by hand."""

# Owner: Ron

import re

import pandas as pd
import pytest

from src import config
from src.analysis import dashboard_tables as dt


@pytest.fixture
def flights():
    """Five made-up flights, all 2-hour (120-minute) trips, so late = 12+ minutes late (10% of 120).

    1. JFK-LAX 8am   arrived 20 min late   -> late
    2. JFK-LAX 8am   arrived 5 min late    -> not late
    3. JFK-LAX 18h   arrived 12 min late   -> late (exactly 10%)
    4. JFK-LAX 18h   cancelled             -> no arrival
    5. LAX-JFK 8am   arrived 30 min late   -> late
    """
    return pd.DataFrame({
        "Year": [2024] * 5, "Reporting_Airline": ["AA"] * 5,
        "Origin": ["JFK", "JFK", "JFK", "JFK", "LAX"], "Dest": ["LAX", "LAX", "LAX", "LAX", "JFK"],
        "Month": [7, 7, 7, 8, 8], "DayOfWeek": [1, 1, 1, 2, 2],
        "DepHour": [8, 8, 18, 18, 8],
        "Cancelled": [0, 0, 0, 1, 0], "Diverted": [0, 0, 0, 0, 0],
        "ArrDelay": [20, 5, 12, None, 30], "CRSElapsedTime": [120] * 5,
    })


def test_route_counts(flights):
    route = dt.tables_for(flights)["route"].set_index(["Origin", "Dest"])
    # JFK-LAX: 4 scheduled, 1 cancelled, 3 arrived, 2 late (flights 1 and 3)
    assert route.loc[("JFK", "LAX"), dt.COUNTS].tolist() == [4, 1, 0, 3, 2]
    assert route.loc[("LAX", "JFK"), dt.COUNTS].tolist() == [1, 0, 0, 1, 1]


def test_airports_both_directions(flights):
    a = dt.tables_for(flights)["airport"].set_index(["Direction", "Airport"])
    # departing JFK: flights 1-4, of which 3 arrived; arriving JFK: flight 5
    assert a.loc[("Departing", "JFK"), "completed"] == 3
    assert a.loc[("Arriving", "JFK"), "late"] == 1


def test_every_table_is_used_by_the_website(flights):
    built = set(dt.tables_for(flights)) | {"route_minutes"}
    script = (config.PROJECT_ROOT / "website" / "scripts" / "build-data.mjs").read_text(encoding="utf-8")
    assert {name for name in built if not re.search(rf"\b{name}\b", script)} == set()
    assert {p.stem for p in dt.OUT.glob("*.csv")} == built


def test_route_minutes_weighted_by_flights():
    # 8am: 3 flights of 100 minutes; 6pm: 1 flight of 140 -> (3 * 100 + 140) / 4 = 110
    flights = pd.DataFrame({"Origin": ["JFK"] * 5, "Dest": ["LAX"] * 5, "Reporting_Airline": ["AA"] * 5,
                            "DepHour": [8, 8, 8, 18, 20], "ArrDelay": [0, 5, 20, 0, 0],
                            "CRSElapsedTime": [100, 100, 100, 140, -30]})   # -30: impossible, dropped
    table = dt.route_minutes(dt.hour_minutes(flights))
    assert table["minutes"].tolist() == [110]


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
