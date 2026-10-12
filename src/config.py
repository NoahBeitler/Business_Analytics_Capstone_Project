"""Central project configuration: paths, scope, and thresholds."""

# Owner: Noach (with Nadav)
# TODO:
# - Define PROJECT_ROOT with pathlib (Path(__file__).resolve().parents[1]).
# - Define DATA_RAW, DATA_INTERIM, DATA_PROCESSED, DATA_REFERENCE, MODELS_DIR, FIGURES_DIR.
# - Define YEARS = range(2021, 2027) and MONTHS; note the latest month BTS has published.
# - Define AIRLINES (carrier codes in scope, e.g. ['AA']) once the team picks the client airline.
# - Optionally define AIRPORTS / ROUTES to limit data size.
# - Define DELAY_THRESHOLD_MIN = 15 (BTS standard for 'on time') and the target column (ArrDel15 vs DepDel15).
# - Define BTS column list to keep (see docs/02_data_dictionary.md) to reduce memory.
# - Define RANDOM_STATE = 42 and train/validation/test date cutoffs for a time-based split.
# - Read optional overrides from environment variables (.env.example).
