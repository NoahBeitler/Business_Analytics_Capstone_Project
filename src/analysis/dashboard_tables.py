"""Small count tables for dashboard pages 1-3 (routes, airports, time of day).

    python -m src.analysis.dashboard_tables      # all flights 2023-2025 -> reports/tables/dashboard/
    python -m src.analysis.dashboard_tables --airports   # also rebuild data/reference/airports.csv

Design: docs/dashboard_design_pages_1_3.md. The dashboard never reads the 20-million-row flight
file; it reads these tables and adds up the rows that match its filters, then calls summarise().

Every table keeps Year and Reporting_Airline, so the sidebar filters (years, airline) work on
every chart. The tables hold COUNTS, not rates, because rates can't be added up across filters:
    scheduled   flights in the schedule
    cancelled   of those, cancelled
    diverted    of those, diverted
    completed   flights that arrived (have an arrival delay)
    late        of the completed flights, late by the team's rule (config.TARGET, src/config.py)
-> late_rate = late / completed, cancelled_share = cancelled / scheduled (see summarise()).

Delay-cause tables follow BTS's own rule: BTS fills cause minutes only for flights 15+ minutes
late (ArrDel15), so they count those flights and add up their minutes per cause
(see src/analysis/delay_causes.py).

Airports: "Departing" rows group flights by Origin and the scheduled departure hour (DepHour);
"Arriving" rows group them by Dest and the scheduled arrival hour (ArrHour).
"""

# Owner: Ron

import argparse

import pandas as pd
import pyarrow.parquet as pq

from src import config
from src.analysis.delay_causes import CAUSES
from src.analysis.metrics import MIN_FLIGHTS
from src.features.build_features import add_target
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.PROJECT_ROOT / "reports" / "tables" / "dashboard"
AIRPORTS_FILE = config.DATA_REFERENCE / "airports.csv"
COUNTS = ["scheduled", "cancelled", "diverted", "completed", "late"]
FILTERS = ["Year", "Reporting_Airline"]
PLACE_COLUMNS = ["Origin", "OriginCityName", "OriginState", "Dest", "DestCityName", "DestState"]
COLUMNS = (FILTERS + PLACE_COLUMNS + ["Month", "DayOfWeek", "DepHour", "ArrHour", "Cancelled", "Diverted",
                                      "ArrDelay", "ArrDel15", "CRSElapsedTime"] + list(CAUSES))

# table name -> the columns it is grouped by (after the filters)
ROUTE_TABLES = {
    "route": ["Origin", "Dest"],
    "route_hour": ["Origin", "Dest", "DepHour"],
    "route_month": ["Origin", "Dest", "Month"],
    "hour_day": ["Origin", "DepHour", "DayOfWeek"],      # page 3; Origin lets the page filter by airport
}
AIRPORT_TABLES = {"airport": [], "airport_hour": ["Hour"], "airport_month": ["Month"]}
CAUSE_TABLES = {"airport_causes": "airport", "hour_causes": "hour"}


def add_flags(flights):
    """Add the count columns (0/1 per flight) used by every table."""
    f = add_target(flights)
    f["scheduled"] = 1
    f["cancelled"] = (f["Cancelled"] == 1).astype("int64")
    f["diverted"] = (f["Diverted"] == 1).astype("int64")
    f["completed"] = f[config.TARGET].notna().astype("int64")
    f["late"] = (f[config.TARGET] == 1).astype("int64")
    return f


def counts(f, by):
    """Add up the count columns per group."""
    return f.groupby(FILTERS + by, observed=True)[COUNTS].sum().reset_index()


def by_airport(f):
    """The same flights twice: once by departing airport, once by arriving airport."""
    dep = f.assign(Direction="Departing", Airport=f["Origin"], Hour=f["DepHour"])
    arr = f.assign(Direction="Arriving", Airport=f["Dest"], Hour=f["ArrHour"])
    return pd.concat([dep, arr], ignore_index=True)


def cause_counts(f, by):
    """BTS rule: flights 15+ minutes late, and their delay minutes per cause, per group."""
    late15 = f[f[config.BTS_LATE] == 1].rename(columns=CAUSES)
    out = late15.groupby(FILTERS + by, observed=True).agg(
        late_15min_flights=(config.BTS_LATE, "size"), **{c: (c, "sum") for c in CAUSES.values()})
    return out.reset_index()


def tables_for(flights):
    """Every dashboard table for one block of flights (e.g. one month)."""
    f = add_flags(flights)
    a = by_airport(f)
    out = {name: counts(f, by) for name, by in ROUTE_TABLES.items()}
    out.update({name: counts(a, ["Direction", "Airport"] + by) for name, by in AIRPORT_TABLES.items()})
    out["airport_causes"] = cause_counts(a, ["Direction", "Airport"])
    out["hour_causes"] = cause_counts(f, ["Origin", "DepHour"])
    return out


def combine(parts):
    """Add up the same table from several blocks (months) into one."""
    first = parts[0]
    keys = [c for c in first.columns if c not in COUNTS + ["late_15min_flights"] + list(CAUSES.values())]
    return pd.concat(parts, ignore_index=True).groupby(keys, observed=True).sum().reset_index()


def summarise(table, by, min_flights=0):
    """Rates for the dashboard: add up the rows per group, then late_rate and cancelled_share.

    Filter `table` first (years, airline), then e.g. summarise(route, ["Origin", "Dest"]).
    vs_average = group's late rate minus the late rate of every row in `table` (percentage points).
    Groups with fewer than min_flights completed flights are dropped (use MIN_FLIGHTS for rankings).
    """
    by = [by] if isinstance(by, str) else list(by)
    g = table.groupby(by, observed=True)[COUNTS].sum().reset_index()
    g = g[g["completed"] >= min_flights].copy()
    average = table["late"].sum() / table["completed"].sum()
    g["late_rate"] = g["late"] / g["completed"]
    g["cancelled_share"] = g["cancelled"] / g["scheduled"]
    g["vs_average"] = 100 * (g["late_rate"] - average)
    g["few_flights"] = g["completed"] < MIN_FLIGHTS     # the "few flights, less reliable" note
    return g.sort_values("late_rate", ascending=False).reset_index(drop=True)


def cause_share(table, by):
    """Share of the 15+ minute delay minutes from each cause, per group (rows add up to 1)."""
    by = [by] if isinstance(by, str) else list(by)
    causes = list(CAUSES.values())
    g = table.groupby(by, observed=True)[["late_15min_flights"] + causes].sum()
    total = g[causes].sum(axis=1)
    g[causes] = g[causes].div(total, axis=0)
    return g.reset_index()


def airports(flights, source):
    """One row per airport in the data: code, name, city, state, latitude, longitude.

    City and state come from the BTS flight data itself (e.g. "New York, NY"); the airport name
    and coordinates come from `source`, the OurAirports table (ourairports.com, public domain),
    matched on the IATA code, or on its keywords for airports renamed since 2025.
    """
    places = pd.concat([
        flights[["Origin", "OriginCityName", "OriginState"]].set_axis(["code", "city", "state"], axis=1),
        flights[["Dest", "DestCityName", "DestState"]].set_axis(["code", "city", "state"], axis=1),
    ]).drop_duplicates("code")
    places["city"] = places["city"].str.rsplit(",", n=1).str[0].str.strip()
    us = source[source["iso_country"].isin(["US", "PR", "VI", "GU", "AS", "MP"])]
    by_code = us[us["iata_code"] != ""].drop_duplicates("iata_code").set_index("iata_code")
    rows = []
    for p in places.itertuples():
        if p.code in by_code.index:
            hit = by_code.loc[p.code]
        else:   # renamed airport: old code kept in the keywords, e.g. "PBI, KPBI"
            kw = us[us["keywords"].str.split(",").apply(lambda ks: p.code in [k.strip() for k in ks])]
            hit = kw.iloc[0] if len(kw) else None
        rows.append({"code": p.code, "name": None if hit is None else hit["name"], "city": p.city,
                     "state": p.state, "latitude": None if hit is None else hit["latitude_deg"],
                     "longitude": None if hit is None else hit["longitude_deg"]})
    return pd.DataFrame(rows).sort_values("code").reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Count tables for dashboard pages 1-3")
    parser.add_argument("--airports", metavar="OURAIRPORTS_CSV",
                        help="also rebuild data/reference/airports.csv from this OurAirports airports.csv")
    args = parser.parse_args()
    ensure_dir(OUT)

    file = pq.ParquetFile(config.CLEAN_FILE)
    parts, places = {}, []
    for i in range(file.num_row_groups):          # one block (month) at a time, to save memory
        flights = file.read_row_group(i, columns=COLUMNS).to_pandas()
        for name, table in tables_for(flights).items():
            parts.setdefault(name, []).append(table)
        places.append(flights[PLACE_COLUMNS].drop_duplicates())
        log.info("block %d/%d: %d flights", i + 1, file.num_row_groups, len(flights))

    for name, table in parts.items():
        table = combine(table)
        table.to_csv(OUT / f"{name}.csv", index=False)
        log.info("%s.csv: %d rows", name, len(table))

    if args.airports:
        source = pd.read_csv(args.airports, keep_default_na=False, na_values=[""],
                             dtype={"iata_code": str, "keywords": str}).fillna({"iata_code": "", "keywords": ""})
        table = airports(pd.concat(places, ignore_index=True), source)
        table.to_csv(AIRPORTS_FILE, index=False)
        log.info("airports.csv: %d airports, %d without coordinates", len(table), table["latitude"].isna().sum())


if __name__ == "__main__":
    main()
