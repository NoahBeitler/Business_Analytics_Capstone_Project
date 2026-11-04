"""Ron: likelihood-ratio test of adding departure hour (DepHour) to model 8.

Uses the team's textbook logistic regression (src/models/logistic_regression.py,
plain maximum likelihood, no penalty) with the same data and split as models 1-8:
fit on all 2023 flights, check on all 2024 flights. 2025 is not used.

    Model 8:            ArrDel15 ~ the 7 predictors
    Model 8 + DepHour:  ArrDel15 ~ the 7 predictors + DepHour (qualitative, one dummy per hour)

The two models are nested, so LR = 2 * (LL with DepHour - LL without) follows a
chi-square distribution with df = number of added DepHour coefficients.

Needs model tables that still contain DepHour (built by src/features/build_features.py).

Usage (from the repo root):
    python docs/individual_updates/ron/dephour_lr_test.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root, so "src" imports work

from scipy.stats import chi2

from src import config
from src.models import logistic_regression as LR
from src.models.train import load_training_data

OUT = Path(__file__).resolve().parent

df = load_training_data()
if "DepHour" not in df.columns:
    sys.exit("No DepHour column: rebuild the model tables with python -m src.features.build_features")
fit, check = df[df.Year == LR.FIT_YEAR], df[df.Year == LR.CHECK_YEAR]
del df

s8, _, _, _ = LR.logistic_regression(config.PREDICTORS, fit, check)
saved = list(config.CATEGORICAL_PREDICTORS)
try:
    config.CATEGORICAL_PREDICTORS = saved + ["DepHour"]  # for this test only; the team spec is unchanged
    sh, table, _, _ = LR.logistic_regression(config.PREDICTORS + ["DepHour"], fit, check)
finally:
    config.CATEGORICAL_PREDICTORS = saved

lr = 2 * (sh["log_likelihood"] - s8["log_likelihood"])
df_lr = sh["coefficients"] - s8["coefficients"]
result = {
    "fit_year": LR.FIT_YEAR, "check_year": LR.CHECK_YEAR,
    "fit_flights": s8["n_flights"], "check_flights": s8["n_check_flights"],
    "lr_chi2": lr, "lr_df": df_lr, "lr_p_value": float(chi2.sf(lr, df_lr)),
    "model_8": {k: s8[k] for k in ("coefficients", "log_likelihood", "mcfadden_r2", "aic", "bic", "auc_check", "brier_check")},
    "model_8_plus_dephour": {k: sh[k] for k in ("coefficients", "log_likelihood", "mcfadden_r2", "aic", "bic", "auc_check", "brier_check")},
}
(OUT / "dephour_lr_test.json").write_text(json.dumps(result, indent=1, default=float))
table.to_csv(OUT / "model_8_plus_dephour.csv", index=False)
print(json.dumps(result, indent=1, default=float))
