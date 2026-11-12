"""Export every flight (Jan 2023 - Dec 2025) to 36 monthly Excel files for review.

One file per month (Excel allows about 1 million rows per sheet), in
data/excel_exports/<year>/. The files are only for reading the predictors in
Excel; the model will be trained from the Parquet files in data/processed/.
The export folder is gitignored because the files are about 1 GB in total.

Columns: each original variable sits next to the predictor generated from it.
DataSplit: "Train" (2023-2024) or "Test" (2025) when ArrDel15 is known,
"Exclude" when it is blank (cancelled, diverted, or no arrival recorded).

After writing, every file's row count and DataSplit counts are checked against
the processed data and the original BTS row counts (verification.csv).

Usage (from the repo root, after src.features.build_features):
    python -m src.data.export_full_excel
"""

# Owner: Nadav

import re
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date

import pandas as pd
import xlsxwriter

from src import config
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

EXPORT_DIR = config.DATA_DIR / "excel_exports"
EXCEL_EPOCH = pd.Timestamp("1899-12-30")  # Excel stores dates as days since this date

# (column, header colour, number format, width); originals next to what they generate
COLUMNS = [
    ("FlightDate", "original", "yyyy-mm-dd", 11),
    ("Month", "original", None, 7),
    ("DayOfWeek", "original", None, 10),
    ("IsWeekend", "generated", None, 10),
    ("Reporting_Airline", "original", None, 9),
    ("Origin", "original", None, 7),
    ("Dest", "original", None, 7),
    ("Route", "generated", None, 9),
    ("CRSDepTime", "original", "0000", 11),
    ("DepHour", "generated", None, 8),
    ("CRSArrTime", "original", "0000", 11),
    ("ArrHour", "generated", None, 8),
    ("CRSElapsedTime", "original", None, 14),
    ("Distance", "original", None, 9),
    ("ArrDel15", "response", None, 9),
    ("DataSplit", "split", None, 9),
]
HEADER_COLOURS = {"original": "#DDEBF7", "generated": "#E2EFDA", "response": "#FCE4D6", "split": "#E7E6E6"}
SOURCE_COLUMNS = [c for c, *_ in COLUMNS if c != "DataSplit"]


def output_path(year, month):
    return EXPORT_DIR / str(year) / f"BTS_Flights_{year}_{month:02d}.xlsx"


def add_data_split(df):
    split = df["Year"].map(lambda y: "Train" if y in config.TRAIN_YEARS else "Test")
    df["DataSplit"] = split.where(df["ArrDel15"].notna(), "Exclude")
    return df


def write_month(year, month):
    """Write one month's flights to its Excel file and return the row count."""
    df = pd.read_parquet(
        config.CLEAN_FILE,
        columns=["Year"] + SOURCE_COLUMNS,
        filters=[("Year", "=", year), ("Month", "=", month)],
    )
    df = add_data_split(df).sort_values(["FlightDate", "CRSDepTime"], kind="stable")
    df["FlightDate"] = (df["FlightDate"] - EXCEL_EPOCH).dt.days

    # Plain Python values; missing values become None so the cell stays blank
    values = df[[c for c, *_ in COLUMNS]].astype(object).where(df[[c for c, *_ in COLUMNS]].notna(), None)
    for col in ["Reporting_Airline", "Origin", "Dest", "Route"]:
        values[col] = values[col].astype(str)

    path = output_path(year, month)
    ensure_dir(path.parent)
    wb = xlsxwriter.Workbook(path, {"constant_memory": True})
    ws = wb.add_worksheet(f"{year}-{month:02d}")
    header_fmt = {
        kind: wb.add_format({"bold": True, "font_name": "Arial", "bg_color": colour,
                             "border": 1, "align": "center"})
        for kind, colour in HEADER_COLOURS.items()
    }
    for i, (name, kind, fmt, width) in enumerate(COLUMNS):
        cell_fmt = wb.add_format({"num_format": fmt, "font_name": "Arial"} if fmt else {"font_name": "Arial"})
        ws.set_column(i, i, width, cell_fmt)
        ws.write(0, i, name, header_fmt[kind])

    for r, row in enumerate(values.itertuples(index=False, name=None), start=1):
        ws.write_row(r, 0, row)

    ws.freeze_panes(1, 0)
    ws.autofilter(0, 0, len(values), len(COLUMNS) - 1)
    wb.close()
    return year, month, len(values)


def count_excel(path):
    """Count data rows and DataSplit labels by reading the sheet XML directly (fast)."""
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
    rows = xml.count("<row ") - 1  # minus the header row
    labels = {label: len(re.findall(rf"<t>{label}</t>", xml)) for label in ("Train", "Test", "Exclude")}
    return rows, labels


def verify():
    """Compare every Excel file with the processed data and the original BTS row counts."""
    raw = pd.read_csv(config.DOWNLOAD_LOG).set_index(["year", "month"])["csv_rows"]
    clean = add_data_split(pd.read_parquet(config.CLEAN_FILE, columns=["Year", "Month", "ArrDel15"]))
    expected = clean.groupby(["Year", "Month", "DataSplit"]).size().unstack(fill_value=0)

    rows = []
    for year in config.YEARS:
        for month in config.MONTHS:
            n, labels = count_excel(output_path(year, month))
            exp = expected.loc[(year, month)]
            rows.append({
                "Year": year, "Month": month,
                "File": str(output_path(year, month).relative_to(EXPORT_DIR)),
                "Original BTS rows": int(raw[(year, month)]),
                "Excel rows": n,
                "Train": labels["Train"], "Test": labels["Test"], "Exclude": labels["Exclude"],
                "Matches": n == raw[(year, month)]
                and all(labels[k] == exp.get(k, 0) for k in ("Train", "Test", "Exclude")),
            })
    table = pd.DataFrame(rows)
    table.to_csv(EXPORT_DIR / "verification.csv", index=False)
    return table


def write_readme(table):
    totals = table[["Original BTS rows", "Excel rows", "Train", "Test", "Exclude"]].sum()
    text = f"""BTS flight data, January 2023 - December 2025: Excel review copies
Created {date.today().isoformat()} by: python -m src.data.export_full_excel
Source: data/processed/flights_clean.parquet (the model uses the Parquet files, not these)

36 files, one per month, in the 2023, 2024 and 2025 folders.
Total flights: {int(totals['Excel rows']):,} (original BTS files: {int(totals['Original BTS rows']):,})
Train: {int(totals['Train']):,}   Test: {int(totals['Test']):,}   Exclude: {int(totals['Exclude']):,}
Row-count check for every file: verification.csv (all match: {bool(table['Matches'].all())})

Header colours: blue = original BTS variable, green = generated predictor,
orange = response (ArrDel15), grey = DataSplit.

Generated predictors (each placed right after the column it comes from):
  IsWeekend = 1 if DayOfWeek is 6 (Sat) or 7 (Sun). DayOfWeek is the weekday of FlightDate.
  Route     = Origin-Dest, e.g. JFK-LAX
  DepHour   = hour of CRSDepTime (hhmm), 2400 -> 0
  ArrHour   = hour of CRSArrTime (hhmm), 2400 -> 0

ArrDel15 = 1 if the flight arrived 15+ minutes late, 0 if not, blank if unknown.
DataSplit = Train (2023-2024) or Test (2025) when ArrDel15 is known;
            Exclude when ArrDel15 is blank (cancelled, diverted, or no arrival recorded).
"""
    (EXPORT_DIR / "README.txt").write_text(text, encoding="utf-8")


def main(workers=6):
    ensure_dir(EXPORT_DIR)
    months = [(y, m) for y in config.YEARS for m in config.MONTHS]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for year, month, n in pool.map(write_month, *zip(*months)):
            log.info("Wrote %d-%02d: %d rows", year, month, n)

    table = verify()
    write_readme(table)
    if table["Matches"].all():
        log.info("All 36 files verified: %d rows", table["Excel rows"].sum())
    else:
        log.warning("Mismatches:\n%s", table[~table["Matches"]])


if __name__ == "__main__":
    main()
