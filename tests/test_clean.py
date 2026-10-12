"""Tests for src/data/clean.py."""

# Owner: Kobi (uses the fixture from conftest.py)
# TODO:
# - Cancelled and diverted flights are flagged and excluded from delay metrics.
# - Delay-cause NaNs are filled with 0 only for non-delayed flights.
# - hhmm times (including 2400) convert correctly; overnight flights handled.
# - Duplicates are removed.
# - Output has the expected columns and dtypes.
