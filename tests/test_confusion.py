"""Tests for src/models/confusion.py, with answers worked out by hand."""

# Owner: Ron

import pytest

from src.models import confusion as cm

# 6 made-up flights: real outcome (1 = late) and the model's chance of being late
Y = [1, 1, 0, 0, 0, 1]
P = [0.9, 0.6, 0.7, 0.2, 0.1, 0.3]


def test_confusion_counts():
    c = cm.confusion(Y, P, 0.5)
    # flagged (>= 0.5): flights 1, 2, 3 -> 1 and 2 late (tp 2), 3 on time (fp 1)
    # not flagged: 4, 5, 6 -> 6 late (fn 1), 4 and 5 on time (tn 2)
    assert (c["tp"], c["fp"], c["fn"], c["tn"]) == (2, 1, 1, 2)
    assert c["precision"] == pytest.approx(2 / 3)
    assert c["recall"] == pytest.approx(2 / 3)
    assert c["flagged_share"] == pytest.approx(3 / 6)
    assert c["accuracy"] == pytest.approx(4 / 6)
    assert c["late_rate"] == pytest.approx(3 / 6)


def test_higher_cutoff_fewer_warnings():
    c = cm.confusion(Y, P, 0.8)
    # only flight 1 flagged: right every time, but misses 2 of the 3 late flights
    assert (c["tp"], c["fp"], c["fn"], c["tn"]) == (1, 0, 2, 3)
    assert c["precision"] == 1.0
    assert c["recall"] == pytest.approx(1 / 3)


def test_cutoff_at_exactly_the_chance_counts_as_flagged():
    assert cm.confusion(Y, P, 0.6)["tp"] == 2      # flight 2 has exactly 0.6


def test_old_vs_new_picture(tmp_path):
    old, new = cm.confusion(Y, P, 0.5), cm.confusion(Y, P, 0.8)
    path = tmp_path / "compare.png"
    cm.plot_compare(old, new, path)
    assert path.exists() and path.stat().st_size > 0
