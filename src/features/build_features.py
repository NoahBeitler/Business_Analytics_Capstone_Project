"""Build the generated predictors and the model-ready train/test tables.

Generated columns (all known before departure):
    DepHour   = hour of the scheduled departure time CRSDepTime (2400 -> 0)
    FlightLength = scheduled flight time band, e.g. "2-3h" (config.FLIGHT_LENGTH_BANDS)
    ScheduledDepartures = flights scheduled to leave the same airport in the same hour of the
                same day (airport busyness; counted before cancelled flights are removed)
    ArrHour   = hour of the scheduled arrival time CRSArrTime (2400 -> 0)
    IsWeekend = 1 if DayOfWeek is 6 (Saturday) or 7 (Sunday), else 0
    Route     = Origin + "-" + Dest, e.g. "JFK-LAX"
    OriginRain, OriginSnow, OriginGusts, DestRain, DestSnow, DestGusts
              = the day's weather at the departure / arrival airport on FlightDate, in bands
                (config.WEATHER_BANDS), from config.WEATHER_FILE (src/data/weather.py);
                no weather in the file for that airport and day: a fair day (none / none / calm)

The dependent variable LateArrival (see src/config.py):
    late = ArrDelay >= 15 minutes, or ArrDelay >= 10% of the scheduled time CRSElapsedTime
           (whichever bar is lower: 10% on flights under 2.5 hours, 15 minutes from then on)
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
OUTCOME_COLUMNS = ["LateThresholdMin", config.BTS_LATE]


def late_threshold(scheduled_minutes):
    """Minutes of arrival delay that count as late: 15, or 10% of the scheduled time if that is less
    (late if the flight reaches either bar), e.g. 6 on a 1-hour flight, 15 from 2.5 hours on."""
    minutes = pd.Series(scheduled_minutes, dtype="float")
    return (config.LATE_SHARE * minutes).clip(upper=config.DELAY_THRESHOLD_MIN)


def proportional_threshold(scheduled_minutes, share, floor=0, long_min=420, long_late_min=45, proportional_only=False):
    """The earlier proportional rule family (Nov 18-23), kept for src/models/late_rule_search.py and
    robustness checks: `share` of the scheduled time, never under `floor`, and a fixed `long_late_min`
    from `long_min` scheduled minutes (or the share for every flight with proportional_only=True)."""
    minutes = pd.Series(scheduled_minutes, dtype="float")
    proportional = (share * minutes).clip(lower=floor)
    if proportional_only or long_late_min is None:
        return proportional
    return pd.Series(np.where(minutes >= long_min, long_late_min, proportional), index=minutes.index)


def add_target(df):
    """Add LateThresholdMin and the outcome LateArrival (missing when there is no arrival)."""
    df = df.copy()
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


def weather_bands(weather):
    """Daily weather numbers -> one row per airport and day with the Rain, Snow and Gusts bands."""
    out = pd.DataFrame({"airport": weather["airport"].astype(str), "FlightDate": pd.to_datetime(weather["date"])})
    for kind, (column, edges, labels) in config.WEATHER_BANDS.items():
        out[kind] = pd.cut(weather[column], edges + [np.inf], labels=labels, right=False).astype(object)
    return out


def add_weather(df, weather=None):
    """Add the weather predictors for both ends of each flight (config.WEATHER_PREDICTORS)."""
    if weather is None:
        weather = pd.read_csv(config.WEATHER_FILE)
    bands = weather_bands(weather)
    kinds = list(config.WEATHER_BANDS)
    out = df.copy()
    dates = pd.to_datetime(out["FlightDate"])
    for end in ["Origin", "Dest"]:
        keys = pd.DataFrame({"airport": out[end].astype(str).to_numpy(), "FlightDate": dates.to_numpy()})
        joined = keys.merge(bands, on=["airport", "FlightDate"], how="left")
        # No weather for that airport and day: a fair day (the first band: none / none / calm). A separate
        # "unknown" level would duplicate the airport dummies of the airports without weather data (the
        # regression could not separate them); the airport's own coefficient carries its average instead.
        for kind in kinds:
            out[f"{end}{kind}"] = joined[kind].fillna(config.WEATHER_BANDS[kind][2][0]).to_numpy()
    return out


def make_model_table(df, weather=None):
    """Keep flights with an arrival result and only the model columns."""
    df = add_target(df)
    if set(config.WEATHER_PREDICTORS) - set(df.columns):
        df = add_weather(df, weather)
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
        log.info("%s: %.1f%% of flights have a bar under 15 min; late rate %.1f%% (BTS 15-minute rate %.1f%%)",
                 name, 100 * (part["LateThresholdMin"] < config.DELAY_THRESHOLD_MIN).mean(), 100 * part[config.TARGET].mean(),
                 100 * part[config.BTS_LATE].mean())


if __name__ == "__main__":
    build_model_tables()
