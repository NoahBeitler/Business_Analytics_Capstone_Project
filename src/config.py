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
# What counts as a late arrival (the dependent variable, built in src/features/build_features.py),
# proportional to the scheduled gate-to-gate time CRSElapsedTime (team decision, Nov 18, 2026):
#   flight under 7 hours -> late if it arrives 10%+ of its scheduled time late, at least 10 minutes
#                           (10 min up to 1h40, 12 on a 2-hour flight, 30 on 5 hours, 42 just under 7)
#   flight of 7+ hours   -> late if it arrives 45+ minutes late
# Why: a traveler on an 8-hour flight is not bothered by 15 minutes, so a fixed 15 minutes is
# too strict for long trips and too loose for short ones.
# How the values were chosen (python -m src.models.late_rule_search, 10% sample, 2023-2024): every
# rule shape was set to call as many flights late as BTS's 15 minutes (20.7%); the share then comes
# out at about 10%, and the shape with a 10-minute minimum and 45 minutes from 7 hours was the most
# predictable (AUC within flight-length bands 0.6486, vs 0.6469 for a fixed 15 minutes).
# (Before Nov 18: 15 minutes, or 7.7% of the scheduled time on flights of 3+ hours; before
# Nov 11: BTS's ArrDel15, 15+ minutes for every flight.)
LATE_SHARE = 0.10              # share of the scheduled time that counts as late, under 7 hours
LONG_FLIGHT_MIN = 420          # scheduled minutes from which a flight is "long" (7 hours)
LONG_FLIGHT_LATE_MIN = 45      # minutes that count as late on a long flight (None = the same share)
# These three values can be chosen with evidence: python -m src.models.late_rule_search --sample 0.1
MIN_LATE_MIN = 10              # never fewer minutes than this (so a 1-hour flight is not "late" after 6 minutes)
DELAY_THRESHOLD_MIN = 15       # BTS's 15-minute standard: only used to check BTS's own ArrDel15 flag
TARGET = "LateArrival"         # 1 = late by the rule above, 0 = not
BTS_LATE = "ArrDel15"          # BTS's own 15-minute flag, kept for comparison and data checks

# Predictors known before departure, chosen in notebooks/03_eda.ipynb (2023-2024 data only):
#   kept from BTS: airline, origin, destination, month, day of week
#   added:   DepHour (scheduled departure hour; the strongest link with being late)
#   changed: scheduled flight time enters as length bands (FlightLength), because the late
#            rate is flat up to ~3 hours and then falls, which one straight-line term misses
#   dropped: Distance (correlation 0.98 with flight time, a near-duplicate)
# This gives 8 models: one logistic regression per predictor, plus all 7 combined (model 8).
CATEGORICAL_PREDICTORS = ["Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek", "DepHour", "FlightLength"]
NUMERIC_PREDICTORS = []
PREDICTORS = CATEGORICAL_PREDICTORS + NUMERIC_PREDICTORS

# Scheduled flight time bands for FlightLength (minutes; the last band is open-ended)
FLIGHT_LENGTH_BANDS = [0, 60, 120, 180, 240, 360]
FLIGHT_LENGTH_LABELS = ["<1h", "1-2h", "2-3h", "3-4h", "4-6h", "6h+"]

# Extra predictors tested one at a time on top of model 8 (src/models/run.py, step 2).
# A candidate joins the final model if the likelihood-ratio test is significant AND it raises
# the 2024 AUC by at least MIN_AUC_GAIN.
#   ScheduledDepartures = flights scheduled to leave the same airport in the same hour of the
#                         same day (airport busyness; counted from the schedule)
#   Route               = the route's past late rate, learned from the fitting years only
CANDIDATE_PREDICTORS = ["ScheduledDepartures", "Route"]
MIN_AUC_GAIN = 0.002

# Interactions tested the same way: every pair of the 7 predictors, e.g. "Month:DepHour" lets the
# evening effect differ by month. Origin:Dest is left out: that is the route (tested above).
INTERACTIONS = [f"{a}:{b}" for i, a in enumerate(CATEGORICAL_PREDICTORS) for b in CATEGORICAL_PREDICTORS[i + 1:]
                if {a, b} != {"Origin", "Dest"}]

# Variable types in course terms. Month, DayOfWeek and DepHour are stored as numbers but
# used as categories, so each value gets its own coefficient (e.g. the model can
# learn that July is high risk and October low risk).
VARIABLE_TYPES = {
    **{p: "Qualitative" for p in CATEGORICAL_PREDICTORS},
    "ScheduledDepartures": "Quantitative",
    "Route": "Qualitative (entered as its past late rate)",
    TARGET: "Qualitative (binary dependent variable)",
}

# Known only after the flight happens: must never be used as predictors
LEAKAGE_COLUMNS = [
    "DepTime", "DepDelay", "DepDel15", "ArrTime", "ArrDelay", "ActualElapsedTime",
    "Cancelled", "CancellationCode", "Diverted",
    "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay",
]

RANDOM_STATE = 42
