"""Build the generated predictors and the model-ready train/test tables.

Generated columns (all known before departure):
    DepHour   = hour of the scheduled departure time CRSDepTime (2400 -> 0)
    FlightLength = scheduled flight time band, e.g. "2-3h" (config.FLIGHT_LENGTH_BANDS)
    ScheduledDepartures = flights scheduled to leave the same airport in the same hour of the
                same day (airport busyness; counted before cancelled flights are removed)
    ArrHour   = hour of the scheduled arrival time CRSArrTime (2400 -> 0)
    IsWeekend = 1 if DayOfWeek is 6 (Saturday) or 7 (Sunday), else 0
    Route     = Origin + "-" + Dest, e.g. "JFK-LAX"

The dependent variable LateArrival (see src/config.py):
    long flight = scheduled gate-to-gate time CRSElapsedTime >= 420 minutes (7 hours)
    late        = ArrDelay >= 10% of CRSElapsedTime (at least 10 min) on a flight under 7 hours, or
                  ArrDelay >= 45 minutes on a long flight
ArrDelay is used only to build the outcome; it is never a predictor.

Model tables keep only flights with an arrival result (cancelled and diverted
flights have none), the pre-departure predictors, and are split by year:
2023-2024 for training, 2025 for testing.

Usage (from the repo root, after src.data.clean):
    python -m src.features.build_features
"""

# Owner: Noach (Kobi and Nadav decide the features and leakage rules)

import numpy as np
import pandas as pd

from src import config
from src.utils import get_logger, hhmm_to_hour

log = get_logger(__name__)

ID_COLUMNS = ["FlightDate", "Year"]  # kept to identify rows, not used as predictors
# Columns kept in the model tables besides the predictors: candidate predictors and
# schedule fields for analysis. Not used by a model unless it is given them.
ANALYSIS_COLUMNS = ["DepHour", "ArrHour", "IsWeekend", "Route", "ScheduledDepartures",
                    "CRSDepTime", "CRSElapsedTime", "Distance"]
# How each flight's outcome was decided, kept for checking (never predictors)
OUTCOME_COLUMNS = ["IsLongFlight", "LateThresholdMin", config.BTS_LATE]


def is_long_flight(scheduled_minutes, long_min=None):
    """True for a long flight: scheduled for at least config.LONG_FLIGHT_MIN minutes (7 hours)."""
    long_min = config.LONG_FLIGHT_MIN if long_min is None else long_min
    return pd.Series(scheduled_minutes, dtype="float") >= long_min


def late_threshold(scheduled_minutes, share=None, long_min=None, long_late_min=None, floor=None, proportional_only=False):
    """Minutes of arrival delay that count as late: `share` of the scheduled time (never under `floor`),
    or a fixed `long_late_min` on flights of `long_min`+ minutes. Defaults come from src/config.py;
    proportional_only=True (or LONG_FLIGHT_LATE_MIN = None in the config) uses the share for every
    flight, with no fixed minutes for long ones."""
    share = config.LATE_SHARE if share is None else share
    long_late_min = config.LONG_FLIGHT_LATE_MIN if long_late_min is None and not proportional_only else long_late_min
    floor = config.MIN_LATE_MIN if floor is None else floor
    minutes = pd.Series(scheduled_minutes, dtype="float")
    proportional = (share * minutes).clip(lower=floor)
    if proportional_only or long_late_min is None:
        return proportional
    return pd.Series(np.where(is_long_flight(minutes, long_min), long_late_min, proportional), index=minutes.index)


def add_target(df):
    """Add IsLongFlight, LateThresholdMin, and the outcome LateArrival (missing when there is no arrival)."""
    df = df.copy()
    df["IsLongFlight"] = is_long_flight(df["CRSElapsedTime"]).astype("int8").to_numpy()
    df["LateThresholdMin"] = late_threshold(df["CRSElapsedTime"]).to_numpy()
    late = (df["ArrDelay"] >= df["LateThresholdMin"]).astype("float")
    df[config.TARGET] = late.where(df["ArrDelay"].notna())
    return df


def flight_length(scheduled_minutes):
    """Scheduled flight time band, e.g. 150 minutes -> "2-3h"."""
    edges = config.FLIGHT_LENGTH_BANDS + [np.inf]
    return pd.cut(pd.Series(scheduled_minutes, dtype="float"), edges, labels=config.FLIGHT_LENGTH_LABELS, right=False)


def scheduled_departures(flights):
    """Flights scheduled to leave the same airport in the same hour of the same day."""
    return flights.groupby(["Origin", "FlightDate", "DepHour"], observed=True)["Origin"].transform("size")


def add_predictors(df):
    """Add DepHour, ArrHour, IsWeekend, Route, and FlightLength to a flight table."""
    df = df.copy()
    df["DepHour"] = hhmm_to_hour(df["CRSDepTime"]).to_numpy()
    df["FlightLength"] = flight_length(df["CRSElapsedTime"]).to_numpy()
    df["ArrHour"] = hhmm_to_hour(df["CRSArrTime"]).to_numpy()
    df["IsWeekend"] = df["DayOfWeek"].isin([6, 7]).astype("int8")
    df["Route"] = (df["Origin"].astype(str) + "-" + df["Dest"].astype(str)).astype("category")
    return df


def make_model_table(df):
    """Keep flights with an arrival result and only the model columns."""
    df = add_target(df)
    if "FlightLength" not in df:  # clean files built before FlightLength existed
        df["FlightLength"] = flight_length(df["CRSElapsedTime"]).to_numpy()
    df["ScheduledDepartures"] = scheduled_departures(df).to_numpy()  # before cancelled flights go
    extra = [c for c in dict.fromkeys(ANALYSIS_COLUMNS + OUTCOME_COLUMNS) if c in df.columns and c not in config.PREDICTORS]
    model = df.loc[df[config.TARGET].notna(), ID_COLUMNS + config.PREDICTORS + extra + [config.TARGET]]

    leaked = set(model.columns) & set(config.LEAKAGE_COLUMNS)
    assert not leaked, f"After-the-fact columns must not be predictors: {leaked}"

    before = len(model)
    model = model.dropna(subset=config.PREDICTORS)
    if len(model) < before:
        log.info("Dropped %d rows with a missing predictor", before - len(model))

    model = model.astype({config.TARGET: "int8"})
    return model.reset_index(drop=True)


def split_train_test(model):
    """Time-based split: train on 2023-2024, test on 2025."""
    train = model[model["Year"].isin(config.TRAIN_YEARS)].reset_index(drop=True)
    test = model[model["Year"].isin(config.TEST_YEARS)].reset_index(drop=True)
    return train, test


def build_model_tables():
    clean = pd.read_parquet(config.CLEAN_FILE)
    model = make_model_table(clean)
    train, test = split_train_test(model)
    train.to_parquet(config.TRAIN_FILE, index=False)
    test.to_parquet(config.TEST_FILE, index=False)
    log.info("Train (2023-2024): %d rows -> %s", len(train), config.TRAIN_FILE)
    log.info("Test (2025): %d rows -> %s", len(test), config.TEST_FILE)
    for name, part in [("Train", train), ("Test", test)]:
        log.info("%s: %.1f%% long flights (7+ h); late rate %.1f%% (BTS 15-minute rate %.1f%%)", name,
                 100 * part["IsLongFlight"].mean(), 100 * part[config.TARGET].mean(),
                 100 * part[config.BTS_LATE].mean())


if __name__ == "__main__":
    build_model_tables()
