# Flight Delay Guide (website)

**Owner:** Nadav · Built with React, TypeScript and Vite. Pages 1–3 (Routes, Airports, Time of day) follow Ron's `docs/dashboard_design_pages_1_3.md`;
page 5 (Delay risk) follows the Streamlit prototype `dashboard/pages/5_delay_risk_predictor.py`.
Page 4 (Delay reasons) was approved by Kobi on Dec 14; it is built from the to-do list in `dashboard/pages/4_delay_reasons.py`;
its cancellation charts read `reports/tables/delay_causes/cancellations_by_month.csv` (2023–2024, no filters).

You need [Node.js](https://nodejs.org) 22 or newer.

```bash
cd website
npm install      # first time only
npm run dev      # open http://localhost:5173
npm run build    # production files in dist/
```

There is no server or database. `scripts/build-data.mjs` runs before every `dev` and `build`. It reads
`reports/tables/dashboard/*.csv`, `data/reference/airports.csv`, the late rule in `src/config.py` and `MIN_FLIGHTS`
in `src/analysis/metrics.py`, and writes small JSON files to `public/data/` (not in Git). After rebuilding the CSV tables in Python,
run the site again and it picks them up.

Page 5 computes the model's chance in the browser from `models/final_model_coefficients.csv` (exported to
`public/data/model.json`); it matches `src.models.predict.predict_one` exactly. After rerunning the model
(`python -m src.models.run`), run the site again. Typical flight times come from
`reports/tables/dashboard/route_minutes.csv` (`python -m src.data.dashboard_tables --minutes`).

| File | What it does |
|---|---|
| `src/data.ts` | Loads the data and adds up counts (same definitions as `summarise()` in `src/analysis/dashboard_tables.py`); the model's prediction |
| `src/pages/RoutesPage.tsx`, `AirportsPage.tsx`, `TimePage.tsx`, `ReasonsPage.tsx`, `RiskPage.tsx` | Pages 1–5 |
| `src/components/` | Filter bar, bar chart, line chart, heatmap, rankings, U.S. map, risk-by-hour chart, cause charts and route table |
| `vercel.json` | Lets page links work on Vercel (set the project's root directory to `website`) |
