"""Five-fold ROC AUC for Models 1–14 (one per predictor, then all 13 combined) under three late-arrival definitions.

Not to be confused with src/models/cross_validation.py. That module is the main
5-fold cross-validation of models 1-14 under the project's single final
LateArrival definition (stratified random folds and consecutive time blocks,
2023-2024, written to models/cross_validation/). This module
(cross_validate.py) is Kobi's separate sensitivity check: it repeats models
1-14 under three late-arrival definitions (the Nov 18-23 proportional rule,
fixed 15 minutes, and the final 15-minutes-or-10% rule) with stratified folds
only, written to reports/tables/five_fold_auc_by_fold.csv and
five_fold_auc_summary.csv. Use cross_validation.py for the headline
cross-validation numbers; use this file only for the late-rule comparison.

Run from the repository root with:
    python -m src.models.cross_validate --sample 0.1

The default input is flights_clean.parquet. To rebuild from the project's
24 monthly BTS ZIPs for 2023–2024, add --from-raw.
"""
import argparse
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from src import config
from src.features.build_features import add_weather, flight_length, proportional_threshold
from src.models.logit import Logit
from src.utils import hhmm_to_hour

N_FOLDS = 5
SOURCE_COLUMNS = [
    "FlightDate", "Year", "Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek",
    "CRSDepTime", "CRSElapsedTime", "ArrDelay",
]
OUTCOMES = ["project_10_percent", "fixed_15_minutes", "15_minutes_or_10_percent"]
MODEL_COLUMNS = config.PREDICTORS + OUTCOMES


def prepare(flights):
    """Keep eligible flights and construct a common feature set and three labels."""
    flights = flights.dropna(subset=SOURCE_COLUMNS).copy()
    flights["DepHour"] = hhmm_to_hour(flights["CRSDepTime"]).to_numpy()
    minutes = flights["CRSElapsedTime"]
    flights["FlightLength"] = flight_length(minutes).to_numpy()
    flights = add_weather(flights)   # the 6 weather predictors (Dec 8, 2026)
    delay = flights["ArrDelay"]
    # The Nov 18-23 project rule: 10% of the scheduled time, at least 10 minutes, 45 minutes from 7 hours
    flights["project_10_percent"] = (delay >= proportional_threshold(minutes, 0.10, floor=10)).astype("int8")
    flights["fixed_15_minutes"] = (delay >= 15).astype("int8")
    flights["15_minutes_or_10_percent"] = (
        (delay >= 15) | (delay >= 0.10 * minutes)
    ).astype("int8")
    flights = flights.dropna(subset=config.PREDICTORS)
    for name in ("Reporting_Airline", "Origin", "Dest"):
        flights[name] = flights[name].astype("category")
    return flights[MODEL_COLUMNS]


def from_raw():
    """Read and deduplicate each BTS month using the project's retained raw columns."""
    tables = []
    for year in config.TRAIN_YEARS:
        for month in config.MONTHS:
            path = config.DATA_RAW / f"bts_ontime_{year}_{month:02d}.zip"
            with ZipFile(path) as archive:
                filename = next(name for name in archive.namelist() if name.lower().endswith(".csv"))
                with archive.open(filename) as source:
                    flights = pd.read_csv(
                        source, usecols=config.KEEP_COLUMNS, low_memory=False,
                        dtype={name: "string" for name in config.TEXT_COLUMNS},
                    )
            if not ((flights["Year"] == year) & (flights["Month"] == month)).all():
                raise ValueError(f"Unexpected year or month in {path}")
            tables.append(prepare(flights.drop_duplicates()))
            print(f"Prepared {year}-{month:02d}", flush=True)
    # Align category levels across months before concatenating airport and carrier codes.
    for name in ("Reporting_Airline", "Origin", "Dest"):
        levels = pd.api.types.union_categoricals([part[name] for part in tables]).categories
        for part in tables:
            part[name] = part[name].cat.set_categories(levels)
    return pd.concat(tables, ignore_index=True)


def cross_validate(flights):
    """Fit the original Logit class independently for each model, outcome, and fold."""
    split_labels = (
        4 * flights[OUTCOMES[0]] + 2 * flights[OUTCOMES[1]] + flights[OUTCOMES[2]]
    )
    splitter = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
    models = [[name] for name in config.PREDICTORS] + [config.PREDICTORS]
    results = []
    for fold, (fit_rows, check_rows) in enumerate(splitter.split(flights, split_labels), 1):
        fit, check = flights.iloc[fit_rows].copy(), flights.iloc[check_rows]
        for outcome in OUTCOMES:
            fit[config.TARGET] = fit[outcome]
            for number, predictors in enumerate(models, 1):
                model = Logit(predictors).fit(fit)
                auc = roc_auc_score(check[outcome], model.predict_proba(check))
                results.append({
                    "late_rule": outcome, "model": number, "predictors": " + ".join(predictors),
                    "fold": fold, "training_flights": len(fit), "validation_flights": len(check),
                    "roc_auc": auc,
                })
            print(f"Fold {fold}/{N_FOLDS} completed for {outcome}", flush=True)
    return pd.DataFrame(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=float, default=1.0, help="fraction of eligible flights to include")
    parser.add_argument("--from-raw", action="store_true", help="read the 2023–2024 monthly BTS ZIPs")
    parser.add_argument("--output-dir", type=Path, default=config.PROJECT_ROOT / "reports" / "tables")
    args = parser.parse_args()
    if not 0 < args.sample <= 1:
        parser.error("--sample must be greater than 0 and no greater than 1")
    if args.from_raw:
        flights = from_raw()
    else:
        clean = pd.read_parquet(
            config.CLEAN_FILE, columns=SOURCE_COLUMNS, filters=[("Year", "in", config.TRAIN_YEARS)],
        )
        flights = prepare(clean)
    print(f"Eligible training-period flights: {len(flights):,}", flush=True)
    if args.sample < 1:
        flights = flights.sample(frac=args.sample, random_state=config.RANDOM_STATE)
    print(f"Flights included in five-fold validation: {len(flights):,}", flush=True)
    scores = cross_validate(flights)
    summary = scores.groupby(["late_rule", "model", "predictors"], sort=False, as_index=False).agg(
        folds=("roc_auc", "size"), mean_roc_auc=("roc_auc", "mean"), sd_roc_auc=("roc_auc", "std"),
    )
    summary = summary.sort_values(["late_rule", "model"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scores.to_csv(args.output_dir / "five_fold_auc_by_fold.csv", index=False, float_format="%.8f")
    summary.to_csv(args.output_dir / "five_fold_auc_summary.csv", index=False, float_format="%.8f")


if __name__ == "__main__":
    main()
