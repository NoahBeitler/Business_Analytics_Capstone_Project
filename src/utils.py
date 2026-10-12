"""Shared helper functions used across the pipeline."""

# Owner: Noach
# TODO:
# - Logging setup helper (get_logger(name)) so every script logs the same way.
# - ensure_dir(path): create output folders if missing.
# - Time helpers: convert BTS hhmm integers (e.g. 1435) to hour / minutes-after-midnight; handle 2400.
# - Read/write helpers for parquet with consistent dtypes.
# - Timer/context manager for timing slow steps on large files.
