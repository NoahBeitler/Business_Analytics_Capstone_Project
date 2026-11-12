"""Validate the imported, cleaned, and model-ready data and write a report.

Checks: all 36 months imported with the same row counts as the raw files,
identical columns in every month, missing values, duplicates, the response
variable, the generated predictors, category consistency across years, the
train/test split, and a cross-check of January 2025 against our Data Dictionary.

The report is written to docs/data_validation_report.md (small, safe to commit).

Usage (from the repo root, after src.features.build_features):
    python -m src.data.validate
"""

# Owner: Kobi (data-quality lead); code by Noach

import numbers
from datetime import date

import pandas as pd

from src import config
from src.data.download_bts import raw_path
from src.data.load import read_header
from src.utils import get_logger

log = get_logger(__name__)

# January 2025 figures from our Data Dictionary (docs/data_dictionary/Airline_Delay_Data_Dictionary.xlsx)
JAN_2025_DICTIONARY = {
    "Flight records": 539_747,
    "Missing ArrDel15": 17_478,
    "Airlines": 14,
    "Airports (Origin)": 329,
    "CRSElapsedTime min": 25,
    "CRSElapsedTime max": 693,
    "Distance min": 31,
    "Distance max": 5_095,
}


def md_table(df):
    """Format a DataFrame as a Markdown table (no extra packages needed)."""
    df = df.reset_index() if df.index.name or isinstance(df.index, pd.MultiIndex) else df
    lines = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    plain = {"Year", "Month"}  # numbers shown without thousands separators
    for row in df.itertuples(index=False):
        cells = [f"{v:,}" if isinstance(v, numbers.Integral) and not isinstance(v, bool)
                 and col not in plain else str(v)
                 for col, v in zip(df.columns, row)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def ok(passed):
    if passed == "warn":
        return "⚠️ Pass with note (see section)"
    return "✅ Pass" if passed else "❌ FAIL"


def check_import(combined, report, results):
    raw = pd.read_csv(config.DOWNLOAD_LOG)
    loaded = combined.groupby(["Year", "Month"]).size().rename("loaded_rows").reset_index()
    months = raw.merge(loaded, left_on=["year", "month"], right_on=["Year", "Month"], how="left")
    months["match"] = months["csv_rows"] == months["loaded_rows"]

    expected = len(config.YEARS) * len(config.MONTHS)
    results[f"All {expected} months downloaded"] = len(raw) == expected
    results["Every month fully imported (row counts match raw files)"] = bool(months["match"].all())

    headers = {tuple(read_header(raw_path(y, m))) for y, m in zip(raw["year"], raw["month"])}
    results["Identical raw columns in all months"] = len(headers) == 1

    by_year = months.groupby("year")[["csv_rows", "loaded_rows"]].sum()
    by_year.loc["Total"] = by_year.sum()
    by_year.index.name = "Year"
    by_year.columns = ["Raw CSV rows", "Imported rows"]

    table = months[["year", "month", "csv_rows", "loaded_rows", "match"]].copy()
    table.columns = ["Year", "Month", "Raw CSV rows", "Imported rows", "Match"]
    table["Match"] = table["Match"].map({True: "✅", False: "❌"})

    report += [
        "## 1. Import completeness",
        f"- Months downloaded: **{len(raw)} of {expected}**",
        f"- Raw files have **{len(next(iter(headers)))} columns**: the 109 BTS variables plus one empty, "
        "unnamed column, because every CSV line ends with an extra comma; "
        f"{f'all {len(raw)} months have exactly the same columns' if len(headers) == 1 else 'COLUMNS DIFFER between months'}. "
        f"We keep {len(config.KEEP_COLUMNS)} of them (see `src/config.py`).",
        "- Every month was loaded with the same fixed data types (`src/data/load.py`).",
        "",
        "### Records per year",
        md_table(by_year.astype(int)),
        "",
        "<details><summary>Records per month</summary>",
        "",
        md_table(table.astype({"Raw CSV rows": int, "Imported rows": int})),
        "",
        "</details>",
        "",
    ]


def check_dates(combined, report, results):
    built = (
        combined["Year"].astype(str) + "-"
        + combined["Month"].astype(str).str.zfill(2) + "-"
        + combined["DayofMonth"].astype(str).str.zfill(2)
    )
    mismatched = int((built != combined["FlightDate"]).sum())
    weekday = pd.to_datetime(built, format="%Y-%m-%d").dt.day_of_week + 1  # Monday = 1, like BTS
    wrong_dow = int((weekday != combined["DayOfWeek"]).sum())
    results["FlightDate matches Year/Month/DayofMonth"] = mismatched == 0
    results["DayOfWeek matches the calendar date"] = wrong_dow == 0
    report += [
        "## 2. Date consistency",
        f"- Raw `FlightDate` text that does not match Year/Month/DayofMonth: **{mismatched:,}**",
        f"- `DayOfWeek` values that do not match the calendar date: **{wrong_dow:,}**",
        "",
    ]


def check_missing(combined, report):
    n = len(combined)
    completed = combined[(combined["Cancelled"] == 0) & (combined["Diverted"] == 0)]
    missing = pd.DataFrame({
        "Missing (all flights)": combined.isna().sum(),
        "% of all flights": (combined.isna().mean() * 100).round(2),
        "Missing (completed flights)": completed.isna().sum(),
    })
    missing = missing[missing["Missing (all flights)"] > 0]
    missing.index.name = "Column"
    report += [
        "## 3. Missing values",
        f"Columns not listed have no missing values. Total flights: {n:,}; "
        f"completed (not cancelled or diverted): {len(completed):,}.",
        "",
        md_table(missing.astype({"Missing (all flights)": int, "Missing (completed flights)": int})),
        "",
        "How to read this:",
        "- Actual times, actual delays, and `ArrDel15` are missing for cancelled and diverted flights, "
        "because those flights never had a normal arrival. This is expected.",
        "- `CancellationCode` is only filled for cancelled flights.",
        "- Delay-cause minutes (`CarrierDelay` ...) are only filled for flights that arrived 15+ minutes late.",
        "- `Tail_Number` is sometimes missing (mostly cancelled flights). It is not a predictor.",
        "- `Flight_Number_Reporting_Airline` and `CRSElapsedTime` have a few blanks in the raw data. "
        "Flight number is not a predictor; model rows with a missing `CRSElapsedTime` are dropped.",
        "",
    ]


def check_response(combined, report, results):
    y = combined[config.BTS_LATE]
    no_outcome = (combined["Cancelled"] == 1) | (combined["Diverted"] == 1)
    missing_completed = int((y.isna() & ~no_outcome).sum())
    has_outcome = y.notna()
    late = combined.loc[has_outcome, "ArrDelay"] >= config.DELAY_THRESHOLD_MIN
    disagree = int((late.astype(int) != y[has_outcome]).sum())
    # A handful of BTS records depart but never get an arrival: report them, they are excluded anyway
    results["ArrDel15 missing only for cancelled/diverted flights"] = (
        True if missing_completed == 0 else "warn" if missing_completed < 10 else False)
    results["ArrDel15 = 1 exactly when ArrDelay >= 15"] = disagree == 0

    status = pd.DataFrame({
        "Flights": [int((combined["Cancelled"] == 1).sum()),
                    int((combined["Diverted"] == 1).sum()),
                    int(has_outcome.sum())],
    }, index=pd.Index(["Cancelled", "Diverted", "Completed with valid ArrDel15"], name="Group"))
    report += [
        "## 4. BTS late flag (ArrDel15; our response LateArrival is built from ArrDelay, see the model tables)",
        md_table(status),
        "",
        f"- Missing `ArrDel15`: **{int(y.isna().sum()):,}** "
        f"(completed flights with missing `ArrDel15`: {missing_completed:,})",
        "- Completed flights with missing `ArrDel15` are BTS reporting errors: the flight departed "
        "but no arrival was recorded, and it is not marked cancelled or diverted. With no response "
        "they cannot be used, so they are excluded from the model tables like cancelled flights.",
        f"- Rows where `ArrDel15` disagrees with `ArrDelay >= 15`: **{disagree:,}**",
        f"- Late-arrival rate among flights with a valid response: **{y.mean():.1%}**",
        "- Cancelled and diverted flights stay in `flights_clean.parquet` for the dashboard "
        "but are excluded from the model tables.",
        "",
    ]


def check_duplicates(combined, clean, report, results):
    exact = int(combined.duplicated().sum())
    key = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline", "Origin", "Dest", "CRSDepTime"]
    key_dupes = int(clean.duplicated(subset=key).sum())
    results["No exact duplicates remain after cleaning"] = int(clean.drop(columns=[
        "DepHour", "ArrHour", "IsWeekend", "Route", "FlightLength"], errors="ignore").duplicated().sum()) == 0
    report += [
        "## 5. Duplicates",
        f"- Exact duplicate rows in the imported data: **{exact:,}** (removed in `src/data/clean.py`)",
        f"- Flights sharing the same date, airline, flight number, origin, destination, and scheduled "
        f"departure after cleaning: **{key_dupes:,}**"
        + (". These are kept; they differ in other columns and BTS reports them as separate records."
           if key_dupes else "."),
        "",
    ]


def check_transformations(clean, report, results):
    dep_ok = (clean["DepHour"] == (clean["CRSDepTime"] // 100) % 24).all()
    arr_ok = (clean["ArrHour"] == (clean["CRSArrTime"] // 100) % 24).all()
    hour_range = clean["DepHour"].between(0, 23).all() and clean["ArrHour"].between(0, 23).all()
    weekend_ok = (clean["IsWeekend"] == clean["DayOfWeek"].isin([6, 7]).astype(int)).all()
    route_ok = (clean["Route"].astype(str) == clean["Origin"].astype(str) + "-" + clean["Dest"].astype(str)).all()
    results["DepHour / ArrHour correct and within 0-23"] = bool(dep_ok and arr_ok and hour_range)
    results["IsWeekend matches DayOfWeek"] = bool(weekend_ok)
    results["Route = Origin-Dest"] = bool(route_ok)

    midnight = int((clean["CRSDepTime"] == 2400).sum() + (clean["CRSArrTime"] == 2400).sum())
    examples = clean[["CRSDepTime", "DepHour", "CRSArrTime", "ArrHour", "DayOfWeek", "IsWeekend",
                      "Origin", "Dest", "Route"]].sample(5, random_state=config.RANDOM_STATE)
    report += [
        "## 6. Generated predictors",
        "| Predictor | Rule | Check |",
        "|---|---|---|",
        f"| `DepHour` | hour of `CRSDepTime` (hhmm // 100; 2400 -> 0) | {ok(dep_ok and hour_range)} |",
        f"| `ArrHour` | hour of `CRSArrTime` (hhmm // 100; 2400 -> 0) | {ok(arr_ok and hour_range)} |",
        f"| `IsWeekend` | 1 if `DayOfWeek` is 6 (Sat) or 7 (Sun) | {ok(weekend_ok)} |",
        f"| `Route` | `Origin` + \"-\" + `Dest` | {ok(route_ok)} |",
        "",
        f"- Scheduled times written as 2400 (midnight), mapped to hour 0: {midnight:,}",
        f"- Distinct routes: {clean['Route'].nunique():,}",
        f"- Weekend share of flights: {clean['IsWeekend'].mean():.1%}",
        "",
        "Five random example rows:",
        "",
        md_table(examples.astype(str)),
        "",
    ]


def check_categories(clean, report):
    per_year = clean.groupby("Year").agg(
        Flights=("Year", "size"),
        Airlines=("Reporting_Airline", "nunique"),
        Airports=("Origin", "nunique"),
        Routes=("Route", "nunique"),
        Cancelled=("Cancelled", "sum"),
        Diverted=("Diverted", "sum"),
    ).astype(int)
    airlines = clean.groupby("Year", observed=True)["Reporting_Airline"].unique().apply(
        lambda a: ", ".join(sorted(map(str, a))))
    report += [
        "## 7. Consistency across years",
        md_table(per_year),
        "",
        "Airlines reported each year:",
        "",
        *[f"- **{year}**: {codes}" for year, codes in airlines.items()],
        "",
    ]


def check_split(report, results):
    train = pd.read_parquet(config.TRAIN_FILE)
    test = pd.read_parquet(config.TEST_FILE)
    leaked = (set(train.columns) | set(test.columns)) & set(config.LEAKAGE_COLUMNS)
    results["Train is 2023-2024 only, test is 2025 only"] = (
        set(train["Year"]) == set(config.TRAIN_YEARS) and set(test["Year"]) == set(config.TEST_YEARS))
    results["Model tables have no after-the-fact columns"] = not leaked
    results["Model tables have no missing values"] = not (train.isna().any().any() or test.isna().any().any())

    split = pd.DataFrame({
        "Years": ["2023-2024", "2025"],
        "Flights": [len(train), len(test)],
        f"Late ({config.TARGET} = 1)": [int(train[config.TARGET].sum()), int(test[config.TARGET].sum())],
        "Late rate": [f"{train[config.TARGET].mean():.1%}", f"{test[config.TARGET].mean():.1%}"],
    }, index=pd.Index(["Train", "Test"], name="Set"))

    unseen_rows = []
    for col in ["Reporting_Airline", "Origin", "Dest", "Route"]:
        new = set(test[col].astype(str)) - set(train[col].astype(str))
        flights = int(test[col].astype(str).isin(new).sum())
        unseen_rows.append((col, len(new), flights, f"{flights / len(test):.2%}"))
    unseen = pd.DataFrame(unseen_rows, columns=["Predictor", "New categories in 2025",
                                                "2025 flights affected", "% of test"])
    report += [
        "## 8. Train / test split",
        md_table(split),
        "",
        f"Columns in the model tables: `{'`, `'.join(train.columns)}`. "
        "`FlightDate` and `Year` identify rows and are not predictors.",
        "",
        "Categories that appear in 2025 but never in 2023-2024 (the model cannot learn them; "
        "it scores them with the shared \"infrequent\" group, see `src/models/logit.py`):",
        "",
        md_table(unseen),
        "",
    ]


def check_jan_2025(combined, report, results):
    jan = combined[(combined["Year"] == 2025) & (combined["Month"] == 1)]
    if jan.empty:
        report += ["## 9. Cross-check: January 2025", "Skipped: January 2025 is not loaded.", ""]
        return
    ours = {
        "Flight records": len(jan),
        "Missing ArrDel15": int(jan[config.BTS_LATE].isna().sum()),
        "Airlines": int(jan["Reporting_Airline"].nunique()),
        "Airports (Origin)": int(jan["Origin"].nunique()),
        "CRSElapsedTime min": int(jan["CRSElapsedTime"].min()),
        "CRSElapsedTime max": int(jan["CRSElapsedTime"].max()),
        "Distance min": int(jan["Distance"].min()),
        "Distance max": int(jan["Distance"].max()),
    }
    rows = [(k, v, ours[k], "✅" if v == ours[k] else "❌") for k, v in JAN_2025_DICTIONARY.items()]
    results["January 2025 matches our Data Dictionary"] = all(r[3] == "✅" for r in rows)
    report += [
        "## 9. Cross-check: January 2025 vs. our Data Dictionary",
        md_table(pd.DataFrame(rows, columns=["Statistic", "Data Dictionary", "This pipeline", "Match"])),
        "",
    ]


def main():
    results = {}
    body = []

    combined = pd.read_parquet(config.COMBINED_FILE)
    check_import(combined, body, results)
    check_dates(combined, body, results)
    check_missing(combined, body)
    check_response(combined, body, results)
    check_jan_2025(combined, jan_section := [], results)

    clean = pd.read_parquet(config.CLEAN_FILE)
    check_duplicates(combined, clean, body, results)
    del combined
    check_transformations(clean, body, results)
    check_categories(clean, body)
    del clean
    check_split(body, results)
    body += jan_section

    summary = pd.DataFrame([(k, ok(v)) for k, v in results.items()], columns=["Check", "Result"])
    header = [
        "# Data Validation Report",
        "",
        f"Generated by `python -m src.data.validate` on {date.today().isoformat()}. "
        "Do not edit by hand; re-run the pipeline instead.",
        "",
        "Data: BTS Reporting Carrier On-Time Performance, January 2023 - December 2025, all carriers.",
        "",
        "## Summary",
        md_table(summary),
        "",
    ]
    config.VALIDATION_REPORT.write_text("\n".join(header + body) + "\n", encoding="utf-8")
    log.info("Wrote %s", config.VALIDATION_REPORT)
    failed = [k for k, v in results.items() if v is False]
    if failed:
        log.warning("Failed checks: %s", failed)


if __name__ == "__main__":
    main()
