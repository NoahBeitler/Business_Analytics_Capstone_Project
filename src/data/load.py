"""Load the raw BTS monthly zips and combine them into one Parquet file.

Each month is read straight from its zip (the raw files are never changed),
only the columns in config.KEEP_COLUMNS are kept, and every month is given the
same data types, so 2023, 2024, and 2025 end up with identical variables.

Usage (from the repo root):
    python -m src.data.load
"""

# Owner: Noach (Kobi decides which files/columns)

import zipfile

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from src import config
from src.data.download_bts import raw_path
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

# One fixed type per column, used for every month
DTYPES = {col: "string" for col in config.TEXT_COLUMNS}
DTYPES.update({
    "Year": "Int16", "Month": "Int8", "DayofMonth": "Int8", "DayOfWeek": "Int8",
    "Flight_Number_Reporting_Airline": "Int32",
    "CRSDepTime": "Int16", "DepTime": "Int16", "CRSArrTime": "Int16", "ArrTime": "Int16",
    "DepDel15": "Int8", "ArrDel15": "Int8", "Cancelled": "Int8", "Diverted": "Int8",
    "CRSElapsedTime": "Int16", "ActualElapsedTime": "Int16", "Distance": "Int16",
    "DepDelay": "Float32", "ArrDelay": "Float32",
    "CarrierDelay": "Float32", "WeatherDelay": "Float32", "NASDelay": "Float32",
    "SecurityDelay": "Float32", "LateAircraftDelay": "Float32",
})


def read_header(zip_path):
    """Return the column names of the CSV inside a BTS zip."""
    with zipfile.ZipFile(zip_path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            return pd.read_csv(f, nrows=0).columns.tolist()


def load_month(year, month):
    """Read one month's CSV out of its zip with the project's fixed data types."""
    path = raw_path(year, month)
    with zipfile.ZipFile(path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            # Read numbers as floats first (BTS writes e.g. "123.00"), then cast
            df = pd.read_csv(
                f,
                usecols=config.KEEP_COLUMNS,
                dtype={c: "string" for c in config.TEXT_COLUMNS},
                low_memory=False,
            )
    df = df[config.KEEP_COLUMNS].astype(DTYPES)
    return df


def load_all(years=config.YEARS, months=config.MONTHS):
    """Combine all months into data/interim/flights_combined.parquet."""
    ensure_dir(config.DATA_INTERIM)
    expected_header = None
    writer = None
    total = 0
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
            total += len(df)
            log.info("%d-%02d: %d rows", year, month, len(df))
    writer.close()
    log.info("Wrote %s (%d rows)", config.COMBINED_FILE, total)


if __name__ == "__main__":
    load_all()
