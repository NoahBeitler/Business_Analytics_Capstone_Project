# Findings and Recommendations

**Owner:** Nadav (with Ron) · **Written:** 2026-11-18, updated 2026-11-25 for the current late rule · **Data:** BTS On-Time Performance, January 2023 – December 2025, all carriers

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**Short answer: yes, for ranking risk; no, for promising an individual flight.** The schedule alone (airline, airports, month, weekday, departure hour, flight length) separates risky flights from safe ones clearly: the riskiest tenth of 2025 flights was late 3.5 times as often as the safest tenth. But most delays come from things a schedule cannot see (the day's weather, air traffic, a late incoming plane), so the model ranks flights rather than predicting them with certainty (ROC AUC 0.639 on 2025).

**What "late" means here** (Kobi's definition, adopted Nov 23): a flight is late if it arrives 15+ minutes late, **or** 10%+ of its scheduled flight time late, whichever bar is lower: 6 minutes on a 1-hour flight, 12 on a 2-hour flight, and 15 minutes from 2.5 hours on. Short hops are held to a proportional bar; no flight needs more than BTS's 15-minute standard. By this rule 23.0% of 2023–2024 flights were late (BTS's 15 minutes: 20.7%), and 24.4% in 2025.

Sources: `notebooks/03_eda.ipynb` (late rates, 2023–2024), `notebooks/04_delay_causes.ipynb` (delay causes, 2023–2024, flights 15+ minutes late), `notebooks/06_modeling.ipynb` (model, tested on 2025). Late rates below are for 2023–2024 unless marked otherwise; rankings only include groups with 1,000+ flights.

## Key Findings

1. **The departure hour matters most.** Flights leaving at 5–6 am are late 10–11% of the time; at 7–8 pm, 32–33%. With everything else held equal, a 7 pm departure has **3.7 times the odds** of arriving late compared with a 6 am departure. Of all the schedule fields, the departure hour is the strongest single signal (AUC 0.618 on its own; it adds +0.071 AUC on average to any group of predictors).
2. **Delays build up through the day because planes carry them forward.** Late-arriving incoming aircraft cause 15% of delay minutes for 6 am departures but 50% by 7 pm. Across all flights, **76% of delay minutes start inside the airline system** (the airline's own problems 35%, delays passed on from the plane's earlier flight 40%); weather, air traffic and security together are 24%.
3. **Summer and the holidays are the worst months.** July flights are late 32% of the time, June 29%; October and November about 16–17%. With the other factors held equal, July has 2.4 times the odds of October.
4. **Airlines differ a lot.** Hawaiian (32%), Frontier (31%) and JetBlue (29%) are late most often; Republic (16%), Endeavor (17%) and Delta (18%) least. Held equal on route, time and season, Republic has 0.51 times and Delta 0.68 times the odds of Southwest; Frontier 1.27 times and Hawaiian 2.06 times.
5. **Short hops are late most often.** Flights under 1 hour are late 28% of the time, against 22–23% for flights of 2+ hours, because a 6-minute delay already counts on a 1-hour flight. Hawaiian's inter-island flights (30–60 minutes) are the clearest case: Honolulu–Lihue and Honolulu–Maui are late about 30% of the time, which is why Hawaiian ranks worst. Under BTS's flat 15 minutes the pattern reverses (short flights 18% late), so this finding comes from the definition: a few minutes matter more on a short trip.
6. **Some airports and routes are consistently worse.** Among the large airports, Fort Lauderdale (30%), Miami, Baltimore and Charlotte (28–29%), Dallas/Fort Worth and Orlando (28%) have the highest late rates for departures; Portland (18%), San Jose, Minneapolis, Salt Lake City and LaGuardia (19%) the lowest.
7. **Weather cancels more than it delays.** Weather is only 6% of delay minutes but 55% of cancellations; cancellations peak in January and July.

## Problem Times

| When | Late rate | Note |
|---|---|---|
| 5–6 am departures | 10–11% | Safest part of the day |
| Noon departures | 21% | About average |
| 6–8 pm departures | 32–33% | Worst part of the day |
| Thursday, Friday, Sunday | 24–25% | Worst days; Fri and Sun evenings at 8 pm reach 36–37% |
| Tuesday, Wednesday | 20–21% | Best days |
| June, July | 29–32% | Summer storms and peak traffic |
| January | 25% | Winter weather; also the most cancellations |
| September – November | 16–19% | Best months |

## Problem Airports

Large airports (100,000+ departures in 2023–2024), late rate of departing flights:

| Highest late rate | Late | Lowest late rate | Late |
|---|---|---|---|
| Fort Lauderdale (FLL) | 29.6% | Portland (PDX) | 18.2% |
| Miami (MIA) | 28.5% | San Jose (SJC) | 19.0% |
| Baltimore (BWI) | 28.5% | Minneapolis (MSP) | 19.1% |
| Charlotte (CLT) | 28.4% | Salt Lake City (SLC) | 19.1% |
| Dallas/Fort Worth (DFW) | 27.6% | New York LaGuardia (LGA) | 19.1% |
| Orlando (MCO) | 27.5% | Washington Dulles (IAD) | 19.4% |

Orlando, Miami and Newark have the most delay from causes outside the airline's control (air traffic and weather) among the 25 busiest airports. Smaller airports such as Aspen (33%) and Nantucket (29%) are also often late but carry few flights.

## Problem Routes

Busy routes (10,000+ flights in 2023–2024):

| Most often late | Late | Least often late | Late |
|---|---|---|---|
| Las Vegas – San Diego | 40.8% | Los Angeles – Seattle | 14.9% |
| Las Vegas – San Francisco | 38.0% | Los Angeles – Houston | 15.2% |
| San Diego – San Francisco | 37.0% | Anchorage – Seattle | 15.4% |
| Los Angeles – San Francisco | 35.3% | Phoenix – Seattle | 16.3% |
| San Francisco – Las Vegas | 34.7% | Honolulu – Los Angeles | 16.5% |

Short California and Nevada shuttle routes, especially into and out of San Francisco, are late most often; longer West Coast and transcontinental routes least.

## Delay Causes

| Cause | Share of delay minutes | Whose problem |
|---|---|---|
| Late incoming aircraft | 40.2% | Knock-on from the plane's earlier flight |
| Airline (crew, maintenance, ...) | 35.4% | The airline's own |
| Air traffic system | 18.5% | Outside the airline |
| Weather | 5.6% | Outside the airline |
| Security | 0.2% | Outside the airline |

- Measured on flights 15+ minutes late, the only flights for which BTS records causes (so these shares do not depend on our late rule).
- Per arrived flight, Republic averages 9.0 delay minutes and Frontier 23.6; counting only the airline-caused part, Republic is lowest (2.4 minutes) and JetBlue highest (9.4).

## Model Results

Binary logistic regression with 7 predictors known at booking: airline, origin, destination, month, day of week, scheduled departure hour, and flight length band. Fit on 2023, compared on 2024, refitted on 2023–2024 and tested once on 2025 (10% random sample: 1.37 million training flights, 688,000 test flights).

| 2025 test | Model | Baseline (same probability for every flight) |
|---|---|---|
| ROC AUC (ranking; 0.5 = coin flip) | **0.639** | 0.500 |
| PR AUC | 0.358 | 0.245 |
| Brier score (lower is better) | 0.177 | 0.185 |
| Riskiest vs safest tenth of flights | 43.1% vs 12.3% late | — |

- **5-fold cross-validation** on 2023–2024 (stratified random folds): AUC 0.663 ± 0.001, and the 7-predictor model beat every single-predictor model in all 5 folds. Kobi's independent run gives the same 0.663. On 5 consecutive time blocks the AUC is 0.639 ± 0.025, close to the 2025 test.
- **How an agent can use it:** compare the flights a customer is choosing between. The model's probability is most useful as a ranking (which option is safer) and as a warning (flights in the top risk band are late about 43% of the time). Its probabilities ran low in 2025, a worse year than the training years (24.5% late against 23.0%): by up to 4 points across the risk tenths, and by 6–9 points in October–December.

**What did not help:** airport busyness, the route's past late rate, and 20 interactions between predictors each added at most 0.002 to the AUC, and some made it worse on the next year. A more flexible method (gradient-boosted trees) scored only 0.004 higher. The limit is the information in a schedule, not the method.

## Recommendations

For travel agents and their customers, in order of impact:

1. **Book the earliest flight that works.** Morning departures (before 9 am) are late about half as often as evening ones. This matters most before a tight connection, a cruise departure, an event or a business meeting.
2. **Avoid the last connection of the day.** An evening flight is both more likely to be late and has no later flight to rebook onto if it is cancelled.
3. **Allow longer connections in summer and in January,** and at the airports with the highest late rates (Fort Lauderdale, Miami, Baltimore, Charlotte, Dallas/Fort Worth, Orlando). Prefer a connection through a lower-delay hub (Minneapolis, Salt Lake City) when the fares are similar.
4. **Factor in the airline.** When fares and times are similar, Republic, Endeavor and Delta flights were late least often; Hawaiian, Frontier and JetBlue most often.
5. **Prefer Tuesday and Wednesday travel** when the dates are flexible; Thursday, Friday and Sunday evenings are the riskiest slots of the week.
6. **Pad short hops in a tight itinerary.** Short flights (under an hour) miss their schedule by a few minutes more often than any other length; when one feeds a connection, leave extra time.
7. **Show the risk band at booking.** Use the model to label each option Low / Medium / High risk (dashboard page 5), and warn customers on High-risk itineraries with tight plans.

## What to Monitor

- Refit the model each year: delay levels shift (2025 was worse than 2023–2024), and the probabilities should be recalibrated to the latest year.
- Watch the routes and airports in the tables above each season, and add the latest month of BTS data as it is published.
- Treat one-off events separately: the July 19–23, 2024 IT outage caused 10,485 cancellations, 57% of all July 2024 cancellations (Delta alone 5,737). Without it, July's cancellation rate would be 2.0% instead of 2.7%.

## Limitations

- The model sees only the schedule. Weather, air-traffic restrictions, crew problems and the day's knock-on delays cause most lateness and are not known at booking.
- Results come from a 10% random sample of flights (1.37 million training flights); estimates at this size are stable, and a run on every flight confirmed the model choice (AUC 0.648 on all 2024 flights).
- Airports with fewer than 1,000 flights share one group in the model, so their own risk is not estimated.
- Delay causes are recorded only for flights 15+ minutes late, so cause shares describe those flights.
