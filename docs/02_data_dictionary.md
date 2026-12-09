# Data Dictionary

**Owner:** Nadav (with Kobi)

Fields used from the BTS Reporting Carrier On-Time Performance table, plus derived columns. Based on our January 2025 Data Dictionary ([`data_dictionary/Airline_Delay_Data_Dictionary.xlsx`](data_dictionary/Airline_Delay_Data_Dictionary.xlsx)), extended to all 36 months. Observed ranges, missing values, and row counts for the full data are in [data_validation_report.md](data_validation_report.md).

## Source

| Item | Value |
|------|-------|
| Publisher | U.S. Bureau of Transportation Statistics (BTS) |
| Table | Reporting Carrier On-Time Performance (1987-present) |
| Web page | https://www.transtats.bts.gov/ONTIME/ |
| Download URL pattern | `https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{YEAR}_{MONTH}.zip` |
| Period | January 2023 – December 2025 (36 monthly files), all reporting carriers |
| Downloaded | 2026-10-28 with `python -m src.data.download_bts` |
| Raw format | One zip per month with one CSV; saved unchanged as `data/raw/bts_ontime_YYYY_MM.zip` |
| Columns | 109 variables (as in our January 2025 dictionary). Software reports 110 because every CSV line, including the header, ends with an extra comma, which creates an empty unnamed 110th column. It is empty in all 36 files and is not loaded. |
| Download log | `data/raw/download_log.csv`: URL, file size, MD5 checksum, and row count per month (local only) |

## Model variables

| Variable | Role | Type | Description |
|----------|------|------|-------------|
| `LateArrival` | **Response** | Binary (0/1) | 1 if the flight arrived late: 15+ minutes late, or 10%+ of its scheduled flight time late (the lower bar counts: 10% on flights under 2.5 hours, 15 minutes from then on). Built from `ArrDelay` and `CRSElapsedTime`; missing for cancelled or diverted flights. See `src/config.py`. |
| `ArrDel15` | Comparison only | Binary (0/1) | BTS's own flag: 1 if the flight arrived 15+ minutes late. The response before Nov 11, 2026. |
| `LateThresholdMin` | Outcome detail | Minutes | The minutes of delay that make the flight late: 15, or 10% of the scheduled time if less. Never a predictor. |
| `Reporting_Airline` | Predictor | Categorical | BTS carrier code of the airline reporting the flight (e.g. AA, DL, WN). |
| `Origin` | Predictor | Categorical | Three-letter code of the departure airport (e.g. JFK). |
| `Dest` | Predictor | Categorical | Three-letter code of the destination airport (e.g. LAX). |
| `Month` | Predictor | Categorical (1–12) | Month of the flight. |
| `DayOfWeek` | Predictor | Categorical (1–7) | Day of the week, 1 = Monday … 7 = Sunday. |
| `Distance` | Not a predictor | Numeric (miles) | Distance between the two airports. Dropped: correlation 0.98 with `CRSElapsedTime`. |
| `CRSElapsedTime` | Builds `FlightLength` and the late bar | Numeric (minutes) | Scheduled flight duration, gate to gate. |
| `DepHour` | Predictor (generated) | Categorical (0–23) | Hour of the scheduled departure, from `CRSDepTime`. |
| `FlightLength` | Predictor (generated) | Categorical | Scheduled flight time band: <1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+. |
| `OriginRain`, `DestRain` | Predictor (weather) | Categorical | Precipitation that day at the departure / arrival airport: none (<0.1 mm), light (<2.5), moderate (<10), heavy (<25), very heavy (25+); a fair day (none / none / calm) if the airport has no weather data yet. From `data/reference/weather_daily.csv` (Open-Meteo archive). |
| `OriginSnow`, `DestSnow` | Predictor (weather) | Categorical | Snowfall that day: none, some (<2 cm), heavy (2+ cm). |
| `OriginGusts`, `DestGusts` | Predictor (weather) | Categorical | Strongest wind gust that day: calm (<40 km/h), windy (40–60), very windy (60+). |
| `ScheduledDepartures` | Candidate predictor (generated) | Numeric | Flights scheduled to leave the same airport in the same hour of the same day (cancelled flights included), i.e. airport busyness. |
| `ArrHour` | Analysis only (generated) | Categorical (0–23) | Hour of the scheduled arrival, from `CRSArrTime`. |
| `IsWeekend` | Analysis only (generated) | Binary (0/1) | 1 if the flight is on Saturday or Sunday. |
| `Route` | Candidate predictor (as its past late rate) + dashboard | Categorical | Origin and destination together, e.g. `JFK-LAX`. Direction matters (`LAX-JFK` is a different route). |

## Derived fields

| Field | Built from | Rule | Used for |
|-------|-----------|------|----------|
| `DepHour` | `CRSDepTime` (hhmm) | `CRSDepTime // 100`, with 2400 (midnight) → 0 | Model + dashboard |
| `ArrHour` | `CRSArrTime` (hhmm) | `CRSArrTime // 100`, with 2400 → 0 | Analysis + dashboard |
| `IsWeekend` | `DayOfWeek` | 1 if `DayOfWeek` ∈ {6, 7}, else 0 | Analysis + dashboard |
| `Route` | `Origin`, `Dest` | `Origin + "-" + Dest` | Model candidate + dashboard |
| `FlightLength` | `CRSElapsedTime` | Bands at 60, 120, 180, 240, 360 minutes | Model |
| `OriginRain` … `DestGusts` | `Origin`/`Dest`, `FlightDate`, `data/reference/weather_daily.csv` | Join on airport and day; numbers cut into bands (`config.WEATHER_BANDS`) | Model |
| `ScheduledDepartures` | `Origin`, `FlightDate`, `DepHour` | Count of scheduled flights in that airport-day-hour | Model candidate |
| `FlightDate` | `Year`, `Month`, `DayofMonth` | Real date (checked against the raw `FlightDate` text) | Dashboard, sorting |
| `FlightStatus` | `Cancelled`, `Diverted` | "Cancelled", "Diverted", or "Completed" | Dashboard |
| `CancellationReason` | `CancellationCode` | A → Carrier, B → Weather, C → National Air System, D → Security | Dashboard |

Code: `src/features/build_features.py` (`add_predictors`) and `src/data/clean.py`. Tests: `tests/test_features.py`, `tests/test_clean.py`.

## Other raw fields kept (dashboard and checks only, never predictors)

These describe what happened **after** the schedule was set, so using them in the model would be data leakage. The full list is `LEAKAGE_COLUMNS` in `src/config.py`, and the model tables are checked automatically to make sure none of them is included.

| Field | Description |
|-------|-------------|
| `Year`, `DayofMonth` | Calendar parts of the flight date. `Year` decides the train/test split. |
| `Flight_Number_Reporting_Airline` | Airline's flight number |
| `Tail_Number` | Aircraft registration (not used: the optional cascade analysis was dropped) |
| `OriginCityName`, `OriginState`, `DestCityName`, `DestState` | Airport city and state, for dashboard labels |
| `CRSDepTime`, `CRSArrTime` | Scheduled local times (hhmm). Used to build `DepHour` and `ArrHour`. |
| `DepTime`, `ArrTime` | Actual local times (hhmm) |
| `DepDelay`, `ArrDelay` | Actual delay in minutes (negative = early) |
| `DepDel15` | 1 if departed 15+ minutes late |
| `ActualElapsedTime` | Actual gate-to-gate minutes |
| `Cancelled`, `Diverted` | 1 if the flight was cancelled / diverted |
| `CancellationCode` | Reason letter for cancelled flights (replaced by `CancellationReason`) |
| `CarrierDelay`, `WeatherDelay`, `NASDelay`, `SecurityDelay`, `LateAircraftDelay` | Minutes of delay by cause. Only filled for flights that arrived 15+ minutes late. |

The remaining raw columns (DOT IDs, airport sequence IDs, state FIPS codes, wheels-off/on, taxi times, gate-return and diversion details) are marked "Not relevant" in our January 2025 dictionary and are not loaded.

## Files produced

| File | Rows | Contents | In Git? |
|------|------|----------|---------|
| `data/raw/bts_ontime_YYYY_MM.zip` | one month each | Original BTS files, never modified | No |
| `data/interim/flights_combined.parquet` | all flights | 33 kept columns, same types for every month, values unchanged | No |
| `data/processed/flights_clean.parquet` | all flights, incl. cancelled/diverted | Clean table + derived fields, for the dashboard | No |
| `data/processed/model_train.parquet` | 2023–2024, flights with an arrival result | `FlightDate`, `Year`, 13 predictors (7 schedule + 6 weather), `ScheduledDepartures`/`Route` (candidates), `ArrHour`/`IsWeekend`/`CRSElapsedTime`/`Distance` (analysis), `LateArrival`, `ArrDel15`, `LateThresholdMin` | No |
| `data/processed/model_test.parquet` | 2025, flights with an arrival result | Same columns as train | No |
| `docs/data_dictionary/Airline_Delay_Data_Dictionary.xlsx` | 11 variables | Original Excel Data Dictionary (January 2025): planned use, description, range, categorical levels, missing values | Yes |

## Reference Tables

`data/reference/airports.csv`, `carriers.csv`, and `delay_cause_definitions.csv` hold lookup names for the dashboard (owned by Ron and Kobi).
`data/reference/weather_daily.csv` holds the daily weather at each airport, 2023–2025 (`airport`, `date`, `precipitation_mm`, `snowfall_cm`, `wind_gusts_kmh`, `temp_min_c`, `weather_code` (WMO)), from the Open-Meteo Historical Weather API (ERA5 reanalysis, CC BY 4.0), made by `python -m src.data.weather` (owned by Ron). The model's six weather predictors are built from it.
