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
# What counts as a late arrival (the dependent variable, built in src/features/build_features.py)
# (team decision, Nov 23, 2026, Kobi's definition): a flight is late if it arrives
#   15+ minutes late, OR 10%+ of its scheduled gate-to-gate time (CRSElapsedTime) late.
# Either bar is enough, so the lower one counts: 10% of the scheduled time on flights under
# 2.5 hours (6 minutes on a 1-hour flight, 12 on 2 hours), 15 minutes from 2.5 hours on.
# Why: on a short hop a few minutes is a large share of the trip, so short flights are held to
# a proportional bar; no flight needs more than BTS's 15-minute standard to count as late.
# (Earlier definitions: Nov 18-23, 10% of the scheduled time with a 10-minute minimum and 45 minutes
# from 7 hours, chosen by src/models/late_rule_search.py; Nov 11-18, 15 minutes or 7.7% from 3 hours;
# before Nov 11, BTS's ArrDel15, 15+ minutes for every flight.)
DELAY_THRESHOLD_MIN = 15       # minutes late that always count as late (also BTS's ArrDel15 standard)
LATE_SHARE = 0.10              # share of the scheduled time that also counts as late
TARGET = "LateArrival"         # 1 = late by the rule above, 0 = not
BTS_LATE = "ArrDel15"          # BTS's own 15-minute flag, kept for comparison and data checks

# Predictors known before departure, chosen in notebooks/03_eda.ipynb (2023-2024 data only):
#   kept from BTS: airline, origin, destination, month, day of week
#   added:   DepHour (scheduled departure hour; the strongest link with being late)
#   changed: scheduled flight time enters as length bands (FlightLength), because the late
#            rate falls up to ~2 hours and is then flat, which one straight-line term misses
#   dropped: Distance (correlation 0.98 with flight time, a near-duplicate)
# Plus the 6 weather predictors below (Dec 8, 2026).
# This gives 14 models: one logistic regression per predictor (models 1-13), plus all 13 combined (model 14).
CATEGORICAL_PREDICTORS = ["Reporting_Airline", "Origin", "Dest", "Month", "DayOfWeek", "DepHour", "FlightLength"]
NUMERIC_PREDICTORS = []

# Weather predictors (team decision, Dec 8, 2026): the day's weather at the departure and arrival
# airports, from Open-Meteo's historical archive (src/data/weather.py -> WEATHER_FILE), joined on the
# airport and FlightDate in src/features/build_features.py. Each is a few bands (WEATHER_BANDS).
# The real weather is like a perfect forecast: the model is for checking a flight shortly before it
# leaves, when the forecast is known; weeks ahead the weather is not known. Airports not yet in
# WEATHER_FILE count as a fair day (their airport dummy carries their average).
# BTS's WeatherDelay is NOT used: it is filled in after the flight (see LEAKAGE_COLUMNS).
WEATHER_FILE = DATA_REFERENCE / "weather_daily.csv"
WEATHER_PREDICTORS = ["OriginRain", "OriginSnow", "OriginGusts", "DestRain", "DestSnow", "DestGusts"]
WEATHER_BANDS = {   # column in WEATHER_FILE -> (band edges, labels); a value v is in [edge_i, edge_i+1)
    "Rain": ("precipitation_mm", [0, 0.1, 2.5, 10, 25], ["none", "light", "moderate", "heavy", "very heavy"]),
    "Snow": ("snowfall_cm", [0, 0.01, 2], ["none", "some", "heavy"]),
    "Gusts": ("wind_gusts_kmh", [0, 40, 60], ["calm", "windy", "very windy"]),
}

PREDICTORS = CATEGORICAL_PREDICTORS + NUMERIC_PREDICTORS + WEATHER_PREDICTORS

# Scheduled flight time bands for FlightLength (minutes; the last band is open-ended)
FLIGHT_LENGTH_BANDS = [0, 60, 120, 180, 240, 360]
FLIGHT_LENGTH_LABELS = ["<1h", "1-2h", "2-3h", "3-4h", "4-6h", "6h+"]

# Extra predictors tested one at a time on top of the combined model (model 14; src/models/run.py, step 2).
# A candidate joins the final model if the likelihood-ratio test is significant AND it raises
# the 2024 AUC by at least MIN_AUC_GAIN.
#   ScheduledDepartures = flights scheduled to leave the same airport in the same hour of the
#                         same day (airport busyness; counted from the schedule)
#   Route               = the route's past late rate, learned from the fitting years only
CANDIDATE_PREDICTORS = ["ScheduledDepartures", "Route"]
MIN_AUC_GAIN = 0.002

# High-risk cut-off (team vote, Dec 8, 2026): the cut-off with the best F-beta score on 2024, with
# beta = 0.5, which counts precision (a "late" warning that is right) twice as much as recall.
# Why: telling a customer a flight will be late when it arrives on time is the worst mistake.
# (Before: best F1, beta = 1, precision and recall equal.)
THRESHOLD_BETA = 0.5

# Interactions tested the same way: every pair of the 7 schedule predictors, e.g. "Month:DepHour" lets the
# evening effect differ by month. Origin:Dest is left out: that is the route (tested above).
INTERACTIONS = [f"{a}:{b}" for i, a in enumerate(CATEGORICAL_PREDICTORS) for b in CATEGORICAL_PREDICTORS[i + 1:]
                if {a, b} != {"Origin", "Dest"}]

# Variable types in course terms. Month, DayOfWeek and DepHour are stored as numbers but
# used as categories, so each value gets its own coefficient (e.g. the model can
# learn that July is high risk and October low risk).
VARIABLE_TYPES = {
    **{p: "Qualitative" for p in CATEGORICAL_PREDICTORS + WEATHER_PREDICTORS},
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
