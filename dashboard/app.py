"""Dashboard entry point. Run with: streamlit run dashboard/app.py"""

# Owner: Noach
# TODO:
# - st.set_page_config(title, layout='wide'); load assets/style.css.
# - Load data/processed summary tables with st.cache_data (never the full raw data).
# - Sidebar filters shared across pages: airline, year range, origin airport (components/filters.py).
# - Landing page: project question, client, and KPI cards: total flights, delay rate, average delay, cancellation rate (components/kpi_cards.py).
# - Short 'how to use this dashboard' text for airline schedulers.
# - Monthly trend chart of delay rate and cancellation rate.
# - Note the data source (BTS) and data date range in the footer.
