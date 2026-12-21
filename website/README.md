# Flight Delay Guide (website)

**Owner:** Nadav · Built with React, TypeScript and Vite. Two pages:

- **Check a flight** (`/`, `src/pages/CheckFlightPage.tsx`): the model's chance a planned flight arrives late, a safer hour,
  the other airlines on the route, and the route's worst months, cancellations and airport warnings. It follows the
  Streamlit prototype, now in `archive/streamlit_dashboard/pages/5_delay_risk_predictor.py`.
- **Travel tips** (`/tips`, `src/pages/TipsPage.tsx`): late share by departure hour and by airline, and cancellations by month
  (`reports/tables/delay_causes/cancellations_by_month.csv`, 2023–2024).

Until Dec 21 there were five pages (Routes, Airports, Time of day, Delay reasons, Delay risk; designs by Ron and Kobi).
The professor asked us to keep only what is useful to the customer, so they were folded into these two; the old pages are in Git history.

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

Check a flight computes the model's chance in the browser from `models/final_model_coefficients.csv` (exported to
`public/data/model.json`); it matches `src.models.predict.predict_one` exactly. After rerunning the model
(`python -m src.models.run`), run the site again. Typical flight times come from
`reports/tables/dashboard/route_minutes.csv` (`python -m src.data.dashboard_tables --minutes`).

| File | What it does |
|---|---|
| `src/data.ts` | Loads the data and adds up counts (same definitions as `summarise()` in `src/analysis/dashboard_tables.py`); the model's prediction |
| `src/pages/CheckFlightPage.tsx`, `TipsPage.tsx` | The two pages |
| `src/components/` | Risk-by-hour chart, line chart, ranking and stacked bars |
| `vercel.json` | Lets page links work on Vercel (set the project's root directory to `website`) |
