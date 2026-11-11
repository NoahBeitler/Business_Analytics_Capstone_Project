"""Chance that a planned flight arrives late (used by dashboard page 5).

    from src.models.predict import predict_one
    predict_one("DL", "ATL", "BOS", "2025-07-04", crs_elapsed_time=144, distance=946)

Uses the final model saved by `python -m src.models.run` (models/delay_model.joblib).
"""

# Owner: Noach

from functools import lru_cache

import joblib
import pandas as pd

from src import config
from src.utils import require_file

DEFAULT_MODEL_PATH = config.MODELS_DIR / "delay_model.joblib"
RISK_LABELS = [(0.15, "Low"), (0.30, "Medium"), (1.01, "High")]


@lru_cache(maxsize=2)
def load_model(path=DEFAULT_MODEL_PATH):
    """The saved bundle: {"model": Logit, "threshold": float, "info": training stats}."""
    return joblib.load(require_file(path, "Train the model first: python -m src.models.run"))


def model_input(flights):
    """The model's predictors from schedule fields (Month and DayOfWeek come from the date)."""
    df = flights.copy()
    for col in ("Reporting_Airline", "Origin", "Dest"):
        df[col] = df[col].astype(str).str.strip().str.upper()
    dates = pd.to_datetime(df["FlightDate"])
    df["Month"] = dates.dt.month
    df["DayOfWeek"] = dates.dt.day_of_week + 1  # BTS: 1 = Monday ... 7 = Sunday
    for col in ("CRSElapsedTime", "Distance"):
        if (pd.to_numeric(df[col]) <= 0).any():
            raise ValueError(f"{col} must be a positive number")
    return df


def predict_one(airline, origin, dest, flight_date, crs_elapsed_time, distance, model_path=DEFAULT_MODEL_PATH):
    """Score one planned flight; returns what the dashboard shows."""
    bundle = load_model(model_path)
    model = bundle["model"]
    flight = model_input(pd.DataFrame([{"Reporting_Airline": airline, "Origin": origin, "Dest": dest,
                                        "FlightDate": flight_date, "CRSElapsedTime": crs_elapsed_time,
                                        "Distance": distance}]))
    probability = float(model.predict_proba(flight)[0])
    rarely_seen = {col: flight[col].iloc[0] for col in ("Reporting_Airline", "Origin", "Dest")
                   if col in model.categorical and str(flight[col].iloc[0]) not in model.known_levels(col)}
    return {
        "delay_probability": probability,
        "risk_label": next(label for limit, label in RISK_LABELS if probability < limit),
        "flagged_late": probability >= bundle["threshold"],
        "average_late_rate": bundle["info"]["late_rate"],
        "rarely_seen_in_training": rarely_seen,  # scored as "infrequent": leans on the other predictors
    }
