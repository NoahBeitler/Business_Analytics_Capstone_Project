# Dashboard User Test

> **Superseded:** this document describes the five-page dashboard as of Dec 14; the live dashboard was simplified to two pages (Check a flight, Travel tips) on Dec 21. Kept as a record.

**Tester:** Nadav (Ron to add his own pass) · **Date:** 2026-12-14 · **Site:** https://business-analytics-capstone-project.vercel.app (build matching `main` as of Dec 14)

**How we tested:** as a travel agent helping a customer pick and check flights. Every page was tested on a desktop width and on a phone width (375 px), with the year and airline filters and the browser console open.

**Scenarios used:**
1. A customer flying Atlanta → Boston: is the route usually on time, and which hour is safest?
2. A customer on a known bad route (Los Angeles → San Francisco), only looking at 2025.
3. A customer leaving Chicago O'Hare on Delta: what time should they fly?
4. Why is Delta late, and how does it compare with other airlines?
5. A booked ATL → BOS Delta flight checked again with a bad forecast (snow and wind in Boston, then heavy rain in Atlanta, then a July Friday at 8 pm).

## Result

**All five pages work.** Every filter, switch, chart and table responded correctly, and the browser console showed no errors. Shared links keep the chosen route, airport and airline. The numbers match the findings (for example, 5 am departures 10% late vs 33% at 8 pm), and the risk estimate moves in the expected direction with the weather: ATL → BOS on Delta at 5:30 pm goes from 17% (fair day) to 23% with heavy snow in Boston, 28% with strong wind added, and 46% (High) with very heavy rain in Atlanta as well.

## Issues found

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

## What worked well

- The questions at the top of each page ("Is my customer's route usually on time?") match how an agent thinks.
- The agent tips turn each chart into advice.
- The Delay risk page's "Safer choice" (for example, "Leaving around 7 am lowers the chance to 10%") is the most useful single feature for an agent.
- The "Counts as late for this flight" line explains our late rule for each flight.
- The page never pretends to predict an individual flight: it says "about 24 in 100 similar flights arrive late".

## Next

- Ron: do your own pass with the same scenarios and add anything new to the table.
- Issues 1 and 3–8 are fixed; issue 2 was not a bug, and issue 9 needs only an explanation.
