"""Tests for src/features/build_features.py."""

# Owner: Noach
# TODO:
# - Departure hour and hour bucket are correct for edge times (0000, 0559, 2359).
# - Day of week / month / season match the date.
# - Historical rate features use only training-period rows (leakage test).
# - Congestion counts are correct on the fixture.
# - No NaNs in the final feature matrix.
