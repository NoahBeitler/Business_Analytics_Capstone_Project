"""Score flights with the trained model."""

# Owner: Nadav (with Noach)
# TODO:
# - load_model(path=config.MODELS_DIR / 'delay_model.joblib').
# - predict_proba(flights_df): build features for new/hypothetical flights and return delay probability.
# - predict_one(carrier, origin, dest, date, dep_hour): convenience wrapper for dashboard page 5.
# - Validate inputs (unknown airports/routes) and return clear error messages.
