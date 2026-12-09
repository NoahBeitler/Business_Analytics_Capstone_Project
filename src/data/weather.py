"""Daily weather at the busiest airports, 2023-2025, from Open-Meteo's historical weather archive.

    python -m src.data.weather              # the 60 busiest airports -> data/reference/weather_daily.csv
    python -m src.data.weather --top 80     # more airports (Open-Meteo's free limit is ~5,000 units an hour;
                                            #  3 years at one airport costs ~80 units)

Why: BTS has no weather before the flight (WeatherDelay is filled in after it, so it can never be a
predictor). This adds the weather that actually happened at each airport on each day, to test how
much the model gains from it. Using the real weather is like having a perfect forecast, so the gain
is a best case; at booking time weeks ahead, the weather is not known at all.

Source: Open-Meteo Historical Weather API (https://open-meteo.com, free, CC BY 4.0), ERA5 reanalysis,
at each airport's coordinates from data/reference/airports.csv. Days are local days (timezone=auto).

Columns: airport, date, precipitation_mm, snowfall_cm, wind_gusts_kmh, temp_min_c, weather_code
(WMO code; 95-99 = thunderstorm, 71-77 and 85-86 = snow).
"""

# Owner: Ron

import argparse
import time

import pandas as pd
import requests

from src import config
from src.utils import get_logger

log = get_logger(__name__)

URL = "https://archive-api.open-meteo.com/v1/archive"
OUT = config.DATA_REFERENCE / "weather_daily.csv"
DAILY = {"precipitation_sum": "precipitation_mm", "snowfall_sum": "snowfall_cm",
         "wind_gusts_10m_max": "wind_gusts_kmh", "temperature_2m_min": "temp_min_c", "weather_code": "weather_code"}
ROUTES = config.PROJECT_ROOT / "reports" / "tables" / "dashboard" / "route.csv"


def busiest(n):
    """The n airports with the most scheduled departures in 2023-2025."""
    routes = pd.read_csv(ROUTES)
    return routes.groupby("Origin")["scheduled"].sum().nlargest(n).index.tolist()


def fetch(code, lat, lon, start, end):
    params = {"latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
              "daily": ",".join(DAILY), "timezone": "auto"}
    for attempt in range(70):        # up to ~70 minutes: the free limit is per hour
        try:
            r = requests.get(URL, params=params, timeout=120)
        except requests.RequestException as e:   # dropped connection: wait and try again
            log.info("%s: %s, retrying in 20 s", code, type(e).__name__)
            time.sleep(20)
            continue
        if r.status_code == 429:          # over the free limit: wait and try again
            log.info("%s: rate limited, waiting 60 s", code)
            time.sleep(60)
            continue
        r.raise_for_status()
        daily = r.json()["daily"]
        out = pd.DataFrame({"date": daily["time"], **{new: daily[old] for old, new in DAILY.items()}})
        return out.assign(airport=code)
    raise RuntimeError(f"{code}: still rate limited after 70 tries")


def main():
    parser = argparse.ArgumentParser(description="Daily weather at the busiest airports")
    parser.add_argument("--top", type=int, default=60)
    args = parser.parse_args()
    places = pd.read_csv(config.DATA_REFERENCE / "airports.csv").set_index("code")
    done = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame()
    have = set(done["airport"]) if len(done) else set()
    start, end = f"{config.YEARS[0]}-01-01", f"{config.YEARS[-1]}-12-31"
    parts = [done] if len(done) else []
    for code in busiest(args.top):
        if code in have:
            continue
        parts.append(fetch(code, places.loc[code, "latitude"], places.loc[code, "longitude"], start, end))
        log.info("%s: %d days", code, len(parts[-1]))
        pd.concat(parts, ignore_index=True)[["airport", "date", *DAILY.values()]].to_csv(OUT, index=False)
        time.sleep(1)
    log.info("-> %s", OUT)


if __name__ == "__main__":
    main()
