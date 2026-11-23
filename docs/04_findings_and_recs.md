# Findings and Recommendations

**Owner:** Nadav (with Ron) · **Written:** 2026-11-18 · **Data:** BTS On-Time Performance, January 2023 – December 2025, all carriers

> **Note (Nov 23, 2026):** the team changed the definition of late to Kobi's: 15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower. The numbers below are from the Nov 18 rule (10% of the scheduled time, at least 10 minutes, 45 minutes from 7 hours) and will be updated after the rerun.

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Short answer: yes, for ranking risk; no, for promising an individual flight.** The schedule alone (airline, airports, month, weekday, departure hour, flight length) separates risky flights from safe ones clearly: the riskiest tenth of 2025 flights was late 4.2 times as often as the safest tenth. But most delays come from things a schedule cannot see (the day's weather, air traffic, a late incoming plane), so the model ranks flights rather than predicting them with certainty (ROC AUC 0.653 on 2025).

**What "late" means here:** a flight is late if it arrives 10%+ of its scheduled flight time late, at least 10 minutes (12 minutes on a 2-hour flight, 30 on a 5-hour flight), or 45+ minutes late on a flight of 7+ hours. The 10% and the 10-minute minimum were chosen by testing (`src/models/late_rule_search.py`), so the rule calls as many flights late as BTS's 15-minute standard, about 1 in 5 (20.8% in 2023–2024).

Sources: `notebooks/03_eda.ipynb` (late rates, 2023–2024), `notebooks/04_delay_causes.ipynb` (delay causes, 2023–2024, flights 15+ minutes late), `notebooks/06_modeling.ipynb` (model, tested on 2025). Late rates below are for 2023–2024 unless marked otherwise; rankings only include groups with 1,000+ flights.

## Key Findings

1. **The departure hour matters most.** Flights leaving at 5–6 am are late 9–10% of the time; at 7–8 pm, 30–31%. With everything else held equal, a 7 pm departure has **3.9 times the odds** of arriving late compared with a 6 am departure. Of all the schedule fields, the departure hour is the strongest single signal (AUC 0.622 on its own; it adds +0.069 AUC on average to any group of predictors).
2. **Delays build up through the day because planes carry them forward.** Late-arriving incoming aircraft cause 15% of delay minutes for 6 am departures but 50% by 7 pm. Across all flights, **76% of delay minutes start inside the airline system** (the airline's own problems 35%, delays passed on from the plane's earlier flight 40%); weather, air traffic and security together are 24%.
3. **Summer and the holidays are the worst months.** July flights are late 29% of the time, June 26%; October and November about 14–15%. With the other factors held equal, July has 2.5 times the odds of October.
4. **Airlines differ a lot.** Frontier (29%), JetBlue (26%) and Spirit (25%) are late most often; Republic (15%), Delta (16%) and Endeavor (16.5%) least. Held equal on route, time and season, Republic has 0.52 times and Delta 0.69 times the odds of Southwest; Frontier 1.31 times.
5. **Longer flights are late less often under a time-fair rule.** Flights of 5+ hours are late 9–12% of the time, against 22–23% for flights under 2 hours: a long flight can make up time in the air, and a fixed delay is a smaller share of the trip.
6. **Some airports and routes are consistently worse.** Among the large airports, Fort Lauderdale (27%), Charlotte (27%), Baltimore, Dallas/Fort Worth, Orlando and Miami (25–26%) have the highest late rates; Honolulu (15%), Portland (16%), Washington Dulles and Los Angeles (17%) the lowest.
7. **Weather cancels more than it delays.** Weather is only 6% of delay minutes but 55% of cancellations; cancellations peak in January and July.

## Problem Times

| When | Late rate | Note |
|---|---|---|
| 5–6 am departures | 9–10% | Safest part of the day |
| Noon departures | 19% | About average |
| 6–8 pm departures | 29–31% | Worst part of the day |
| Thursday, Friday, Sunday | 22–23% | Worst days; Fri and Sun evenings at 8 pm reach 33–34% |
| Tuesday, Wednesday | 18–19% | Best days |
| June, July | 26–29% | Summer storms and peak traffic |
| January | 23% | Winter weather; also the most cancellations |
| September – November | 14–17% | Best months |

## Problem Airports

Large airports (100,000+ departures in 2023–2024):

| Highest late rate | Late | Lowest late rate | Late |
|---|---|---|---|
| Fort Lauderdale (FLL) | 27.2% | Honolulu (HNL) | 15.4% |
| Charlotte (CLT) | 26.6% | Portland (PDX) | 15.8% |
| Baltimore (BWI) | 25.8% | Washington Dulles (IAD) | 16.5% |
| Dallas/Fort Worth (DFW) | 25.7% | Los Angeles (LAX) | 16.7% |
| Orlando (MCO) | 25.6% | San Jose (SJC) | 17.1% |
| Miami (MIA) | 25.4% | Minneapolis (MSP) | 17.5% |

Orlando, Miami and Newark have the most delay from causes outside the airline's control (air traffic and weather) among the 25 busiest airports. Smaller airports such as Aspen (31%) and Nantucket (28%) are also often late but carry few flights.

## Problem Routes

Busy routes (10,000+ flights in 2023–2024):

| Most often late | Late | Least often late | Late |
|---|---|---|---|
| Las Vegas – San Francisco | 37.8% | Honolulu – Los Angeles | 8.6% |
| Las Vegas – San Diego | 37.4% | Los Angeles – Honolulu | 10.1% |
| San Diego – San Francisco | 36.8% | JFK – Los Angeles | 11.0% |
| Los Angeles – San Francisco | 34.1% | JFK – San Francisco | 11.0% |
| Charlotte – Orlando | 33.7% | San Francisco – JFK | 11.1% |

Short California and Nevada shuttle routes into San Francisco are late most often; long transcontinental and Hawaii flights least (partly because the time-fair rule allows long flights more minutes).

## Delay Causes

| Cause | Share of delay minutes | Whose problem |
|---|---|---|
| Late incoming aircraft | 40.2% | Knock-on from the plane's earlier flight |
| Airline (crew, maintenance, ...) | 35.4% | The airline's own |
| Air traffic system | 18.5% | Outside the airline |
| Weather | 5.6% | Outside the airline |
| Security | 0.2% | Outside the airline |

- Measured on flights 15+ minutes late, the only flights for which BTS records causes.
- Per arrived flight, Republic averages 9.0 delay minutes and Frontier 23.6; counting only the airline-caused part, Republic is lowest (2.4 minutes) and JetBlue highest (9.4).

## Model Results

Binary logistic regression with 7 predictors known at booking: airline, origin, destination, month, day of week, scheduled departure hour, and flight length band. Fit on 2023, compared on 2024, refitted on 2023–2024 and tested once on 2025 (10% random sample: 1.37 million training flights, 688,000 test flights).

| 2025 test | Model | Baseline (same probability for every flight) |
|---|---|---|
| ROC AUC (ranking; 0.5 = coin flip) | **0.653** | 0.500 |
| PR AUC | 0.346 | 0.224 |
| Brier score (lower is better) | 0.165 | 0.174 |
| Riskiest vs safest tenth of flights | 42.0% vs 9.9% late | — |

**How an agent can use it:** compare the flights a customer is choosing between. The model's probability is most useful as a ranking (which option is safer) and as a warning (flights in the top risk band are late about 40% of the time). Its probabilities ran 1–3 points low in 2025, a worse year than the training years (22.3% late against 20.8%).

**What did not help:** airport busyness, the route's past late rate, and 20 interactions between predictors each added at most 0.002 to the AUC, and some made it worse on the next year. A more flexible method (gradient-boosted trees) scored only 0.003 higher. The limit is the information in a schedule, not the method.

## Recommendations

For travel agents and their customers, in order of impact:

1. **Book the earliest flight that works.** Morning departures (before 9 am) are late about half as often as evening ones. This matters most before a tight connection, a cruise departure, an event or a business meeting.
2. **Avoid the last connection of the day.** An evening flight is both more likely to be late and has no later flight to rebook onto if it is cancelled.
3. **Allow longer connections in summer and in January,** and at the airports with the highest late rates (Fort Lauderdale, Charlotte, Baltimore, Dallas/Fort Worth, Orlando, Miami). Prefer a connection through a lower-delay hub when the fares are similar.
4. **Factor in the airline.** When fares and times are similar, Republic, Delta, Endeavor, Alaska and United flights were late least often; Frontier, JetBlue and Spirit most often.
5. **Prefer Tuesday and Wednesday travel** when the dates are flexible; Thursday, Friday and Sunday evenings are the riskiest slots of the week.
6. **Show the risk band at booking.** Use the model to label each option Low / Medium / High risk (dashboard page 5), and warn customers on High-risk itineraries with tight plans.

## What to Monitor

- Refit the model each year: delay levels shift (2025 was worse than 2023–2024), and the probabilities should be recalibrated to the latest year.
- Watch the routes and airports in the tables above each season, and add the latest month of BTS data as it is published.
- Treat one-off events separately: the July 19–23, 2024 IT outage caused 10,485 cancellations, 57% of all July 2024 cancellations (Delta alone 5,737). Without it, July's cancellation rate would be 2.0% instead of 2.7%.

## Limitations

- The model sees only the schedule. Weather, air-traffic restrictions, crew problems and the day's knock-on delays cause most lateness and are not known at booking.
- Results come from a 10% random sample of flights (1.37 million training flights); estimates at this size are stable, and a run on every flight confirmed the model choice (AUC 0.660 on all 2024 flights).
- Airports with fewer than 1,000 flights share one group in the model, so their own risk is not estimated.
- Delay causes are recorded only for flights 15+ minutes late, so cause shares describe those flights.
