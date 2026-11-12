"""Ron: likelihood-ratio test of adding departure hour (DepHour) to model 8.

Departure hour is now one of the model's predictors (chosen in notebooks/03_eda.ipynb).
This script reruns the test with the team's current model code and late-arrival
definition: model 8 without DepHour vs model 8 (run.added_predictor_test).

    python docs/individual_updates/ron/dephour_lr_test.py      -> models/departure_hour_test.json

The results from Nov 4, 2026 (original 15-minute definition) are kept in dephour_lr_test.json
and model_8_plus_dephour.csv beside this file. The current result is also in section 4 of
notebooks/06_modeling.ipynb.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root, so "src" imports work

from src import config
from src.models import run

train, _ = run.load()
fit, check = train[train["Year"] == run.FIT_YEAR], train[train["Year"] == run.CHECK_YEAR]
without_hour = [p for p in config.PREDICTORS if p != "DepHour"]
result = run.added_predictor_test(fit, check, without_hour, "DepHour")
(run.OUT / "departure_hour_test.json").write_text(json.dumps(result, indent=2, default=float) + "\n")
print(json.dumps({k: result[k] for k in ("lr_chi2", "lr_df", "lr_p_value", "auc_gain")}, indent=1))
