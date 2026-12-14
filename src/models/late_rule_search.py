"""Find the best proportional late rule:  python -m src.models.late_rule_search --sample 0.1

Note (Nov 23, 2026): the team has since adopted Kobi's definition (15+ minutes OR 10%+ of the
scheduled time, src/config.py). This search tested a different family of rules (a share with a
minimum and fixed minutes from 7 hours); its results are kept as evidence for that earlier choice.

A rule says how many minutes late counts as "late" for a flight of a given scheduled length:
    a share of the scheduled time (e.g. 5%), never under a floor (e.g. 10 minutes),
    and a fixed number of minutes from 7 hours (e.g. 45), or the same share for every flight.

The test, on 2023-2024 only (2025 stays untouched for the final test):
  late_rate          share of flights the rule calls late
  auc_within_length  the combined model (fit 2023, checked 2024) AUC computed inside each 1-hour length band and
                     averaged: how well the schedule predicts the rule's late flights, beyond flight
                     length itself (plain AUC rises just because the late bar depends on flight length,
                     which is also a predictor)
  length_gap_pts     highest minus lowest late rate across the length bands
  brier_skill        1 - Brier / Brier of the no-predictor baseline

Why rules are compared at the same late rate: a stricter rule (a bigger delay needed to count as
late) always looks more predictable, because big delays follow clearer patterns. The "share curve"
below shows this. So for each rule shape (floor x minutes from 7 hours) the share is solved so the
rule calls exactly as many flights late as BTS's 15 minutes does. The shapes then differ only in
WHICH flights are late (more short or more long ones), and the one whose late flights the schedule
predicts best (highest auc_within_length) is recommended.
-> models/late_rule_search/rules.csv, recommended.json
"""

# Owner: Noach

import argparse
import json

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

from src import config
from src.features.build_features import add_predictors, add_weather, proportional_threshold
from src.models.logit import Logit
from src.utils import ensure_dir, get_logger, require_file

log = get_logger(__name__)

OUT = config.MODELS_DIR / "late_rule_search"
CURVE_SHARES = [0.03, 0.05, 0.07, 0.10, 0.15]  # share curve: no floor, 45 min from 7 hours
FLOORS = [0, 5, 10]                            # minimum minutes for the shapes compared at BTS's late rate
LONG_FLIGHT_MIN = 420                          # scheduled minutes from which a flight is "long" (7 hours)
LONG_FLIGHT_MINUTES = [45, 30, 60, None]       # fixed minutes from 7 hours; None = the same share for every flight
MIN_BAND_FLIGHTS = 1000                        # length bands with fewer flights are left out of the gap and AUC
LENGTH_BANDS = [0, 60, 120, 180, 240, 300, 360, 420, np.inf]
LENGTH_LABELS = ["<1h", "1-2h", "2-3h", "3-4h", "4-5h", "5-6h", "6-7h", "7h+"]
COLUMNS = ["FlightDate", "Year", "Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek", "CRSDepTime", "CRSArrTime",
           "CRSElapsedTime", "ArrDelay"]


def load_flights(sample=None):
    """2023-2024 flights with an arrival delay, their predictors, and their scheduled length band."""
    flights = pd.read_parquet(require_file(config.CLEAN_FILE, "Build it first: python -m src.data.clean"),
                              columns=COLUMNS, filters=[("Year", "in", config.TRAIN_YEARS)])
    flights = flights[flights["ArrDelay"].notna() & (flights["CRSElapsedTime"] > 0)]
    if sample:
        flights = flights.sample(frac=sample, random_state=config.RANDOM_STATE)
    return prepare(flights)


def prepare(flights):
    """Add the model's predictors and a 1-hour length band to flights that have ArrDelay."""
    flights = add_predictors(flights)
    if set(config.WEATHER_PREDICTORS) - set(flights.columns):
        flights = add_weather(flights)
    flights = flights.dropna(subset=config.PREDICTORS + ["ArrDelay", "CRSElapsedTime"]).reset_index(drop=True)
    flights["LengthBand"] = pd.cut(flights["CRSElapsedTime"].astype(float), LENGTH_BANDS, labels=LENGTH_LABELS,
                                   right=False).astype(str)
    return flights


def make_rule(share, floor=0, long_late_min=45, kind="proportional"):
    long_part = "same share from 7h" if long_late_min is None else f"{long_late_min} min from 7h"
    name = f"{100 * share:.1f}% under 7h, {long_part}" + (f", at least {floor} min" if floor else "")
    return {"name": name, "kind": kind, "share": share, "floor": floor, "long_late_min": long_late_min}


REFERENCES = [{"name": "Reference: BTS, 15 min for every flight", "kind": "reference", "fixed": 15},
              {"name": "Reference: Nov 11 rule, 15 min or 7.7% from 3h", "kind": "reference", "nov11": True}]


def thresholds(minutes, rule):
    minutes = pd.Series(minutes, dtype="float")
    if "fixed" in rule:
        return pd.Series(float(rule["fixed"]), index=minutes.index)
    if rule.get("nov11"):
        return pd.Series(np.where(minutes >= 180, (0.077 * minutes).clip(lower=15), 15.0), index=minutes.index)
    return proportional_threshold(minutes, share=rule["share"], long_min=LONG_FLIGHT_MIN,
                                  long_late_min=rule["long_late_min"], floor=rule["floor"],
                                  proportional_only=rule["long_late_min"] is None)


def late_rate(flights, rule):
    return float((flights["ArrDelay"].to_numpy() >= thresholds(flights["CRSElapsedTime"], rule).to_numpy()).mean())


def solve_share(flights, target_rate, floor, long_late_min, tol=1e-5):
    """The share at which a rule shape calls `target_rate` of the flights late (bisection; the late
    rate falls as the share rises). None if no share gets that low."""
    low, high = 0.0, 1.0
    if late_rate(flights, make_rule(high, floor, long_late_min)) > target_rate:
        return None
    while high - low > tol:
        mid = (low + high) / 2
        if late_rate(flights, make_rule(mid, floor, long_late_min)) > target_rate:
            low = mid
        else:
            high = mid
    return float(np.ceil(high * 1e4) / 1e4)      # round up, so the late rate stays at or under the target


def evaluate(flights, rule):
    """The test for one rule (see the module docstring)."""
    df = flights.copy()
    df[config.TARGET] = (df["ArrDelay"] >= thresholds(df["CRSElapsedTime"], rule).to_numpy()).astype("int8")
    bands = df.groupby("LengthBand")[config.TARGET].agg(["size", "mean"])
    bands = bands[bands["size"] >= MIN_BAND_FLIGHTS]

    fit, check = df[df["Year"] == config.TRAIN_YEARS[0]], df[df["Year"] == config.TRAIN_YEARS[-1]]
    p = Logit(config.PREDICTORS).fit(fit).predict_proba(check)
    y = check[config.TARGET].to_numpy()
    within, weight = 0.0, 0
    for idx in check.groupby("LengthBand").indices.values():
        if len(idx) >= MIN_BAND_FLIGHTS and 0 < y[idx].mean() < 1:
            within += roc_auc_score(y[idx], p[idx]) * len(idx)
            weight += len(idx)
    baseline = brier_score_loss(y, np.full(len(y), fit[config.TARGET].mean()))
    row = {k: rule.get(k) for k in ("name", "kind", "share", "floor", "long_late_min")}
    row.update({"late_rate": float(df[config.TARGET].mean()),
                "length_gap_pts": float(100 * (bands["mean"].max() - bands["mean"].min())),
                "auc_within_length": within / weight if weight else np.nan,
                "auc": float(roc_auc_score(y, p)),
                "brier_skill": float(1 - brier_score_loss(y, p) / baseline),
                **{f"late_rate_{b}": float(r) for b, r in bands["mean"].items()}})
    log.info("%-46s late %5.1f%%  length gap %5.1f pts  AUC within length %.4f  (AUC %.4f)", row["name"],
             100 * row["late_rate"], row["length_gap_pts"], row["auc_within_length"], row["auc"])
    return row


def search(flights):
    """References, the share curve, then every rule shape at BTS's late rate. Returns (table, winner, bts_rate)."""
    rows = [evaluate(flights, r) for r in REFERENCES]
    bts = rows[0]["late_rate"]
    rows += [evaluate(flights, make_rule(s, 0, 45, kind="share curve")) for s in CURVE_SHARES]
    for floor in FLOORS:
        for long_late_min in LONG_FLIGHT_MINUTES:
            share = solve_share(flights, bts, floor, long_late_min)
            if share is not None:
                rows.append(evaluate(flights, make_rule(share, floor, long_late_min, kind="same late rate as BTS")))
    table = pd.DataFrame(rows)
    same = table[(table["kind"] == "same late rate as BTS") & table["auc_within_length"].notna()]
    if same.empty:
        raise ValueError(f"No length band has {MIN_BAND_FLIGHTS}+ flights; use a larger sample")
    winner = same.loc[same["auc_within_length"].idxmax()]
    return table, winner, bts


def main():
    parser = argparse.ArgumentParser(description="Find the best proportional late rule")
    parser.add_argument("--sample", type=float, help="use this random fraction of the flights, e.g. 0.1")
    args = parser.parse_args()
    ensure_dir(OUT)
    table, winner, bts = search(load_flights(args.sample))
    table.to_csv(OUT / "rules.csv", index=False)
    long_late = None if pd.isna(winner["long_late_min"]) else int(winner["long_late_min"])
    result = {"recommended": winner["name"], "share": float(winner["share"]), "floor": int(winner["floor"]),
              "long_flight_min": LONG_FLIGHT_MIN, "long_late_min": long_late,
              "late_rate": winner["late_rate"], "bts_15min_late_rate": bts,
              "auc_within_length": winner["auc_within_length"], "length_gap_pts": winner["length_gap_pts"],
              "how_chosen": "share solved so each rule shape calls as many flights late as BTS's 15 minutes; "
                            "then the shape with the highest AUC within flight-length bands",
              "set_in_src_config": {"LATE_SHARE": float(winner["share"]), "LONG_FLIGHT_LATE_MIN": long_late,
                                    "MIN_LATE_MIN": int(winner["floor"])}}
    (OUT / "recommended.json").write_text(json.dumps(result, indent=2) + "\n")
    log.info("Recommended: %s (late rate %.1f%% = BTS %.1f%%, AUC within length %.4f)", winner["name"],
             100 * winner["late_rate"], 100 * bts, winner["auc_within_length"])


if __name__ == "__main__":
    main()
