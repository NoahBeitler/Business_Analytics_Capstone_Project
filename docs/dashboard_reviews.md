# Dashboard Design and Reviews

How the dashboard got to its current form, newest first. The live site has two pages (Check a flight, Travel tips) since Dec 21; sections 2 and 3 describe the five-page version before that and are kept as a record.

1. [Two-page dashboard review (Kobi, Dec 21)](#1-two-page-dashboard-review-kobi-dec-21)
2. [User test of the five-page site (Nadav, Dec 14)](#2-user-test-of-the-five-page-site-nadav-dec-14)
3. [Design of the first pages 1–3 (Ron)](#3-design-of-the-first-pages-13-ron)

---

## 1. Two-page dashboard review (Kobi, Dec 21)

Review of the Dec 21 simplification (professor's request: keep only what is
useful to the customer), answering the open TODO item "Ron and Kobi: look over
the two pages and say if something important is missing." Reviewed
`website/src/pages/CheckFlightPage.tsx`, `website/src/pages/TipsPage.tsx`,
`website/src/main.tsx`, `website/src/data.ts`, and the live site
(https://business-analytics-capstone-project.vercel.app, loads, HTTP 200;
it is a JavaScript app, so the check was code + live data files, not a
visual click-through).

### Verdict

**Nothing important is missing for a travel-agency customer or for the
professor demo. Ship it as is.** The two pages keep every number a customer
can act on and drop the analysis-only views, which still live in the
notebooks and the final report.

What survived the cut, and where:

- **Check a flight** (home): the model's late chance, risk label, and points
  vs. the average flight; a "What to suggest" box (safer hour on the same
  airline, a better airline on the route, worst-month warning); the route's
  own history (past late rate overall and at the chosen hour, worst months,
  cancellation share vs. average, airport warnings when an endpoint is
  clearly worse than average); risk by departure hour with past rates; and
  the other airlines on the route, safest first. This folds in the old
  Routes, Airports, and Delay risk pages where they matter — per route,
  not as network-wide rankings.
- **Travel tips**: late share by departure hour (old Time of day page),
  airlines ranked by late share, and cancellations by month and reason
  (the cancellation half of my old Delay reasons page).
- Old links still work: `/risk?from=…&to=…` lands on the home page with the
  route kept, `/time` and `/reasons` redirect to Travel tips, anything else
  falls back to the home page. No dead links to removed pages in the code.

### What was removed, and whether it matters

- **Route/airport rankings, map, route table, hour×weekday heatmap:** not
  customer-actionable. A customer asks about *their* flight, which Check a
  flight answers with the route's own history. Fine to lose.
- **Delay-cause breakdown for late arrivals** (airline vs. late aircraft vs.
  air traffic vs. weather vs. security — the main chart on my old page 4):
  the one real loss. It explains *why* flights are late, but a customer
  cannot act on it, and the professor asked for customer-useful only. The
  cancellation-reason breakdown is still on Travel tips, and the full cause
  analysis is in `notebooks/04_delay_causes.ipynb` and the report's EDA /
  delay-cause section, so it can be shown from there if he asks. Acceptable.
- **Year/airline filters:** everything is now 2023–2025 pooled. A customer
  does not need them; the only cost is that a recent trend (e.g. an airline
  getting worse in 2025) is averaged away. Acceptable for the demo; worth
  knowing if asked.
- **Day-of-week pattern:** the model uses weekday, but no page shows it (the
  heatmap is gone). Minor: "fly Tuesday instead of Friday" is advice an
  agent could give. Not worth a third page; mention it as a known limit if
  asked.

### Checks that passed

- Live data reconciles exactly with the report: `routes.json` sums to
  20,928,579 scheduled, 287,134 cancelled, 20,588,134 completed
  (2023–2025), matching the cleaning audit.
- The model file is the final model: 13 predictors (7 schedule + 6 weather),
  trained 2023–2024, `modelRule` is null (no stale-definition warning),
  risk labels Low < 15%, Medium < 32.0%, High above — the Medium/High line
  is the team's F0.5 cut-off 0.320.
- Sample flight behaves sensibly: ATL–BOS on Delta, fair weather, January
  weekday — about 6% late at 6 am, 12% at noon, 19% at 5 pm. The
  safer-hour suggestion only appears when another hour the airline actually
  flies (20+ flights in that hour in 2025) is 2+ points safer, and route /
  month / airport callouts require 30+ past flights and a 2+ point gap, so
  the page does not dress up noise as advice.
- Honest limits are on the page: "How to read this" states the late
  definition, that blank weather means typical weather for the route and month unless a forecast is added, and
  that the model ranks risk, does not know air traffic or the incoming
  plane, and covers late arrivals only, not cancellations.

### Minor issues found (none block the demo)

1. **Two slightly different "averages."** Check a flight compares against
   the average *training* flight (23.0%, 2023–2024); Travel tips' gray line
   is the all-years late rate (23.5%, 2023–2025). Both are labeled, but a
   sharp professor could ask why they differ. One-sentence answer: training
   years vs. all years.
2. **Travel tips lead count.** "Three patterns from 20,588,134 U.S. flights"
   counts completed arrivals, not scheduled flights (20,928,579). The
   airline chart itself correctly says "arrivals." Wording only.
3. **Cancellation years.** The cancellation chart is 2023–2024 (delay-cause
   data), while the rest of the site is 2023–2025. It is disclosed under
   the chart ("2023–2024, all airlines"), just not in the tip text above
   it. Know it before presenting.
4. **Edge-case notice bug.** If a shared link has only an invalid airline
   (e.g. `/?airline=XX`), the "wasn't flown regularly" notice prints
   "undefined–?" for the route. Cosmetic; normal use never hits it.
5. **Past dates accepted.** The date picker allows a date in the past; the
   model only uses month and weekday, so the number is still meaningful,
   but the demo should use a future date.
6. **Other-airlines table uses one flight time** (the chosen airline's
   typical minutes) for every airline. Flight-length bands are coarse, so
   this almost never changes a band; noted for honesty.

### Bottom line

The simplification does what the professor asked: a customer (or the
professor, live) gets a risk number, a safer alternative, and three
general tips, with the analysis one click away in the report instead of on
the site. My page 4's cancellation content survived on Travel tips; the
late-arrival cause breakdown is the only substantive cut, and it is covered
in the report. No changes needed before the presentation.

---

## 2. User test of the five-page site (Nadav, Dec 14)

**Tester:** Nadav (Ron to add his own pass) · **Date:** 2026-12-14 · **Site:** https://business-analytics-capstone-project.vercel.app (build matching `main` as of Dec 14)

**How we tested:** as a travel agent helping a customer pick and check flights. Every page was tested on a desktop width and on a phone width (375 px), with the year and airline filters and the browser console open.

**Scenarios used:**
1. A customer flying Atlanta → Boston: is the route usually on time, and which hour is safest?
2. A customer on a known bad route (Los Angeles → San Francisco), only looking at 2025.
3. A customer leaving Chicago O'Hare on Delta: what time should they fly?
4. Why is Delta late, and how does it compare with other airlines?
5. A booked ATL → BOS Delta flight checked again with a bad forecast (snow and wind in Boston, then heavy rain in Atlanta, then a July Friday at 8 pm).

### Result

**All five pages work.** Every filter, switch, chart and table responded correctly, and the browser console showed no errors. Shared links keep the chosen route, airport and airline. The numbers match the findings (for example, 5 am departures 10% late vs 33% at 8 pm), and the risk estimate moves in the expected direction with the weather: ATL → BOS on Delta at 5:30 pm goes from 17% (fair day) to 23% with heavy snow in Boston, 28% with strong wind added, and 46% (High) with very heavy rain in Atlanta as well.

### Issues found

| # | Page | Issue | Severity | Suggested fix |
|---|---|---|---|---|
| 1 | Delay risk | **The weather carries over when you change the route.** After entering a storm for ATL → BOS and switching to ABE → CLT, the page kept "very heavy rain" (now at ABE) and "heavy snow, very windy" (now at CLT), and showed 74% High. An agent comparing two flights could get a wrong answer without noticing. | High | **Fixed (Dec 14):** the weather is now tied to the route; a new route starts on a fair day (changing only the airline keeps it). |
| 2 | Delay risk | Clearing the flight-time box makes the estimate disappear with no message (a value of 0 does show "between 20 and 1,400 minutes"). | Low | **Not a bug (rechecked Dec 14):** an empty box shows the same "Fill in … between 20 and 1,400 minutes" message; the first test missed it. |
| 3 | Airports | The agent tip says ATL is "late more often than average" and suggests longer connections, although ATL is only +0.4 points above average. | Medium | **Fixed (Dec 14):** the tip now says "clearly more/less often" only beyond 2 points; otherwise "about as often as the average airport". |
| 4 | Airports | The "20 most often late" list shows only airport codes, and is led by small airports (HOB Hobbs, USA Concord, PVU Provo) that most customers never use. | Low | **Fixed (Dec 14):** the city now shows under each code in the airport and route rankings. |
| 5 | Routes | When a route is late more often than average, the tip says "or a nonstop instead of a connection". The page shows a single nonstop leg, so this reads oddly. | Low | **Fixed (Dec 14):** now says "or another airport nearby if the customer is flexible". |
| 6 | Delay reasons | The tip combines the filtered delay causes ("Delta Air Lines") with cancellation figures for all airlines in 2023–2024 ("Weather causes 55% of cancellations"), and the cancellation section says it doesn't follow the filters "yet", which reads as unfinished. | Low | **Fixed (Dec 14):** the tip says "Across all airlines (2023-2024), weather causes …", reads "For Delta Air Lines flights" when an airline is chosen, and the note says the charts "don't change with the filters". |
| 7 | Airports, Routes | Washington Dulles (IAD) and Reagan National (DCA) both appear as "Washington, VA", and JFK and LaGuardia both as "New York, NY", so an agent can't tell them apart in the dropdowns. | Low | **Fixed (Dec 14):** when a city has more than one airport, every dropdown adds a short name, e.g. "DCA – Washington, VA · Ronald Reagan Washington National", "IAD – Washington, VA · Washington Dulles". |
| 8 | All pages (phone) | On a phone the menu is cut off after "Delay reaso…", and "Delay risk" is hidden off-screen. The menu does scroll sideways, but nothing shows that it can. | Medium | **Fixed (Dec 14):** the menu wraps onto two lines on narrow screens. |
| 9 | Routes vs Delay risk | The same route shows different flight counts: ATL → BOS has 15,085 flights on Routes and 14,922 on Delay risk. Routes counts every scheduled flight (cancelled included), and Delay risk counts only flights that arrived. | Info | Not a bug, but have an answer ready if the professor asks. |

### What worked well

- The questions at the top of each page ("Is my customer's route usually on time?") match how an agent thinks.
- The agent tips turn each chart into advice.
- The Delay risk page's "Safer choice" (for example, "Leaving around 7 am lowers the chance to 10%") is the most useful single feature for an agent.
- The "Counts as late for this flight" line explains our late rule for each flight.
- The page never pretends to predict an individual flight: it says "about 24 in 100 similar flights arrive late".

### Next

- Ron: do your own pass with the same scenarios and add anything new to the table.
- Issues 1 and 3–8 are fixed; issue 2 was not a bug, and issue 9 needs only an explanation.

---

## 3. Design of the first pages 1–3 (Ron)

**Designer:** Ron · **Builder:** Nadav · **Files:** `dashboard/pages/1_route_performance.py`, `2_airport_performance.py`, `3_time_of_day.py`

**User:** a travel agent helping a customer choose a flight. **Question for the three pages:** *which routes, airports and times of day are most likely to arrive late, and what should I tell the customer?*

### Rules for all three pages

- **Plain language.** Say "late" (not "ArrDel15" or "LateArrival") and "share of flights that arrived late" (not "late rate").
- **One sentence under every chart:** *How to read it*. **One tip box per page:** *Agent tip*, which is advice the agent can give a customer.
- **Show the definition of late** in small text on every page, read from `src/config.py` so it updates if the team changes it: *"Late = arrived 15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower."*
- **Fair rankings.** Routes and airports with fewer than **1,000 flights** (`MIN_FLIGHTS` in `src/analysis/metrics.py`) are left out of every "best/worst" list, so a tiny route can't top the list by chance. Show them in search results with a "few flights, less reliable" note.
- **Compare with the average.** Every page shows the all-flights late share as a gray reference line or in a card, so a number is never shown without context.
- **Colors.** One color scale for late share (light = fewer late, dark = more late), the same on all pages. Gray for averages. No red/green, so it works for color-blind users.
- **Shared sidebar filters** (from `components/filters.py`): years and airline. Every chart on these pages respects them.
- **Cancellations** appear as a separate number, never mixed into the late share (cancelled flights have no arrival).

### Page 1: Routes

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

### Page 2: Airports

**Question:** *Which airports are most likely to make my customer late, leaving or arriving?*

| # | Element | What it shows | How to read it |
|---|---|---|---|
| 1 | **Toggle** | Departing from / Arriving at | Switches every chart on the page. |
| 2 | **Map of the U.S.** | One circle per airport: size = number of flights, color = share late (needs `data/reference/airports.csv` coordinates) | Big dark circles are busy airports with many late flights. |
| 3 | **Bar chart: 20 airports with the highest and lowest share late** (min. 1,000 flights) | Two lists, with the average line | Shows which airports to avoid for tight connections. |
| 4 | **Airport picker → 3 small charts** | For the chosen airport: share late by departure hour · by month · delay causes (from notebook 04: airline, late incoming aircraft, air traffic system, weather) | The causes chart tells the agent *why*: weather and air traffic depend on the airport, not the airline. |

**Agent tip:** *For connections through an airport with a high share late, book a longer connection time, or connect through a more reliable airport.*

### Page 3: Time of Day

**Question:** *What time should my customer fly?*

| # | Element | What it shows | How to read it |
|---|---|---|---|
| 1 | **Line chart: share late by scheduled departure hour** (5:00–23:00) | One line for all flights; the earliest and latest hours labeled with their value | Delays build up during the day: early flights are late least often. |
| 2 | **Heatmap: departure hour × day of week** | Share late for each hour and day, using the shared color scale | Shows the best and worst hour-day combinations at a glance. |
| 3 | **"Why it builds up" chart** | Share of delay minutes caused by a late incoming aircraft, by departure hour (from notebook 04) | Late planes pass their delay to the next flight, so evening flights inherit the day's delays. |
| 4 | **Filters** | Airport (departing) and airline | Lets the agent check the pattern for the customer's own airport or airline. |

**Agent tip:** *When it matters (a tight connection, an important meeting), book the earliest flight that works.*

### Data the pages need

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

### Open decisions for the team

1. **Which years do pages 1–3 show?** All three years (2023–2025) gives the agent the most recent picture. These pages only describe the past and choose nothing in the model, so using 2025 here doesn't affect the model's one final test. Alternatively, show 2023–2024 only, to match the model.
2. **Should the 1,000-flight minimum be adjustable** with a slider, or fixed?
3. **Delay causes** use BTS's own 15-minute rule (BTS reports causes only for flights 15+ minutes late), not the team's definition of late. Add a one-line note on page 2 chart 4 and page 3 chart 3 saying so.
