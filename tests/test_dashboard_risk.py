"""Tests for the page 5 calculations and history table."""

import pandas as pd

from dashboard.components import risk
from src.data.dashboard_tables import history_table, minutes_table


def test_history_counts_late_cancelled_and_latest_year():
    flights = pd.DataFrame({
        "Origin": "AAA", "Dest": "BBB", "Reporting_Airline": "DL", "DepHour": 8, "Year": [2024, 2025, 2025],
        "CRSElapsedTime": 60.0, "ArrDelay": [7.0, 5.0, None]})  # 6+ min is late on a 1-hour flight
    row = history_table(flights).iloc[0]
    assert (row["flights"], row["late"], row["flights_latest_year"], row["minutes"]) == (2, 1, 2, 60)


def test_history_drops_impossible_times():
    flights = pd.DataFrame({"Origin": "AAA", "Dest": "BBB", "Reporting_Airline": "DL", "DepHour": 8, "Year": [2025],
                            "CRSElapsedTime": -61.0, "ArrDelay": 0.0})
    assert history_table(flights).empty


def test_safer_hour_needs_a_clear_gain():
    assert risk.safer_hour(pd.Series({6: 0.10, 17: 0.35}), 17) == 6
    assert risk.safer_hour(pd.Series({6: 0.34, 17: 0.35}), 17) is None
    assert risk.safer_hour(pd.Series({6: 0.10, 17: 0.35}), 6) is None


def test_past_late_rate_hides_small_groups():
    assert risk.past_late_rate(pd.DataFrame({"flights": [29], "late": [10]})) == (None, 29)
    assert risk.past_late_rate(pd.DataFrame({"flights": [30], "late": [15]})) == (0.5, 30)


def test_labels_and_hours():
    assert [risk.risk_label(p) for p in (0.1, 0.15, 0.3, 0.3196, 1.0)] == ["Low", "Medium", "Medium", "High", "High"]
    assert [risk.hour_name(h) for h in (0, 12, 17)] == ["12 am", "12 pm", "5 pm"]


def test_minutes_table_weights_by_flights():
    history = pd.DataFrame({"Origin": "AAA", "Dest": "BBB", "Reporting_Airline": "DL", "DepHour": [8, 9, 10],
                            "flights": [3, 1, 0], "minutes": [100, 120, 200]})  # 0 flights still counts once
    assert minutes_table(history)["minutes"].tolist() == [round((300 + 120 + 200) / 5)]
