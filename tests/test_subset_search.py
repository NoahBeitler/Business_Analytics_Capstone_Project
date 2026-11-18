"""Tests for src/models/subset_search.py, with answers worked out by hand."""

# Owner: Ron

import pandas as pd
import pytest

from src.models import subset_search as ss

P = ["A", "B", "C"]


@pytest.fixture
def results():
    """All 7 groups of three made-up predictors, with made-up 2024 AUCs and coefficient counts."""
    return pd.DataFrame({
        "size":         [1, 1, 1, 2, 2, 2, 3],
        "predictors":   ["A", "B", "C", "A + B", "A + C", "B + C", "A + B + C"],
        "auc_check":    [0.60, 0.55, 0.52, 0.640, 0.610, 0.560, 0.645],
        "coefficients": [10, 5, 3, 15, 13, 8, 18],
    })


def test_contribution(results):
    c = ss.contribution(results, P).set_index("predictor")
    # A: (A+B - B) = 0.09, (A+C - C) = 0.09, (A+B+C - B+C) = 0.085  -> mean 0.088333
    assert c.loc["A", "pairs"] == 3
    assert c.loc["A", "mean_auc_gain"] == pytest.approx((0.09 + 0.09 + 0.085) / 3)
    # C: (A+C - A) = 0.01, (B+C - B) = 0.01, (A+B+C - A+B) = 0.005
    assert c.loc["C", "mean_auc_gain"] == pytest.approx(0.025 / 3)
    assert c.index[0] == "A"   # sorted, biggest gain first


def test_leaders(results):
    # Best group of size 3 is A+B+C (0.645). Groups within 0.005 of it: A+B+C and A+B (0.640);
    # the most compact of those is A+B (15 coefficients).
    assert ss.leaders(results) == ["A + B + C", "A + B"]
