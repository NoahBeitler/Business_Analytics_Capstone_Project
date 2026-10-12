"""Build model and dashboard features from the clean flight table."""

# Owner: Noach (Kobi and Nadav decide the features and leakage rules)
# TODO:
# - Model predictors (Phase 1: only things known when the schedule is planned): airline, origin, destination, route (ORIGIN-DEST), scheduled departure hour and DepTimeBlk, day of week, weekend flag, month, season, scheduled duration (CRSElapsedTime), distance.
# - Leakage-safe historical delay rates by route, origin, destination, and airline: for each flight use only flights BEFORE it (e.g. expanding window or prior-period rates), never later flights.
# - Never use as predictors: actual dep/arr times, ArrDelay/DepDelay, taxi and wheels-off/on times, delay-cause columns. Add an assertion that these columns are not in X.
# - Exclude cancelled and diverted flights from the model table (they have no normal arrival delay).
# - Dashboard-only extras (not model inputs): delay-cause columns, aircraft rotation via Tail_Number for the cascade analysis.
# - Optional: weather only from forecast data available beforehand; otherwise month/season stand in.
# - Encode categoricals for logistic regression (one-hot; group rare routes/airports into 'other').
# - Return feature matrix X and target y = ArrDel15; save to data/processed/features.parquet.
