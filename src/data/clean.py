"""Clean the combined flight data into an analysis-ready table.

Rules (row counts for each are in docs/data_validation_report.md):
1. Text codes become categories, so airlines and airports use the same labels in every year.
2. FlightDate becomes a real date (built from Year, Month, DayofMonth).
3. Exact duplicate rows are removed.
4. Cancelled and diverted flights are KEPT (the dashboard needs them for
   cancellation and diversion rates). FlightStatus labels each flight.
   They have no arrival result (LateArrival), so they are left out of the model tables later.
5. CancellationCode letters are mapped to readable reasons.
6. The generated predictors (DepHour, ArrHour, IsWeekend, FlightLength, Route) are added.

Delay-cause minutes (CarrierDelay, ...) are left as BTS provides them: BTS only
fills them for flights that arrived 15+ minutes late. They are dashboard-only.

Usage (from the repo root, after src.data.load):
    python -m src.data.clean
"""

# Owner: Noach (Kobi decides the cleaning rules in notebooks/02)

import pandas as pd

from src import config
from src.features.build_features import add_predictors
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

CATEGORY_COLUMNS = [
    "Reporting_Airline", "Tail_Number", "Origin", "OriginCityName", "OriginState",
    "Dest", "DestCityName", "DestState",
]
CANCELLATION_REASONS = {"A": "Carrier", "B": "Weather", "C": "National Air System", "D": "Security"}


def clean(df):
    """Apply the cleaning rules and return the clean table."""
    df = df.copy()
    df[CATEGORY_COLUMNS] = df[CATEGORY_COLUMNS].astype("category")

    df["FlightDate"] = pd.to_datetime(
        {"year": df["Year"], "month": df["Month"], "day": df["DayofMonth"]}
    )

    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    log.info("Removed %d exact duplicate rows", before - len(df))

    df["FlightStatus"] = "Completed"
    df.loc[df["Diverted"] == 1, "FlightStatus"] = "Diverted"
    df.loc[df["Cancelled"] == 1, "FlightStatus"] = "Cancelled"
    df["FlightStatus"] = df["FlightStatus"].astype("category")

    df["CancellationReason"] = df["CancellationCode"].map(CANCELLATION_REASONS).astype("category")
    df = df.drop(columns="CancellationCode")

    return add_predictors(df)


def main():
    ensure_dir(config.DATA_PROCESSED)
    combined = pd.read_parquet(config.COMBINED_FILE)
    log.info("Loaded %d rows from %s", len(combined), config.COMBINED_FILE)
    clean_df = clean(combined)
    clean_df.to_parquet(config.CLEAN_FILE, index=False)
    log.info("Wrote %s (%d rows)", config.CLEAN_FILE, len(clean_df))


if __name__ == "__main__":
    main()
