"""Build model and dashboard features from the clean flight table."""

# TODO:
# - Time features: scheduled departure hour, hour bucket (early morning / morning / afternoon / evening / red-eye), day of week, month, season, holiday flag.
# - Route feature: ORIGIN-DEST string; route distance group.
# - Airport congestion: number of scheduled departures at the origin in the same hour (and arrivals at destination).
# - Historical rates: route / airport / hour delay rate computed ONLY from training-period data (avoid leakage).
# - Aircraft rotation: using Tail_Number, the order of the flight in the aircraft's day and the previous leg's scheduled turnaround time.
# - Prior-leg delay is only known close to departure; decide whether the model is 'schedule planning' (exclude) or 'day-of' (include).
# - Encode categoricals (one-hot for small cardinality, target/frequency encoding for routes).
# - Return a feature matrix X and target y; save to data/processed/features.parquet.
