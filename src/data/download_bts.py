"""Download BTS On-Time Performance monthly files into data/raw/.

The zip files are saved exactly as BTS provides them and are never unzipped or
edited in place; later steps read the CSV straight out of each zip.

Usage (from the repo root):
    python -m src.data.download_bts     # all 36 months listed in src/config.py

Manual fallback if the URL ever changes: go to
https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr
("Reporting Carrier On-Time Performance (1987-present)"), tick "Prezipped File",
pick the year and month, and save the zip into data/raw/ with the name below.
"""

# Owner: Noach

import csv
import hashlib
import io
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

from src import config
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)


def raw_path(year, month):
    return config.DATA_RAW / f"bts_ontime_{year}_{month:02d}.zip"


def download_month(year, month, retries=3):
    """Download one month's zip to data/raw/, skipping it if already there."""
    path = raw_path(year, month)
    if path.exists() and zipfile.is_zipfile(path):
        log.info("%s already downloaded, skipping", path.name)
        return path

    url = config.BTS_URL.format(year=year, month=month)
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=300)
            response.raise_for_status()
            if not zipfile.is_zipfile(io.BytesIO(response.content)):
                raise ValueError("response is not a zip file")
            tmp = path.with_suffix(".part")
            tmp.write_bytes(response.content)
            tmp.replace(path)  # only a complete file ever gets the final name
            log.info("Downloaded %s (%.1f MB)", path.name, len(response.content) / 1e6)
            return path
        except (requests.RequestException, ValueError) as err:
            log.warning("Attempt %d for %d-%02d failed: %s", attempt, year, month, err)
            time.sleep(5 * attempt)
    raise RuntimeError(f"Could not download {year}-{month:02d} from {url}")


def count_rows(path):
    """Count data rows in the CSV inside a zip (without unzipping to disk)."""
    with zipfile.ZipFile(path) as zf:
        csv_name = next(n for n in zf.namelist() if n.lower().endswith(".csv"))
        with zf.open(csv_name) as f:
            return sum(1 for _ in f) - 1  # minus the header line


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def download_range(years=config.YEARS, months=config.MONTHS, workers=4):
    """Download every month (a few at a time) and write data/raw/download_log.csv."""
    ensure_dir(config.DATA_RAW)
    year_months = [(year, month) for year in years for month in months]

    # The BTS server is slow per connection, so download a few months in parallel
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(lambda ym: download_month(*ym), year_months))

    rows = []
    for year, month in year_months:
        path = raw_path(year, month)
        rows.append({
            "year": year,
            "month": month,
            "file": path.name,
            "source_url": config.BTS_URL.format(year=year, month=month),
            "size_bytes": path.stat().st_size,
            "md5": md5(path),
            "csv_rows": count_rows(path),
            "logged_on": date.today().isoformat(),
        })

    with open(config.DOWNLOAD_LOG, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    log.info("Wrote %s (%d months)", config.DOWNLOAD_LOG, len(rows))


if __name__ == "__main__":
    download_range()
