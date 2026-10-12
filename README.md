# Business Analytics Capstone Project

**Question:** Can an airline use historical flight data to find problem areas in its schedule and make better scheduling decisions?

**Client:** A U.S. airline's operations / scheduling department.

**Data:** U.S. Bureau of Transportation Statistics On-Time Performance data (2021–2026) — https://www.transtats.bts.gov/ONTIME/

**Deliverables:** A dashboard (delay rate by route/airport, average delay, cancellation rate, delays by time of day, delay reasons) and a simple model estimating the probability a flight is delayed.

## Structure
- `docs/` – proposal, data dictionary, methodology, findings, timeline, AI usage log, `individual_updates/`
- `data/` – raw, interim, processed, reference data
- `notebooks/` – acquisition, cleaning, EDA, delay causes, cascade analysis, modeling
- `src/` – reusable pipeline code (data, features, analysis, models)
- `models/` – saved model and metrics
- `dashboard/` – Streamlit app
- `reports/` – figures, `final_report.ipynb` (written report with code appendix), `presentation/` (deck + technical Q&A appendix)
- `tests/`, `scripts/`
- `CONTRIBUTING.md` – group workflow
