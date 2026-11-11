"""Late-rate summaries used by the EDA notebook (notebooks/03_eda.ipynb) and the dashboard.

    rate_table(flights, "DepHour")          # flights and late rate per hour
    association(flights, "DepHour")         # how strongly the late rate depends on the hour
    year_overview(clean)                    # flights, cancellations, late rate per year

"Late" is config.TARGET (LateArrival, see src/config.py); pass outcome=config.BTS_LATE
for BTS's plain 15-minute flag.
"""

# Owner: Noach (Ron decides which KPIs and groupings)

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from scipy.stats import chi2_contingency

from src import config

MIN_FLIGHTS = 1000   # smaller groups are left out of rankings, so a tiny route can't top a list by chance


def rate_table(flights, by, outcome=config.TARGET, min_flights=0):
    """Flights and late rate per group, worst first; vs_average is in percentage points."""
    table = (flights.groupby(by, observed=True)[outcome]
             .agg(flights="size", late_rate="mean").reset_index())
    table = table[table["flights"] >= min_flights]
    table["vs_average"] = 100 * (table["late_rate"] - flights[outcome].mean())
    return table.sort_values("late_rate", ascending=False).reset_index(drop=True)


def association(flights, by, outcome=config.TARGET, min_flights=MIN_FLIGHTS):
    """How much the late rate differs between the groups of one predictor.

    spread_pts = worst group's late rate minus best group's (percentage points)
    cramers_v  = strength of the link between the predictor and being late
                 (0 = none, 1 = the predictor decides it); chi-square test p-value
    Groups with fewer than min_flights flights are left out.
    """
    table = rate_table(flights, by, outcome, min_flights)
    if len(table) < 2:
        raise ValueError(f"{by}: fewer than 2 groups with {min_flights}+ flights")
    kept = flights[flights[by].isin(table[by])]
    counts = pd.crosstab(kept[by], kept[outcome])
    chi2, p, _, _ = chi2_contingency(counts, correction=False)
    n, k = counts.to_numpy().sum(), min(counts.shape) - 1
    return {"predictor": by, "groups": len(table), "flights": int(n),
            "best_group": str(table[by].iloc[-1]), "best_rate": table["late_rate"].iloc[-1],
            "worst_group": str(table[by].iloc[0]), "worst_rate": table["late_rate"].iloc[0],
            "spread_pts": 100 * (table["late_rate"].iloc[0] - table["late_rate"].iloc[-1]),
            "cramers_v": float(np.sqrt(chi2 / (n * k))), "p_value": float(p)}


def year_overview(clean):
    """Per year: scheduled flights, cancelled and diverted shares, completed flights, late rates."""
    completed = clean[clean[config.TARGET].notna()]
    out = pd.DataFrame({
        "scheduled_flights": clean.groupby("Year").size(),
        "cancelled_share": clean.groupby("Year")["Cancelled"].mean(),
        "diverted_share": clean.groupby("Year")["Diverted"].mean(),
        "completed_flights": completed.groupby("Year").size(),
        "late_rate": completed.groupby("Year")[config.TARGET].mean(),
        "bts_15min_late_rate": completed.groupby("Year")[config.BTS_LATE].mean(),
    })
    return out.reset_index()


def scheduled_departures(clean):
    """How busy the origin airport is: flights scheduled to leave it in the same hour of the same day.

    Counted from the schedule (cancelled flights included), so it is known before departure.
    """
    return clean.groupby(["Origin", "FlightDate", "DepHour"], observed=True)["Origin"].transform("size")


def near_holiday(dates, days=3):
    """1 if the date is within `days` days of a U.S. federal holiday (Thanksgiving, July 4, ...), else 0."""
    dates = pd.to_datetime(pd.Series(dates))
    holidays = USFederalHolidayCalendar().holidays(dates.min() - pd.Timedelta(days=days),
                                                   dates.max() + pd.Timedelta(days=days))
    near = pd.DatetimeIndex(sorted({h + pd.Timedelta(days=d) for h in holidays for d in range(-days, days + 1)}))
    return dates.isin(near).astype("int8")
