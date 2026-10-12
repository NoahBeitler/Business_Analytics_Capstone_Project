"""Download BTS On-Time Performance monthly files into data/raw/."""

# Owner: Noach
# TODO:
# - Find the stable download URL for the BTS 'Reporting Carrier On-Time Performance (1987-present)' prezipped files.
# - download_month(year, month) -> Path: download one month's zip to data/raw/, skip if already present.
# - Unzip the CSV and name it bts_ontime_YYYY_MM.csv; delete the zip afterwards to save disk.
# - download_range(years, months): loop with retries, timeouts, and polite delays between requests.
# - Handle months not yet published (404) gracefully and log them.
# - Validate each file: non-empty, expected columns present, row count logged.
# - Add a __main__ CLI (argparse: --start 2021-01 --end 2026-06).
# - Document manual-download fallback in docs/02_data_dictionary.md in case the URL changes.
