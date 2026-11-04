"""Build the generated predictors and the model-ready train/test tables.

Generated predictors (all known before departure):
    DepHour   = hour of the scheduled departure time CRSDepTime (2400 -> 0)
    ArrHour   = hour of the scheduled arrival time CRSArrTime (2400 -> 0)
    IsWeekend = 1 if DayOfWeek is 6 (Saturday) or 7 (Sunday), else 0
    Route     = Origin + "-" + Dest, e.g. "JFK-LAX"

Model tables keep only flights with a valid ArrDel15 (cancelled and diverted
flights have none), only pre-departure predictors, and are split by year:
2023-2024 for training, 2025 for testing. One-hot encoding and scaling are
done later in the modeling step, fitted on the training data only.

Usage (from the repo root, after src.data.clean):
    python -m src.features.build_features
"""

# Owner: Noach (Kobi and Nadav decide the features and leakage rules)

import pandas as pd

from src import config
from src.utils import get_logger, hhmm_to_hour

log = get_logger(__name__)

ID_COLUMNS = ["FlightDate", "Year"]  # kept to identify rows, not used as predictors
# Generated schedule columns kept in the model tables for analysis only (e.g. checking
# what the model misses by not knowing the departure hour). Not predictors unless
# they are also listed in config.PREDICTORS.
ANALYSIS_COLUMNS = ["DepHour", "ArrHour", "IsWeekend", "Route"]


def add_predictors(df):
    """Add DepHour, ArrHour, IsWeekend, and Route to a flight table."""
    df = df.copy()
    df["DepHour"] = hhmm_to_hour(df["CRSDepTime"]).to_numpy()
    df["ArrHour"] = hhmm_to_hour(df["CRSArrTime"]).to_numpy()
    df["IsWeekend"] = df["DayOfWeek"].isin([6, 7]).astype("int8")
    df["Route"] = (df["Origin"].astype(str) + "-" + df["Dest"].astype(str)).astype("category")
    return df


def make_model_table(df):
    """Keep flights with a valid response and only the model columns."""
    extra = [c for c in ANALYSIS_COLUMNS if c in df.columns and c not in config.PREDICTORS]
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


if __name__ == "__main__":
    build_model_tables()
