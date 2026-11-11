"""Ron: likelihood-ratio test of adding departure hour (DepHour) to model 8.

The test is now part of the team's model run (src/models/run.py, departure_hour_test),
so it always uses the current definition of a late arrival and the same model code.
This script runs just that test:

    python docs/individual_updates/ron/dephour_lr_test.py      -> models/departure_hour_test.json

The results from Nov 4, 2026 (original 15-minute definition) are kept in dephour_lr_test.json
and model_8_plus_dephour.csv beside this file.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root, so "src" imports work

from src.models import run

train, _ = run.load()
fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
result = run.departure_hour_test(fit, check)
if result is None:
    sys.exit("No DepHour column: rebuild the model tables with python -m src.features.build_features")
print(json.dumps({k: result[k] for k in ("lr_chi2", "lr_df", "lr_p_value")}, indent=1))
