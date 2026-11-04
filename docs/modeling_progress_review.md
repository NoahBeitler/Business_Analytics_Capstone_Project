# Project Review: Statistical Modeling Progress

**Project:** Airline Schedule Reliability and Flight Delays
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project

**Question:** Can an airline use historical flight data to find problem areas in its schedule and make better scheduling decisions? We model the probability that a scheduled flight arrives 15 or more minutes late.

---

## a. What we have accomplished so far

1. **Built the full dataset.** We downloaded all 36 monthly U.S. Bureau of Transportation Statistics (BTS) On-Time Performance files for January 2023 – December 2025: 20,928,579 flights from all reporting airlines. We cleaned them, checked them against the raw files (every month's row count matches), and built model-ready tables.
2. **Defined the model.** Binary logistic regression for `ArrDel15` (1 = arrived 15+ minutes late, 0 = not), using 7 predictors that are known when the schedule is made.
3. **Step 1: one simple logistic regression per predictor (7 models)** to see how much each variable explains on its own.
4. **Step 2: one multiple logistic regression with all 7 predictors (model 8)**, tuned on 2023 → 2024, fitted on all 13.7 million flights from 2023–2024, and tested once on the 6.9 million flights of 2025.
5. **Compared every model with a baseline** that gives every flight the average late rate.
6. **Wrote the work as reusable, tested code.** Any team member can rebuild the data and rerun every model with a few commands, and 34 automated tests check the cleaning, predictors, and models.

## b. How we did it

**Data**

| Table | Years | Flights | Late rate |
|-------|-------|---------|-----------|
| Training | 2023–2024 | ≈13.7 million | ≈20.7% |
| Test | 2025 | 6,879,484 | 22.3% |

Cancelled and diverted flights (about 340,000) have no arrival delay, so they are excluded from the model. They stay in the data for the dashboard's cancellation rates.

**Variables**

| Variable | Role | Type |
|----------|------|------|
| `ArrDel15` | Dependent variable (Y) | Qualitative (binary) |
| `Reporting_Airline` | Predictor | Qualitative (15 airlines) |
| `Origin` | Predictor | Qualitative (departure airport) |
| `Dest` | Predictor | Qualitative (arrival airport) |
| `Month` | Predictor | Qualitative (1–12) |
| `DayOfWeek` | Predictor | Qualitative (1 = Monday … 7 = Sunday) |
| `Distance` | Predictor | Quantitative (miles) |
| `CRSElapsedTime` | Predictor | Quantitative (scheduled minutes) |

**Method**

- Python with pandas and scikit-learn (`LogisticRegression`).
- Qualitative predictors are turned into 0/1 dummy variables, with the most common category as the reference (Southwest for airlines, October for month, Friday for day of week, Atlanta for airports). Airports with very few flights are grouped into one "infrequent" category. Quantitative predictors are rescaled (per 100 miles, per hour).
- **Time-based split:** models are fitted on earlier flights and checked on later flights. Step 1 and the tuning of model 8 fit on 2023 and check on 2024. The final model 8 is fitted on 2023–2024 and tested once on 2025.
- **Tuning model 8:** six versions compared on 2023 → 2024 (regularization C = 0.01, 0.1, 1, each with and without balanced class weights); the best by AUC was refitted on all of 2023–2024, preferring the unweighted model when AUCs are within 0.001 because its probabilities match real delay rates. The probability threshold for "high risk" was chosen to maximize F1 on 2024.
- **Measures:** ROC AUC (ranking, 0.5 = coin flip), PR AUC, Brier score (accuracy of the probabilities; lower is better), McFadden R², likelihood-ratio test, and precision / recall / F1 at the threshold.

## c. Why we took these steps

- **Logistic regression** because the outcome is binary (late or not) and the coefficients turn into **odds ratios** that a scheduling team can understand ("Frontier flights have 1.65 times the odds of arriving late compared with Southwest"). A black-box model might score slightly higher but could not explain *where* the schedule has problems, which is the client's question.
- **Only predictors known before departure.** Actual times, actual delay minutes, taxi times, and the BTS delay-cause columns are known only after the flight, so using them would make the model look good while being useless for planning (data leakage). The delay causes are used in the dashboard instead.
- **One predictor at a time first, then all together** (as requested) to see each variable's own effect, then how much they add when combined and how their odds ratios change once the others are held constant.
- **Time-based split** because an airline would use past years to plan future schedules. A random split would let the model learn from the "future" and overstate its accuracy. The 2025 test set was used only once, for the final model.
- **A baseline** so we can show the model adds information beyond "about 1 in 5 flights is late".
- **Brier score and calibration**, not only AUC, because the dashboard will show each flight's probability of being late, so the probabilities themselves must be accurate.
- **Grouping rare categories** keeps estimates stable: an airport with a few hundred flights would otherwise get an unreliable coefficient.

## d. Code and summary of output

### Code (all in the repository)

| File | What it does |
|------|--------------|
| `src/data/download_bts.py`, `load.py`, `clean.py`, `validate.py` | Download, combine, clean, and validate the 36 monthly BTS files |
| `src/features/build_features.py` | Build the model tables and the time-based train/test split |
| `src/config.py` | Predictors, variable types, years, and leakage rules in one place |
| `notebooks/06_modeling.ipynb` | **One group notebook** on every flight, using the same pipeline and settings as the scripts: Step 1 (7 simple regressions), Step 2 (all 7 combined), predictor checks, odds ratios in plain language, calibration, error analysis, departure-hour check, and the final 2025 test (charts in `reports/figures/`) |
| `src/models/univariate.py` | The 8 models (7 single-predictor + all combined) on the full data, fit 2023 → check 2024 |
| `src/models/train.py` | Tunes and fits the final model on 2023–2024 |
| `src/models/evaluate.py` | Tests the final model once on 2025 against the baseline |
| `src/models/predict.py` | Delay probability for a planned flight (for the dashboard) |
| `tests/` | 34 automated tests |

To reproduce: `python -m src.models.univariate`, `python -m src.models.train`, `python -m src.models.evaluate` (data steps in `scripts/run_pipeline.sh`).

### Step 1: one predictor at a time (models 1–7)

Each model fitted on **all 6,743,403 flights from 2023** and scored on **all 6,965,247 flights from 2024** (`src/models/univariate.py`). McFadden R² comes from an earlier 1,000,000-flight 2023 sample; the group notebook `notebooks/06_modeling.ipynb` recomputes it on every flight. Every predictor is statistically significant (likelihood-ratio p < 0.001), but with millions of flights the size of the effect matters more than the p-value.

| Model | Predictor | Type | Coefficients | McFadden R² | ROC AUC 2024 | Brier 2024 |
|-------|-----------|------|--------------|-------------|--------------|------------|
| 1 | Month | Qualitative | 11 | 0.0122 | 0.557 | 0.1637 |
| 2 | Reporting_Airline | Qualitative | 14 | 0.0123 | 0.550 | 0.1644 |
| 3 | Origin | Qualitative | 279 | 0.0081 | 0.546 | 0.1643 |
| 4 | Dest | Qualitative | 280 | 0.0055 | 0.532 | 0.1647 |
| 5 | DayOfWeek | Qualitative | 6 | 0.0018 | 0.530 | 0.1645 |
| 6 | Distance | Quantitative | 1 | 0.0013 | 0.517 | 0.1649 |
| 7 | CRSElapsedTime | Quantitative | 1 | 0.0010 | 0.515 | 0.1649 |

No single schedule variable explains much alone (all R² near 0.01, AUC 0.52–0.55); season (month) and airline matter most.

**Largest effects (odds ratio compared with the reference category, each predictor alone):**

- **Airline** (vs Southwest, 21.8% late): Frontier 1.65, JetBlue 1.62, Spirit 1.45; Delta 0.70, SkyWest 0.69.
- **Month** (vs October, 15.5% late): July 2.17, June 2.01, March 1.69; November 0.85.
- **Day of week** (vs Friday, 22.5% late): Tuesday 0.72, Wednesday 0.80, Saturday 0.83.
- **Departure airport** (vs Atlanta): Fort Lauderdale 1.92, Orlando 1.74, Miami 1.71, Las Vegas 1.64.
- **Distance** 1.015 per 100 miles; **scheduled flight time** 1.066 per hour.

### Step 2: all 7 predictors combined (model 8)

**Checked on 2024** (fitted on all 2023 flights, scored on all 2024 flights):

| Measure | Model 8 (all 7) | Best single predictor (Month) | Baseline |
|---------|-----------------|-------------------------------|----------|
| ROC AUC | **0.597** | 0.557 | 0.500 |

On Ron's 1M / 500k samples model 8 gave the same picture (ROC AUC 0.595, PR AUC 0.271 vs 0.209 for the baseline, Brier 0.163 vs 0.165).

**Tuning (2023 → 2024, full data):**

| C | Class weight | ROC AUC | Log loss | Best F1 (threshold) |
|---|--------------|---------|----------|---------------------|
| 0.01 | none | 0.5968 | 0.5032 | 0.362 (0.168) |
| **0.1** | **none** | **0.5969** | **0.5033** | **0.362 (0.168)** |
| 1 | none | 0.5967 | 0.5033 | 0.362 (0.168) |
| 0.01 | balanced | 0.5972 | 0.6728 | 0.363 (0.440) |
| 0.1 | balanced | 0.5973 | 0.6726 | 0.363 (0.441) |
| 1 | balanced | 0.5971 | 0.6729 | 0.363 (0.439) |

All six versions rank flights almost identically (AUC within 0.0006), so the settings barely matter. Balanced class weights give no real gain in AUC or F1 but make the probabilities much worse (log loss 0.673 vs 0.503), so we kept the **unweighted model with C = 0.1** and a high-risk threshold of 0.168. The final model has 658 coefficients and was fitted on all 13,708,650 flights from 2023–2024.

**Final test on 2025** (model 8 refitted on all 13.7 million flights from 2023–2024, tested once):

| Measure (2025 test, 6,879,484 flights) | Model 8 | Baseline |
|----------------------------------------|---------|----------|
| ROC AUC | **0.574** | 0.500 |
| PR AUC | **0.273** | 0.223 |
| Brier score (lower is better) | **0.1721** | 0.1736 |

At the chosen threshold (flag a flight as high risk if its predicted probability is ≥ 16.8%): precision 0.246, recall 0.736, F1 0.369.

**Interpretation of the final model on 2025** (the saved final model, scored on every 2025 flight; matches `models/model_metrics.json` exactly):

- **Largest effects (odds ratios, other 6 predictors held fixed, vs the most common category):** July 2.45 and June 2.06 compared with October; flights landing at San Francisco 1.93 and Aspen 2.02 compared with Atlanta; flights leaving Hawaiian airports much lower (Kona 0.29, Honolulu 0.43); Hawaiian Airlines 1.68 compared with Southwest once its low-delay airports are held fixed.
- **`Distance` and `CRSElapsedTime`** are almost the same variable (correlation 0.983) and together have no effect (joint odds ratio 1.00 for a trip 500 miles longer).
- **Calibration:** the riskiest tenth of 2025 flights was late 2.0 times as often as the safest tenth (31.5% vs 15.5%). Because 2025 was a worse year, the model's probabilities are a little low (largest gap 5.1 percentage points).
- **Where it is worst:** October–December 2025 (December under-predicted by 8.6 points), PSA Airlines and Republic (8.0 points each); Republic is the hardest airline to rank (AUC 0.516).

### What the results mean so far

- Combining the 7 predictors beats every single predictor (2024 AUC 0.597 vs 0.557 for month alone) and the baseline, and still beats the baseline on 2025, a year the model never saw.
- The model is **modest** (AUC 0.574). That is expected for schedule-only predictors: weather, air-traffic control, and a late incoming aircraft cause many delays and are not known in advance. 2025 was also a worse year (22.3% late vs about 20.7%), which the model slightly under-predicts.
- At this stage the model is most useful for **identifying risky parts of the schedule** (low-cost carriers, summer months, Florida and Las Vegas airports, Fridays and Sundays) rather than predicting individual flights. Its precision (25%) is only a little above the 22% late rate.
- **The biggest gap is time of day.** The 7-predictor model predicts about 20–22% late at every hour, but actual 2025 late rates rise from 8.9% at 5 am to 32.6% at 7 pm. Scheduled departure hour (known when the schedule is made) was the strongest single predictor in our earlier tests (AUC 0.62 on 2024), and adding it to model 8 raises the 2024 ROC AUC from 0.597 to 0.652 and lowers the Brier score from 0.162 to 0.157 (all flights, fit on 2023, checked on 2024).

### Next steps

1. Decide whether to add scheduled departure hour as an 8th predictor (AUC 0.597 → 0.652 on 2024), or report it as the main limitation. It is also the most actionable lever for schedulers.
2. Consider dropping one of `Distance` / `CRSElapsedTime`, which carry the same information.
3. Turn the odds ratios into plain-language scheduling recommendations.
4. Dashboard pages (route, airport, time of day, delay reasons, delay-risk predictor).

---

*Generative AI use (course policy): we used Claude Code (Anthropic) to help write and test parts of the data and modeling code and to draft documentation. Each use is logged in `docs/ai_usage_log.md`.*
