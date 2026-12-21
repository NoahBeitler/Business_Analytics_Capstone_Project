# Archive

Kept as a record of earlier work. Nothing here is used by the current code, and the
current results never depend on these files.

| Folder | What it is | Why it was archived |
|---|---|---|
| `results_15min_rule/` | Model results, tables and charts presented on Nov 4, 2026, when a late arrival was BTS's `ArrDel15` (15+ minutes late) and the predictors included Distance but not departure hour | Replaced by the current model (`LateArrival`, 7 predictors chosen in `notebooks/03_eda.ipynb`); its saved model cannot be loaded by the current code |
| `docs/` | The Nov 4 project review and the modeling-day plan | Describe the earlier model (C = 0.1, threshold 0.168, two versions of model 8) |
| `excel_exports/` | Scripts that exported the flights to Excel for review, and the sample workbook | One-off review aids; they show the earlier response (`ArrDel15`) and predictors |
| `streamlit_dashboard/` | The first dashboard: a five-page Streamlit app (routes, airports, time of day, delay reasons, delay risk), with the risk-page helpers and their test | Replaced by the website in `website/` (Nov 30), which was simplified to two pages on Dec 21. Archived Dec 21; it needs `pip install streamlit` and its imports still use the old `dashboard` package name, so it does not run from here as is |
| `Flight_Delay_Calculator_2026-11-23.html` | The Nov 23 copy of the one-page calculator, with the 7-predictor model | Out of date; the current calculator is `docs/index.html`, refreshed by `scripts/export_calculator_model.py` |

The current results are in `models/` (made by `python -m src.models.run`).
