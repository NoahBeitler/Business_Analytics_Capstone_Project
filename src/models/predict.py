"""Chance that a planned flight arrives late (the website's Check a flight page applies the same model).

    from src.models.predict import predict_one
    predict_one("DL", "ATL", "BOS", "2025-07-04", dep_time=1730, crs_elapsed_time=144)
    predict_one("DL", "ATL", "BOS", "2025-07-04", 1730, 144, weather={"OriginRain": "heavy", "DestGusts": "windy"})

Weather (config.WEATHER_PREDICTORS): the day's forecast at the departure and arrival airports, in the
bands of config.WEATHER_BANDS. Weather not given (e.g. weeks ahead, at booking) is the TYPICAL weather
for that route and month: the chance is averaged over every past day of that month in config.WEATHER_FILE,
with each day's real weather at both airports (team decision, Dec 22, 2026; before, a fair day, which made
booking-time chances too low: on 2025 flights 17% on average against 24% late). Weather that is given
replaces that day's value.

Uses the final model saved by `python -m src.models.run` (models/delay_model.joblib).
"""

# Owner: Noach

from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from src import config
from src.features.build_features import flight_length
from src.utils import hhmm_to_hour, require_file

DEFAULT_MODEL_PATH = config.MODELS_DIR / "delay_model.joblib"
# Risk labels: [upper limit, label]. "High" starts at the model's high-risk cut-off (best F0.5 on 2024,
# models/model_metrics.json -> test.model.threshold), so a High label and a "late" warning always match
# (team decision, Dec 14, 2026; before, High started at 30%). After a rerun that moves the cut-off,
# update the 0.3196 here; tests/test_models.py checks that it matches the saved model.
RISK_LABELS = [(0.15, "Low"), (0.3196, "Medium"), (1.01, "High")]
FAIR_WEATHER = {f"{end}{kind}": labels[0] for end in ("Origin", "Dest")
                for kind, (_, _, labels) in config.WEATHER_BANDS.items()}   # none / none / calm


@lru_cache(maxsize=2)
def load_model(path=DEFAULT_MODEL_PATH):
    """The saved bundle: {"model": Logit, "threshold": float, "info": training stats,
    and "busyness": typical scheduled departures per airport and hour, if the model uses it}."""
    return joblib.load(require_file(path, "Train the model first: python -m src.models.run"))


def model_input(flights, busyness=None):
    """The model's predictors from schedule fields: Month and DayOfWeek come from the date,
    DepHour from the departure time (hhmm), FlightLength from the scheduled minutes.
    Missing ScheduledDepartures are filled with the airport's typical count for that hour;
    missing weather with a fair day (FAIR_WEATHER); predict_one fills it with the typical weather first."""
    df = flights.copy()
    for col in ("Reporting_Airline", "Origin", "Dest"):
        df[col] = df[col].astype(str).str.strip().str.upper()
    minutes = pd.to_numeric(df["CRSElapsedTime"], errors="coerce")
    if not (minutes > 0).all():
        raise ValueError("CRSElapsedTime must be a positive number of minutes")
    dep = pd.to_numeric(df["CRSDepTime"], errors="coerce")
    if not (dep.between(0, 2400) & (dep % 100 < 60) & (dep % 1 == 0)).all():
        raise ValueError("CRSDepTime must be a time written as hhmm, e.g. 1730 for 5:30 pm")
    df["CRSElapsedTime"], df["CRSDepTime"] = minutes, dep.astype(int)
    dates = pd.to_datetime(df["FlightDate"])
    df["Month"] = dates.dt.month
    df["DayOfWeek"] = dates.dt.day_of_week + 1  # BTS: 1 = Monday ... 7 = Sunday
    df["DepHour"] = hhmm_to_hour(df["CRSDepTime"]).to_numpy()
    df["FlightLength"] = flight_length(df["CRSElapsedTime"]).to_numpy()
    df["Route"] = df["Origin"] + "-" + df["Dest"]
    for col, fair in FAIR_WEATHER.items():
        given = df[col] if col in df else pd.Series(None, index=df.index, dtype=object)
        bad = given.notna() & ~given.isin(config.WEATHER_BANDS[col.removeprefix("Origin").removeprefix("Dest")][2])
        if bad.any():
            raise ValueError(f"{col} must be one of {config.WEATHER_BANDS[col.removeprefix('Origin').removeprefix('Dest')][2]}")
        df[col] = given.fillna(fair)
    if busyness is not None:
        typical = [busyness.get((o, h), busyness.mean()) for o, h in zip(df["Origin"], df["DepHour"])]
        given = df["ScheduledDepartures"] if "ScheduledDepartures" in df else pd.Series(np.nan, index=df.index)
        df["ScheduledDepartures"] = given.fillna(pd.Series(typical, index=df.index)).astype(float)
    return df


_TYPICAL = {}


def typical_weather(origin, dest, month, weather_file=None):
    """Every past day of that month with weather at both airports: one row per day, the 6 weather predictors.
    Empty when either airport has no weather data (the flight is then scored as a fair day)."""
    weather_file = weather_file or config.WEATHER_FILE
    if weather_file not in _TYPICAL:
        from src.features.build_features import weather_bands
        bands = weather_bands(pd.read_csv(weather_file))
        bands["Month"] = bands["FlightDate"].dt.month
        _TYPICAL[weather_file] = bands
    bands = _TYPICAL[weather_file]
    days = bands[bands["Month"] == int(month)]
    kinds = list(config.WEATHER_BANDS)
    o = days[days["airport"] == origin].set_index("FlightDate")[kinds].add_prefix("Origin")
    d = days[days["airport"] == dest].set_index("FlightDate")[kinds].add_prefix("Dest")
    return o.join(d, how="inner").reset_index(drop=True)[config.WEATHER_PREDICTORS]


def predict_one(airline, origin, dest, flight_date, dep_time, crs_elapsed_time, scheduled_departures=None,
                weather=None, model_path=DEFAULT_MODEL_PATH, weather_file=None):
    """Score one planned flight (dep_time as hhmm, e.g. 1730); returns what the dashboard shows.
    weather: optional dict, e.g. {"OriginRain": "heavy", "DestSnow": "some"}. Weather not given is the
    typical weather for that route and month (the chance is averaged over those past days)."""
    bundle = load_model(model_path)
    model = bundle["model"]
    base = {"Reporting_Airline": airline, "Origin": str(origin).strip().upper(), "Dest": str(dest).strip().upper(),
            "FlightDate": flight_date, "CRSDepTime": dep_time, "CRSElapsedTime": crs_elapsed_time,
            "ScheduledDepartures": scheduled_departures}
    given = dict(weather or {})
    days = pd.DataFrame()
    if set(config.WEATHER_PREDICTORS) - set(given):
        days = typical_weather(base["Origin"], base["Dest"], pd.Timestamp(flight_date).month, weather_file)
    rows = (pd.DataFrame([{**base, **day, **given} for day in days.to_dict("records")]) if len(days)
            else pd.DataFrame([{**base, **given}]))
    flight = model_input(rows, bundle.get("busyness"))
    probability = float(model.predict_proba(flight).mean())
    rarely_seen = {col: flight[col].iloc[0] for col in ("Reporting_Airline", "Origin", "Dest")
                   if col in model.categorical and str(flight[col].iloc[0]) not in model.known_levels(col)}
    return {
        "delay_probability": probability,
        "risk_label": next(label for limit, label in RISK_LABELS if probability < limit),
        "flagged_late": probability >= bundle["threshold"],
        "average_late_rate": bundle["info"]["late_rate"],
        "rarely_seen_in_training": rarely_seen,  # scored as "infrequent": leans on the other predictors
        "typical_weather_days": len(days),       # past days averaged over for the weather not given (0 = fair day)
    }
