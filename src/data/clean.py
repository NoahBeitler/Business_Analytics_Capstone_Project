"""Clean the combined flight data into an analysis-ready table."""

# Owner: Noach (Kobi decides the cleaning rules in notebooks/02)
# TODO:
# - Parse FlightDate to datetime; build scheduled departure/arrival datetimes from CRSDepTime/CRSArrTime.
# - Flag cancelled (Cancelled == 1) and diverted (Diverted == 1) flights; keep them for cancellation rate but exclude from delay metrics.
# - Map CancellationCode (A carrier, B weather, C NAS, D security) to labels.
# - Fill delay-cause columns (CarrierDelay, WeatherDelay, NASDelay, SecurityDelay, LateAircraftDelay) with 0 where the flight was not delayed 15+ min; document this.
# - Drop exact duplicate rows; check for duplicate (date, carrier, flight number, origin) keys.
# - Check and handle impossible values (negative air time, arrival before departure without overnight).
# - Handle overnight flights that cross midnight.
# - Keep ArrDel15 as the model target and ArrDelay minutes for the dashboard; neither is ever a predictor.
# - Save data/processed/flights_clean.parquet.
# - Write each cleaning rule and the rows it affected to docs/03_methodology.md.
