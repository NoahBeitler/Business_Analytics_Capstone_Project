"""KPI calculations shared by notebooks and the dashboard."""

# Owner: Noach (Ron decides which KPIs and groupings)
# TODO:
# - delay_rate(df, by=None): share of non-cancelled flights with ArrDel15 == 1, optionally grouped.
# - avg_delay(df, by=None, delayed_only=False): mean arrival delay minutes.
# - cancellation_rate(df, by=None): share of scheduled flights cancelled.
# - on_time_performance(df, by=None): 1 - delay_rate - cancellation/diversion share (match BTS definition).
# - Add a min_flights argument so tiny routes/airports don't top the rankings by chance.
# - summary_table(df, by): flights, delay rate, avg delay, cancellation rate in one DataFrame.
# - Write route_summary.csv, airport_summary.csv, hourly_summary.csv to data/processed/ for the dashboard.
# - Unit tests in tests/test_metrics.py.
