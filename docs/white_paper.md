# Predicting Late Flights from the Schedule and the Weather

## Technical White Paper

**Project:** Business Analytics Capstone, Fall 2026 (IDS 3000-241)
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project (branch `main`)
**Live dashboard:** https://business-analytics-capstone-project.vercel.app
**Written:** December 14, 2026; section 9 updated December 16 with Ron's cut-off explanation. Describes the code and results on `main` as of December 16 (weather for all 362 airports, December 9; risk labels tied to the cut-off, December 14).

---

## How to read this paper

This paper is for the technical reader: someone who wants to rebuild our results from nothing, check that our numbers are right, or fix and extend the code after we hand it over. It assumes you can use a terminal, Python and Git. It does not assume you were in any of our meetings.

It is written in the order you would work:

| Part | What it gives you |
|---|---|
| 1. The project in one page | What we built and why, in plain words |
| 2. Reproduce it | The exact commands, in order, with what each one should produce |
| 3. How the code is organized | A map of the repository and how data flows through it |
| 4–9. How each step works | The data pipeline, the definition of "late", the predictors, the regression engine, the modeling workflow and the high-risk cut-off, with the real code |
| 10. Results you should get | Numbers to check your rebuild against |
| 11–12. Using the model | Scoring one flight in Python, on the website and in the calculator page |
| 13. Tests | What the test suite protects and how to run it |
| 14. Recipes | Step-by-step instructions for the changes people most often need |
| 15. Troubleshooting | Error messages we have hit, what causes them, and the fix |
| 16. Known limitations and open issues | What is not finished or not perfect |
| Appendices | Settings, output files, glossary, and an index of every code file |

Code in this paper is copied from the repository. When a block is shortened, the omitted lines are marked `...`. File paths are relative to the repository root, and every command is run from the repository root.

---

## 1. The project in one page

**The question.** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late, and warn them about risky ones?

**The data.** The U.S. Bureau of Transportation Statistics (BTS) *Reporting Carrier On-Time Performance* files: every domestic flight by every reporting airline, January 2023 to December 2025. That is 36 monthly files and **20,928,579 flights**. We add the day's weather at each airport from the free Open-Meteo historical archive.

**What counts as late.** A flight is late if it arrives **15 or more minutes late, or 10% or more of its scheduled flight time late, whichever bar is lower**. That is 6 minutes on a 1-hour flight, 12 minutes on a 2-hour flight, and 15 minutes on any flight of 2.5 hours or more. About 23% of 2023–2024 flights were late by this rule.

**The model.** A binary logistic regression that gives each flight a probability of arriving late. It uses 13 predictors:

- 7 from the schedule, all known at booking: airline, origin airport, destination airport, month, day of week, scheduled departure hour, and flight length band;
- 6 from the weather that day: rain, snow and wind gusts at the departure airport and at the arrival airport.

**How it was tested.** The data is split by time, the way the model would really be used:

- fit on 2023 and compare models on 2024;
- refit the chosen model on 2023–2024;
- test it **once** on 2025, a year it never saw.

All results come from a 10% random sample of flights (1.37 million training flights, 688,000 test flights). The leading models were confirmed on larger samples.

**The headline results (2025 test).**

| Measure | Model | Baseline (every flight gets the average) |
|---|---|---|
| ROC AUC (0.5 = coin flip, 1 = perfect) | **0.675** | 0.500 |
| Late rate, riskiest tenth of flights | 50.6% | 24.5% |
| Late rate, safest tenth of flights | 10.2% | 24.5% |
| Flights flagged "high risk" at the cut-off 0.320 | 21% | — |
| Of the flagged flights, how many were late (precision) | 43% | — |

Without the weather predictors the 2025 AUC is 0.639. The model ranks flights by risk well. It cannot promise that any single flight will be on time, because most delays come from things a schedule cannot see.

**What was delivered.**

1. A reproducible pipeline (`src/`), from download to final model.
2. A group modeling notebook with its outputs (`notebooks/06_modeling.ipynb`).
3. A dashboard website with five pages: routes, airports, time of day, delay reasons and delay risk (`website/`).
4. A single-page delay calculator (`docs/index.html`).
5. 76 automated tests (`tests/`).

---

## 2. Reproduce it

### 2.1 What you need

| Item | Version or size | Notes |
|---|---|---|
| Python | 3.10 or newer | The code uses `zip(..., strict=True)`, added in 3.10. This paper's checks ran on Python 3.13. |
| scikit-learn | **1.3 or newer**; 1.9.1 to load the saved model without a warning | `TargetEncoder` appeared in 1.3. The saved model `models/delay_model.joblib` was written with 1.9.1. |
| Other Python packages | `requirements.txt`, plus `statsmodels` for one test | Not pinned yet (see section 16). Without `statsmodels`, the test that compares our regression with it is skipped. |
| Node.js | 22 or newer | Only for the website. |
| Disk | About 6 GB free | About 1 GB of raw zips plus Parquet files. |
| Memory | 8 GB for the 10% sample runs; **16 GB or more** for any run on every flight | A fit on every 2023–2024 flight with all 13 predictors needs more than 8 GB. |
| Network | transtats.bts.gov; archive-api.open-meteo.com | Open-Meteo only if you download more weather. |

### 2.2 One-time setup

Windows Command Prompt:

```
git clone https://github.com/NoahBeitler/Business_Analytics_Capstone_Project.git
cd Business_Analytics_Capstone_Project
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

macOS, Linux or Git Bash: the same, but activate with `source .venv/bin/activate` (Git Bash on Windows: `source .venv/Scripts/activate`).

Every later command assumes the virtual environment is active: the prompt starts with `(.venv)`. If you see `ModuleNotFoundError: No module named 'pandas'`, it is not active (section 15).

Check the install before going further:

```
pytest
```

You should see `75 passed, 1 skipped` (the count grows as tests are added). The skipped test is the comparison with `statsmodels`; `pip install statsmodels` and it runs and passes. The tests use small made-up tables, so they need no flight data.

### 2.3 Rebuild the data (once, about 1–1.5 hours)

The flight data is too large for GitHub, so everyone rebuilds it locally with the same scripts. The raw files are never changed. Each step reads the previous step's file and writes a new one.

```
python -m src.data.download_bts
python -m src.data.load
python -m src.data.clean
python -m src.features.build_features
python -m src.data.validate
```

| Step | Writes | Time | What to check |
|---|---|---|---|
| `download_bts` | `data/raw/bts_ontime_YYYY_MM.zip` (36 files, about 1 GB) and `data/raw/download_log.csv` | 30–60 min (the BTS server is slow) | 36 zips. It skips files already downloaded, so you can rerun it after a failure. |
| `load` | `data/interim/flights_combined.parquet` | A few minutes | The log ends with `Wrote ... (20928579 rows)`. |
| `clean` | `data/processed/flights_clean.parquet` | A few minutes | All flights, including cancelled and diverted ones. |
| `build_features` | `data/processed/model_train.parquet` (2023–2024) and `model_test.parquet` (2025) | A few minutes | The log prints the late rate: about 23.0% for train and 24.4% for test. |
| `validate` | `docs/data_validation_report.md` | A few minutes | Every check reads Pass. |

**You do not need to download the weather.** The weather file our results used is already in the repository (`data/reference/weather_daily.csv`: all 362 airports, every day of 2023–2025). `python -m src.data.weather` skips airports already in the file, so running it adds nothing. Section 14.4 explains how to download it again from scratch.

### 2.4 Rerun the models (about 40–60 minutes on the 10% sample)

These are the commands that produced the published numbers. Each one uses the same 10% random sample (`random_state = 42`), so a rerun on the same data gives the same flights.

```
python -m src.models.explore --sample 0.1
python -m src.models.subset_search --confirm-sample 0.5
python -m src.models.cross_validation --sample 0.1
python -m src.models.run --sample 0.1
python -m src.models.weather_test --sample 0.1
python -m src.models.confusion --sample 0.1
python scripts/make_results_tables.py
python scripts/export_calculator_model.py
```

| Command | What it does | Writes to |
|---|---|---|
| `explore` | How strongly the predictors are linked to each other (Cramér's V) | `models/exploration/` |
| `subset_search` | A model for every combination of the predictors; the leaders are confirmed on a separate 50% sample | `models/subset_search/` |
| `cross_validation` | 5-fold cross-validation of models 1–14 on 2023–2024 | `models/cross_validation/` |
| `run` | Models 1–14, the extra-term tests, the tree comparison, and the final 2025 test. Saves the final model. | `models/` |
| `weather_test` | The same model with and without the weather | `models/weather_test/` |
| `confusion` | Confusion matrix at each candidate cut-off, chosen on 2024 and tested on 2025 | `models/confusion_matrix/`, `reports/figures/confusion_matrix_2025.png`, `confusion_matrix_2025_old_vs_new.png` |
| `make_results_tables.py` | Formats the outputs above as the report's tables | `reports/tables/model_results.xlsx` and `table1`–`table11` CSVs |
| `export_calculator_model.py` | Writes the final model's coefficients into the calculator page | `docs/index.html` |

Then run the notebooks from the repository root so their outputs match:

```
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks\03_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks\06_modeling.ipynb
```

Compare what you get with section 10.

**About `scripts/run_pipeline.sh`.** This script runs every step in one go (Git Bash or any Unix shell). It is good for a first build, but it runs `src.models.run` and `cross_validation` on **every flight**, not on the 10% sample. So its numbers will differ slightly from ours, and it needs much more memory (section 2.1). To match the paper, use the commands above.

---

## 3. How the code is organized

### 3.1 The folders

```
Business_Analytics_Capstone_Project/
├── src/                     All pipeline code (run as python -m src.<folder>.<file>)
│   ├── config.py            Every setting in one place: paths, years, late rule, predictors, cut-off rule
│   ├── utils.py             Logger, folder creation, hhmm -> hour, "file missing" messages
│   ├── data/                Download, combine, clean, validate, weather, dashboard history tables
│   ├── features/            The late rule, generated predictors, model tables, train/test split
│   ├── analysis/            Late-rate summaries, delay causes, dashboard count tables
│   └── models/              The regression (logit.py) and every modeling step
├── tests/                   pytest tests on small made-up tables (no real data needed)
├── notebooks/               02 cleaning, 03 EDA, 04 delay causes, 06 modeling (the group notebook)
├── models/                  Model outputs: CSV/JSON tables and the saved final model (committed)
├── reports/
│   ├── figures/             PNG charts from the notebooks and scripts
│   ├── tables/              Results tables, EDA tables, dashboard count tables (committed)
│   └── final_report.ipynb   The written report
├── website/                 The dashboard website (React + TypeScript + Vite), deployed on Vercel
├── docs/                    Methodology, data dictionary, findings, validation report, calculator page (index.html)
├── data/
│   ├── raw/                 BTS zips (not in Git)
│   ├── interim/             Combined Parquet (not in Git)
│   ├── processed/           Clean and model tables (not in Git, except two small dashboard files)
│   └── reference/           Airports, carriers, delay-cause definitions, daily weather (in Git)
├── scripts/                 run_pipeline.sh, make_results_tables.py, export_calculator_model.py
├── dashboard/               An earlier Streamlit prototype of the risk page (kept for reference)
└── archive/                 Earlier results and documents, kept as a record
```

Every Python file starts with a docstring that explains what it does and how to run it, and an `# Owner:` line naming the team member responsible for it.

### 3.2 How data flows

```
 BTS website ──download_bts──▶ data/raw/*.zip  (36 files, never changed)
                                   │
                                 load            same 33 columns and types for every month
                                   ▼
                    data/interim/flights_combined.parquet   (20,928,579 rows)
                                   │
                                 clean           dates, duplicates, status labels, DepHour, Route ...
                                   ▼
                    data/processed/flights_clean.parquet ──────────▶ dashboard count tables
                                   │                                 (reports/tables/dashboard/)
 Open-Meteo ──weather──▶ data/reference/weather_daily.csv                       │
                                   │                                             ▼
                          build_features   late rule + predictors + weather   website/ (Vercel)
                                   ▼
            data/processed/model_train.parquet (2023-24)   model_test.parquet (2025)
                                   │
          explore · subset_search · cross_validation · run · weather_test · confusion
                                   ▼
              models/  (tables, metrics, delay_model.joblib)
                    │                              │
        make_results_tables.py         export_calculator_model.py / website build
                    ▼                              ▼
            reports/tables/            docs/index.html, website page 5
```

### 3.3 One rule that keeps the code consistent: `src/config.py`

Every number the team agreed on lives in `src/config.py`: the years, the late rule, the predictors, the bands and the cut-off rule. No other file repeats those values; they all import them. The website's build script even reads the late rule and the flight-length bands from `config.py` with a regular expression.

So **to change a project decision, change `config.py` and rerun**; do not edit the value in the file that uses it. Appendix A lists every setting.

---

## 4. The data pipeline

### 4.1 Download (`src/data/download_bts.py`)

Each month is one prezipped file on the BTS server:

```python
BTS_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
```

`download_month` saves each file under a temporary `.part` name and renames it only once the download is complete and is a valid zip. A half-downloaded file can therefore never pass as a real one. It retries three times with a growing wait and skips files that already exist. Four months download in parallel because the server is slow per connection.

The script also writes `data/raw/download_log.csv`: for each file, its URL, size, MD5 checksum and number of CSV rows. Use it to prove that two people have the same raw data.

If BTS ever changes the URL, the docstring at the top of the file gives the manual download page and the file name each zip must have.

### 4.2 Combine (`src/data/load.py`)

The raw files have 110 columns. We keep the 33 listed in `config.KEEP_COLUMNS`. Each month is read straight out of its zip, given one fixed set of data types, and appended to a single Parquet file:

```python
for year in years:
    for month in months:
        header = read_header(raw_path(year, month))
        if expected_header is None:
            expected_header = header
        elif header != expected_header:
            raise ValueError(f"{year}-{month:02d} has different columns from the first month")

        df = load_month(year, month)
        table = pa.Table.from_pandas(df, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(config.COMBINED_FILE, table.schema)
        writer.write_table(table)  # fails if a month's types differ
```

Two safeguards are built in:

- the import stops if any month's columns differ from the first month's;
- the Parquet writer refuses a month whose types differ.

Together they guarantee that all three years have identical variables.

Writing month by month keeps memory low: only one month (about 600,000 rows) is in memory at a time.

### 4.3 Clean (`src/data/clean.py`)

The cleaning rules, in order:

1. Airline and airport codes become categories, so they use the same labels in every year.
2. `FlightDate` is rebuilt as a real date from `Year`, `Month` and `DayofMonth`.
3. Exact duplicate rows are removed.
4. Each flight gets a `FlightStatus`: Completed, Cancelled or Diverted. **Cancelled and diverted flights are kept**, because the dashboard reports cancellation rates. They have no arrival delay, so they drop out of the model tables later.
5. Cancellation codes A–D become readable reasons (Carrier, Weather, National Air System, Security).
6. The generated columns are added: `DepHour`, `ArrHour`, `IsWeekend`, `Route` and `FlightLength` (section 6).

Missing values are left as BTS provides them, because they carry meaning:

- actual times are missing for cancelled flights;
- delay-cause minutes exist only for flights 15 or more minutes late.

`src/data/validate.py` checks every rule and writes the row counts to `docs/data_validation_report.md`.

### 4.4 Weather (`src/data/weather.py`)

BTS has no weather before the flight. Its `WeatherDelay` field is filled in after the flight, so it can never be a predictor. We add weather from Open-Meteo's historical archive (ERA5 reanalysis): one row per airport and day, holding total precipitation, snowfall, the strongest wind gust, the minimum temperature and a weather code.

```
python -m src.data.weather --top 400     # the 400 busiest airports, busiest first
```

Points to know:

- **Coordinates** come from `data/reference/airports.csv`. "Busiest" is measured from `reports/tables/dashboard/route.csv` (committed), so this step does not need the flight data.
- **Rate limit.** The free archive allows about 5,000 "units" an hour, and three years at one airport costs about 80. In practice that is about 128 airports a day. On a `429 Too Many Requests` the script waits a minute and tries again, for up to 70 minutes.
- **It resumes.** It saves after every airport and skips airports already in the file, so you can run it again on later days.
- **Coverage:** all 362 airports in the data, every day of 2023–2025 (completed December 9, 2026). A day missing from the file would count as a fair day (section 6.3).
- **Days are local days** (`timezone=auto`), matching BTS's local `FlightDate`.

### 4.5 Model tables (`src/features/build_features.py`)

`make_model_table` turns the clean table into what the models read:

```python
def make_model_table(df, weather=None):
    """Keep flights with an arrival result and only the model columns."""
    df = add_target(df)
    if set(config.WEATHER_PREDICTORS) - set(df.columns):
        df = add_weather(df, weather)
    ...
    df["ScheduledDepartures"] = scheduled_departures(df).to_numpy()  # before cancelled flights go
    ...
    model = df.loc[df[config.TARGET].notna(), ID_COLUMNS + config.PREDICTORS + extra + [config.TARGET]]

    leaked = set(model.columns) & set(config.LEAKAGE_COLUMNS)
    assert not leaked, f"After-the-fact columns must not be predictors: {leaked}"
    ...
```

In order, it:

1. adds the outcome `LateArrival` (section 5);
2. joins the weather (section 6.3);
3. counts airport busyness *before* cancelled flights are removed, because cancelled flights were still in the schedule;
4. keeps only flights with an arrival result;
5. **refuses to continue if any after-the-fact column is present** (actual times, delay minutes, cancellation fields, delay-cause minutes; `config.LEAKAGE_COLUMNS`). This is the guard against data leakage, and a test checks it;
6. splits by year: 2023–2024 for training, 2025 for testing.

---

## 5. The outcome: what counts as "late"

### 5.1 The rule

```python
# src/config.py
DELAY_THRESHOLD_MIN = 15       # minutes late that always count as late (also BTS's ArrDel15 standard)
LATE_SHARE = 0.10              # share of the scheduled time that also counts as late
TARGET = "LateArrival"         # 1 = late by the rule above, 0 = not
```

```python
# src/features/build_features.py
def late_threshold(scheduled_minutes):
    """Minutes of arrival delay that count as late: 15, or 10% of the scheduled time if that is less
    (late if the flight reaches either bar), e.g. 6 on a 1-hour flight, 15 from 2.5 hours on."""
    minutes = pd.Series(scheduled_minutes, dtype="float")
    return (config.LATE_SHARE * minutes).clip(upper=config.DELAY_THRESHOLD_MIN)


def add_target(df):
    """Add LateThresholdMin and the outcome LateArrival (missing when there is no arrival)."""
    df = df.copy()
    df["LateThresholdMin"] = late_threshold(df["CRSElapsedTime"]).to_numpy()
    late = (df["ArrDelay"] >= df["LateThresholdMin"]).astype("float")
    df[config.TARGET] = late.where(df["ArrDelay"].notna())
    return df
```

"15 minutes **or** 10%" means the flight is late if it reaches *either* bar. That is the same as saying the bar is the *lower* of the two, which is why the code uses `clip(upper=15)`.

| Scheduled flight time (`CRSElapsedTime`) | 10% of it | Bar used | Arrives 12 minutes late: late? |
|---|---|---|---|
| 60 min | 6 | 6 min | Yes |
| 120 min | 12 | 12 min | Yes |
| 149 min | 14.9 | 14.9 min | No |
| 150 min | 15 | 15 min | No |
| 300 min | 30 | 15 min | No |

### 5.2 Why this rule

BTS's own flag (`ArrDel15`) calls a flight late at 15 minutes regardless of its length. But 15 minutes is a quarter of a 1-hour hop and almost nothing on a 6-hour flight. The team's rule holds short flights to a proportional bar and never asks more than BTS's 15 minutes of any flight.

In 2023–2024 it calls 23.0% of flights late, against 20.7% under BTS's flag. The two rules disagree only on flights under 2.5 hours that arrived between 10% of their time and 15 minutes late.

Two things to know when you read the code:

- **`ArrDelay` is used only to build the outcome.** It is never a predictor.
- **Two earlier rules are still in the code, as a record.** `proportional_threshold()` (used by `src/models/late_rule_search.py`) and Kobi's `src/models/cross_validate.py` keep the rule families the team tried before November 23. They are not part of the current model. Section 14.1 shows how to change the rule.

---

## 6. The predictors

### 6.1 The 7 schedule predictors

All are known when the flight is booked. All are treated as **categories** (qualitative): each value gets its own coefficient. This lets the model learn, for example, that July is risky and October is not, without forcing a straight line through the months.

| Predictor | Built from | How |
|---|---|---|
| `Reporting_Airline` | BTS | As is (15 airlines) |
| `Origin`, `Dest` | BTS | As is (about 360 airports) |
| `Month` | BTS | 1–12 |
| `DayOfWeek` | BTS | 1 = Monday … 7 = Sunday |
| `DepHour` | `CRSDepTime` (hhmm) | `hhmm // 100`, with 2400 → 0 |
| `FlightLength` | `CRSElapsedTime` (minutes) | Bands: <1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+ |

```python
# src/utils.py
def hhmm_to_hour(hhmm):
    """Convert BTS hhmm times (e.g. 1435) to the hour of day (14).
    BTS writes midnight as 2400, which becomes hour 0. Missing values stay missing."""
    hour = pd.Series(hhmm).astype("Int64") // 100
    return (hour % 24).astype("Int8")

# src/features/build_features.py
def flight_length(scheduled_minutes):
    """Scheduled flight time band, e.g. 150 minutes -> "2-3h"."""
    edges = config.FLIGHT_LENGTH_BANDS + [np.inf]
    return pd.cut(pd.Series(scheduled_minutes, dtype="float"), edges, labels=config.FLIGHT_LENGTH_LABELS, right=False)
```

Each band includes its lower edge: 120 minutes is "2-3h", not "1-2h".

### 6.2 Why these and not others

The choice was made in `notebooks/03_eda.ipynb`, on 2023–2024 only (2025 is never looked at before the final test). Each candidate is ranked by two measures:

- **spread:** the late rate of its worst group minus its best;
- **Cramér's V:** the strength of its link with being late.

| Decision | Evidence |
|---|---|
| Add `DepHour` | The strongest link with being late (Cramér's V 0.17): 10% late at 5 am, 33% at 8 pm |
| Use flight length in bands | Its link with being late is not a straight line |
| Drop `Distance` | Correlation 0.98 with scheduled flight time: a near-duplicate, which makes coefficients unstable |
| Leave out `ArrHour`, `IsWeekend`, holidays | Duplicates of other predictors, or too weak |

### 6.3 The 6 weather predictors

The daily numbers are cut into bands, and each band is a category:

```python
# src/config.py
WEATHER_PREDICTORS = ["OriginRain", "OriginSnow", "OriginGusts", "DestRain", "DestSnow", "DestGusts"]
WEATHER_BANDS = {   # column in WEATHER_FILE -> (band edges, labels); a value v is in [edge_i, edge_i+1)
    "Rain": ("precipitation_mm", [0, 0.1, 2.5, 10, 25], ["none", "light", "moderate", "heavy", "very heavy"]),
    "Snow": ("snowfall_cm", [0, 0.01, 2], ["none", "some", "heavy"]),
    "Gusts": ("wind_gusts_kmh", [0, 40, 60], ["calm", "windy", "very windy"]),
}
```

They are joined on airport and date, once for the departure airport and once for the arrival airport:

```python
# src/features/build_features.py
def add_weather(df, weather=None):
    ...
    for end in ["Origin", "Dest"]:
        keys = pd.DataFrame({"airport": out[end].astype(str).to_numpy(), "FlightDate": dates.to_numpy()})
        joined = keys.merge(bands, on=["airport", "FlightDate"], how="left")
        for kind in kinds:
            out[f"{end}{kind}"] = joined[kind].fillna(config.WEATHER_BANDS[kind][2][0]).to_numpy()
    return out
```

**An airport or day with no weather in the file counts as a fair day** (none / none / calm). A separate "unknown" level would duplicate the airport dummies of the airports without weather, and the regression could not tell the two apart. With the fair-day fill, the airport's own coefficient carries its average instead.

**This is the most important caveat in the project.** The weather columns hold the weather that *really happened*, which works like a perfect forecast. So the model is meant for checking a flight shortly before departure, when a forecast exists. Weeks ahead, nobody knows the weather: at that point the honest number is the schedule-only AUC (0.639 on 2025), not 0.675. Section 16 lists this with the other limitations.

### 6.4 Candidates that were tested and left out

`src/models/run.py` (step 2) also tests three kinds of extra term:

- **airport busyness** (`ScheduledDepartures`: flights scheduled to leave the same airport in the same hour of the same day);
- **the route's past late rate** (`Route`, target-encoded);
- **20 interactions** between pairs of schedule predictors, such as `Month:DepHour`.

None met the bar to join the model (section 8.3).

---

## 7. The regression engine: `src/models/logit.py`

Every model in the project is fitted by one class, `Logit`. We wrote our own instead of calling `statsmodels`, for two reasons:

1. **Size.** With about 350 coefficients and millions of flights, a dense design matrix does not fit in memory. `Logit` builds a **sparse** matrix (only the 1s of the dummies are stored).
2. **Course-style output.** It reports coefficients, standard errors, z, p-values, 95% confidence intervals, odds ratios, log-likelihood, the likelihood-ratio test, McFadden R², AIC and BIC.

A test (`test_logit_matches_statsmodels`) fits the same data with `statsmodels` and checks that coefficients, standard errors and p-values match. It runs when `statsmodels` is installed.

### 7.1 Using it

```python
from src.models.logit import Logit

model = Logit(["Reporting_Airline", "Month", "DepHour"]).fit(fit_flights)
model.coefficients()            # one row per coefficient (DataFrame)
model.stats()                   # N, log-likelihood, LR test, McFadden R², AIC, BIC
p = model.predict_proba(other)  # probability of LateArrival = 1 for each row
```

The table you pass to `fit` must contain the predictor columns and `LateArrival`.

### 7.2 How a predictor becomes columns

Each qualitative predictor becomes 0/1 dummy columns, built by scikit-learn's `OneHotEncoder`:

```python
self.references = {c: str(labels[c].value_counts().index[0]) for c in self.categorical}
...
self.encoder = OneHotEncoder(drop=[self.references[c] for c in self.categorical],
                             min_frequency=self.min_flights, handle_unknown="infrequent_if_exist",
                             sparse_output=True).fit(labels)
```

Three rules come out of this, and they explain most of what you see in the coefficient tables:

| Rule | Effect | Example |
|---|---|---|
| **The most common category is the reference** (left out) | Every odds ratio compares with it | Airline vs Southwest (WN), airports vs Atlanta (ATL), month vs October, hour vs 6 am, length vs 1–2h, weather vs none/calm |
| **Categories with fewer than 1,000 fitting flights share one "infrequent" dummy** | Small airports get one shared coefficient instead of a noisy one each | `Origin_infrequent_sklearn`, shown as "(all infrequent)" |
| **A category never seen in fitting is scored as "infrequent"** | A new airport in 2025 still gets a prediction | — |

The 1,000-flight minimum is `MIN_CATEGORY_FLIGHTS` at the top of `logit.py`.

Numbers are turned into text labels first (`as_categories`). So `Month = 7` and `Month = "7"` give the same column in every data set.

### 7.3 Fitting: Newton's method

The coefficients maximize the log-likelihood with no penalty: plain maximum likelihood, as in a statistics course. Each Newton step solves one linear system with the information matrix X'WX:

```python
beta = np.zeros(X.shape[1])
beta[0] = np.log(y.mean() / (1 - y.mean()))  # start at the intercept-only model
for self.iterations in range(1, max_iter + 1):
    p = expit(X @ beta)
    info = (X.T @ X.multiply((p * (1 - p))[:, None])).toarray()  # information matrix X'WX
    step = np.linalg.solve(info, X.T @ (y - p))
    beta += step
    if np.max(np.abs(step)) < tol:
        break
p = expit(X @ beta)
self.beta = beta
self.cov = np.linalg.inv((X.T @ X.multiply((p * (1 - p))[:, None])).toarray())
```

- It starts from the intercept-only model and usually converges in **5–6 iterations**; `stats()` reports the count.
- X'WX is only (number of coefficients)² (about 350 × 350), so it fits in memory as a dense matrix even when X has millions of rows.
- The covariance matrix is the inverse of X'WX at the solution. Standard errors are the square roots of its diagonal, exactly as `statsmodels.Logit` computes them.

### 7.4 What `coefficients()` and `stats()` return

`coefficients()` gives one row per term with:

- `term`, `predictor`, `level`, `reference`;
- `coef`, `std_err`, `z`, `p_value`, `ci_low`, `ci_high`;
- `odds_ratio` (= e^coef) with its 95% interval (`or_ci_low`, `or_ci_high`);
- `flights` and `late_rate` behind each dummy, so you can see how much data supports it.

`stats()` gives the model-level measures:

| Key | Formula |
|---|---|
| `lr_chi2`, `lr_p_value` | 2 × (LL − LL₀), against the intercept-only model, with k degrees of freedom |
| `mcfadden_r2` | 1 − LL / LL₀ |
| `aic` | 2(k + 1) − 2·LL |
| `bic` | ln(N)·(k + 1) − 2·LL |

### 7.5 Interactions and target encoding (used only in the tests of extra terms)

- **An interaction `"A:B"`** adds one 0/1 column for each combination of a level of A and a level of B (neither the reference) that has at least 1,000 fitting flights. Rarer combinations get no extra term. Both A and B must also be in the model as main effects.
- **`Route`** enters as one number: the route's past late rate, learned with scikit-learn's `TargetEncoder` on the fitting flights only. The encoder is smoothed toward the average for small routes and cross-fitted (cv = 5), so a flight's own outcome never feeds its own value. That would be leakage.

### 7.6 Failure you may see

```
ValueError: Too few flights to fit: even the most common category of ['DepHour'] has fewer than 1000 flights. Use a larger sample.
```

This means the sample is so small that even the reference category is "infrequent", and the encoder cannot drop it. Use a larger `--sample`. It happens with tiny test samples, never with the 10% sample.

---

## 8. The modeling workflow

### 8.1 Time split

```
      2023            2024            2025
   ┌────────┐     ┌────────┐     ┌────────┐
   │  fit   │ ──▶ │ check  │     │        │   Steps 1-3: choose predictors and terms (out-of-year AUC)
   └────────┘     └────────┘     │  test  │
   ┌────────────────────────┐    │ (once) │
   │   train (fit + check)  │ ──▶│        │   Step 4: final model, one test
   └────────────────────────┘    └────────┘
```

Every model choice is judged by its **out-of-year ROC AUC** on 2024, never by p-values. With hundreds of thousands of flights almost every term is "significant", including terms that make next year's predictions worse. 2025 is used once, at the end.

### 8.2 Step 1: models 1–14 (`compare_models` in `run.py`)

- **Models 1–13:** one predictor each.
- **Model 14:** all 13 combined.

Each model is fitted on 2023 and scored on 2024. The run writes:

| File | Contents |
|---|---|
| `models/logistic_regression/summary.csv` | One row per model |
| `models/logistic_regression/model_<k>_<name>.csv` | The full coefficient table of model k |
| `models/logistic_regression/alone_vs_combined.csv` | Each odds ratio alone and in model 14 |

### 8.3 Step 2: extra terms (`candidate_tests`)

Each candidate (busyness, route, 20 interactions) is first added to model 14 on its own. Then, best first, each is added to the growing model and **kept only if both**:

- the likelihood-ratio test has p < 0.05, **and**
- the 2024 AUC rises by at least `MIN_AUC_GAIN = 0.002`.

```python
if lr_test(current, bigger)["lr_p_value"] < 0.05 and gain >= config.MIN_AUC_GAIN:
    predictors.append(r["candidate"])
```

Result: **none joined.** The best, airline × departure hour, added 0.0017 to the AUC with χ² = 2,366 on 166 degrees of freedom. Several interactions had χ² in the thousands but *lowered* the 2024 AUC (airline × month: χ² 2,350, AUC −0.0025): they describe 2023's calendar, not a lasting pattern. The final predictors are saved in `models/candidate_tests.json`.

### 8.4 Step 3: a more flexible comparison model (`tree_comparison`)

Gradient-boosted trees (scikit-learn `HistGradientBoostingClassifier`, 300 trees) on the same predictors. Trees learn curves and interactions by themselves, so they show how much a black box could add. On 2024 they score **0.681** against **0.676** for the regression. The limit is the information in the data, not the method.

### 8.5 Step 4: the final model (`final_test`)

The model is refitted on all of 2023–2024 and scored once on 2025, against a baseline that gives every flight the training late rate. The step writes:

| File | Contents |
|---|---|
| `models/model_metrics.json` | Training statistics; 2025 scores for the model and the baseline |
| `models/final_model_coefficients.csv` | Every coefficient with odds ratio and 95% interval |
| `models/calibration.csv` | 2025 flights split into tenths by predicted risk: average prediction vs actual late rate |
| `models/results_by_group.csv` | Actual vs predicted late rate and AUC within each airline, month, weekday, hour and length band |
| `models/delay_model.joblib` | The saved model, used by `predict.py` and the dashboard |

The saved file is a dictionary:

```python
bundle = {"model": model,            # the fitted Logit
          "threshold": threshold,    # the high-risk cut-off (section 9)
          "info": metrics["training"]}   # N, late rate, fit statistics
```

### 8.6 Cross-validation (`src/models/cross_validation.py`)

Models 1–14 are each fitted 5 times on 2023–2024: each time on 4/5 of the flights, then scored on the other 1/5. Every flight is validated exactly once. Two ways of making the folds:

```python
def folds(train, scheme, k=K):
    if scheme == "random":
        splitter = StratifiedKFold(n_splits=k, shuffle=True, random_state=config.RANDOM_STATE)
        return list(splitter.split(np.zeros(len(train)), train[config.TARGET]))
    if scheme == "time":
        order = np.argsort(pd.to_datetime(train["FlightDate"]).to_numpy(), kind="stable")
        blocks = np.array_split(order, k)
        return [(np.sort(np.concatenate(blocks[:i] + blocks[i + 1:])), np.sort(blocks[i])) for i in range(k)]
```

- **Random (stratified)** folds are standard k-fold cross-validation. Each fold has the same late rate.
- **Time** folds are 5 consecutive calendar blocks of about 5 months. Each fold is validated on a period the model did not see.

Random folds always score a little higher, because flights in the same fold share days, storms and outages. Kobi's independent implementation (`src/models/cross_validate.py`) agreed with ours to the third decimal when both were checked on the 7 schedule predictors (November 25).

### 8.7 Which predictors matter: `explore.py` and `subset_search.py`

- **`explore.py`** computes Cramér's V between every pair of predictors: the qualitative version of a correlation matrix.
- **`subset_search.py`** (Ron) fits a model for every combination of 8 blocks: the 7 schedule predictors plus the weather as one block, 2⁸ − 1 = 255 models. It reports the best group of each size and each predictor's average AUC gain. The leaders are then confirmed on a separate 50% sample.

### 8.8 With and without weather: `weather_test.py`

The same 7 schedule predictors, with and without the 6 weather predictors, are fitted and scored on exactly the same flights. On 2024 the AUC rose from 0.645 to 0.676 (LR χ² = 13,901 on 16 degrees of freedom).

---

## 9. Turning a probability into a warning: the cut-off

The model gives every flight a probability of arriving late, for example 12% or 45%. A travel agent needs a yes or no, so the dashboard flags a flight **high risk** when its probability is at or above a cut-off. **The cut-off is 0.320 (exactly 0.3196).** The team voted (December 8) to choose it as the cut-off that maximizes **F0.5** on 2024. Before that vote, the code used the best F1 (0.226).

Why not 0.5? Only about 1 flight in 4 is late (24.5% in 2025), so a 32% probability is already well above average risk. At 0.5 the model would flag only a few percent of flights: even the riskiest tenth of 2025 flights averages a 47% predicted chance (`reports/tables/table7_calibration.csv`).

*Ron's longer walk-through of this section, with the questions to expect, is `docs/cutoff_explanation.md`.*

### 9.1 Precision, recall and the F-score

Once a cut-off is set, every flight falls into one of four boxes:

| | Really late | Really on time |
|---|---|---|
| **Flagged high risk** | True positive (TP): a correct warning | False positive (FP): a false alarm |
| **Not flagged** | False negative (FN): a missed late flight | True negative (TN): correctly left alone |

- **Precision = TP ÷ (TP + FP):** the share of warnings that were right.
- **Recall = TP ÷ (TP + FN):** the share of late flights that got a warning.

Raising the cut-off makes warnings more accurate but rarer, so precision rises and recall falls. Choosing by either one alone fails: maximizing precision pushes the cut-off up until almost nothing is flagged, and maximizing recall pushes it down until almost everything is. The F-score combines the two into one grade per cut-off:

**F-β = (1 + β²) × P × R ÷ (β² × P + R)**

| Rule | β | Meaning |
|---|---|---|
| F1 | 1 | Precision and recall count the same |
| **F0.5** | **0.5** | **Precision counts twice as much as recall** |
| F2 | 2 | Recall counts twice as much |

The F-score is only a tool for comparing cut-offs with each other; the highest wins. Its value (0.406 at our cut-off) is not a measure of the model. The model's quality is its AUC (0.675 on 2025) and the 2025 results in 9.4.

### 9.2 Why F0.5: the business reason

The choice of β answers a business question: which mistake costs the travel agency more?

- **A false alarm:** the agent warns that a flight is likely to arrive late, and it arrives on time. The agent may have steered the customer away from a good flight, onto one that costs more or fits worse, and warnings that are often wrong soon stop being trusted.
- **A missed delay:** no warning, and the flight is late. Unwelcome, but it is what happens today without the model.

False alarms cost more, so precision should count more than recall: F0.5. Note that the model predicts a late **arrival**. It never tells a customer to come to the airport later.

### 9.3 How the cut-off is found

1. Fit the model on 2023.
2. Score every 2024 flight (696,575 in the 10% sample).
3. Try every distinct probability as a cut-off, and compute precision, recall and F0.5 at each.
4. Keep the cut-off with the highest F0.5.

```python
# src/models/run.py
def best_fbeta_threshold(y, p, beta=None):
    beta = config.THRESHOLD_BETA if beta is None else beta          # 0.5
    precision, recall, thresholds = precision_recall_curve(y, p)
    score = (1 + beta ** 2) * precision * recall / np.clip(beta ** 2 * precision + recall, 1e-12, None)
    return float(thresholds[int(np.nanargmax(score[:-1]))])
```

`precision_recall_curve` returns precision and recall at every distinct predicted probability, so step 3 really does try every cut-off. On 2024, the scores rise to one peak and fall again (precision and recall rounded to 3 digits, from `src/models/confusion.py`):

| Cut-off | Precision | Recall | F1 | F0.5 |
|---|---|---|---|---|
| 0.200 | 31.7% | 70.5% | 0.437 | 0.356 |
| **0.226** | 33.8% | 62.8% | **0.439** | 0.372 |
| 0.250 | 35.7% | 55.7% | 0.435 | 0.385 |
| 0.300 | 40.0% | 41.7% | 0.408 | 0.403 |
| **0.320** | 41.7% | 36.6% | 0.390 | **0.406** |
| 0.350 | 44.1% | 29.5% | 0.354 | 0.402 |
| 0.400 | 48.1% | 19.5% | 0.278 | 0.372 |
| 0.450 | 52.0% | 12.2% | 0.197 | 0.314 |

F1 peaks at 0.226 and F0.5 at 0.320. Because F0.5 rewards precision more, it keeps rising to a higher cut-off before it falls.

**Worked example (2024, exact cut-off 0.3196):** TP = 58,866, FP = 82,440, FN = 101,622. Precision = 58,866 ÷ 141,306 = 41.7%. Recall = 58,866 ÷ 160,488 = 36.7%. F0.5 = 1.25 × 0.4166 × 0.3668 ÷ (0.25 × 0.4166 + 0.3668) = **0.406**. For the old cut-off (0.2263): precision 33.8%, recall 62.8%, F1 = **0.439**.

The cut-off is chosen on 2024, never on 2025: 2025 is the test year, and choosing there would be tuning on the test.

### 9.4 The 2025 test

The cut-off is applied unchanged to 2025, once. `src/models/confusion.py` shows the trade-off at several cut-offs:

| Rule (chosen on 2024) | Cut-off | 2025: flagged | Precision | Recall |
|---|---|---|---|---|
| **Best F0.5 (team)** | **0.320** | **21%** | **43.4%** | **37.1%** |
| Best F1 | 0.226 | 44% | 35.1% | 63.4% |
| Riskiest 10% | 0.394 | 10% | 50.4% | 20.9% |
| Riskiest 30% | 0.273 | 31% | 39.2% | 49.6% |

For comparison, 24.5% of all 2025 flights were late. At the team's cut-off, a flagged flight was 1.8 times as likely as average to be late.

The old and the team's cut-off, same model and same 687,948 flights from 2025:

| | Old (best F1, 0.226) | **Team (best F0.5, 0.320)** | Change |
|---|---|---|---|
| True positives (flagged, late) | 106,841 | **62,510** | 44,331 fewer |
| False alarms (flagged, on time) | 197,279 | **81,636** | 115,643 fewer (−59%) |
| Missed (not flagged, late) | 61,641 | **105,972** | 44,331 more |
| True negatives (not flagged, on time) | 322,187 | **437,830** | 115,643 more |
| Precision | 35.1% | **43.4%** | +8.2 points |
| Recall | 63.4% | 37.1% | −26.3 points |

The team's cut-off cut false alarms by more than half and raised the share of correct warnings from 35% to 43%, at the cost of warning about 37% of late flights instead of 63%. `reports/figures/confusion_matrix_2025_old_vs_new.png` shows both matrices side by side; `confusion_matrix_2025.png` shows the team's alone.

### 9.5 Risk labels on the dashboard

`src/models/predict.py` also gives the dashboard three labels. **High starts exactly at the cut-off**, so a High label and a "late" warning always agree (team decision, December 14):

```python
RISK_LABELS = [(0.15, "Low"), (0.3196, "Medium"), (1.01, "High")]   # [upper limit, label]
```

The 0.3196 is typed in by hand. A test (`tests/test_models.py`) fails if it no longer matches the cut-off saved in the model, which reminds you to update it after a rerun.

To change the cut-off rule, see section 14.5.

---

## 10. Results you should get

These are the published numbers. They come from the 10% sample and the committed weather file (all 362 airports). A rebuild with the same data and commands should match **to within about ±0.002 AUC**. Larger differences mean something is different: a changed weather file, a run on every flight, or a different late rule.

### 10.1 Data

| | 2023 | 2024 | 2025 |
|---|---|---|---|
| Scheduled flights | 6,847,899 | 7,079,061 | 7,001,619 |
| With an arrival result | 6,743,403 | 6,965,247 | 6,879,484 |
| Late (team rule) | 22.9% | 23.0% | 24.4% |
| Late (BTS 15 minutes) | 20.6% | 20.8% | 22.3% |

10% sample: fit (2023) 674,290 flights; check (2024) 696,575; train (2023–24) 1,370,865; test (2025) 687,948.

### 10.2 Models 1–14 (fit on 2023, scored on 2024)

| Model | Predictor | Coefficients | McFadden R² | AUC 2024 |
|---|---|---|---|---|
| 1 | Airline | 14 | 0.011 | 0.538 |
| 2 | Origin | 99 | 0.006 | 0.533 |
| 3 | Destination | 99 | 0.005 | 0.527 |
| 4 | Month | 11 | 0.012 | 0.551 |
| 5 | Day of week | 6 | 0.002 | 0.532 |
| 6 | Departure hour | 20 | 0.027 | **0.618** |
| 7 | Flight length | 5 | 0.001 | 0.520 |
| 8 | Origin rain | 4 | 0.012 | 0.567 |
| 9 | Origin snow | 2 | 0.003 | 0.512 |
| 10 | Origin gusts | 2 | 0.002 | 0.524 |
| 11 | Destination rain | 4 | 0.010 | 0.562 |
| 12 | Destination snow | 2 | 0.001 | 0.506 |
| 13 | Destination gusts | 2 | 0.003 | 0.528 |
| **14** | **All 13** | **270** | **0.078** | **0.676** |

Baseline: AUC 0.500, Brier score 0.1773. Model 14's Brier score is 0.1644.

### 10.3 5-fold cross-validation (2023–2024)

| | Random folds: AUC mean ± sd | Time folds: AUC mean ± sd |
|---|---|---|
| Best single predictor (departure hour) | 0.616 ± 0.001 | 0.614 ± 0.024 |
| All 13 (model 14) | **0.688 ± 0.001** | 0.670 ± 0.019 |

### 10.4 Final model on 2025

| | Model | Baseline |
|---|---|---|
| ROC AUC | 0.675 | 0.500 |
| PR AUC | 0.409 | 0.245 |
| Brier score | 0.1710 | 0.1851 |
| Log loss | 0.5209 | 0.5573 |
| At cut-off 0.320: precision / recall / flagged | 0.434 / 0.371 / 21.0% | — |

Calibration (riskiest to safest tenth): predicted 47.4% vs actual 50.6% at the top, 7.1% vs 10.2% at the bottom. The predictions run 0.7–3 points low across the tenths, because 2025 was a worse year than 2023–2024 (24.5% late against 23.0%).

### 10.5 Selected odds ratios (final model, all p < 0.001)

| Predictor (reference) | Level | Odds ratio |
|---|---|---|
| Origin rain (none) | very heavy | 2.13 |
| Origin snow (none) | heavy | 2.72 |
| Origin gusts (calm) | very windy | 1.25 |
| Destination rain (none) | very heavy | 2.07 |

The full table is in `models/final_model_coefficients.csv` and in `reports/tables/table6_odds_ratios.csv`.

---

## 11. Scoring one flight

### 11.1 In Python (`src/models/predict.py`)

```python
from src.models.predict import predict_one

predict_one("DL", "ATL", "BOS", "2025-07-04", dep_time=1730, crs_elapsed_time=144)
```

```
{'delay_probability': 0.3031, 'risk_label': 'Medium', 'flagged_late': False,
 'average_late_rate': 0.2300, 'rarely_seen_in_training': {}}
```

The arguments:

| Argument | Meaning |
|---|---|
| `airline`, `origin`, `dest` | BTS codes; case and spaces don't matter |
| `flight_date` | Any date text pandas can read; month and weekday come from it |
| `dep_time` | Scheduled departure as hhmm; 1730 = 5:30 pm. Checked: must be a real time |
| `crs_elapsed_time` | Scheduled minutes, gate to gate. Must be positive |
| `weather` | Optional, e.g. `{"OriginRain": "heavy", "DestGusts": "windy"}`. Anything not given is a fair day |

The same flight with heavy rain at Atlanta and wind in Boston scores 0.451 (**High**, flagged). Leaving at 7:00 am instead scores 0.132 (**Low**).

`rarely_seen_in_training` lists any airline or airport that was scored as "infrequent". For such a flight the prediction leans on the other predictors.

### 11.2 The arithmetic, by hand

A logistic regression adds up one coefficient for each predictor's level (0 for a reference level), then turns the sum *z* into a probability with 1 / (1 + e^(−z)). For the example above (Atlanta is the reference origin, and fair weather is the reference for all 6 weather predictors):

| Term | Coefficient |
|---|---|
| Intercept | −2.5289 |
| Airline DL (vs WN) | −0.3999 |
| Destination BOS (vs ATL) | +0.1135 |
| Month 7 (vs October) | +0.7649 |
| Friday (vs Monday) | +0.1543 |
| Departure hour 17 (vs 6 am) | +1.3017 |
| Length 2–3h (vs 1–2h) | −0.2382 |
| **Sum z** | **−0.8325** |

1 / (1 + e^0.8325) = **0.3031**. That is exactly what `predict_one` returned. The website and the calculator page do the same sum in JavaScript.

---

## 12. The dashboard website and the calculator page

### 12.1 The website (`website/`)

A static React site with five pages: Routes, Airports, Time of day, Delay reasons and Delay risk. It has **no server and no database**. A build script turns the project's committed CSV tables into small JSON files, and the browser loads them.

```
cd website
npm install      # first time only
npm run dev      # http://localhost:5173
npm run build    # production files in website/dist/
```

`npm run dev` and `npm run build` both run `scripts/build-data.mjs` first. It reads:

| Input | Used for |
|---|---|
| `reports/tables/dashboard/*.csv` | Counts by route, airport, hour, month and delay cause (built by `python -m src.analysis.dashboard_tables`) |
| `data/reference/airports.csv` | Names and coordinates for the map |
| `models/final_model_coefficients.csv`, `models/model_metrics.json` | Page 5's model |
| `src/config.py`, `src/analysis/metrics.py`, `src/models/predict.py` | The late rule, flight-length bands, the minimum group size, risk labels |

It writes `website/public/data/*.json`. These files are not in Git; they are rebuilt every time.

The tables hold **counts, not rates** (scheduled, cancelled, completed, late), because rates cannot be added up across filters. The page adds up the rows that match the filters and divides at the end.

Page 5 scores a flight with the same sum as section 11.2:

```ts
// website/src/data.ts
export function chanceLate(model: Model, f: Flight): number {
  let z = model.intercept;
  ...
    z += t.levels[value] ?? t.infrequent ?? 0;   // reference level = 0; unseen level = "infrequent"
  ...
  return 1 / (1 + Math.exp(-z));
}
```

**Deployment.** The site is hosted on Vercel from Noach's account, with the project's root directory set to `website`. **Every push to `main` redeploys it automatically.** So after you rerun the models and push `models/` and `reports/tables/`, the live site picks up the new numbers on its own.

### 12.2 The calculator page (`docs/index.html`)

A single HTML file (Kobi's design) with the model embedded as JSON inside `<script type="application/json" id="embedded-model">`. After any rerun of `src.models.run`, update it with:

```
python scripts/export_calculator_model.py
```

Note: `Flight_Delay_Calculator.html` at the repository root is an older upload of the same page (November 23) and is **not** updated by this script. `docs/index.html` is the current one.

### 12.3 The Streamlit prototype (`dashboard/`)

An earlier prototype of the risk page, kept for reference. The website replaced it. `pytest` still tests its helper functions (`tests/test_dashboard_risk.py`).

---

## 13. Tests

```
pytest                       # everything (about 1 minute)
pytest tests/test_models.py  # one file
pytest -k late_threshold     # tests whose name matches
```

`pytest.ini` sets `pythonpath = .`, so tests import `src` directly. The fixtures in `tests/conftest.py` are small made-up flight tables. They need no real data and cover the edge cases: a 2400 midnight time, a cancelled flight, a diverted flight and an exact duplicate.

| File | Tests | What it protects |
|---|---|---|
| `test_clean.py` | 4 | Dates, duplicates, status labels, cancellation reasons |
| `test_features.py` | 9 | Generated predictors, flight-length bands, the leakage guard, the time split, busyness counted before cancellations, older clean files |
| `test_models.py` | 28 | The late rule at its edges (`[60, 120, 149, 150, 300, 600]` minutes → bars `[6, 12, 14.9, 15, 15, 15]`); `Logit` against `statsmodels`; reference categories; unseen airports; interactions; target encoding; models 1–14, extra-term selection, trees and the final test on made-up data; `predict_one`, with and without weather, and its input checks; cross-validation folds (each flight validated once, stratified, in time order); the High risk label matching the saved cut-off |
| `test_metrics.py` | 5 | Late-rate summaries and the 1,000-flight minimum |
| `test_delay_causes.py` | 8 | Delay-cause shares and cancellations |
| `test_subset_search.py` | 2 | Subset search and predictor contributions |
| `test_confusion.py` | 4 | Confusion-matrix counts and cut-offs, and the old-vs-team comparison figure |
| `test_dashboard_tables.py`, `test_dashboard_risk.py` | 12 | Dashboard count tables and the risk-page helpers |

**Rule:** run `pytest` before pushing any change in `src/`. When you change a rule in `config.py`, update the test that pins it: for example `test_late_threshold` if you change the late rule. That way the change is deliberate, not an accident.

---

## 14. Recipes: how to change things safely

Each recipe lists every file to touch, in order. After any recipe, run `pytest`, and commit the regenerated `models/`, `reports/` and notebooks so GitHub and the website show the new results.

### 14.1 Change the definition of "late"

1. Edit `DELAY_THRESHOLD_MIN` and/or `LATE_SHARE` in `src/config.py`. For a different *shape* of rule, edit `late_threshold()` in `src/features/build_features.py`.
2. Update `test_late_threshold` in `tests/test_models.py` to the new expected bars, and run `pytest`.
3. Rebuild the outcome and everything that depends on it:
   ```
   python -m src.features.build_features
   python -m src.analysis.dashboard_tables
   python -m src.data.dashboard_tables
   ```
   then all of section 2.4.
4. Update the rule's wording in the README, `docs/03_methodology.md`, `docs/02_data_dictionary.md`, and the first markdown cell of notebooks 03 and 06. The website reads the rule from `config.py` by itself, and warns on page 5 if the saved model was trained under a different rule.

### 14.2 Add or remove a predictor

1. If it is a new column, build it in `add_predictors()` (from the schedule) or in `make_model_table()` (`src/features/build_features.py`). It must be known before the flight. If it is not, add it to `LEAKAGE_COLUMNS` instead.
2. Add or remove it in `CATEGORICAL_PREDICTORS` (a category) in `src/config.py`. For a number, add it to `NUMERIC_PREDICTORS` and give it a unit in `NUMERIC_UNITS` in `src/models/logit.py`, for example `(10.0, "per 10 departures")`.
3. Rebuild the model tables and rerun section 2.4. The model numbers (1–14) shift automatically, because they are generated from `config.PREDICTORS`.
4. Website page 5 and the calculator page take every predictor from the coefficient table. A new predictor needs an input on page 5 (`website/src/pages/RiskPage.tsx` and `predictors()` in `website/src/data.ts`) and in `src/models/predict.py`'s `model_input()`.

### 14.3 Add a new year of data (for example 2026)

1. Add the year to `YEARS` in `src/config.py`, and decide the new split: for example `TRAIN_YEARS = [2024, 2025]` and `TEST_YEARS = [2026]`. Note that `run.py` fits on `TRAIN_YEARS[0]` and checks on `TRAIN_YEARS[-1]`.
2. Run the whole of section 2.3. `download_bts` fetches only the new months.
3. Extend the weather. `src/data/weather.py` downloads `YEARS[0]` to `YEARS[-1]` for airports *not yet in the file*. So to add a year for existing airports, delete `data/reference/weather_daily.csv` (or filter it) and download again, which takes several days at the free limit.
4. Update `JAN_2025_DICTIONARY` in `src/data/validate.py` if you want the dictionary cross-check to cover the new year.
5. Rerun section 2.4 and the dashboard tables.

### 14.4 Download the weather again (new airports, or a fresh copy)

```
python -m src.data.weather --top 400
```

- The script only adds airports that are **not yet** in `data/reference/weather_daily.csv`. For a fresh copy, move the file away first.
- Run it once a day until it stops adding airports (about 128 a day at the free limit; all 362 take three days).
- Then rebuild the model tables and rerun section 2.4.
- Open-Meteo's archive is a reanalysis that is occasionally revised, so a fresh copy can move the results slightly.

### 14.5 Change the high-risk cut-off rule

- Set `THRESHOLD_BETA` in `src/config.py`: 0.5 = precision first (current), 1 = F1, 2 = recall first.
- Rerun `python -m src.models.run --sample 0.1` and `python -m src.models.confusion --sample 0.1`.
- Set the Medium limit in `RISK_LABELS` (`src/models/predict.py`) to the new cut-off (`models/model_metrics.json` → `test.model.threshold`, rounded to 4 decimals). `pytest` fails until you do.
- To use a fixed share of flights instead (for example the riskiest 20%), replace the call to `best_fbeta_threshold` in `candidate_tests()` (`run.py`) with `float(np.quantile(p_final, 0.8))`.

### 14.6 Run on every flight instead of the 10% sample

Leave out `--sample`. You need 16 GB of memory or more; a fit on every 2023–2024 flight with 13 predictors needs more than 8 GB. Keep `subset_search` at `--confirm-sample 0.5` unless you have 32 GB. Expect AUCs within about 0.003 of the sample's: the confirmation on a separate 50% sample (`models/subset_search/confirmed_all_flights.csv`; the file name is older than the 50% option) gave 0.678 against 0.676.

### 14.7 Update the website after any rerun

Commit and push `models/` and `reports/tables/`. Vercel rebuilds the site from `main`. To check locally first: `cd website`, then `npm run build`, then `npm run preview`.

---

## 15. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'pandas'` (or `sklearn`, `scipy`) | The virtual environment is not active | `.venv\Scripts\activate.bat` (Windows) or `source .venv/bin/activate`; the prompt must show `(.venv)` |
| `Missing file: data/processed/model_train.parquet` | The model tables are not built on this computer | Run section 2.3 |
| `The model tables have no ['OriginRain', ...]: rebuild them` | The model tables were built before the weather predictors existed | `python -m src.features.build_features` |
| `ValueError: Too few flights to fit ... Use a larger sample.` | The sample is so small that a reference category has under 1,000 flights | Use `--sample 0.1` or larger |
| `InconsistentVersionWarning: Trying to unpickle estimator OneHotEncoder from version 1.9.1` | Your scikit-learn differs from the one that saved `delay_model.joblib` | Usually harmless (we checked that predictions match). To silence it, `pip install scikit-learn==1.9.1`, or refit with `python -m src.models.run --sample 0.1` |
| `MemoryError`, or the computer freezes during `run`, `subset_search` or `confusion` | A run on every flight | Add `--sample 0.1`; for `subset_search` use `--confirm-sample 0.5` |
| Weather download stops with `rate limited` messages | The free Open-Meteo limit | Leave it; run it again tomorrow. It resumes where it stopped |
| `RuntimeError: Could not download 2025-07` | The BTS server timed out three times | Run `download_bts` again; it skips finished months |
| `... has different columns from the first month` | BTS changed its file layout | Compare the headers; update `config.KEEP_COLUMNS` and `DTYPES` in `load.py` |
| Your AUC differs from section 10 by more than 0.002 | A different weather file, a run on every flight, a different late rule, or different data | `git diff data/reference/weather_daily.csv src/config.py`; check that `download_log.csv` matches a teammate's checksums |
| A notebook chart fails on "(all infrequent)" | That level has no single value to plot | The notebook already skips it; if you add a chart, skip levels containing "infrequent" |
| `git push` rejected (`fetch first`) | A teammate pushed first | `git pull --rebase`, then `git push`. On a notebook conflict, keep your version with `git checkout --theirs <notebook>` (during a rebase "theirs" is *your* commit), `git add` it, then `git -c core.editor=true rebase --continue` |
| Website: `npm run dev` fails with `quoted fields are not supported` | A dashboard CSV contains a quoted field (for example a city name with a comma) | Remove the comma at the source, or extend the small `csv()` reader in `build-data.mjs` |
| The live website shows old numbers | The new outputs were not pushed, or the Vercel build failed | Push `models/` and `reports/tables/`; check the build log on Vercel |

---

## 16. Known limitations and open issues

**Modeling limitations (state these in any report that uses the numbers).**

1. **The weather is observed, not forecast.** The 0.675 AUC assumes a perfect forecast, which suits a check a day or two before departure. At booking weeks ahead, use the schedule-only model: AUC 0.639 on 2025.
2. **The weather is coarse.** It is one value per airport per day (daily totals and the day's strongest gust) from a reanalysis grid, not the airport's own hourly observations. A storm at 6 pm counts the same for a 7 am flight.
3. **A schedule cannot see most causes of delay.** Late incoming aircraft, crew problems, air-traffic restrictions and the day's knock-on delays are not known in advance. The tree model's small gain (+0.005) shows that a more flexible method would not change this.
4. **The probabilities drift with the year's delay level.** 2025 was worse than the training years, so predictions ran low, most of all in October–December. Refit each year.
5. **Small airports share one coefficient** (fewer than 1,000 fitting flights), so their own risk is not estimated.
6. **Delay causes** come from BTS only for flights 15 or more minutes late, so the cause shares describe those flights.

**Code and housekeeping issues (open on December 14).**

| Issue | Where | What to do |
|---|---|---|
| Package versions are not pinned, and `statsmodels` is missing | `requirements.txt` | Pin to the versions that built the published run (scikit-learn 1.9.1 at least) and add `statsmodels` |
| `run_pipeline.sh` differs from the published run (every flight instead of the 10% sample), and its last line still mentions Streamlit | `scripts/run_pipeline.sh` | Add `--sample 0.1`; update the last line |
| The dashboard count tables are not rebuilt by the pipeline | `src.analysis.dashboard_tables`, `src.data.dashboard_tables` | Run them by hand after a change to the late rule; or add them to the pipeline |
| The validation report is dated October 28 | `docs/data_validation_report.md` | Rerun `python -m src.data.validate` |
| `notebooks/02_cleaning.ipynb` is still a template | `notebooks/` | Fill it from `docs/data_validation_report.md`, or point readers to the report |
| Two copies of the calculator page | `Flight_Delay_Calculator.html` (old) and `docs/index.html` (current) | Remove or relabel the root copy |
| Earlier late rules are still in the code | `late_rule_search.py`, `proportional_threshold()`, `cross_validate.py` | Kept on purpose as a record; not used by the current model |

---

## Appendix A. Settings in `src/config.py`

| Setting | Value | Used by |
|---|---|---|
| `YEARS` | 2023, 2024, 2025 | Download, load, weather |
| `TRAIN_YEARS`, `TEST_YEARS` | [2023, 2024], [2025] | The split; `run.py` fits on the first train year and checks on the last |
| `KEEP_COLUMNS` | 33 of the 110 raw columns | `load.py` |
| `DELAY_THRESHOLD_MIN`, `LATE_SHARE` | 15, 0.10 | The late rule |
| `TARGET`, `BTS_LATE` | `LateArrival`, `ArrDel15` | Everywhere |
| `CATEGORICAL_PREDICTORS` | The 7 schedule predictors | Models |
| `WEATHER_PREDICTORS`, `WEATHER_BANDS`, `WEATHER_FILE` | 6 predictors, their bands, the daily file | Features, models, `predict.py` |
| `FLIGHT_LENGTH_BANDS`, `FLIGHT_LENGTH_LABELS` | 0, 60, 120, 180, 240, 360 min | Features, website, calculator |
| `CANDIDATE_PREDICTORS`, `INTERACTIONS`, `MIN_AUC_GAIN` | Busyness and route, 20 pairs, 0.002 | Step 2 of `run.py` |
| `THRESHOLD_BETA` | 0.5 | The high-risk cut-off |
| `LEAKAGE_COLUMNS` | 14 after-the-fact columns | The leakage guard |
| `RANDOM_STATE` | 42 | Every sample, fold and tree |

Other constants worth knowing:

| Constant | Value | File | Meaning |
|---|---|---|---|
| `MIN_CATEGORY_FLIGHTS` | 1,000 | `src/models/logit.py` | Fewer fitting flights means the "infrequent" dummy |
| `MIN_FLIGHTS` | 1,000 | `src/analysis/metrics.py` | Smallest group shown in rankings |
| `RISK_LABELS` | 0.15 / 0.3196 | `src/models/predict.py` | Low / Medium / High; High starts at the cut-off |

## Appendix B. Output files

| File | Written by | Contents |
|---|---|---|
| `models/logistic_regression/summary.csv` | `run` | Models 1–14: fit statistics and 2024 AUC/Brier |
| `models/logistic_regression/model_<k>_<name>.csv` | `run` | Each model's coefficient table |
| `models/candidate_tests.csv`, `.json` | `run` | Extra terms tested; the final predictors and cut-off |
| `models/tree_comparison.json` | `run` | Trees vs regression on 2024 |
| `models/model_metrics.json` | `run` | Final model: training statistics, 2025 scores, baseline |
| `models/final_model_coefficients.csv` | `run` | Final coefficients and odds ratios |
| `models/calibration.csv`, `results_by_group.csv` | `run` | 2025 calibration by tenth; errors by group |
| `models/delay_model.joblib` | `run` | The saved final model |
| `models/cross_validation/folds.csv`, `summary.csv` | `cross_validation` | Every fold; mean ± sd |
| `models/subset_search/*.csv` | `subset_search` | All 255 groups, best by size, contributions, confirmation |
| `models/exploration/predictor_association.csv` | `explore` | Cramér's V between predictors |
| `models/weather_test/*.csv` | `weather_test` | With vs without weather; weather coefficients |
| `models/confusion_matrix/*.csv` | `confusion` | Counts and scores at each cut-off, 2024 and 2025 |
| `reports/tables/model_results.xlsx`, `table1`–`table11` | `make_results_tables.py` | The report's tables |
| `reports/tables/eda/`, `reports/tables/delay_causes/` | Notebooks 03 and 04 | EDA and delay-cause tables |
| `reports/tables/dashboard/` | `src.analysis.dashboard_tables` | Website count tables |
| `docs/data_validation_report.md` | `validate` | Data checks |

## Appendix C. Glossary

| Term | Meaning |
|---|---|
| **ROC AUC** | The chance that a randomly chosen late flight gets a higher predicted risk than a randomly chosen on-time flight. 0.5 is a coin flip, 1 is perfect. Our main measure, because an agent compares flights |
| **PR AUC** | Area under the precision–recall curve. Its baseline is the late rate (0.245), not 0.5 |
| **Brier score** | The average squared gap between predicted probability and outcome. Lower is better; it measures whether the probabilities themselves are right |
| **Calibration** | Whether flights predicted at 30% are really late about 30% of the time |
| **Precision / recall** | Of the flights we flag, the share really late / of the late flights, the share we flag |
| **F0.5, F1** | Scores combining precision and recall. F0.5 weights precision twice as much |
| **Reference category** | The level left out of a qualitative predictor; every odds ratio compares with it |
| **Odds ratio** | e^coefficient. 2.0 means twice the odds of arriving late compared with the reference, with the other predictors held equal |
| **McFadden R²** | 1 − LL/LL₀. Small values (0.05–0.10) are normal for individual-level outcomes like this one |
| **Likelihood-ratio test** | Compares two nested models: 2 × the gain in log-likelihood, χ² with the added coefficients as degrees of freedom |
| **Leakage** | Using information that is only known after the outcome. It makes a model look better than it can be in use |
| **Target encoding** | Replacing a category by its past outcome rate, learned without the row's own outcome |
| **Infrequent** | The shared dummy for categories with fewer than 1,000 fitting flights |


## Appendix D. Code index

Every line of code is in the repository on `main`. This index lists each file, what it does, how to run it, and who owns it. Each file opens with a docstring that explains it in more detail, and the important functions carry their own comments. Notebooks are committed with their outputs, so they can be read on GitHub without running them.

**Pipeline and analysis (Python, run from the repository root).**

| File | Lines | What it does | Run with | Owner |
|---|---|---|---|---|
| `src/config.py` | 138 | Every project setting (Appendix A) | Imported | Noach |
| `src/utils.py` | 49 | Logger, folder creation, `hhmm_to_hour`, missing-file messages | Imported | Noach |
| `src/data/download_bts.py` | 105 | Downloads the 36 monthly BTS zips; writes a checksum log | `python -m src.data.download_bts` | Noach |
| `src/data/load.py` | 90 | Combines the months with fixed columns and types | `python -m src.data.load` | Noach |
| `src/data/clean.py` | 71 | Cleaning rules; adds generated columns | `python -m src.data.clean` | Noach (rules: Kobi) |
| `src/data/weather.py` | 86 | Daily weather per airport from Open-Meteo | `python -m src.data.weather --top 400` | Ron |
| `src/data/validate.py` | 360 | Data checks; writes the validation report | `python -m src.data.validate` | Kobi (code: Noach) |
| `src/data/dashboard_tables.py` | 79 | History tables for the risk page | `python -m src.data.dashboard_tables` | Nadav |
| `src/features/build_features.py` | 169 | The late rule, predictors, weather join, model tables, time split | `python -m src.features.build_features` | Noach |
| `src/analysis/metrics.py` | 75 | Late-rate summaries used by the EDA | Imported | Noach |
| `src/analysis/delay_causes.py` | 144 | Delay-cause shares and cancellations | Imported by notebook 04 | Ron |
| `src/analysis/dashboard_tables.py` | 194 | Count tables for website pages 1–4 | `python -m src.analysis.dashboard_tables` | Ron |
| `src/models/logit.py` | 252 | The logistic regression (section 7) | Imported | Noach |
| `src/models/run.py` | 294 | Models 1–14, extra terms, trees, final 2025 test | `python -m src.models.run --sample 0.1` | Noach |
| `src/models/cross_validation.py` | 102 | 5-fold cross-validation, random and time folds | `python -m src.models.cross_validation --sample 0.1` | Noach |
| `src/models/cross_validate.py` | 131 | Kobi's independent 5-fold check under three late rules | `python -m src.models.cross_validate --sample 0.1` | Kobi |
| `src/models/explore.py` | 66 | Cramér's V between predictors | `python -m src.models.explore --sample 0.1` | Noach |
| `src/models/subset_search.py` | 150 | A model for every group of predictors | `python -m src.models.subset_search --confirm-sample 0.5` | Ron |
| `src/models/weather_test.py` | 83 | With vs without weather | `python -m src.models.weather_test --sample 0.1` | Ron |
| `src/models/confusion.py` | 167 | Confusion matrix at each cut-off, and the old-vs-team figure | `python -m src.models.confusion --sample 0.1` | Ron |
| `src/models/late_rule_search.py` | 186 | The earlier search for a proportional late rule (record only) | `python -m src.models.late_rule_search --sample 0.1` | Noach |
| `src/models/predict.py` | 96 | Scores one planned flight | Imported (section 11) | Noach |
| `scripts/make_results_tables.py` | 254 | The report's results tables | `python scripts/make_results_tables.py` | Noach |
| `scripts/export_calculator_model.py` | 62 | Writes the model into `docs/index.html` | `python scripts/export_calculator_model.py` | Ron |
| `scripts/run_pipeline.sh` | 50 | Every step in order | `bash scripts/run_pipeline.sh` | Noach |

**Notebooks** (open from the repository root; *Restart & Run All*).

| Notebook | What it shows | Owner |
|---|---|---|
| `notebooks/02_cleaning.ipynb` | Planned: cleaning rules with before-and-after counts. **Still a template**; the same counts are in `docs/data_validation_report.md` | Kobi |
| `notebooks/03_eda.ipynb` | Late rates by every candidate predictor; the evidence for the predictor choice | Noach, Ron |
| `notebooks/04_delay_causes.ipynb` | Which delay causes airlines control; cancellations | Ron |
| `notebooks/06_modeling.ipynb` | The group modeling notebook: every model and test, with charts | Whole team |

**Website** (`website/`, TypeScript and React; owner Nadav).

| File | What it does |
|---|---|
| `scripts/build-data.mjs` | Turns the committed CSV tables and the model coefficients into JSON (section 12.1) |
| `src/main.tsx` | The page frame, navigation and shared filters |
| `src/data.ts` | Loading the JSON, adding up counts, and scoring a flight (`chanceLate`) |
| `src/pages/RoutesPage.tsx`, `AirportsPage.tsx`, `TimePage.tsx`, `ReasonsPage.tsx`, `RiskPage.tsx` | The five pages |
| `src/components/*.tsx` | Shared charts, map, tables and the filter bar |

**Tests** (`tests/`): see section 13.

---

*Generative AI use (course policy): this paper was drafted with Claude Code (Anthropic) from the repository's code and outputs, and checked against them. Each use is logged in `docs/ai_usage_log.md`.*
