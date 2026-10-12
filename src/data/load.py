"""Load raw BTS monthly CSVs and combine them."""

# Owner: Noach (Kobi decides which files/columns)
# TODO:
# - load_month(path, columns=config.KEEP_COLUMNS): read with explicit dtypes (category for codes, Int64 for nullable ints).
# - load_all(years): read every month, filter to in-scope airlines early to save memory, concat.
# - Write the combined table to data/interim/flights_combined.parquet.
# - Log row counts per month to spot missing or partial months.
# - Consider chunked reading or pyarrow/duckdb if memory is a problem.
