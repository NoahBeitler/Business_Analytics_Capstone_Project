"""Calculations behind page 5 (delay-risk predictor). No Streamlit here, so it can be tested."""

# Owner: Nadav

import json

import pandas as pd

from src import config
from src.features.build_features import late_threshold
from src.models.predict import RISK_LABELS, load_model, model_input

MIN_HISTORY = 30        # fewer past flights than this is too few to show a late rate
MIN_LATEST_YEAR = 20    # an hour counts as still flown with at least this many flights in the latest year
MIN_GAIN = 0.02         # suggest another hour only if it lowers the chance by 2+ percentage points

AIRLINES = {
    "9E": "Endeavor Air", "AA": "American Airlines", "AS": "Alaska Airlines", "B6": "JetBlue",
    "DL": "Delta Air Lines", "F9": "Frontier Airlines", "G4": "Allegiant Air", "HA": "Hawaiian Airlines",
    "MQ": "Envoy Air", "NK": "Spirit Airlines", "OH": "PSA Airlines", "OO": "SkyWest Airlines",
    "UA": "United Airlines", "WN": "Southwest Airlines", "YX": "Republic Airways",
}


def risk_label(probability):
    return next(label for limit, label in RISK_LABELS if probability < limit)


def hour_name(hour):
    return f"{hour % 12 or 12} {'am' if hour < 12 else 'pm'}"


def still_flown(history):
    """Rows still scheduled regularly in the latest data year."""
    return history[history["flights_latest_year"] >= MIN_LATEST_YEAR]


def typical_minutes(flights):
    """Typical scheduled time, weighted by the number of flights."""
    weights = flights["flights"].clip(lower=1)
    return int(round((flights["minutes"] * weights).sum() / weights.sum()))


def chance_by_hour(airline, origin, dest, date, minutes, hours):
    """The model's chance of a late arrival at each departure hour, everything else the same."""
    flights = pd.DataFrame({"Reporting_Airline": airline, "Origin": origin, "Dest": dest, "FlightDate": date,
                            "CRSDepTime": [h * 100 for h in hours], "CRSElapsedTime": minutes})
    bundle = load_model()
    chances = bundle["model"].predict_proba(model_input(flights, bundle.get("busyness")))
    return pd.Series(chances, index=list(hours), name="chance")


def past_late_rate(flights):
    """(late rate or None, flights). None when there are too few flights to trust."""
    n = int(flights["flights"].sum())
    return (float(flights["late"].sum()) / n if n >= MIN_HISTORY else None), n


def past_rate_by_hour(route):
    """Past late rate per departure hour, only hours with enough flights."""
    by_hour = route.groupby("DepHour")[["flights", "late"]].sum()
    by_hour = by_hour[by_hour["flights"] >= MIN_HISTORY]
    return by_hour.assign(rate=by_hour["late"] / by_hour["flights"])


def safer_hour(chances, chosen):
    """The lowest-chance hour among `chances`, or None if it isn't clearly better than `chosen`."""
    best = chances.idxmin()
    return int(best) if chances[chosen] - chances[best] >= MIN_GAIN else None


def minutes_that_count_as_late(scheduled_minutes):
    return float(late_threshold([scheduled_minutes]).iloc[0])


def current_rule_text():
    """Same wording src/models/run.py writes to model_metrics.json."""
    return (f"{config.DELAY_THRESHOLD_MIN}+ min late, or {config.LATE_SHARE:.0%}+ of the scheduled "
            "flight time late (whichever is lower)")


def outdated_model_rule():
    """The saved model's late rule if it differs from the current one, else None."""
    rule = json.loads((config.MODELS_DIR / "model_metrics.json").read_text(encoding="utf-8")).get("late_rule")
    return None if rule == current_rule_text() else (rule or "unknown")
