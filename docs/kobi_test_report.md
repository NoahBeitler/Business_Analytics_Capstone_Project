# Kobi's test report — fresh-clone pipeline and dashboard

> Update Dec 22: package versions have since been pinned in `requirements.txt` (Dec 21) and the dashboard is now two pages; the findings below are the Dec 16 fresh-clone record.

**Date:** December 16, 2026 · **Tester:** Kobi (data and cleaning-rules lead), run with Muse after Jacob approved executing the cloned code
**Clone:** fresh clone of `NoahBeitler/Business_Analytics_Capstone_Project` at commit `ad57e78` ("Add APA citations and a generative AI statement to the report"), on a Linux machine that is not Noach's laptop.

## Environment

- Linux, Python 3.12.3, Node v24.22.1, npm 10.9.4, 4 CPUs, ~8 GB RAM with a 6 GB shared-memory limit for the test processes (this matters below).
- Fresh venv; `pip install -r requirements.txt` eventually installed everything, but only after retries: the first two attempts died on interrupted wheel downloads (`scipy` at 24.1/35.3 MB, then `pydeck` at 6.8/13.1 MB; `error: incomplete-download`). Installing in three chunks with `--resume-retries 20` worked. That is a network problem, not a repo problem — but note `requirements.txt` is unpinned except `scikit-learn>=1.3`, so a fresh install today pulled pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.10.0, pyarrow 26.0.1, matplotlib 3.11.2, plotly 7.2.0, streamlit 1.68.0, pytest 9.2.0, requests 2.34.2. Everything below ran on those versions. (Pinning is already Noach's open TODO.)
- README setup instructions show Windows venv activation (`.venv\Scripts\activate.bat`); on Linux/macOS it is `source .venv/bin/activate`. Minor doc gap.

## 1. Unit tests

`python -m pytest -q` — **75 passed, 1 skipped**, 1 warning, 10m54s.

The warning: `tests/test_models.py::test_predict_one_with_an_interaction` — `RuntimeWarning: overflow encountered in exp` in pandas. The test still passes; worth a look so a deliberately extreme interaction coefficient does not produce inf/nan probabilities silently.

## 2. Full pipeline from the fresh clone

| Step | Command | Result | Time |
|---|---|---|---|
| Download | `python -m src.data.download_bts` | ✅ 36/36 months, 1,049,533,684 bytes (~1,001 MB on disk), download log written | 10m32s total (files done in ~5 min; the rest is the single-threaded row counting for the log) |
| Combine | `python -m src.data.load` | ✅ `flights_combined.parquet`, 20,928,579 rows, 355 MB | 8m10s |
| Clean | `python -m src.data.clean` | ❌ **OOM-killed (exit 137), twice** | died at 35s and 22s |
| Model tables | `python -m src.features.build_features` | ⚠️ not run stock (needs the clean file; same load-everything pattern) | — |
| Validate | `python -m src.data.validate` | ❌ **OOM-killed (exit 137)** | died at 37s |
| Models | `python -m src.models.run --sample 0.1` | ✅ reproduced the saved results (below) | 17m41s |
| Weather | `src.data.weather` | ⏭️ not re-run on purpose: `data/reference/weather_daily.csv` is committed and the free Open-Meteo archive has a daily airport limit | — |
| Explore / subset search / cross-validation / weather test / confusion | — | ⏭️ not re-run (time; the main model run is the reproducibility check that matters most) | — |

### What breaks: memory

`clean.py` reads the whole 20.9M-row combined parquet into pandas, copies it (`df = df.copy()`), and runs `drop_duplicates()` over all 33 columns. `validate.py` holds the combined **and** clean tables in memory at the same time. On this machine (6 GB process limit) both are killed by the OOM killer with no error message from the code itself — a teammate on a modest laptop would just see the process die. It presumably works on Noach's machine, which is exactly the "works on my laptop" risk this test exists to catch.

**Workaround used to finish the test:** apply the repo's own `clean()` and `make_model_table()` month-by-month (the combined parquet has one row group per month) and stream the results to parquet. Exact duplicates share a flight date and `ScheduledDepartures` groups by airport-day-hour, so month chunks give identical results. That took 5m08s and peaked well under the limit. Recommendation: chunk `clean.py`/`validate.py` the same way, or document a minimum RAM (likely 16 GB) in the README.

### Counts vs. the repo's validation report

| Check | Expected (`docs/data_validation_report.md`) | This run | Match |
|---|---|---|---|
| Downloaded CSV rows, 36 months | 20,928,579 | 20,928,579 | ✅ exact |
| Combined rows | 20,928,579 | 20,928,579 | ✅ exact |
| Clean rows (duplicates removed) | 20,928,579 (0 removed) | 20,928,579 (0 removed every month) | ✅ exact |
| Cancelled | 287,134 | 287,134 | ✅ exact |
| Diverted | 53,309 | 53,309 | ✅ exact |
| No arrival result (`ArrDelay` missing) | 340,445 | 340,445 | ✅ exact |
| Train rows 2023–2024 | 13,708,650 | **13,708,649** | ⚠️ off by 1 |
| Test rows 2025 | 6,879,484 | **6,879,483** | ⚠️ off by 1 |
| ArrDel15 late, train / test | 2,836,665 / 1,534,638 | 2,836,664 / 1,534,637 | ⚠️ off by 1 each |

The off-by-one in each split is real and explained: two completed flights have a **negative** scheduled elapsed time (2023-03-23 YX JFK–PWM has `CRSElapsedTime = -5` and arrived 231 min late; 2025-11-19 OO DTW–LEX has `-60` and arrived 218 min late). Negative elapsed time falls outside every `FlightLength` band, so `FlightLength` is NaN and `make_model_table` drops both rows as "missing predictor" (the log says `Dropped 1 rows with a missing predictor` once per split). The committed validation report still counts them in the split, so the report is stale relative to the current code — rerunning `validate` (once it fits in memory) will change those four numbers by 1. Either fix is fine (drop them, or band negative elapsed times as the shortest band), but the report and code should agree. Impact on results: nil.

### Model reproduction

`python -m src.models.run --sample 0.1` on the rebuilt tables reproduced the committed model: AUC 2024 **0.6759** (model 14), gradient-boosted trees 0.6812, final 2025 test **ROC AUC 0.6754**, Brier 0.1710, F1 0.400 at the 0.320 cut-off. `models/model_metrics.json` differs from the committed file only in last-digit floating-point noise (e.g. log-likelihood −683635.443863172 vs −683635.4438631721); sample sizes identical (1,370,865 train / 687,948 test). No candidate predictor or interaction cleared the +0.002 AUC bar, same as before.

## 3. Dashboard in a clean environment

Live site: https://business-analytics-capstone-project.vercel.app

**Clean build:** `npm ci` (39 packages, 29s) and `npm run build` in `website/` from the fresh clone both succeed with no errors (data step: 39,209 route rows, 362 origin files, 10,212 airport rows, 362 airport files, 6,458 time rows, 362 time files; TypeScript check passes; Vite build 11.77s, dist 30 MB). The built asset hashes (`index-DsNBKU8G.js`, `index-CzjVHawC.css`) are identical to the ones the live site serves, so **the live site is running current `main`**.

**Live pages:** `/`, `/routes`, `/airports`, `/time`, `/reasons`, `/risk` all return HTTP 200 with the app shell; an unknown path also returns 200 and the router redirects it to `/routes`. All data files the pages fetch return 200: `data/routes.json` (1.08 MB), `airports.json`, `time.json`, `model.json`, `cancellations.json`, and per-airport files (checked JFK origin/airport/time). Numbers in the live `routes.json` reconcile exactly with the pipeline: scheduled 20,928,579, cancelled 287,134, completed 20,588,134, late 4,832,175; 362 airports, 15 airlines, years 2023–2025. `cancellations.json` is labelled 2023–2024, matching the on-page disclosure on the reasons page (known, not a new bug).

**Not verified:** interactive behavior in a real browser — clicking filters, console errors, and visual mobile layout were not tested in this environment (no browser available to the tester). The code has a viewport meta tag and CSS breakpoints at 1000/800/520 px, and data loading has error handling with cache eviction on failure, but someone should still do one click-through pass on desktop and phone before the demo. One performance note: first load pulls ~1.4 MB of JSON plus a 431 KB JS bundle (142 KB gzipped); fine on broadband, slowish on weak venue wifi — load the site before presenting.

## Bug / issue list

1. **High — pipeline OOM on modest machines.** `src.data.clean` and `src.data.validate` are killed (exit 137, no message) under a 6 GB memory limit. Chunk them by month or document minimum RAM.
2. **Low — validation report stale by 2 rows.** Current `build_features` drops 2 completed flights with negative `CRSElapsedTime`; `docs/data_validation_report.md` split counts are 1 higher per split than the code now produces. Re-run validation after fixing #1, or band negative elapsed times.
3. **Low — unpinned requirements.** Fresh install pulled pandas 3.1.2 / numpy 2.5.5 etc. It worked this time; pinning (Noach's TODO) prevents a future silent break.
4. **Low — README setup is Windows-only** for venv activation; add the Linux/macOS line.
5. **Info — pytest warning:** `overflow encountered in exp` in `test_predict_one_with_an_interaction`.
6. **Info — dashboard interactive pass still owed** (filters/console/mobile in a real browser); build and live data verified clean.

## Bottom line

The pipeline reproduces the project's numbers exactly from a fresh clone — download, combine, cleaning rules, and the 10%-sample model (AUC 0.675) all check out — **provided the machine has enough RAM**. The one real break is memory: clean and validate die silently on a 6 GB limit. The dashboard builds clean from the clone and the live site serves current code with reconciling numbers.

## Dashboard browser click-through (Dec 16, 2026, clean browser profile)

All 5 pages loaded with real numbers/charts; none stuck on loading. Filters verified working on /routes, /airports, /time, /reasons (toggling 2024 off updated percentages, counts and charts). /risk sample ATL->BOS Delta 5:30 PM gave 15% late (Medium); changing to 7:30 PM updated instantly to 16%. /reasons correctly labels its 2023-2024 unfiltered cancellation section and explains its 21.2% (BTS 15+ rule) vs 23.5% elsewhere. Console errors could not be inspected (no console access); true phone width (~375px) not tested, 956px width was legible.

Minor bugs found:
1. /airports "Most and least reliable airports" list says "arrivals late" with counts differing from the departing map (e.g. SCK 1,601 arrivals vs 1,615 flights) — direction wording to verify.
2. /airports right-hand "How to read it" text truncated at right edge at 1920px width (wrapped correctly at 956px).
3. /risk flight-time input flagged invalid in accessibility tree despite working visually.
