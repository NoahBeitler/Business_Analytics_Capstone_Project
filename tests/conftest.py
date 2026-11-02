"""Shared pytest fixtures."""

# Owner: Noach
# TODO:
# - Fixture: expected values (delay rate, avg delay, cancellation rate) computed by hand.

import pandas as pd
import pytest

from src.data.load import DTYPES


@pytest.fixture
def flights():
    """Six hand-made flights shaped like the combined BTS table (never real data).

    Row 0: on time, weekday          Row 3: cancelled (no ArrDel15)
    Row 1: 20 min late, Saturday     Row 4: diverted (no ArrDel15)
    Row 2: midnight times (2400)     Row 5: exact duplicate of row 0
    """
    rows = [
        # Year Month Day DoW Airline Origin Dest CRSDep CRSArr ArrDelay ArrDel15 Canc Div Code
        (2023, 1, 2, 1, "AA", "JFK", "LAX", 5, 559, -3.0, 0, 0, 0, None),
        (2024, 6, 1, 6, "DL", "ATL", "BOS", 1435, 1759, 20.0, 1, 0, 0, None),
        (2025, 3, 16, 7, "UA", "ORD", "DEN", 2400, 2400, 5.0, 0, 0, 0, None),
        (2025, 3, 17, 1, "WN", "DAL", "HOU", 700, 805, None, None, 1, 0, "B"),
        (2024, 2, 5, 1, "AA", "DFW", "MIA", 1200, 1600, None, None, 0, 1, None),
        (2023, 1, 2, 1, "AA", "JFK", "LAX", 5, 559, -3.0, 0, 0, 0, None),
    ]
    cols = ["Year", "Month", "DayofMonth", "DayOfWeek", "Reporting_Airline", "Origin", "Dest",
            "CRSDepTime", "CRSArrTime", "ArrDelay", "ArrDel15", "Cancelled", "Diverted",
            "CancellationCode"]
    df = pd.DataFrame(rows, columns=cols)

    # Fill the remaining BTS columns so the table has the full combined schema
    for col in DTYPES:
        if col not in df:
            df[col] = None
    df["FlightDate"] = "2023-01-02"
    df["Distance"] = 500
    df["CRSElapsedTime"] = 120
    return df[list(DTYPES)].astype(DTYPES)
