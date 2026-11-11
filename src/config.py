"""Central project configuration: paths, scope, and thresholds."""

# Owner: Noach (scope and split agreed by the team, see PROJECT_PLAN.md)

from pathlib import Path

# ----- Paths -----
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DATA_RAW = DATA_DIR / "raw"              # original BTS zips, never modified
DATA_INTERIM = DATA_DIR / "interim"      # combined data, same values as raw
DATA_PROCESSED = DATA_DIR / "processed"  # clean data and model-ready tables
DATA_REFERENCE = DATA_DIR / "reference"
MODELS_DIR = PROJECT_ROOT / "models"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
DOCS_DIR = PROJECT_ROOT / "docs"

# ----- Output files -----
DOWNLOAD_LOG = DATA_RAW / "download_log.csv"
COMBINED_FILE = DATA_INTERIM / "flights_combined.parquet"
CLEAN_FILE = DATA_PROCESSED / "flights_clean.parquet"      # all flights, for the dashboard
TRAIN_FILE = DATA_PROCESSED / "model_train.parquet"        # 2023-2024, flights with an arrival result
TEST_FILE = DATA_PROCESSED / "model_test.parquet"          # 2025, flights with an arrival result
VALIDATION_REPORT = DOCS_DIR / "data_validation_report.md"

# ----- Scope: January 2023 to December 2025 (36 months, all carriers) -----
YEARS = [2023, 2024, 2025]
MONTHS = list(range(1, 13))
TRAIN_YEARS = [2023, 2024]
TEST_YEARS = [2025]

# BTS "Reporting Carrier On-Time Performance (1987-present)" prezipped monthly files
BTS_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)

# ----- Columns kept from the raw files (the raw files have 109) -----
# Codes and names are read as text, times as hhmm integers, flags and minutes as numbers.
TEXT_COLUMNS = [
    "FlightDate", "Reporting_Airline", "Tail_Number", "Origin", "OriginCityName",
    "OriginState", "Dest", "DestCityName", "DestState", "CancellationCode",
]
NUMBER_COLUMNS = [
    "Year", "Month", "DayofMonth", "DayOfWeek", "Flight_Number_Reporting_Airline",
    "CRSDepTime", "DepTime", "DepDelay", "DepDel15",
    "CRSArrTime", "ArrTime", "ArrDelay", "ArrDel15",
    "Cancelled", "Diverted", "CRSElapsedTime", "ActualElapsedTime", "Distance",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]
KEEP_COLUMNS = TEXT_COLUMNS + NUMBER_COLUMNS

# ----- Model -----
# What counts as a late arrival (the dependent variable, built in src/features/build_features.py):
#   short flight  -> late if it arrives 15+ minutes late (the U.S. DOT / BTS on-time standard)
#   longer flight -> late if it arrives 7.7%+ of its scheduled flight time late (never less than 15 min)
# A "longer flight" is scheduled for 3 hours or more: IATA counts flights under 3 hours as short-haul
# (3-6 h medium-haul, 6+ h long-haul). Set LONG_FLIGHT_MIN = 360 to use IATA's long-haul line instead.
# Why scale with length: longer flights can make up delay in the air (OAG analysis of arrival delays),
# so a fixed 15 minutes is a smaller share of a long trip. 7.7% of 195 minutes = 15 minutes.
DELAY_THRESHOLD_MIN = 15
LONG_FLIGHT_MIN = 180          # scheduled gate-to-gate minutes (CRSElapsedTime) for a "longer flight"
LONG_FLIGHT_LATE_SHARE = 0.077 # share of the scheduled flight time that counts as late on a longer flight
TARGET = "LateArrival"         # 1 = late by the rule above, 0 = not
BTS_LATE = "ArrDel15"          # BTS's own 15-minute flag, kept for comparison and data checks

# Predictors known before departure: the 7 "Predictor" variables taken directly from
# BTS (see docs/data_dictionary/Airline_Delay_Data_Dictionary.xlsx). This gives
# 8 models: one simple logistic regression per predictor, plus all 7 combined.
# The generated columns DepHour, ArrHour, IsWeekend, and Route are still built in
# src/features/build_features.py for the dashboard, but are not model predictors.
CATEGORICAL_PREDICTORS = ["Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek"]
SCALED_PREDICTORS = ["Distance", "CRSElapsedTime"]  # standard-scaled in the model
BINARY_PREDICTORS = []                              # 0/1 predictors, passed through as is
NUMERIC_PREDICTORS = SCALED_PREDICTORS + BINARY_PREDICTORS
PREDICTORS = CATEGORICAL_PREDICTORS + NUMERIC_PREDICTORS

# Variable types in course terms. Month and DayOfWeek are stored as numbers but
# used as categories, so each value gets its own coefficient (e.g. the model can
# learn that July is high risk and October low risk).
VARIABLE_TYPES = {
    **{p: "Qualitative" for p in CATEGORICAL_PREDICTORS},
    **{p: "Quantitative" for p in SCALED_PREDICTORS},
    **{p: "Qualitative (binary)" for p in BINARY_PREDICTORS},
    TARGET: "Qualitative (binary dependent variable)",
}

# Known only after the flight happens: must never be used as predictors
LEAKAGE_COLUMNS = [
    "DepTime", "DepDelay", "DepDel15", "ArrTime", "ArrDelay", "ActualElapsedTime",
    "Cancelled", "CancellationCode", "Diverted",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]

RANDOM_STATE = 42
