"""Page 5: estimate a flight's chance of arriving late with the model.

Also runs on its own: streamlit run dashboard/pages/5_delay_risk_predictor.py
"""

# Owner: Nadav designs the page (Noach: shared app)

import math
import sys
from datetime import date, time, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))  # so "src" and "dashboard" import under streamlit run

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.components import risk
from src.data.dashboard_tables import AIRPORTS_FILE, HISTORY_FILE
from src.models.predict import DEFAULT_MODEL_PATH, load_model

BLUE, LIGHT_BLUE, ORANGE = "#2a78d6", "#9ec5f4", "#eb6834"
RISK_STYLE = {"Low": (st.success, "✅"), "Medium": (st.warning, "⚠️"), "High": (st.error, "🔴")}

st.set_page_config(page_title="Delay risk", page_icon="✈️", layout="wide")


@st.cache_data
def load_history():
    return pd.read_parquet(HISTORY_FILE)


@st.cache_data
def load_airports():
    return pd.read_csv(AIRPORTS_FILE, keep_default_na=False).set_index("code")["city"].to_dict()


def hour_chart(chances, past, chosen):
    """Model chance per hour (bars) with the route's past late rate (diamonds)."""
    hours = list(chances.index)
    fig = go.Figure()
    for name, part, color in [("Model: your hour", chances[[chosen]], BLUE),
                              ("Model: other hours", chances.drop(chosen), LIGHT_BLUE)]:
        fig.add_bar(x=part.index, y=part, name=name, marker=dict(color=color, cornerradius=4),
                    customdata=[risk.hour_name(h) for h in part.index],
                    hovertemplate="%{customdata}: model estimate %{y:.0%}<extra></extra>")
    past = past[past.index.isin(hours)]
    fig.add_scatter(
        x=past.index, y=past["rate"], mode="markers", name="Past late rate, all airlines on this route",
        marker=dict(symbol="diamond", size=10, color=ORANGE, line=dict(width=2, color="white")),
        customdata=list(zip([risk.hour_name(h) for h in past.index], past["flights"])),
        hovertemplate="%{customdata[0]}: %{y:.0%} of %{customdata[1]:,} past flights late<extra></extra>")
    fig.update_layout(height=380, bargap=0.25, barmode="overlay", margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h", y=1.15, x=0))
    fig.update_xaxes(tickvals=hours, ticktext=[risk.hour_name(h) for h in hours], title="Scheduled departure hour")
    fig.update_yaxes(tickformat=".0%", rangemode="tozero", title="Chance of arriving late")
    return fig


st.title("How likely is this flight to arrive late?")
st.write("Choose a planned flight to see its risk and whether another departure hour is safer.")

missing = [p.name for p in (HISTORY_FILE, AIRPORTS_FILE) if not p.exists()]
if missing or not DEFAULT_MODEL_PATH.exists():
    st.error("Missing files. Run `python -m src.data.dashboard_tables`" if missing
             else "No saved model. Run `python -m src.models.run`")
    st.stop()

history, cities = load_history(), load_airports()
flown = risk.still_flown(history)


def airport_name(code):
    return f"{code} · {cities.get(code, '')}"


def airline_name(code):
    return risk.AIRLINES.get(code, code)


def default(options, preferred):
    return options.index(preferred) if preferred in options else 0


with st.container(border=True):
    c1, c2, c3 = st.columns(3)
    origins = sorted(flown["Origin"].unique())
    origin = c1.selectbox("From", origins, default(origins, "ATL"), format_func=airport_name)
    dests = sorted(flown.loc[flown["Origin"] == origin, "Dest"].unique())
    dest = c2.selectbox("To", dests, default(dests, "BOS"), format_func=airport_name)
    route = history[(history["Origin"] == origin) & (history["Dest"] == dest)]
    airlines = sorted(risk.still_flown(route)["Reporting_Airline"].unique(), key=airline_name)
    airline = c3.selectbox("Operating airline", airlines, default(airlines, "DL"), format_func=airline_name,
                           help="The airline that flies the plane, which can differ from the one on the ticket.")
    own = route[route["Reporting_Airline"] == airline]
    own_hours = set(risk.still_flown(own)["DepHour"].tolist())

    c4, c5, c6 = st.columns(3)
    flight_date = c4.date_input("Flight date", date.today() + timedelta(days=14))
    departure = c5.time_input("Scheduled departure (local time)", time(17, 30), step=900)
    minutes = c6.number_input("Scheduled flight time (minutes, gate to gate)", 20, 1400,
                              max(risk.typical_minutes(own), 20), step=5, key=f"min-{origin}-{dest}-{airline}",
                              help="Filled in with this airline's typical time on the route.")

if flight_date is None or departure is None or minutes is None:
    st.info("Fill in the date, departure time and flight time to see the estimate.")
    st.stop()

hour = departure.hour
hours = sorted(own_hours | {hour})
chances = risk.chance_by_hour(airline, origin, dest, flight_date, minutes, hours)
chance = float(chances[hour])
label = risk.risk_label(chance)
bundle = load_model()
average = float(bundle["info"]["late_rate"])
rule = risk.current_rule_text()

old_rule = risk.outdated_model_rule()
if old_rule:
    st.warning(f"The saved model was trained on an earlier definition of late ({old_rule}). The past late rates use "
               f"the current one ({rule}), so they run slightly higher. "
               "Compare them loosely until the model is rerun.")

left, right = st.columns([1, 2], gap="large")
with left:
    st.metric("Chance of arriving late", f"{chance:.0%}",
              f"{100 * (chance - average):+.0f} points vs. the average flight", delta_color="inverse")
    show, icon = RISK_STYLE[label]
    show(f"**{label} risk:** about {round(100 * chance)} in 100 similar flights arrive late", icon=icon)

    best = risk.safer_hour(chances, hour)
    if best is not None:
        st.info(f"**Safer choice:** leaving around **{risk.hour_name(best)}** lowers the chance to "
                f"**{chances[best]:.0%}** ({100 * (chance - chances[best]):.0f} points less).", icon="💡")
    else:
        st.info("No other hour this airline flies on this route is clearly safer.", icon="💡")

    st.markdown("**What happened before** (2023–2025, all airlines)")
    for when, part in [("any hour", route), (f"{risk.hour_name(hour)} hour", route[route["DepHour"] == hour])]:
        rate, n = risk.past_late_rate(part)
        st.write(f"{origin}–{dest}, {when}: "
                 + (f"**{rate:.0%}** late ({n:,} flights)" if rate is not None else f"too few flights ({n})"))
    if hour not in own_hours:
        st.caption(f"{airline_name(airline)} rarely left at this hour on this route in the latest data, "
                   "so check the departure time.")

past = risk.past_rate_by_hour(route)
with right:
    st.subheader("Risk by departure hour")
    st.caption(f"Hours {airline_name(airline)} flies {origin}–{dest}, same date and flight time.")
    st.plotly_chart(hour_chart(chances, past, hour), width="stretch", config={"displayModeBar": False})
    with st.expander("Show as a table"):
        table = pd.DataFrame({"Risk": [risk.risk_label(c) for c in chances], "Model estimate": chances.to_numpy(),
                              "Past late rate": past["rate"].reindex(hours).to_numpy(),
                              "Past flights": past["flights"].reindex(hours).to_numpy()},
                             index=pd.Index([risk.hour_name(h) for h in hours], name="Departure hour"))
        st.dataframe(table.style.format({"Model estimate": "{:.0%}", "Past late rate": "{:.0%}",
                                         "Past flights": "{:,.0f}"}, na_rep="–"))

model = bundle["model"]
rare = [v for c, v in [("Reporting_Airline", airline), ("Origin", origin), ("Dest", dest)]
        if c in model.categorical and v not in model.known_levels(c)]
if rare:
    st.caption(f"ℹ️ {', '.join(rare)} had little training data, so the estimate leans on the other details.")

with st.expander("How to read this"):
    low, medium = (limit for limit, _ in risk.RISK_LABELS[:2])
    late_from = math.ceil(round(risk.minutes_that_count_as_late(minutes), 6))
    st.markdown(f"""
- **Late** under the current rule means {rule}. For this flight, that is {late_from} or more minutes.
- **Risk labels:** Low is under {low:.0%}, Medium is {low:.0%} to under {medium:.0%}, High is {medium:.0%} and over.
- **The estimate** comes from a logistic regression on 2023–2024 flights, using airline, airports, month, weekday, departure hour and flight length.
- **Limits:** it ranks flights by risk and can't say whether one flight will be late. It assumes a fair day (the model's weather predictors at their reference: no rain, no snow, calm); it doesn't know air traffic or the incoming plane, and it covers late arrivals only, not cancellations.
- **Source:** U.S. Bureau of Transportation Statistics, On-Time Performance.
""")
