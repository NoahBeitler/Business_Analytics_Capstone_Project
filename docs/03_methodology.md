# Methodology

**Owner:** Kobi (cleaning) and Nadav (modeling)

How the data was cleaned, analyzed, and modeled, in enough detail to replicate. Every step runs from the repo root with the commands in the README.

## Definitions

- **Late arrival (response, `LateArrival`):** 1 if the flight arrived late, else 0 (since Nov 23, 2026):
  - **Late if it arrived 15+ minutes late, OR 10%+ of its scheduled flight time late** (Kobi's definition). Either bar is enough, so the lower one counts: 6 minutes on a 1-hour flight, 12 on a 2-hour flight, and 15 minutes from 2.5 hours on.
  - Why: on a short hop a few minutes is a large share of the trip, so short flights are held to a proportional bar; no flight needs more than BTS's 15-minute standard to count as late. Kobi's 5-fold comparison (`reports/tables/five_fold_auc_summary.csv`) shows the model results are about the same under this rule, a fixed 15 minutes, and the Nov 18 rule. The rule is tested in `tests/test_models.py`. Settings in `src/config.py`, code in `src/features/build_features.py`.
  - Earlier rule (Nov 18–23): 10% of the scheduled time, at least 10 minutes, 45 minutes from 7 hours, chosen by `python -m src.models.late_rule_search`: every rule shape (a share of the scheduled time, an optional minimum, and fixed minutes from 7 hours) is tested on 2023–2024. A stricter rule always looks more predictable, because big delays follow clearer patterns, so each shape's share is solved to call exactly as many flights late as BTS's 15 minutes; the shapes then differ only in which flights count as late, and the one the schedule predicts best (AUC within flight-length bands, so flight length itself gets no credit) is recommended. Its values go into `src/config.py`.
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

Seven predictors from the schedule, known when a flight is booked, and six weather predictors, known from the forecast shortly before the flight (added Dec 8, 2026). Code: `src/features/build_features.py`; tests: `tests/test_features.py`, `tests/test_models.py`.

| Predictor | How it is built | Why it is in the model (EDA, 2023–2024) |
|---|---|---|
| `Reporting_Airline`, `Origin`, `Dest`, `Month`, `DayOfWeek` | Taken directly from BTS | Clear late-rate differences between groups |
| `DepHour` | Hour of scheduled departure `CRSDepTime` (hhmm // 100; 2400 → 0) | The strongest link with being late (Cramér's V 0.172): 10.2% late at 5:00, 33.0% at 20:00 |
| `FlightLength` | `CRSElapsedTime` in bands: <1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+ | Its link with being late is not a straight line, so it enters as bands |
| `OriginRain`, `DestRain` | Precipitation that day at the departure / arrival airport: none (<0.1 mm), light (<2.5), moderate (<10), heavy (<25), very heavy (25+) | Weather causes delays the schedule cannot see; tested with and without it (`src/models/weather_test.py`) |
| `OriginSnow`, `DestSnow` | Snowfall that day: none, some (<2 cm), heavy (2+ cm) | As above |
| `OriginGusts`, `DestGusts` | Strongest wind gust that day: calm (<40 km/h), windy (40–60), very windy (60+) | As above |

**Weather data.** Daily weather at each airport's coordinates (`data/reference/airports.csv`) from Open-Meteo's historical weather archive (ERA5 reanalysis, free, CC BY 4.0), downloaded by `python -m src.data.weather` into `data/reference/weather_daily.csv` and joined on the airport and `FlightDate` (local day). The free archive allows about 128 airports a day, so it was downloaded busiest airports first over two days (all 362 airports now have weather); an airport without weather data would count as a fair day (no rain, no snow, calm), and its own airport coefficient carries its average delay. (A separate "unknown" level was tried first, but it duplicates the airport dummies of those airports, so the regression cannot separate them and their coefficients become unstable.) Thunderstorms were tried too, but the archive's daily weather code never marks one, so there is no storm predictor.

**What the weather predictors mean for use.** They are the weather that really happened, which is like a perfect forecast, so the gain they show is a best case. The model is therefore for checking a flight close to departure, when the forecast is known; weeks ahead, the agent leaves the weather blank and the model uses the typical weather for that route and month (the chance averaged over every past day of that month at both airports).

Left out: `Distance` (correlation 0.98 with scheduled flight time, a near-duplicate; two near-duplicates make coefficients unstable), `ArrHour` (carries the same information as departure hour), `IsWeekend` (contained in `DayOfWeek`), holidays (weak, and holiday periods were slightly *less* late).

**Leakage precautions:** actual times, actual delay minutes, `DepDel15`, cancellation/diversion fields, and delay-cause minutes (including BTS's `WeatherDelay`, which is filled in after the flight; the weather predictors come from a separate weather archive instead) are listed in `LEAKAGE_COLUMNS` (`src/config.py`). Building the model tables fails if any of them is present, and a test checks this too.

## Modeling

All steps run with `python -m src.models.explore`, `python -m src.models.subset_search`, `python -m src.models.run`, `python -m src.models.weather_test` and `python -m src.models.confusion`; the group notebook `notebooks/06_modeling.ipynb` runs the same code and shows the results.

- **Model:** binary logistic regression by plain maximum likelihood (no penalty), fitted with Newton's method on a sparse design matrix (`src/models/logit.py`). Standard errors come from the inverse information matrix; a test confirms coefficients, standard errors and p-values match `statsmodels`.
- **Encoding:** each qualitative predictor becomes 0/1 dummies with its most common category as the reference. Categories with fewer than 1,000 fitting flights share one "infrequent" dummy, which also scores categories first seen in later years.
- **5-fold cross-validation** (`python -m src.models.cross_validation`; not `cross_validate.py`, which is Kobi's separate check of models 1–14 under three late-arrival definitions): models 1–14 are each fitted 5 times on 2023–2024, each time on 4/5 of the flights and scored on the remaining 1/5, so every flight is validated once; reported as the mean and standard deviation of the 5 validation AUCs and Brier scores. Two fold schemes: stratified random folds (the standard version) and 5 consecutive time blocks (each fold validated on a period the model did not see). 2025 is not used.
- **Step 1, models 1–14:** one regression per predictor (models 1–13: the 7 schedule predictors, then the 6 weather predictors), then all 13 combined (model 14). Fit on 2023, AUC and Brier score on 2024. Output: coefficients, standard errors, z, p-values, 95% confidence intervals, odds ratios, log-likelihood, likelihood-ratio test, McFadden R², AIC, BIC.
- **Subsets (`src/models/subset_search.py`):** a model for every subset of 8 blocks, the 7 schedule predictors and the 6 weather predictors as one "Weather" block (255 subsets; the 13 predictors one by one would be 8,191), fit on 2023 and checked on 2024 on a 10% sample. For each size the best subset shows how few blocks do most of the work; for each block, the average AUC gain when it is added to the same subset without it (127 pairs each). The leaders (best subset of each size from 3 up, and the most compact subset within 0.005 AUC of the best) are refitted on a separate 50% sample of 2023 flights and scored on 50% of 2024 flights to confirm (every flight with 13 predictors needs more than 8 GB of memory).
- **Associations (`src/models/explore.py`):** Cramér's V between every pair of predictors plays the role of a correlation matrix for qualitative variables (high values mean overlapping information).
- **Step 2, extra terms:** airport busyness (flights scheduled to leave the same airport in the same hour of the same day), the route's past late rate (target-encoded: learned from the fitting flights only, smoothed toward the average for small routes, cross-fitted so a flight's own outcome never feeds its own value), and the 20 interactions between pairs of schedule predictors (one 0/1 column per combination with 1,000+ fitting flights). Each is screened on its own against the combined model; then, best first, each is added to the growing model and kept only if the likelihood-ratio test is significant **and** the 2024 AUC still rises by at least 0.002.
- **Step 3, comparison model:** gradient-boosted trees (scikit-learn `HistGradientBoostingClassifier`) on the same predictors. Trees learn curves and interactions by themselves, so a small gap means the logistic regression is not leaving much on the table.
- **With vs without weather (`src/models/weather_test.py`):** the 7 schedule predictors alone and with the 6 weather predictors, on the same flights, fit 2023 and scored on 2024: AUC, Brier score, precision and recall when the riskiest 20% are flagged, and a likelihood-ratio test. Note on the 0.639 quoted elsewhere (README, final report, white paper): that is the schedule-only variant scored on the same 2025 test set as the final model's 0.675. The committed comparison file `models/weather_test/comparison.csv` covers only the fit-2023 / score-2024 comparison (AUC 0.645 without weather, 0.676 with weather) and does not itself contain a 2025 schedule-only row, so 0.639 cannot be read off that file; no separate committed 2025 schedule-only output file is in the repo.
- **Step 4, final model:** refitted on 2023–2024 and tested once on 2025. The "high-risk" cut-off is the one that maximizes **F0.5** on 2024 (team vote, Dec 8, 2026): F0.5 counts precision (a warning that is right) twice as much as recall, because telling a customer a flight will be late when it arrives on time is the worst mistake. Before, it was the best F1. `python -m src.models.confusion` shows the confusion matrix at this and other cut-offs (best F1, riskiest 10/20/30/50%), chosen on 2024 and tested once on 2025.
- **Baseline:** every flight gets the training late rate (AUC 0.5).

## Evaluation

- **ROC AUC** (main measure): how well the model ranks late flights above on-time ones; 0.5 = coin flip. This is what a travel agent needs when comparing flights.
- **PR AUC, precision, recall, F1** at the threshold, and the confusion matrix.
- **Brier score and log loss:** accuracy of the probabilities (lower is better), compared with the baseline.
- **Calibration:** flights split into tenths by predicted risk; each tenth's average prediction against its actual late rate.
- **Error analysis:** actual vs predicted late rate and AUC within each airline, month, weekday, departure hour and flight length.

## Limitations

- The weather predictors are the weather that really happened at each airport that day, which is like a perfect forecast; a real forecast is less accurate, so the gain from weather (2024 AUC 0.645 → 0.676) is a best case. Weeks ahead, at booking, the weather is not known, and the model averages over the typical weather for that route and month.
- Weather is daily, not hourly: a storm in the evening counts for the morning flights too.
- Air-traffic restrictions, crew problems and a late incoming aircraft cause many delays and are not in the predictors. The tree model scores only slightly higher (0.681 vs 0.676 on 2024), so the model ranks risk; it does not predict individual flights with certainty.
- The probabilities depend on the year's overall delay level: 2025 was a worse year (24.5% late vs 23.0% in training), so the 2025 predictions run up to 3 points low across the risk tenths (5–8 points in October–December).
- The results use a 10% random sample of flights (1.37 million in training); estimates at that size are stable, and the leading subsets were confirmed on a separate 50% sample.
- Small airports share one "infrequent" group, so their individual risk is not estimated.
- Delay-cause minutes are only recorded for flights 15+ minutes late, so cause shares describe late flights only.
