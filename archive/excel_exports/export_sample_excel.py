"""Write a small Excel file showing real transformed flights and yearly counts.

Meant for showing the data preparation to the professor: a few real flights
per year with every predictor, the four generated predictors next to the
columns they come from, and ArrDel15. It is not the modeling data (that is
data/processed/model_*.parquet, about 20 million rows).

Usage (from the repo root, after src.features.build_features):
    python -m src.data.export_sample_excel
"""

# Owner: Nadav

import numbers
from datetime import date

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src import config
from src.utils import get_logger

log = get_logger(__name__)

OUTPUT_FILE = config.DOCS_DIR / "BTS_Predictor_Sample_2023-2025.xlsx"
PER_YEAR = {"On time": 4, "Late": 4, "Cancelled": 1, "Diverted": 1}  # 10 flights per year

FONT = "Arial"
GROUP_COLORS = {  # header fill per column group
    "Flight": "D9D9D9",
    "Original predictors": "DDEBF7",
    "Source for generated": "FFF2CC",
    "Generated predictors": "E2EFDA",
    "Response": "FCE4D6",
    "Context only": "EDEDED",
}

# (column in the clean table, header in Excel, group, number format)
SAMPLE_COLUMNS = [
    ("Year", "Year", "Flight", "0"),
    ("FlightDate", "FlightDate", "Flight", "yyyy-mm-dd"),
    ("FlightStatus", "FlightStatus", "Flight", None),
    ("Reporting_Airline", "Reporting_Airline", "Original predictors", None),
    ("Origin", "Origin", "Original predictors", None),
    ("Dest", "Dest", "Original predictors", None),
    ("Month", "Month", "Original predictors", "0"),
    ("DayOfWeek", "DayOfWeek", "Original predictors", "0"),
    ("Distance", "Distance (miles)", "Original predictors", "#,##0"),
    ("CRSElapsedTime", "CRSElapsedTime (min)", "Original predictors", "0"),
    ("CRSDepTime", "CRSDepTime (hhmm)", "Source for generated", "0000"),
    ("CRSArrTime", "CRSArrTime (hhmm)", "Source for generated", "0000"),
    ("DepHour", "DepHour", "Generated predictors", "0"),
    ("ArrHour", "ArrHour", "Generated predictors", "0"),
    ("IsWeekend", "IsWeekend", "Generated predictors", "0"),
    ("Route", "Route", "Generated predictors", None),
    ("ArrDel15", "ArrDel15", "Response", "0"),
    ("ArrDelay", "ArrDelay (min)", "Context only", "0"),
    ("ModelUse", "Used in model?", "Context only", None),
]


def thin_border():
    side = Side(style="thin", color="BFBFBF")
    return Border(left=side, right=side, top=side, bottom=side)


def style_header(cell, fill):
    cell.font = Font(name=FONT, bold=True)
    cell.fill = PatternFill("solid", fgColor=fill)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = thin_border()


def style_body(cell, number_format=None, bold=False):
    cell.font = Font(name=FONT, bold=bold)
    cell.border = thin_border()
    if number_format:
        cell.number_format = number_format


def pick_sample(clean):
    """Pick a fixed random set of real flights per year (same rows every run)."""
    groups = {
        "On time": clean["ArrDel15"] == 0,
        "Late": clean["ArrDel15"] == 1,
        "Cancelled": clean["FlightStatus"] == "Cancelled",
        "Diverted": clean["FlightStatus"] == "Diverted",
    }
    parts = []
    for year in config.YEARS:
        in_year = clean["Year"] == year
        for name, n in PER_YEAR.items():
            rows = clean[in_year & groups[name].fillna(False)]
            parts.append(rows.sample(n, random_state=config.RANDOM_STATE))
    sample = pd.concat(parts).sort_values(["Year", "FlightDate", "CRSDepTime"])

    split = {y: "Train" for y in config.TRAIN_YEARS} | {y: "Test" for y in config.TEST_YEARS}
    sample["ModelUse"] = sample["Year"].map(split).where(
        sample["ArrDel15"].notna(), "No (no ArrDel15)")
    return sample


def yearly_counts(clean):
    raw = pd.read_csv(config.DOWNLOAD_LOG).groupby("year")["csv_rows"].sum()
    status = clean.groupby(["Year", "FlightStatus"], observed=True).size().unstack(fill_value=0)
    counts = pd.DataFrame({
        "raw": raw,
        "processed": clean.groupby("Year").size(),
        "cancelled": status["Cancelled"],
        "diverted": status["Diverted"],
        "valid": clean.groupby("Year")["ArrDel15"].count(),
        "late": clean.groupby("Year")["ArrDel15"].sum(),
    })
    counts["no_arrival"] = counts["processed"] - counts["cancelled"] - counts["diverted"] - counts["valid"]
    return counts.astype(int)


def write_read_me(ws, n_sample):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 95
    rows = [
        ("Airline Schedule Reliability: Sample of Transformed BTS Flights", None),
        (None, None),
        ("Purpose", f"Shows {n_sample} real flights (10 per year, 2023-2025) after our data preparation, "
                    "so the predictors, the generated predictors, and the response are easy to see. "
                    "The full prepared data has about 20.9 million flights and is not in this file."),
        ("Source", "U.S. Bureau of Transportation Statistics (BTS), Reporting Carrier On-Time Performance, "
                   "January 2023 - December 2025, all reporting airlines. https://www.transtats.bts.gov/ONTIME/"),
        ("Sheets", "Flights per Year: how many flights were processed each year and how many go into the model.\n"
                   "Sample Flights: the real example flights, with column headers colored by role."),
        (None, None),
        ("Generated predictor", "Rule"),
        ("DepHour", "Hour of the scheduled departure CRSDepTime (hhmm). 1435 -> 14. Midnight 2400 -> 0."),
        ("ArrHour", "Hour of the scheduled arrival CRSArrTime (hhmm). 0559 -> 5. Midnight 2400 -> 0."),
        ("IsWeekend", "1 if DayOfWeek is 6 (Saturday) or 7 (Sunday), otherwise 0. BTS uses 1 = Monday."),
        ("Route", "Origin + \"-\" + Dest, e.g. JFK-LAX. Direction matters: LAX-JFK is a different route."),
        (None, None),
        ("Response", "ArrDel15 = 1 if the flight arrived 15 or more minutes late, 0 otherwise. It is blank for "
                     "cancelled and diverted flights; these stay in the data for the dashboard but are "
                     "excluded from the model."),
        ("Model split", "Train: 2023-2024. Test: 2025. Only information known before departure is used."),
        ("Context only", "ArrDelay is shown only to explain ArrDel15. It is known after the flight, so it is "
                         "never a predictor."),
        (None, None),
        ("Why 110 columns?", "Every line of the BTS CSV, including the header, ends with an extra comma. "
                             "Software reading the file therefore sees a 110th column with no name and no "
                             "values. The real variables are the 109 listed in our January 2025 Data "
                             "Dictionary. We do not use the empty column."),
        (None, None),
        ("Created", f"{date.today().isoformat()} by src/data/export_sample_excel.py from "
                    "data/processed/flights_clean.parquet. Sample rows are picked at random "
                    f"(random_state={config.RANDOM_STATE}) within each year and outcome."),
    ]
    for r, (label, text) in enumerate(rows, start=1):
        a, b = ws.cell(r, 1, label), ws.cell(r, 2, text)
        a.font = Font(name=FONT, bold=True)
        b.font = Font(name=FONT, bold=label in ("Generated predictor",))
        a.alignment = Alignment(vertical="top")
        b.alignment = Alignment(wrap_text=True, vertical="top")
    ws["A1"].font = Font(name=FONT, bold=True, size=14)


def write_counts(ws, counts):
    headers = ["Year", "Raw CSV rows", "Flights processed", "Rows match raw?", "Cancelled", "Diverted",
               "No arrival recorded (BTS error)", "Valid ArrDel15 (used in model)",
               "Late (ArrDel15 = 1)", "Late rate", "Model set"]
    widths = [8, 14, 15, 11, 12, 11, 15, 16, 14, 10, 10]
    ws.cell(1, 1, "Flights processed per year").font = Font(name=FONT, bold=True, size=14)
    for c, (h, w) in enumerate(zip(headers, widths), start=1):
        style_header(ws.cell(3, c, h), "DDEBF7")
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.row_dimensions[3].height = 45

    first = 4
    for i, (year, row) in enumerate(counts.iterrows()):
        r = first + i
        values = [str(year), row["raw"], row["processed"], f'=IF(B{r}=C{r},"Yes","No")',
                  row["cancelled"], row["diverted"], row["no_arrival"],
                  f"=C{r}-E{r}-F{r}-G{r}", row["late"], f"=IF(H{r}=0,0,I{r}/H{r})",
                  "Train" if year in config.TRAIN_YEARS else "Test"]
        for c, v in enumerate(values, start=1):
            cell = ws.cell(r, c, v)
            style_body(cell, "0.0%" if c == 10 else "#,##0")
            cell.font = Font(name=FONT, color="0000FF" if c in (2, 3, 5, 6, 7, 9) else "000000")
    last = first + len(counts) - 1
    t = last + 1
    totals = ["Total"] + [f"=SUM({get_column_letter(c)}{first}:{get_column_letter(c)}{last})"
                          for c in range(2, 4)]
    totals += [f'=IF(B{t}=C{t},"Yes","No")']
    totals += [f"=SUM({get_column_letter(c)}{first}:{get_column_letter(c)}{last})" for c in range(5, 10)]
    totals += [f"=IF(H{t}=0,0,I{t}/H{t})", ""]
    for c, v in enumerate(totals, start=1):
        style_body(ws.cell(t, c, v), "0.0%" if c == 10 else "#,##0", bold=True)

    notes = [
        "Blue numbers are counts from the pipeline (src/data/validate.py, docs/data_validation_report.md); "
        "black cells are formulas.",
        "Raw CSV rows = data rows in the 12 original BTS monthly files for that year.",
        "Valid ArrDel15 = Flights processed - Cancelled - Diverted - No arrival recorded.",
        "No arrival recorded: 2 flights departed but BTS has no arrival for them and does not mark them "
        "cancelled or diverted, so they have no response.",
    ]
    for i, note in enumerate(notes):
        ws.cell(t + 2 + i, 1, note).font = Font(name=FONT, italic=True, color="595959")
    ws.freeze_panes = "B4"


def write_sample(ws, sample):
    # Row 1: group bands, row 2: column headers
    start = 1
    for c, (_, header, group, _) in enumerate(SAMPLE_COLUMNS, start=1):
        style_header(ws.cell(2, c, header), GROUP_COLORS[group])
        ws.column_dimensions[get_column_letter(c)].width = max(10, len(header) + 2)
        is_last = c == len(SAMPLE_COLUMNS) or SAMPLE_COLUMNS[c][2] != group
        if is_last:
            ws.merge_cells(start_row=1, start_column=start, end_row=1, end_column=c)
            style_header(ws.cell(1, start, group), GROUP_COLORS[group])
            start = c + 1
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["S"].width = 17
    ws.row_dimensions[2].height = 32

    for r, (_, flight) in enumerate(sample.iterrows(), start=3):
        for c, (col, _, _, fmt) in enumerate(SAMPLE_COLUMNS, start=1):
            value = flight[col]
            if pd.isna(value):
                value = None
            elif col == "FlightDate":
                value = value.date()
            elif isinstance(value, numbers.Number):
                value = int(value) if float(value).is_integer() else float(value)
            else:
                value = str(value)  # codes and categories
            style_body(ws.cell(r, c, value), fmt)
    ws.freeze_panes = "D3"


def main():
    cols = [c for c, *_ in SAMPLE_COLUMNS if c != "ModelUse"] + ["Cancelled", "Diverted"]
    clean = pd.read_parquet(config.CLEAN_FILE, columns=cols)
    log.info("Loaded %d rows", len(clean))

    sample = pick_sample(clean)
    counts = yearly_counts(clean)
    assert ((clean["Cancelled"] == 1) & (clean["Diverted"] == 1)).sum() == 0, "cancelled and diverted overlap"
    del clean

    wb = Workbook()
    write_read_me(wb.active, len(sample))
    wb.active.title = "Read Me"
    write_counts(wb.create_sheet("Flights per Year"), counts)
    write_sample(wb.create_sheet("Sample Flights"), sample)
    wb.save(OUTPUT_FILE)
    log.info("Wrote %s", OUTPUT_FILE)


if __name__ == "__main__":
    main()
