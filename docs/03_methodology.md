# Methodology

**Owner:** Kobi (cleaning) and Nadav (modeling)

How the data was cleaned, analyzed, and modeled, in enough detail to replicate. Every step runs from the repo root with the commands in the README.

## Definitions

- **Late arrival (response, `LateArrival`):** 1 if the flight arrived late, else 0, where late depends on the scheduled flight time (`CRSElapsedTime`):
  - under 3 hours: late if it arrived **15+ minutes** late (the U.S. DOT / BTS on-time standard);
  - 3 hours or more: late if it arrived **7.7%+ of its scheduled flight time** late, never less than 15 minutes (e.g. 23 minutes on a 5-hour flight).
  - Why: IATA counts flights under 3 hours as short-haul, and longer flights can make up delay in the air, so a fixed 15 minutes is a smaller share of a long trip. 7.7% equals 15 minutes at 195 minutes. The rule changes the outcome for 0.7% of flights (all of them 3+ hours). Settings in `src/config.py`, code in `src/features/build_features.py`.
  - `ArrDelay` builds the response only and is never a predictor. BTS's own 15-minute flag `ArrDel15` is kept for comparison.
- **Flights with an arrival result:** neither cancelled nor diverted. Only these have a response; cancelled and diverted flights stay in the clean table for the dashboard's cancellation and diversion rates.
- **Time-based split:** fit on 2023, check on 2024; final model fitted on 2023–2024 and tested once on 2025.

## Data cleaning

Pipeline: `src/data/load.py` → `src/data/clean.py`. Row counts for every step are in [data_validation_report.md](data_validation_report.md).

1. **Import:** each of the 36 monthly zips is read directly (raw files are never changed). We keep 33 of the 110 columns and give every month the same fixed data types. The import stops with an error if any month has different columns or types, so all three years have identical variables.
2. **Completeness:** the number of imported rows for each month must equal the number of rows in that month's raw CSV.
3. **Dates:** `FlightDate` is rebuilt from `Year`, `Month`, `DayofMonth` and checked against the raw text; `DayOfWeek` is checked against the calendar.
4. **Duplicates:** exact duplicate rows are removed.
5. **Status labels:** `FlightStatus` (Completed / Cancelled / Diverted) and a readable `CancellationReason` are added for the dashboard.
6. **Missing values:** left as BTS provides them. They are expected (actual times are missing for cancelled flights; delay-cause minutes exist only for flights 15+ minutes late). Model rows with a missing predictor are dropped and counted.

## Descriptive analysis (EDA)

`notebooks/03_eda.ipynb`, on 2023–2024 only (2025 is the test year, so it is not looked at when choosing predictors). It shows the late rate by every candidate predictor, the hour × weekday pattern, the worst routes and airports, the distance–flight time correlation, and new candidates. Each candidate is ranked by:

- **spread:** late rate of the worst group minus the best group (groups with 1,000+ flights);
- **Cramér's V:** strength of the link with being late (0 = none, 1 = decides it), from a chi-square test. With millions of flights almost every p-value is near 0, so p alone cannot choose predictors.

Results: `reports/tables/eda/predictor_evidence.csv`, charts in `reports/figures/03_*.png`. Delay causes (which causes the airline controls) are in `notebooks/04_delay_causes.ipynb`.

## Predictors

Only information known when a flight is booked. Code: `src/features/build_features.py`; tests: `tests/test_features.py`.

| Predictor | How it is built | Why it is in the model (EDA, 2023–2024) |
|---|---|---|
| `Reporting_Airline`, `Origin`, `Dest`, `Month`, `DayOfWeek` | Taken directly from BTS | Clear late-rate differences between groups |
| `DepHour` | Hour of scheduled departure `CRSDepTime` (hhmm // 100; 2400 → 0) | The strongest link with being late (Cramér's V 0.167): 8.7% late at 5:00, 29.4% at 20:00 |
| `FlightLength` | `CRSElapsedTime` in bands: <1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+ | The late rate is flat to about 3 hours and then falls, which a single straight-line term misses |

Left out: `Distance` (correlation 0.98 with scheduled flight time, a near-duplicate; two near-duplicates make coefficients unstable), `ArrHour` (carries the same information as departure hour), `IsWeekend` (contained in `DayOfWeek`), holidays (weak, and holiday periods were slightly *less* late).

**Leakage precautions:** actual times, actual delay minutes, `DepDel15`, cancellation/diversion fields, and delay-cause minutes are listed in `LEAKAGE_COLUMNS` (`src/config.py`). Building the model tables fails if any of them is present, and a test checks this too.

## Modeling

All steps run with `python -m src.models.run`; the group notebook `notebooks/06_modeling.ipynb` runs the same code and shows the results.

- **Model:** binary logistic regression by plain maximum likelihood (no penalty), fitted with Newton's method on a sparse design matrix (`src/models/logit.py`). Standard errors come from the inverse information matrix; a test confirms coefficients, standard errors and p-values match `statsmodels`.
- **Encoding:** each qualitative predictor becomes 0/1 dummies with its most common category as the reference. Categories with fewer than 1,000 fitting flights share one "infrequent" dummy, which also scores categories first seen in later years.
- **Step 1, models 1–8:** one regression per predictor (models 1–7), then all 7 combined (model 8). Fit on 2023, AUC and Brier score on 2024. Output: coefficients, standard errors, z, p-values, 95% confidence intervals, odds ratios, log-likelihood, likelihood-ratio test, McFadden R², AIC, BIC.
- **Step 2, extra candidates:** airport busyness (flights scheduled to leave the same airport in the same hour of the same day) and the route's past late rate (target-encoded: learned from the fitting flights only, smoothed toward the average for small routes, cross-fitted so a flight's own outcome never feeds its own value). Each is added to model 8 on its own; it joins only if the likelihood-ratio test is significant **and** the 2024 AUC rises by at least 0.002.
- **Step 3, comparison model:** gradient-boosted trees (scikit-learn `HistGradientBoostingClassifier`) on the same predictors. Trees learn curves and interactions by themselves, so a small gap means the logistic regression is not leaving much on the table.
- **Step 4, final model:** refitted on 2023–2024 and tested once on 2025. The "high-risk" threshold is the one that maximizes F1 on 2024.
- **Baseline:** every flight gets the training late rate (AUC 0.5).

## Evaluation

- **ROC AUC** (main measure): how well the model ranks late flights above on-time ones; 0.5 = coin flip. This is what a travel agent needs when comparing flights.
- **PR AUC, precision, recall, F1** at the threshold, and the confusion matrix.
- **Brier score and log loss:** accuracy of the probabilities (lower is better), compared with the baseline.
- **Calibration:** flights split into tenths by predicted risk; each tenth's average prediction against its actual late rate.
- **Error analysis:** actual vs predicted late rate and AUC within each airline, month, weekday, departure hour and flight length.

## Limitations

- The schedule cannot see the day's weather, air-traffic restrictions, crew problems or a late incoming aircraft, which cause most delays. This caps the AUC (the tree model scores only slightly higher), so the model ranks risk; it does not predict individual flights with certainty.
- The probabilities depend on the year's overall delay level: 2025 was a worse year (21.6% late vs 19.9% in training), so the 2025 predictions run 1–3 points low.
- The current results use a 10% random sample of flights (1.37 million in training); estimates at that size are stable, but the full run is the final reference.
- Small airports share one "infrequent" group, so their individual risk is not estimated.
- Delay-cause minutes are only recorded for flights 15+ minutes late, so cause shares describe late flights only.
