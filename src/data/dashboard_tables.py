"""Small history tables for dashboard page 5, so it never loads the 20.9 million flights.

    data/processed/dashboard_history.parquet   per origin, destination, airline and departure hour:
        flights (completed), late, flights_latest_year (scheduled in the last data year, to know what
        is still flown), minutes (typical scheduled flight time)
    data/processed/dashboard_airports.csv      airport code and city
    reports/tables/dashboard/route_minutes.csv typical scheduled minutes per origin, destination and airline
        (for the website's page 5; `python -m src.data.dashboard_tables --minutes` rebuilds only this file
        from the history table above)

Years 2023-2025; late = the current rule in src/config.py. Rerun if that rule changes.

Usage (from the repo root, after src.data.clean):
    python -m src.data.dashboard_tables
"""

# Owner: Nadav

import pandas as pd

from src import config
from src.features.build_features import add_target
from src.utils import get_logger, require_file

log = get_logger(__name__)

HISTORY_FILE = config.DATA_PROCESSED / "dashboard_history.parquet"
AIRPORTS_FILE = config.DATA_PROCESSED / "dashboard_airports.csv"
MINUTES_FILE = config.PROJECT_ROOT / "reports" / "tables" / "dashboard" / "route_minutes.csv"
KEYS = ["Origin", "Dest", "Reporting_Airline", "DepHour"]


def history_table(flights):
    """Flights, late flights and typical minutes per route, airline and departure hour."""
    df = add_target(flights)
    df["latest"] = df["Year"] == df["Year"].max()
    table = df.groupby(KEYS, observed=True).agg(
        flights=(config.TARGET, "count"), late=(config.TARGET, "sum"),
        flights_latest_year=("latest", "sum"), minutes=("CRSElapsedTime", "median")).reset_index()
    table = table[table["minutes"] > 0]  # drops missing and impossible (negative) scheduled times
    for col in KEYS[:3]:
        table[col] = table[col].astype(str)
    return table.astype({"DepHour": "int16", "flights": "int32", "late": "int32",
                         "flights_latest_year": "int32", "minutes": "int16"})


def minutes_table(history):
    """Typical scheduled minutes per route and airline, weighted by flights (as typical_minutes on page 5)."""
    weights = history["flights"].clip(lower=1)
    table = (history.assign(weighted=history["minutes"] * weights, weights=weights)
             .groupby(KEYS[:3], observed=True)[["weighted", "weights"]].sum())
    return (table["weighted"] / table["weights"]).round().astype(int).rename("minutes").reset_index()


def write_minutes(history):
    MINUTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    minutes_table(history).to_csv(MINUTES_FILE, index=False)
    log.info("route minutes -> %s", MINUTES_FILE)


def build():
    path = require_file(config.CLEAN_FILE)
    history = history_table(pd.read_parquet(path, columns=KEYS + ["Year", "CRSElapsedTime", "ArrDelay"]))
    history.to_parquet(HISTORY_FILE, index=False)
    log.info("%d rows -> %s", len(history), HISTORY_FILE)
    write_minutes(history)

    airports = (pd.read_parquet(path, columns=["Origin", "OriginCityName"]).drop_duplicates("Origin")
                .set_axis(["code", "city"], axis=1).sort_values("code"))
    airports.to_csv(AIRPORTS_FILE, index=False)
    log.info("%d airports -> %s", len(airports), AIRPORTS_FILE)


if __name__ == "__main__":
    import sys
    if "--minutes" in sys.argv:
        write_minutes(pd.read_parquet(require_file(HISTORY_FILE)))
    else:
        build()
