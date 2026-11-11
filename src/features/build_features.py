"""Build the generated predictors and the model-ready train/test tables.

Generated predictors (all known before departure):
    DepHour   = hour of the scheduled departure time CRSDepTime (2400 -> 0)
    ArrHour   = hour of the scheduled arrival time CRSArrTime (2400 -> 0)
    IsWeekend = 1 if DayOfWeek is 6 (Saturday) or 7 (Sunday), else 0
    Route     = Origin + "-" + Dest, e.g. "JFK-LAX"

The dependent variable LateArrival (see src/config.py for the sources):
    longer flight = scheduled gate-to-gate time CRSElapsedTime >= 180 minutes
    late          = ArrDelay >= 15 minutes on a short flight, or
                    ArrDelay >= max(15, 7.7% of CRSElapsedTime) on a longer flight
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
# Generated schedule columns kept in the model tables for analysis only (e.g. checking
# what the model misses by not knowing the departure hour). Not predictors unless
# they are also listed in config.PREDICTORS.
ANALYSIS_COLUMNS = ["DepHour", "ArrHour", "IsWeekend", "Route"]
# How each flight's outcome was decided, kept for checking (never predictors)
OUTCOME_COLUMNS = ["IsLongFlight", "LateThresholdMin", config.BTS_LATE]


def is_long_flight(scheduled_minutes):
    """True for a "longer flight": scheduled for at least config.LONG_FLIGHT_MIN minutes (3 hours)."""
    return pd.Series(scheduled_minutes, dtype="float") >= config.LONG_FLIGHT_MIN


def late_threshold(scheduled_minutes):
    """Minutes of arrival delay that count as late: 15, or 7.7% of the flight time on a longer flight."""
    minutes = pd.Series(scheduled_minutes, dtype="float")
    share = (config.LONG_FLIGHT_LATE_SHARE * minutes).clip(lower=config.DELAY_THRESHOLD_MIN)
    return pd.Series(np.where(is_long_flight(minutes), share, config.DELAY_THRESHOLD_MIN), index=minutes.index)


def add_target(df):
    """Add IsLongFlight, LateThresholdMin, and the outcome LateArrival (missing when there is no arrival)."""
    df = df.copy()
    df["IsLongFlight"] = is_long_flight(df["CRSElapsedTime"]).astype("int8").to_numpy()
    df["LateThresholdMin"] = late_threshold(df["CRSElapsedTime"]).to_numpy()
    late = (df["ArrDelay"] >= df["LateThresholdMin"]).astype("float")
    df[config.TARGET] = late.where(df["ArrDelay"].notna())
    return df


def add_predictors(df):
    """Add DepHour, ArrHour, IsWeekend, and Route to a flight table."""
    df = df.copy()
    df["DepHour"] = hhmm_to_hour(df["CRSDepTime"]).to_numpy()
    df["ArrHour"] = hhmm_to_hour(df["CRSArrTime"]).to_numpy()
    df["IsWeekend"] = df["DayOfWeek"].isin([6, 7]).astype("int8")
    df["Route"] = (df["Origin"].astype(str) + "-" + df["Dest"].astype(str)).astype("category")
    return df


def make_model_table(df):
    """Keep flights with an arrival result and only the model columns."""
    df = add_target(df)
    extra = [c for c in ANALYSIS_COLUMNS + OUTCOME_COLUMNS if c in df.columns and c not in config.PREDICTORS]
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
        log.info("%s: %.1f%% longer flights; late rate %.1f%% (BTS 15-minute rate %.1f%%)", name,
                 100 * part["IsLongFlight"].mean(), 100 * part[config.TARGET].mean(),
                 100 * part[config.BTS_LATE].mean())


if __name__ == "__main__":
    build_model_tables()
