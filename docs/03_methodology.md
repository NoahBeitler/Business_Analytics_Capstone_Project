# Methodology

**Owner:** Kobi (cleaning) and Nadav (modeling)

How the data was cleaned, analyzed, and modeled. Detailed enough to replicate.

## Definitions

- **Late arrival (response):** `ArrDel15` = 1 if the flight arrived 15 or more minutes after its scheduled arrival time (BTS standard), otherwise 0.
- **Completed flight:** neither cancelled nor diverted. Only completed flights have an `ArrDel15` value.
- **Cancelled / diverted flights** have no normal arrival, so they have no response. They stay in the clean table for the dashboard's cancellation and diversion rates and are **excluded from model training and testing**.
- **Time-based split:** train on all completed flights from 2023–2024, test on all completed flights from 2025.

## Data Cleaning

Pipeline: `src/data/load.py` → `src/data/clean.py`. Row counts for every step are in [data_validation_report.md](data_validation_report.md).

1. **Import:** each of the 36 monthly zips is read directly (raw files are never changed). We keep 33 of the 110 columns and give every month the same fixed data types. The import stops with an error if any month has different columns or types, so all three years are guaranteed to have identical variables.
2. **Completeness:** the number of imported rows for each month must equal the number of rows in that month's raw CSV.
3. **Dates:** `FlightDate` is rebuilt as a real date from `Year`, `Month`, `DayofMonth` and checked against the raw text; `DayOfWeek` is checked against the calendar.
4. **Duplicates:** exact duplicate rows are removed.
5. **Status labels:** `FlightStatus` (Completed / Cancelled / Diverted) and readable `CancellationReason` are added for the dashboard.
6. **Missing values:** left as BTS provides them. They are expected (actual times are missing for cancelled flights; delay-cause minutes exist only for flights 15+ minutes late). Model rows with a missing predictor are dropped and counted.

## Feature Engineering

Only information known **before departure** (when the schedule is made) is used. Code: `src/features/build_features.py`. Tests: `tests/test_features.py`.

| Predictor | How it is built |
|-----------|-----------------|
| `Reporting_Airline`, `Origin`, `Dest`, `Month`, `DayOfWeek`, `Distance`, `CRSElapsedTime` | Taken directly from BTS |
| `DepHour` | Hour of scheduled departure `CRSDepTime` (hhmm // 100; 2400 → 0) |
| `ArrHour` | Hour of scheduled arrival `CRSArrTime` (hhmm // 100; 2400 → 0) |
| `IsWeekend` | 1 if `DayOfWeek` is 6 or 7 |
| `Route` | `Origin` + "-" + `Dest` |

**Leakage precautions:** actual times, actual delay minutes, `DepDel15`, cancellation/diversion fields, and delay-cause minutes are listed in `LEAKAGE_COLUMNS` (`src/config.py`). Building the model tables fails if any of them is present, and a unit test checks this too.

**Planned for the modeling step:** one-hot encode the categorical predictors and scale `Distance` and `CRSElapsedTime`, fitted on the 2023–2024 training data only. Rare categories, and categories that first appear in 2025, go into an "Other" group.

## Descriptive Analysis

_TBD_

## Cascade Analysis

_TBD_

## Modeling

_TBD_

## Evaluation

_TBD_

## Limitations

_TBD_

## TODO

- [x] Define 'delayed' (ArrDel15: arrival 15+ min late) and how cancelled/diverted flights are treated.
- [x] List every cleaning rule with rows affected (rows affected: docs/data_validation_report.md).
- [x] Describe each feature and leakage precautions.
- [ ] Add why each feature was chosen (link to EDA results).
- [ ] Describe KPI formulas (delay rate, average delay, cancellation rate).
- [ ] Describe the cascade analysis approach (aircraft rotations via Tail_Number).
- [ ] Describe models, time-based split, hyperparameters, and baselines.
- [ ] Describe evaluation metrics and why (AUC, calibration).
- [ ] List limitations and assumptions.
