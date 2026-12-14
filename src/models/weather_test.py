"""Does the day's weather make the model better? Same model with and without weather.

    python -m src.models.weather_test --sample 0.1   # quick, 10% of flights
    python -m src.models.weather_test                # every flight

Needs data/reference/weather_daily.csv (python -m src.data.weather) and the model tables.

Same rules as models 1-14 (src/models/run.py): fit on 2023, score 2024. 2025 is not used here.
Both models are fitted and scored on exactly the same flights, so the comparison is fair.

Weather predictors (config.WEATHER_PREDICTORS, built in src/features/build_features.py): the weather
that really happened that day at the departure airport and at the arrival airport, in bands:
    <End>Rain   precipitation that day: none (<0.1 mm), light (<2.5), moderate (<10), heavy (<25), very heavy
    <End>Snow   snowfall that day: none, some (<2 cm), heavy (2+ cm)
    <End>Gusts  strongest gust that day: calm (<40 km/h), windy (40-60), very windy (60+)
with <End> = Origin or Dest. (Thunderstorms were tried too, but the archive's daily weather code
never marks one, so there is no storm predictor.)

Important: the real weather is like a PERFECT forecast, so the gain is a best case. At booking
time, weeks ahead, nobody knows the weather; a day-before forecast is less accurate than this.

-> models/weather_test/comparison.csv
"""

# Owner: Ron

import argparse

import numpy as np
import pandas as pd
from scipy.stats import chi2
from sklearn.metrics import brier_score_loss, roc_auc_score

from src import config
from src.models import run
from src.models.logit import Logit
from src.utils import ensure_dir, get_logger

log = get_logger(__name__)

OUT = config.MODELS_DIR / "weather_test"
SCHEDULE = config.CATEGORICAL_PREDICTORS        # the 7 schedule predictors
WEATHER = config.WEATHER_PREDICTORS              # the 6 weather predictors


def compare(fit, check, predictors):
    """Fit with and without weather on the same flights; scores on 2024."""
    rows, models = [], {}
    for name, preds in [("without weather", predictors), ("with weather", predictors + WEATHER)]:
        model = Logit(preds).fit(fit)
        p = model.predict_proba(check)
        y = check[config.TARGET].to_numpy()
        top = p >= np.quantile(p, 0.8)          # flag the riskiest 20% of flights
        rows.append({"model": name, "predictors": len(preds), **{k: model.stats()[k] for k in ["coefficients", "log_likelihood"]},
                     "auc_2024": roc_auc_score(y, p), "brier_2024": brier_score_loss(y, p),
                     "precision_top20_2024": y[top].mean(), "recall_top20_2024": y[top].sum() / y.sum()})
        models[name] = model
    a, b = rows
    lr = 2 * (b["log_likelihood"] - a["log_likelihood"])
    df = b["coefficients"] - a["coefficients"]
    b.update({"lr_chi2": lr, "lr_df": df, "lr_p_value": chi2.sf(lr, df)})
    return pd.DataFrame(rows), models["with weather"]


def main():
    parser = argparse.ArgumentParser(description="Model with and without the day's weather")
    parser.add_argument("--sample", type=float, help="random fraction of flights, e.g. 0.1")
    args = parser.parse_args()
    ensure_dir(OUT)
    flights = run.load(args.sample)[0]
    fit, check = flights[flights["Year"] == run.FIT_YEAR], flights[flights["Year"] == run.CHECK_YEAR]
    log.info("Fit %d flights (2023), check %d (2024)", len(fit), len(check))
    table, model = compare(fit, check, SCHEDULE)
    table.to_csv(OUT / "comparison.csv", index=False)
    coef = model.coefficients()
    coef[coef["predictor"].isin(WEATHER)].to_csv(OUT / "weather_coefficients.csv", index=False)
    for r in table.itertuples():
        log.info("%-16s AUC %.4f  Brier %.5f  precision top 20%% %.3f  recall top 20%% %.3f",
                 r.model, r.auc_2024, r.brier_2024, r.precision_top20_2024, r.recall_top20_2024)


if __name__ == "__main__":
    main()
