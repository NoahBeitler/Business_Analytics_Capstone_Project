# Project Proposal

**Owner:** Nadav

## Business Question

Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

Late flights cost travelers missed connections, missed meetings and events, and extra hotel nights. An agency that can tell its customers which flights carry more risk gives better advice and fewer disrupted trips.

## Client

A U.S. travel agency that books flights for its customers. Its agents compare flights for customers and decide which ones to recommend. (Changed on 2026-11-11 from an airline's scheduling department, by team decision.)

## Data Source

U.S. Bureau of Transportation Statistics (BTS), Reporting Carrier On-Time Performance: https://www.transtats.bts.gov/ONTIME/. One record per domestic flight by every reporting U.S. airline: schedule, actual times, delays, cancellations, diversions, and delay causes. Public, free, and updated monthly.

## Scope

- January 2023 – December 2025 (36 months), all reporting airlines and airports: 20,928,579 flights.
- Model: flights with an arrival result (cancelled and diverted flights have none). Fit and compare on 2023–2024, test once on 2025.

## Deliverables

- A dashboard website: delay rates by airline, airport, route, time of day, day of week and month; cancellations; delay causes; and a page that estimates a flight's risk of arriving late.
- A logistic regression for the probability that a flight arrives late, with coefficients explained as odds ratios.
- Written report with code appendix, final presentation, and technical Q&A appendix.

## Success Criteria

- The model ranks flights by risk better than a baseline (ROC AUC above 0.5 on 2025, a year it never saw) and its probabilities are better than the baseline's (lower Brier score).
- Every predictor in the model is justified by the data (EDA) and explained in plain language.
- A travel agent can use the dashboard to compare flights and see which airlines, airports, times and months to prefer or avoid.

## Risks

| Risk | How we handle it |
|---|---|
| Data size (about 20 million rows) | Parquet files, only the needed columns, a random sample when memory is short |
| Data leakage | Only information known before the flight (the schedule, and the day's weather from a forecast); a check stops the build if after-the-fact columns (such as BTS's `WeatherDelay`) are present |
| Weather and the day's events are not in the BTS data | Daily weather at every airport added from the Open-Meteo archive (Dec 2026); air traffic and the day's knock-on delays remain a limitation, so the model ranks risk rather than predicting individual flights |
| Scope creep | Core dashboard and model first; optional work (cascade analysis) dropped |
