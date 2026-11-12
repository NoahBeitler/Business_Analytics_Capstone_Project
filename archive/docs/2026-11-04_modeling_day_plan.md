# Modeling Day: Who Does What

**Goal for today:** run the logistic regression for `ArrDel15` (arrived 15+ minutes late) on our 2023–2024 training data, evaluate it on 2025, and understand what it says. Model rules are in [PROJECT_PLAN.md](../PROJECT_PLAN.md), sections 4.2–4.5.

Everyone works directly on `main` (no other branches). > **Update:** the modeling notebooks are now combined into one group notebook, `notebooks/06_modeling.ipynb`, so everyone trains and tests on the same flights, split, model, and settings. Each person's work is a section of it (Nadav: sections 1–3 and 8, Kobi: section 4, Ron: sections 5–7). The file names below are from the original plan.

Each person works in **their own file**, so nobody edits the same thing and pulls don't conflict.

| Person | Job | Your file |
|--------|-----|-----------|
| Nadav | Main model: baseline, logistic regression, tuning, final test result | `notebooks/06_modeling.ipynb` |
| Kobi | Predictor checks: which predictors overlap or don't help | `notebooks/06b_model_diagnostics.ipynb` (new) |
| Ron | Interpretation: odds ratios, calibration, where the model is wrong | `notebooks/06c_model_interpretation.ipynb` (new) |
| Noach | Code: turn the agreed model into `src/models/train.py` and `evaluate.py` | `src/models/`, `models/` |

---

## 0. Setup (everyone, first 30 minutes)

1. **Get the data.** The model tables are not in Git. Nadav shares `data/processed/model_train.parquet` (70 MB) and `model_test.parquet` (36 MB). Put them in your own `data/processed/` folder. (The other option is to run `scripts/run_pipeline.sh` yourself, which downloads all 36 months and takes much longer.)
2. **Get the latest `main`.** We only use the `main` branch, so don't create a new one:
   ```bash
   git checkout main
   git pull
   pip install -r requirements.txt
   ```
3. **Run the starter code below** to check that it works on your laptop. Use the same settings so everyone's numbers can be compared.

### Starter code (shared by everyone)

Run it from the repo root (or from `notebooks/` after `import os; os.chdir("..")`). On a 1M-row sample it trains in about 10 seconds. The full 13.7M rows take a few minutes.

```python
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src import config

# Same sample for everyone (random_state=42). Remove .sample(...) for the full data.
train = pd.read_parquet(config.TRAIN_FILE).sample(1_000_000, random_state=config.RANDOM_STATE)
test = pd.read_parquet(config.TEST_FILE).sample(500_000, random_state=config.RANDOM_STATE)
X_train, y_train = train[config.PREDICTORS], train[config.TARGET]
X_test, y_test = test[config.PREDICTORS], test[config.TARGET]

preprocess = ColumnTransformer([
    # Categories with fewer than 1,000 training flights are grouped into "infrequent" (= "Other")
    ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=1000),
     config.CATEGORICAL_PREDICTORS),
    ("num", StandardScaler(), ["Distance", "CRSElapsedTime"]),
    ("bin", "passthrough", ["IsWeekend"]),
])
model = Pipeline([("prep", preprocess), ("logit", LogisticRegression(max_iter=1000))])
model.fit(X_train, y_train)

p = model.predict_proba(X_test)[:, 1]
print("ROC AUC ", roc_auc_score(y_test, p))
print("PR AUC  ", average_precision_score(y_test, p))
print("Brier   ", brier_score_loss(y_test, p))
print("Baseline Brier", brier_score_loss(y_test, [y_train.mean()] * len(y_test)))
```

First result (1M-row sample): **ROC AUC 0.645** (a coin flip is 0.5), PR AUC 0.336, Brier 0.166 compared with 0.174 for the baseline. That's a modest model, which is normal for schedule-only predictors with no weather data. It's our starting point.

> **Test-set rule:** The 2025 test set is for the final answer only. For tuning and comparing versions, train on **2023** and validate on **2024** (`train[train.Year == 2023]` and `train[train.Year == 2024]`).

---

## Nadav: main model (`06_modeling.ipynb`)

- [ ] Baseline: predict the 2023–2024 late rate (20.7%) for every flight. Report its Brier score and its AUC (0.5).
- [ ] Main logistic regression with all predictors (the starter code).
- [ ] Compare on 2023 → 2024: default compared with `class_weight="balanced"`, and a few values of `C` (for example 0.01, 0.1, 1).
- [ ] Choose a probability threshold for "high risk". Report precision, recall, F1 and the confusion matrix at that threshold.
- [ ] **Midday:** use Kobi's findings to decide which predictors to keep. Write down the final spec and tell Noach and Ron.
- [ ] Fit the final model on all of 2023–2024 and evaluate it **once** on 2025.

## Kobi: predictor checks (`06b_model_diagnostics.ipynb`)

Some of our predictors carry the same information. That makes the coefficients hard to explain even when accuracy is fine. Check these and report back by midday:

- [ ] `IsWeekend` compared with `DayOfWeek`: `IsWeekend` is fully determined by `DayOfWeek`, so keeping both makes their coefficients meaningless. Recommend dropping one.
- [ ] `Distance` compared with `CRSElapsedTime`: calculate their correlation. If it's above 0.9, recommend keeping only one.
- [ ] `Route` compared with `Origin` + `Dest`: compare the AUC with and without `Route`.
- [ ] `DepHour` compared with `ArrHour`: same idea.
- [ ] Drop-one test: remove one predictor at a time (2023 → 2024) and record how much the AUC falls. This shows which predictors matter most.
- [ ] `min_frequency`: try 500, 1,000 and 5,000. How many categories are left, and does the AUC change?

## Ron: interpretation (`06c_model_interpretation.ipynb`)

Start with the starter model. When Nadav freezes the final spec, rerun on that model.

- [ ] Odds-ratio table: `np.exp(coef)` with feature names from `model.named_steps["prep"].get_feature_names_out()`. List the top 10 predictors that raise delay risk and the top 10 that lower it, in plain language (for example, "a 7 pm departure has 1.8 times the odds of arriving late compared with ...").
- [ ] Calibration chart: put the predicted probabilities into 10 bins and compare each bin with the actual late rate. Use plotly, which is already in `requirements.txt`.
- [ ] Error analysis: AUC and actual compared with predicted late rate by airline, month and departure hour. Where does the model do worst?
- [ ] Save the charts to `reports/figures/`.

## Noach: model code (`src/models/`)

- [x] `train.py`: use the starter pipeline as a function. Train on `config.TRAIN_FILE`, save `models/delay_model.joblib`, and log the predictors and settings.
- [x] `evaluate.py`: compute ROC AUC, PR AUC, Brier score, precision, recall, F1 at the threshold, and the baseline. Write `models/model_metrics.json`.
- [ ] Once Nadav freezes the final spec (midday), update the predictor list in `config.py` and rerun.
- [x] Add the train and evaluate steps to `scripts/run_pipeline.sh`.
- [x] Add `models/*.joblib` to `.gitignore` if the saved model is large. Not needed: the saved model is about 0.4 MB.

---

## Checkpoints

| When | What |
|------|------|
| Start | Everyone has the data, the latest `main`, and the starter code running |
| Midday | Kobi shares the predictor findings, then Nadav freezes the final predictor list and C/class weight |
| Afternoon | Noach reruns the scripts with the final spec; Ron reruns the interpretation on the final model |
| End of day | Each person pulls, pushes their own file to `main`, and tells the group; someone else looks over each change |

Before committing a notebook: **Restart kernel and Run all**, and don't commit big data outputs.
