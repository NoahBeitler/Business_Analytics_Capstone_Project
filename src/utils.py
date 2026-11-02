"""Shared helper functions used across the pipeline."""

# Owner: Noach

import logging
from pathlib import Path

import pandas as pd


def get_logger(name):
    """Return a logger that prints time, level, and message."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger(name)


def ensure_dir(path):
    """Create a folder (and its parents) if it does not exist yet."""
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


def hhmm_to_hour(hhmm):
    """Convert BTS hhmm times (e.g. 1435) to the hour of day (14).

    BTS writes midnight as 2400, which becomes hour 0. Missing values stay missing.
    """
    hour = pd.Series(hhmm).astype("Int64") // 100
    return (hour % 24).astype("Int8")


MISSING_DATA_HELP = (
    "The model tables are not in Git, so they must be on your computer.\n"
    "  Option A: get model_train.parquet and model_test.parquet from Nadav and put them in data/processed/\n"
    "  Option B: build them: python -m src.data.download_bts, then src.data.load, "
    "src.data.clean, src.features.build_features"
)


def require_file(path, help_text=MISSING_DATA_HELP):
    """Stop with a short, clear message if a needed file is missing."""
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"Missing file: {path}\n{help_text}")
    return path
