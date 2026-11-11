"""Break delay minutes and cancellations down by BTS cause.

How BTS reports causes (checked on the 2023-2024 data, see notebooks/04_delay_causes.ipynb):
- Cause minutes are filled only for flights that arrived 15+ minutes late (BTS ArrDel15).
  On-time, cancelled and diverted flights have no cause minutes.
- For those flights the five causes add up to the arrival delay.
- Cancelled flights have one reason instead (CancellationReason: Carrier, Weather,
  National Air System, Security). There is no "late aircraft" reason for cancellations.

Cause definitions and the traveler takeaway for each cause are in
data/reference/delay_cause_definitions.csv (source: BTS, "Understanding the
Reporting of Causes of Flight Delays and Cancellations").
"""

# Owner: Ron (with Noach)

import pandas as pd

from src import config

DEFINITIONS_FILE = config.DATA_REFERENCE / "delay_cause_definitions.csv"

# Column -> short cause name, in the BTS order
CAUSES = {
    "CarrierDelay": "carrier",
    "WeatherDelay": "weather",
    "NASDelay": "nas",
    "SecurityDelay": "security",
    "LateAircraftDelay": "late_aircraft",
}
CAUSE_COLUMNS = list(CAUSES)
CAUSE_NAMES = list(CAUSES.values())

# Plain-language labels for charts and tables
LABELS = {
    "carrier": "Airline (crew, maintenance, ...)",
    "weather": "Extreme weather",
    "nas": "Air traffic system (NAS)",
    "security": "Security",
    "late_aircraft": "Late incoming aircraft",
}

# Who the cause belongs to: the airline itself, a knock-on from an earlier flight, or outside the airline
GROUPS = {
    "carrier": "Airline's own",
    "late_aircraft": "Knock-on from earlier flight",
    "weather": "Outside the airline",
    "nas": "Outside the airline",
    "security": "Outside the airline",
}

CANCEL_REASONS = ["Carrier", "Weather", "National Air System", "Security"]


def load_definitions():
    """The cause definitions table (one row per cause)."""
    return pd.read_csv(DEFINITIONS_FILE)


def late_flights(flights):
    """Flights that have cause minutes: arrived (not cancelled or diverted) with all five causes filled."""
    arrived = (flights["Cancelled"] == 0) & (flights["Diverted"] == 0)
    filled = flights[CAUSE_COLUMNS].notna().all(axis=1)
    return flights[arrived & filled]


def cause_minutes(late, by=None):
    """Total delay minutes per cause (columns = cause names), plus late_flights and total_minutes.

    `late` should come from late_flights(). With `by`, one row per group.
    """
    minutes = late[CAUSE_COLUMNS].rename(columns=CAUSES)
    if by is None:
        out = minutes.sum().to_frame().T
        out.insert(0, "late_flights", len(late))
    else:
        keys = late[by]
        grouped = minutes.groupby(keys, observed=True)
        out = grouped.sum()
        out.insert(0, "late_flights", grouped.size())
        out = out.reset_index()
    out["total_minutes"] = out[CAUSE_NAMES].sum(axis=1)
    return out


def cause_share(late, by=None):
    """Share of delay minutes by cause (each row adds up to 1), plus late_flights and total_minutes."""
    out = cause_minutes(late, by)
    out[CAUSE_NAMES] = out[CAUSE_NAMES].div(out["total_minutes"], axis=0)
    return out


def main_cause(late):
    """The cause with the most minutes for each late flight (ties go to the first cause in BTS order)."""
    minutes = late[CAUSE_COLUMNS].rename(columns=CAUSES)
    cause = minutes.idxmax(axis=1)
    return cause.where(minutes.sum(axis=1) > 0)


def group_share(share):
    """Collapse a cause_share() table into the three groups in GROUPS (each row adds up to 1)."""
    out = share.drop(columns=CAUSE_NAMES).copy()
    for group in dict.fromkeys(GROUPS.values()):
        out[group] = share[[c for c, g in GROUPS.items() if g == group]].sum(axis=1)
    return out


def minutes_per_flight(flights, by):
    """Average delay minutes per arrived flight, by cause and group.

    Every arrived flight counts (on-time flights add 0 minutes), so a group's number
    combines how often its flights are late and how late they are. This is a fair way
    to compare groups of different sizes, e.g. airlines.
    """
    arrived = flights[(flights["Cancelled"] == 0) & (flights["Diverted"] == 0)]
    minutes = arrived[CAUSE_COLUMNS].fillna(0).rename(columns=CAUSES)
    grouped = minutes.groupby(arrived[by], observed=True)
    out = grouped.mean()
    out.insert(0, "arrived_flights", grouped.size())
    out["all_causes"] = out[CAUSE_NAMES].sum(axis=1)
    return out.reset_index()


def cancellations(flights, by=None):
    """Scheduled flights, cancelled flights, cancellation rate, and the share of each reason among cancellations."""
    df = flights[["Cancelled", "CancellationReason"] + ([by] if by else [])].copy()
    reason = df["CancellationReason"].astype(object)
    for r in CANCEL_REASONS:
        df[r] = (reason == r).astype(int)
    cols = ["Cancelled"] + CANCEL_REASONS
    if by is None:
        out = df[cols].sum().to_frame().T
        out.insert(0, "scheduled_flights", len(df))
    else:
        grouped = df.groupby(by, observed=True)
        out = grouped[cols].sum()
        out.insert(0, "scheduled_flights", grouped.size())
        out = out.reset_index()
    out = out.rename(columns={"Cancelled": "cancelled_flights"})
    out["cancellation_rate"] = out["cancelled_flights"] / out["scheduled_flights"]
    cancelled = out["cancelled_flights"].where(out["cancelled_flights"] > 0)
    for r in CANCEL_REASONS:
        out[r] = out[r] / cancelled
    return out
