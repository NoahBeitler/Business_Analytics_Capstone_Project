"""Tests for src/analysis/metrics.py."""

# Owner: Ron (uses the fixture from conftest.py)
# TODO:
# - delay_rate, avg_delay, cancellation_rate match hand-computed fixture values.
# - Grouped versions return one row per group.
# - min_flights filter drops small groups.
# - Empty input returns NaN / empty frame instead of crashing.
