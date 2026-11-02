"""Score planned flights with the trained model (used by dashboard page 5).

Inputs are the schedule fields an airline knows before the flight:
airline, origin, destination, date, scheduled departure and arrival times
(hhmm, e.g. 1435), scheduled duration in minutes, and distance in miles.
Month and DayOfWeek are derived from the date, the same way as in training.
The scheduled times are checked and kept for the dashboard; the current model
spec (src/config.py) does not use them as predictors.

Example:
    from src.models.predict import predict_one
    predict_one("DL", "ATL", "BOS", "2025-07-04", crs_dep_time=1435,
                crs_arr_time=1659, crs_elapsed_time=144, distance=946)
"""

# Owner: Noach

from functools import lru_cache

import joblib
import pandas as pd

from src import config
from src.features.build_features import add_predictors

DEFAULT_MODEL_PATH = config.MODELS_DIR / "delay_model.joblib"

SCHEDULE_COLUMNS = [
    "Reporting_Airline", "Origin", "Dest", "FlightDate",
    "CRSDepTime", "CRSArrTime", "CRSElapsedTime", "Distance",
]
RISK_LABELS = [(0.15, "Low"), (0.30, "Medium"), (1.01, "High")]


@lru_cache(maxsize=2)
def load_model(path=DEFAULT_MODEL_PATH):
    """Load the saved model bundle (pipeline, threshold, known categories, training info)."""
    try:
        return joblib.load(path)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"No trained model at {path}. Run: python -m src.models.train"
        ) from None


def build_model_input(flights):
    """Turn schedule fields into the model's predictor columns."""
    missing = [c for c in SCHEDULE_COLUMNS if c not in flights]
    if missing:
        raise ValueError(f"Missing schedule columns: {missing}")

    df = flights[SCHEDULE_COLUMNS].copy()
    for col in ("Reporting_Airline", "Origin", "Dest"):
        df[col] = df[col].astype(str).str.strip().str.upper()
    dates = pd.to_datetime(df["FlightDate"])
    df["Month"] = dates.dt.month
    df["DayOfWeek"] = dates.dt.day_of_week + 1  # BTS: 1 = Monday ... 7 = Sunday

    for col in ("CRSDepTime", "CRSArrTime"):
        times = pd.to_numeric(df[col])
        if ((times < 0) | (times > 2400) | (times % 100 >= 60)).any():
            raise ValueError(f"{col} must be a time in hhmm format, e.g. 1435")
    for col in ("CRSElapsedTime", "Distance"):
        if (pd.to_numeric(df[col]) <= 0).any():
            raise ValueError(f"{col} must be a positive number")

    return add_predictors(df)[config.PREDICTORS]


def unknown_values(flights_input, bundle):
    """Airlines, airports, or routes the model saw rarely or never during training.

    These are scored with the shared 'infrequent' column, so their prediction
    leans on the other predictors. The dashboard can show this as a warning.
    """
    known = bundle["frequent_categories"]
    notes = {}
    for col in ("Reporting_Airline", "Origin", "Dest", "Route"):
        if col not in known or col not in flights_input:
            continue  # not a predictor in the current model spec
        values = set(flights_input[col].astype(str)) - set(known[col])
        if values:
            notes[col] = sorted(values)
    return notes


def predict_proba(flights, model_path=DEFAULT_MODEL_PATH):
    """Probability of arriving 15+ minutes late for each planned flight (a pandas Series)."""
    bundle = load_model(model_path)
    X = build_model_input(flights)
    return pd.Series(bundle["pipeline"].predict_proba(X)[:, 1], index=flights.index,
                     name="delay_probability")


def risk_label(probability):
    """Plain-language label for one probability."""
    return next(label for limit, label in RISK_LABELS if probability < limit)


def predict_one(airline, origin, dest, flight_date, crs_dep_time, crs_arr_time,
                crs_elapsed_time, distance, model_path=DEFAULT_MODEL_PATH):
    """Score one planned flight. Returns a dict the dashboard can show directly."""
    bundle = load_model(model_path)
    flight = pd.DataFrame([{
        "Reporting_Airline": airline, "Origin": origin, "Dest": dest, "FlightDate": flight_date,
        "CRSDepTime": crs_dep_time, "CRSArrTime": crs_arr_time,
        "CRSElapsedTime": crs_elapsed_time, "Distance": distance,
    }])
    X = build_model_input(flight)
    probability = float(bundle["pipeline"].predict_proba(X)[0, 1])
    return {
        "delay_probability": probability,
        "risk_label": risk_label(probability),
        "flagged_late": probability >= bundle["threshold"],
        "threshold": bundle["threshold"],
        "average_late_rate": bundle["info"]["train_late_rate"],
        "rarely_seen_in_training": unknown_values(X, bundle),
    }


def known_options(model_path=DEFAULT_MODEL_PATH):
    """Airlines and airports the model knows well, for dashboard dropdowns."""
    known = load_model(model_path)["frequent_categories"]
    return {col: sorted(known[col]) for col in ("Reporting_Airline", "Origin", "Dest") if col in known}
