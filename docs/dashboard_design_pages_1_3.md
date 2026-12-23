# Dashboard Design – Pages 1–3 (Routes, Airports, Time of Day)

> **Superseded:** this document describes the five-page dashboard design; the live dashboard was simplified to two pages (Check a flight, Travel tips) on Dec 21. Kept as a record.

**Designer:** Ron · **Builder:** Nadav · **Files:** `dashboard/pages/1_route_performance.py`, `2_airport_performance.py`, `3_time_of_day.py`

**User:** a travel agent helping a customer choose a flight. **Question for the three pages:** *which routes, airports and times of day are most likely to arrive late, and what should I tell the customer?*

## Rules for all three pages

- **Plain language.** Say "late" (not "ArrDel15" or "LateArrival") and "share of flights that arrived late" (not "late rate").
- **One sentence under every chart:** *How to read it*. **One tip box per page:** *Agent tip*, which is advice the agent can give a customer.
- **Show the definition of late** in small text on every page, read from `src/config.py` so it updates if the team changes it: *"Late = arrived 15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower."*
- **Fair rankings.** Routes and airports with fewer than **1,000 flights** (`MIN_FLIGHTS` in `src/analysis/metrics.py`) are left out of every "best/worst" list, so a tiny route can't top the list by chance. Show them in search results with a "few flights, less reliable" note.
- **Compare with the average.** Every page shows the all-flights late share as a gray reference line or in a card, so a number is never shown without context.
- **Colors.** One color scale for late share (light = fewer late, dark = more late), the same on all pages. Gray for averages. No red/green, so it works for color-blind users.
- **Shared sidebar filters** (from `components/filters.py`): years and airline. Every chart on these pages respects them.
- **Cancellations** appear as a separate number, never mixed into the late share (cancelled flights have no arrival).

## Page 1: Routes

**Question:** *Is my customer's route usually on time?*

| # | Element | What it shows | How to read it |
|---|---|---|---|
| 1 | **Route picker** | Two dropdowns: from (origin) and to (destination) | Pick the customer's trip. |
| 2 | **4 cards** for the chosen route | Flights in the data · share late · difference from the average (e.g. "+6 points") · share cancelled | The difference card says at a glance if the route is better or worse than usual. |
| 3 | **Bar chart: the route by departure hour** | Share late for each departure hour on this route, with the all-flights average as a gray line | Lower bars = better hours to book on this route. |
| 4 | **Bar chart: the route by month** | Share late for each month on this route, with the average line | Shows which months to warn the customer about. |
| 5 | **Rankings: the 15 most and 15 least reliable routes** | Two horizontal bar charts, side by side (min. 1,000 flights) | For agents comparing options, e.g. two connections. |
| 6 | **Searchable table of all routes** | Route, flights, share late, difference from average, share cancelled; sortable | For looking up any route. |

**Agent tip:** *If the customer's route is late more often than average, suggest the earliest departure hour on the route (chart 3), or a nonstop instead of a connection.*

## Page 2: Airports

**Question:** *Which airports are most likely to make my customer late, leaving or arriving?*

| # | Element | What it shows | How to read it |
|---|---|---|---|
| 1 | **Toggle** | Departing from / Arriving at | Switches every chart on the page. |
| 2 | **Map of the U.S.** | One circle per airport: size = number of flights, color = share late (needs `data/reference/airports.csv` coordinates) | Big dark circles are busy airports with many late flights. |
| 3 | **Bar chart: 20 airports with the highest and lowest share late** (min. 1,000 flights) | Two lists, with the average line | Shows which airports to avoid for tight connections. |
| 4 | **Airport picker → 3 small charts** | For the chosen airport: share late by departure hour · by month · delay causes (from notebook 04: airline, late incoming aircraft, air traffic system, weather) | The causes chart tells the agent *why*: weather and air traffic depend on the airport, not the airline. |

**Agent tip:** *For connections through an airport with a high share late, book a longer connection time, or connect through a more reliable airport.*

## Page 3: Time of Day

**Question:** *What time should my customer fly?*

| # | Element | What it shows | How to read it |
|---|---|---|---|
| 1 | **Line chart: share late by scheduled departure hour** (5:00–23:00) | One line for all flights; the earliest and latest hours labeled with their value | Delays build up during the day: early flights are late least often. |
| 2 | **Heatmap: departure hour × day of week** | Share late for each hour and day, using the shared color scale | Shows the best and worst hour-day combinations at a glance. |
| 3 | **"Why it builds up" chart** | Share of delay minutes caused by a late incoming aircraft, by departure hour (from notebook 04) | Late planes pass their delay to the next flight, so evening flights inherit the day's delays. |
| 4 | **Filters** | Airport (departing) and airline | Lets the agent check the pattern for the customer's own airport or airline. |

**Agent tip:** *When it matters (a tight connection, an important meeting), book the earliest flight that works.*

## Data the pages need

The dashboard reads small summary tables, never the 20-million-row flight file.

| Table | Used for | Status |
|---|---|---|
| Share late by route (`reports/tables/eda/late_rate_by_route.csv`) | Page 1 rankings and table | **Exists** |
| Share late by origin / destination (`late_rate_by_Origin.csv`, `late_rate_by_Dest.csv`) | Page 2 rankings and map | **Exists** |
| Share late by hour, and hour × day (`late_rate_by_DepHour.csv`, `late_rate_hour_by_day.csv`) | Page 3 charts 1–2 | **Exists** |
| Late-aircraft share by hour (`reports/tables/delay_causes/cause_share_by_hour.csv`) | Page 3 chart 3 | **Exists** |
| Delay causes by airport (`reports/tables/delay_causes/airport_minutes_per_flight.csv`) | Page 2 chart 4 | **Exists for the 25 busiest airports only**; needs all airports with 1,000+ flights |
| Route × hour and route × month | Page 1 charts 3–4 | **Needed** |
| Airport × hour and airport × month | Page 2 chart 4 | **Needed** |
| Share cancelled by route and by airport | Page 1 cards, page 2 | **Needed** |
| Every table split by year and airline | The sidebar filters | **Needed** (or the filters only apply where the table has them) |
| Airport names, cities and coordinates (`data/reference/airports.csv`) | Page 2 map and readable names everywhere | **Empty**: Ron fills it in |

All "Exists" tables must be **rebuilt after the rerun with the current definition of late** (the files on GitHub are from the Nov 18 rule).

## Open decisions for the team

1. **Which years do pages 1–3 show?** All three years (2023–2025) gives the agent the most recent picture. These pages only describe the past and choose nothing in the model, so using 2025 here doesn't affect the model's one final test. Alternatively, show 2023–2024 only, to match the model.
2. **Should the 1,000-flight minimum be adjustable** with a slider, or fixed?
3. **Delay causes** use BTS's own 15-minute rule (BTS reports causes only for flights 15+ minutes late), not the team's definition of late. Add a one-line note on page 2 chart 4 and page 3 chart 3 saying so.
