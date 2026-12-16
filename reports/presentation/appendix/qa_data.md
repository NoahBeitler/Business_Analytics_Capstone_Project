# Technical Q&A Appendix: Data and Cleaning

**Owner:** Kobi · **Draft:** 2026-12-16 · Numbers from `docs/data_validation_report.md` (BTS Reporting Carrier On-Time Performance, January 2023 – December 2025) and the final model (13 predictors with weather, 10% sample, tested on 2025).

Likely questions about the data and the cleaning rules, each with a short answer to say out loud, the detail behind it, and where to find the evidence. The audit behind these answers is shown step by step in `notebooks/02_cleaning.ipynb`.

---

## Source and scope

### 1. Where does the data come from, and what is one row?

**Short answer:** The U.S. Bureau of Transportation Statistics (BTS) Reporting Carrier On-Time Performance data, January 2023 to December 2025 — all 36 monthly files, all reporting carriers, 20,928,579 flights. One row is one reported flight.

**Detail:** Each row carries the airline, origin and destination airports, scheduled and actual departure and arrival times, distance and scheduled elapsed time, cancellation or diversion status, and — only for flights that arrived 15 or more minutes late — BTS's delay-cause minutes. The raw monthly ZIPs (about 1 GB) are not stored in GitHub; `src/data/download_bts.py` downloads them, `src/data/load.py` reads each month directly from its ZIP and keeps 33 of the 110 raw columns (the 109 BTS variables plus one empty trailing column) with the same fixed data types every month. Daily weather at both airports (rain, snow, wind gusts, from the Open-Meteo historical archive) is joined on airport and date for the 6 weather predictors.

**Evidence:** `src/config.py` (kept columns), `src/data/load.py`, `docs/02_data_dictionary.md`, `docs/data_validation_report.md` section 1.

### 2. Why 2023–2025? Why not more years, or fewer?

**Short answer:** Three full recent years give us two years to learn from and a full future year to test on, under one consistent reporting system — 20.9 million flights is already far more than the model needs.

**Detail:** The design needs a genuine future test: fit on 2023, compare choices on 2024, refit on 2023–2024, and test once on 2025. One year would not allow that; going further back would add older schedules, airlines that no longer report (2025 already has 14 reporting airlines vs 15 in 2023–2024), and pre-2023 travel patterns that say less about a flight a customer books now. Consistency checks support the window: the same raw columns in all 36 months, similar flight counts each year (6.85M, 7.08M, 7.00M), and January 2025 matching our data dictionary exactly.

**Evidence:** `docs/data_validation_report.md` sections 1, 7 and 9; `docs/TODO.md` (agreed rules).

### 3. How do you know the import did not lose or corrupt flights?

**Short answer:** We checked rather than assumed: all 36 months present, identical raw columns every month, and the imported row count matched the raw CSV row count in every single month.

**Detail:** 6,847,899 flights in 2023, 7,079,061 in 2024, 7,001,619 in 2025, total 20,928,579 imported = 20,928,579 raw. Every month was loaded with the same fixed data types, so the three years have identical variables. As an independent cross-check, January 2025 in the pipeline matches the data dictionary exactly: 539,747 records, 17,478 missing `ArrDel15`, 14 airlines, 329 origin airports, and the same minima/maxima for scheduled elapsed time and distance.

**Evidence:** `docs/data_validation_report.md` sections 1 and 9; `src/data/validate.py`; `notebooks/02_cleaning.ipynb`.

### 4. What exactly counts as "late"?

**Short answer:** A flight is late if it arrives 15 or more minutes late, or 10% or more of its scheduled flight time late — whichever bar is lower. That was my definition, adopted by the team on Nov 23.

**Detail:** For a 1-hour flight the bar is 6 minutes; for 2 hours, 12 minutes; from 2.5 hours on, the bar is BTS's standard 15 minutes. The idea: on a short hop a few minutes is a large share of the trip, so short flights are held to a proportional bar, but no flight needs more than the industry-standard 15 minutes to count as late. The outcome is built as `LateArrival` in `src/features/build_features.py` from `ArrDelay` and `CRSElapsedTime`; BTS's own `ArrDel15` flag is kept for comparison and data checks, and validation confirmed `ArrDel15 = 1` exactly when `ArrDelay >= 15`, with zero disagreements. Note the delay-cause analysis still uses the 15-minute rule, because BTS only records causes for those flights.

**Evidence:** `src/config.py` (`DELAY_THRESHOLD_MIN`, `LATE_SHARE`), `src/features/build_features.py` (`late_threshold`, `add_target`), `docs/data_validation_report.md` section 4.

## Cleaning rules

### 5. Cleaning removed zero flights. Did you actually clean anything?

**Short answer:** Yes — cleaning standardized the records instead of discarding them. 20,928,579 flights enter and the same number leave; the only exclusion in the whole pipeline is at the model-table stage, for a stated reason.

**Detail:** The six rules in `src/data/clean.py`: (1) airline/airport/city/state text codes become categories so labels match across years; (2) `FlightDate` is rebuilt as a real date from Year/Month/DayofMonth; (3) exact duplicates are removed — there were none; (4) cancelled and diverted flights are kept and labelled in `FlightStatus`; (5) cancellation codes A/B/C/D become readable reasons; (6) scheduled, pre-departure predictors are added (`DepHour`, `ArrHour`, `IsWeekend`, `Route`, `FlightLength`). Deleting rows to look busy would have thrown away real flights and hidden disruption. The notebook shows the before/after count for every rule, and each rule's check was run over all 20.9 million rows, not a sample.

**Evidence:** `src/data/clean.py`, `notebooks/02_cleaning.ipynb`, `docs/data_validation_report.md` sections 2, 5 and 6.

### 6. Why keep cancelled and diverted flights? Aren't they just missing data?

**Short answer:** They are the disruption a traveler most wants to avoid, so the dashboard reports them; they leave only the model tables, because a flight that never arrived has no late/not-late outcome to learn from.

**Detail:** 287,134 cancelled and 53,309 diverted flights stay in `flights_clean.parquet`, labelled by `FlightStatus`, with cancellation reasons translated (A = Carrier, B = Weather, C = National Air System, D = Security). At the model-table stage, flights with no arrival result are excluded — 340,445 in total (the cancelled and diverted flights plus 2 completed flights with no arrival recorded, which we treat as BTS reporting errors) — leaving 20,588,134 flights for modelling. Cancellations are never counted as "not late"; late-arrival risk and cancellation risk are reported as two different things.

**Evidence:** `src/data/clean.py` rule 4, `src/features/build_features.py` (`make_model_table`), `docs/data_validation_report.md` section 4.

### 7. There is a lot of missing data. Why didn't you impute it?

**Short answer:** Most missingness here is structural, not dirty data — the value does not exist, so inventing one would be fabrication.

**Detail:** `ArrDelay`/`ArrDel15` are missing for 340,445 flights (1.63%) because cancelled and diverted flights have no normal arrival. `CancellationCode` is filled only for cancelled flights (missing for 98.63%, by design). Delay-cause minutes are missing for about 79% of flights because BTS records them only for arrivals 15+ minutes late — so they are dashboard-only, never predictors. `Tail_Number` is missing for 48,139 flights (mostly cancelled) and is not a predictor. The only near-empty predictor-relevant column is `CRSElapsedTime` with 8 raw blanks, none of them on completed flights, so no model row is lost to it; a model row missing a predictor would be dropped at the model-table stage rather than imputed.

**Evidence:** `docs/data_validation_report.md` section 3, `notebooks/02_cleaning.ipynb` section 3.

### 8. How did you prevent data leakage from the data side?

**Short answer:** Anything known only after the flight is on a leakage list in `src/config.py`, and building the model tables fails if any of those columns is present.

**Detail:** The 14 leakage columns are the actual times and delays (`DepTime`, `DepDelay`, `DepDel15`, `ArrTime`, `ArrDelay`, `ActualElapsedTime`), the outcome-side status fields (`Cancelled`, `CancellationCode`, `Diverted`), and the five delay-cause minute columns. They can describe the past on the dashboard but a traveler choosing a flight does not know them. `ArrDelay` is used only to build the `LateArrival` outcome, never as a predictor, and `make_model_table` asserts that no leakage column survives into the model tables. BTS's `WeatherDelay` is likewise never used; the weather predictors come from the Open-Meteo archive instead. Predictors were also chosen using 2023–2024 data only, so 2025 could not influence the choice.

**Evidence:** `src/config.py` (`LEAKAGE_COLUMNS`), `src/features/build_features.py` (`make_model_table`), `docs/data_validation_report.md` summary table.

### 9. Were there duplicates?

**Short answer:** No — zero exact duplicate rows in the imported data, and zero flights sharing the same date, airline, flight number, origin, destination and scheduled departure after cleaning.

**Detail:** `clean.py` still runs the exact-duplicate removal as a rule (and logs how many it removed), so the guarantee holds if the data are ever rebuilt; on the current data it removed 0. The key-based check is the stronger statement: even near-duplicates that differ in some other column would have shown up as repeated flight keys, and there are none.

**Evidence:** `src/data/clean.py` rule 3, `docs/data_validation_report.md` section 5.

### 10. Why rebuild FlightDate? Was the raw date wrong?

**Short answer:** The raw date was never wrong — validation found zero mismatches — rebuilding it as a real date from Year/Month/DayofMonth just guarantees one consistent type for joins and sorting.

**Detail:** The raw `FlightDate` text agreed with Year/Month/DayofMonth for every one of the 20.9 million rows, and `DayOfWeek` matched the calendar date with zero mismatches. Rebuilding means the weather join (on airport and `FlightDate`) and the year split never depend on parsing text the same way in two places. If a future BTS file did contain a bad date, the mismatch check in validation would catch it instead of silently propagating.

**Evidence:** `src/data/clean.py` rule 2, `docs/data_validation_report.md` section 2.

### 11. What is the 2400 time thing?

**Short answer:** Five scheduled times in 20.9 million are written as 2400 — midnight at the end of the day — and we map them to hour 0 so `DepHour`/`ArrHour` stay within 0–23.

**Detail:** Scheduled times are hhmm integers, so the hour is `hhmm // 100`; without the special case, 2400 would produce hour 24, a category that does not exist for any other flight and would break the hour predictor. Validation checked that both generated hours are correct and within 0–23 over all rows, that `IsWeekend` matches `DayOfWeek` (Saturday = 6, Sunday = 7; weekend share 27.7%), and that `Route` equals Origin-Dest (7,548 distinct routes).

**Evidence:** `src/features/build_features.py` (`add_predictors`), `src/utils.py` (`hhmm_to_hour`), `docs/data_validation_report.md` section 6.

### 12. How is the weather joined, and what happens when weather is missing?

**Short answer:** Daily rain, snow and wind gusts at each airport are joined on airport and date, turned into bands, and a missing airport-day counts as a fair day.

**Detail:** The 6 weather predictors are `OriginRain`, `OriginSnow`, `OriginGusts`, `DestRain`, `DestSnow`, `DestGusts`, banded in `src/config.py` (for example rain: none / light / moderate / heavy / very heavy). Weather covers all 362 airports. If an airport-day has no weather record, it gets the fair-day band (none / none / calm) rather than an "unknown" category: an unknown level would duplicate the airport dummy for airports without weather data, so the regression could not separate the two — the airport's own coefficient carries its average instead. The honest caveat: training used the weather that actually happened, which is like a perfect forecast, so the weather gain (2024 AUC 0.645 → 0.676) is an upper bound; the tool is for checking a flight shortly before departure, when the forecast is good.

**Evidence:** `src/config.py` (`WEATHER_PREDICTORS`, `WEATHER_BANDS`), `src/features/build_features.py` (`add_weather`), `src/data/weather.py`.

## Split, reproducibility, limitations

### 13. Why split train/test by year instead of randomly?

**Short answer:** Because the real use is predicting future flights, so the model is judged on a future year it never saw: train 2023–2024 (13,708,650 flights), test 2025 (6,879,484).

**Detail:** A random split would let the model learn from flights in the same months, weather systems and schedule periods as the test flights, and would flatter the score. The time split is the harder, honest test, and 2025 was tested once. It also surfaces real drift: the BTS 15-minute late rate rose from 20.7% in training to 22.3% in 2025, and 7 origin and 7 destination airports appear in 2025 that never appear in 2023–2024 (about 0.03% of test flights; they fall into the pooled infrequent category). The saved final run fits on a 10% sample of these tables and scores AUC 0.675 on 2025.

**Evidence:** `src/features/build_features.py` (`split_train_test`), `docs/data_validation_report.md` section 8.

### 14. How would someone reproduce the cleaning from a fresh clone?

**Short answer:** Install `requirements.txt`, then run the pipeline modules in order from the repo root and rerun the cleaning notebook; its audit table should match the regenerated validation report.

**Detail:** The commands are `python -m src.data.download_bts`, `python -m src.data.load`, `python -m src.data.clean`, `python -m src.features.build_features`, and `python -m src.data.validate`. The raw ZIPs are re-downloaded rather than stored in GitHub, and the interim/processed parquet files are rebuilt, never edited by hand. `notebooks/02_cleaning.ipynb` also runs without the data files: it shows the recorded counts from the validation report, clearly labelled, and recomputes from `flights_clean.parquet` when that file is present. If a future BTS revision changes a count, the notebook's recorded counts are updated from the regenerated report, never the other way round. One known staleness: the current validation report's model-column list predates the weather predictors and `LateArrival`, so validation should be rerun after a full rebuild — the cleaning counts themselves reconcile exactly.

**Evidence:** `notebooks/02_cleaning.ipynb` sections 5–6, `docs/data_validation_report.md`, `README.md`.

### 15. What are the data limitations you would warn a user about?

**Short answer:** The data describe reported U.S. domestic flights in 2023–2025; the model predicts late arrival only — not cancellation — and knows nothing about today: no live traffic, no incoming-aircraft status, and weather only as good as the forecast.

**Detail:** Only reporting carriers are in BTS data, so small/non-reporting operators are absent, and the airline mix shifts (15 reporting airlines in 2023–2024, 14 in 2025). Cancelled and diverted flights have no arrival outcome, so they are modelled separately on the dashboard, not in the late-arrival probability. Delay causes exist only for 15+-minute arrivals, so cause shares describe that subset, not all delay. Missing weather is treated as a fair day, which can understate risk at poorly covered airports. And schedules, fleets and airline behaviour after 2025 will drift away from the training years, which is why the time-based test — not a random split — is the number we quote.

**Evidence:** `docs/data_validation_report.md` sections 3, 4 and 7; `src/config.py` weather notes; `reports/final_report.ipynb` (Data and Data cleaning sections).
