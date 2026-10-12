#!/usr/bin/env bash
# Run the full pipeline from a fresh clone.
#
# Owner: Noach
# TODO:
# - set -euo pipefail and cd to the repo root.
# - Step 1: python -m src.data.download_bts --start 2021-01 --end <latest>.
# - Step 2: python -m src.data.load.
# - Step 3: python -m src.data.clean.
# - Step 4: python -m src.features.build_features.
# - Step 5: python -m src.analysis.metrics (writes dashboard summary CSVs).
# - Step 6: python -m src.models.train && python -m src.models.evaluate.
# - Step 7: echo how to start the dashboard (streamlit run dashboard/app.py).
# - Add flags to skip download or training; print timing for each step.
# - Windows users: add a run_pipeline.ps1 equivalent or document running the steps by hand.
