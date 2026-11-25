# Flight Delay Guide (website)

**Owner:** Nadav · Built with React, TypeScript and Vite. Page 1 (Routes) follows Ron's `docs/dashboard_design_pages_1_3.md`.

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

| File | What it does |
|---|---|
| `src/data.ts` | Loads the data and adds up counts (same definitions as `summarise()` in `src/analysis/dashboard_tables.py`) |
| `src/pages/RoutesPage.tsx` | Page 1 |
| `src/components/` | Filter bar, bar chart and route table, shared by later pages |
| `vercel.json` | Lets page links work on Vercel (set the project's root directory to `website`) |
