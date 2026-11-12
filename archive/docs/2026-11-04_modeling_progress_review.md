# Project Review: Statistical Modeling Progress

**Project:** Airline Schedule Reliability and Flight Delays
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project

**Question:** Can an airline use historical flight data to find problem areas in its schedule and make better scheduling decisions? We model the probability that a scheduled flight arrives 15 or more minutes late.

> **Note (Nov 11, 2026):** the results below use the original definition of a late arrival (BTS's `ArrDel15`: 15+ minutes late). The models have since been rebuilt with a new definition, `LateArrival`: 15+ minutes late, or 7.7%+ of the scheduled flight time on flights of 3+ hours. The code was also simplified to `src/models/logit.py` and `src/models/run.py`. The results files referenced below are archived in `models/archive_15min/`; new results come from `python -m src.models.run`.

---

## a. What we have accomplished so far

1. **Built the full dataset.** We downloaded all 36 monthly U.S. Bureau of Transportation Statistics (BTS) On-Time Performance files for January 2023 – December 2025: 20,928,579 flights from all reporting airlines. We cleaned and validated them (every month's row count matches the raw files) and built model-ready tables.
2. **Defined the model.** Binary logistic regression for `ArrDel15` (1 = arrived 15+ minutes late, 0 = not), with 7 predictors that are known when the schedule is made.
3. **Step 1 – one simple logistic regression per predictor (models 1–7)** and **Step 2 – one multiple logistic regression with all 7 predictors (model 8).** Each has a full statistical output: coefficients, standard errors, z-tests, p-values, 95% confidence intervals, odds ratios, log-likelihood, likelihood-ratio test, McFadden R², AIC, and BIC. All 8 use **every 2023 flight** (6,743,403) and are checked on **every 2024 flight** (6,965,247).
4. **Final model and test.** Model 8 was tuned on 2023 → 2024, refitted on all 13,708,650 flights from 2023–2024, and tested **once** on all 6,879,484 flights of 2025, against a baseline.
5. **Interpretation.** Odds ratios in plain language, calibration, and error analysis by airline, month, and departure hour.
6. **One reproducible workflow.** All modeling is in one group notebook and a few scripts that share the same data, split, model, and settings; 39 automated tests check the data, the predictors, and the models (including that our regression output equals the standard `statsmodels` package).

## b. How we did it

**Data**

| Table | Years | Flights | Late rate | Used for |
|-------|-------|---------|-----------|----------|
| Fit | 2023 | 6,743,403 | 20.5% | Models 1–8 (estimates and statistical tests) |
| Check | 2024 | 6,965,247 | 20.9% | Comparing models and choosing settings |
| Train | 2023–2024 | 13,708,650 | 20.7% | Final model |
| Test | 2025 | 6,879,484 | 22.3% | One final test |

Cancelled and diverted flights (340,445) have no arrival delay, so they are excluded from the model; they stay in the data for the dashboard's cancellation rates.

**Variables**

| Variable | Role | Type | How it enters the regression |
|----------|------|------|------------------------------|
| `ArrDel15` | Dependent variable (Y) | Qualitative (binary) | 1 = 15+ minutes late |
| `Reporting_Airline` | Predictor | Qualitative | Dummies; reference = Southwest (WN) |
| `Origin` | Predictor | Qualitative | Dummies; reference = Atlanta (ATL) |
| `Dest` | Predictor | Qualitative | Dummies; reference = Atlanta (ATL) |
| `Month` | Predictor | Qualitative | Dummies; reference = October |
| `DayOfWeek` | Predictor | Qualitative | Dummies; reference = Friday |
| `Distance` | Predictor | Quantitative | Per 100 miles |
| `CRSElapsedTime` | Predictor | Quantitative | Per hour of scheduled flight time |

**Method**

- Python (pandas, scikit-learn, SciPy). Each qualitative predictor becomes 0/1 dummy variables, with its most common category as the reference. Airports with fewer than 1,000 flights in 2023 are grouped into one "infrequent" dummy, leaving 232 origin and 232 destination dummies.
- **Statistical regressions (models 1–8):** plain maximum-likelihood logistic regression (no penalty), fitted with Newton's method on all 6.7 million 2023 flights. Standard errors come from the inverse information matrix, exactly as in a statistics package; our test confirms the coefficients, standard errors, and p-values match `statsmodels` to six significant digits, and a team member independently reran model 8 and got the same log-likelihood, coefficients, and AUC.
- **Two versions of model 8, clearly labeled:** the *textbook* model 8 (no penalty, fit 2023, checked 2024) gives the coefficient table and statistical tests; the *final* model 8 (C = 0.1, fit on 2023–2024) is the one tested on 2025 and interpreted. They give the same picture.
- **Time-based split:** fit on 2023, check on 2024; the final model is fitted on 2023–2024 and tested once on 2025.
- **Tuning the final model:** six versions compared on 2023 → 2024 (regularization C = 0.01, 0.1, 1, each with and without balanced class weights). The probability threshold for "high risk" maximizes F1 on 2024.
- **Measures:** McFadden R², likelihood-ratio χ², AIC/BIC (fit); ROC AUC (ranking, 0.5 = coin flip), PR AUC, Brier score (accuracy of the probabilities, lower is better), precision / recall / F1 (prediction).

## c. Why we took these steps

- **Logistic regression** because the outcome is binary (late or not) and the coefficients become **odds ratios** a scheduling team can understand ("JetBlue flights have 1.30 times the odds of arriving late compared with Southwest, other things equal"). A black-box model might score slightly higher but could not show *where* the schedule has problems, which is the client's question.
- **Only predictors known before departure.** Actual times, actual delay minutes, taxi times, and the BTS delay-cause columns are known only after the flight; using them would make the model look good but useless for planning (data leakage). Delay causes go into the dashboard instead.
- **One predictor at a time, then all together** (as requested): to see each variable's own effect, then how much they add together and how each odds ratio changes once the others are held constant.
- **Full statistical output** (standard errors, confidence intervals, likelihood-ratio tests, AIC/BIC) so each effect's precision and each model's fit can be judged, not only its accuracy.
- **Time-based split** because an airline uses past years to plan future schedules; a random split would let the model learn from the "future". The 2025 test set was used only once.
- **A baseline** to show the model adds information beyond "about 1 in 5 flights is late"; **Brier score and calibration** because the dashboard will show each flight's probability of being late.
- **Grouping rare airports** keeps estimates stable; an airport with a few hundred flights would get an unreliable coefficient.

## d. Code and summary of output

### Code (all in the repository)

| File | What it does |
|------|--------------|
| `src/data/download_bts.py`, `load.py`, `clean.py`, `validate.py` | Download, combine, clean, and validate the 36 monthly BTS files |
| `src/features/build_features.py` | Model tables and the time-based split |
| `src/config.py` | Predictors, variable types, years, and leakage rules in one place |
| `src/models/logistic_regression.py` | **Models 1–8 with full statistical output** (coefficients, SE, z, p, CI, odds ratios, LR test, R², AIC, BIC) |
| `src/models/univariate.py`, `train.py`, `evaluate.py` | Model comparison on 2024, tuning and final fit on 2023–2024, the one test on 2025 |
| `docs/individual_updates/ron/dephour_lr_test.py` | Likelihood-ratio test of adding departure hour to model 8 |
| `notebooks/06_modeling.ipynb` | **One group notebook** with every step on every flight: models 1–8, predictor checks, plain-language odds ratios, calibration, error analysis, final 2025 test |
| `tests/` | 39 automated tests |

To reproduce: `python -m src.models.logistic_regression`, `python -m src.models.train`, `python -m src.models.evaluate` (data steps in `scripts/run_pipeline.sh`). Full outputs are in `models/` and `models/logistic_regression/`.

### Step 1 and Step 2: the 8 logistic regressions

Fit on every 2023 flight (N = 6,743,403); AUC and Brier on every 2024 flight. Every model's likelihood-ratio test against the intercept-only model has p < 0.001.

| Model | Predictors | Type | Coef. | Log-likelihood | LR χ² | McFadden R² | AIC | AUC 2023 | AUC 2024 | Brier 2024 |
|-------|------------|------|-------|----------------|-------|-------------|-----|----------|----------|------------|
| 1 | Reporting_Airline | Qual. | 14 | −3,384,231 | 84,447 | 0.0123 | 6,768,492 | 0.576 | 0.550 | 0.1644 |
| 2 | Origin | Qual. | 232 | −3,398,741 | 55,427 | 0.0081 | 6,797,949 | 0.563 | 0.546 | 0.1643 |
| 3 | Dest | Qual. | 232 | −3,406,967 | 38,974 | 0.0057 | 6,814,401 | 0.552 | 0.532 | 0.1647 |
| 4 | Month | Qual. | 11 | −3,385,277 | 82,356 | 0.0120 | 6,770,578 | 0.578 | 0.557 | 0.1637 |
| 5 | DayOfWeek | Qual. | 6 | −3,420,422 | 12,066 | 0.0018 | 6,840,857 | 0.529 | 0.530 | 0.1645 |
| 6 | Distance | Quant. | 1 | −3,421,965 | 8,980 | 0.0013 | 6,843,933 | 0.533 | 0.517 | 0.1649 |
| 7 | CRSElapsedTime | Quant. | 1 | −3,422,938 | 7,033 | 0.0010 | 6,845,880 | 0.528 | 0.515 | 0.1649 |
| **8** | **All 7 combined** | Mixed | **497** | **−3,309,023** | **234,864** | **0.0343** | **6,619,041** | **0.630** | **0.597** | **0.1621** |

Baseline (2023 late rate for every 2024 flight): AUC 0.500, Brier 0.1648.

- Each predictor alone explains little (McFadden R² ≤ 0.012); **month and airline** matter most.
- **Combining them fits much better:** model 8 has about 3 times the best single model's R² and the lowest AIC and BIC, despite 497 coefficients, and the best AUC on 2024 (0.597 vs 0.557).

### Model 8 coefficients (selected; all 498 in `models/logistic_regression/model_8_all_variables_combined.csv`)

Odds ratio vs the reference category, other 6 predictors held fixed, with 95% confidence interval. All shown have p < 0.001 unless noted.

| Predictor | Category | Coefficient (SE) | Odds ratio [95% CI] |
|-----------|----------|------------------|---------------------|
| Airline (vs Southwest) | Hawaiian | 0.540 (0.014) | 1.72 [1.67, 1.76] |
| | Frontier | 0.399 (0.006) | 1.49 [1.47, 1.51] |
| | JetBlue | 0.266 (0.006) | 1.30 [1.29, 1.32] |
| | Delta | −0.346 (0.005) | 0.71 [0.70, 0.71] |
| | Endeavor | −0.459 (0.008) | 0.63 [0.62, 0.64] |
| | Republic | −0.614 (0.007) | 0.54 [0.53, 0.55] |
| Month (vs October) | July | 0.782 (0.005) | 2.18 [2.17, 2.20] |
| | June | 0.701 (0.005) | 2.02 [2.00, 2.04] |
| | March | 0.536 (0.005) | 1.71 [1.69, 1.73] |
| | November | −0.153 (0.005) | 0.86 [0.85, 0.87] |
| Day (vs Friday) | Tuesday | −0.308 (0.004) | 0.74 [0.73, 0.74] |
| | Sunday | 0.004 (0.004), p = 0.21 | 1.00 [1.00, 1.01] |
| Origin (vs Atlanta) | Fort Lauderdale | 0.368 (0.009) | 1.44 [1.42, 1.47] |
| | Newark | 0.325 (0.009) | 1.38 [1.36, 1.41] |
| | Honolulu | −0.823 (0.016) | 0.44 [0.43, 0.45] |
| Destination (vs Atlanta) | San Francisco | 0.494 (0.009) | 1.64 [1.61, 1.67] |
| | Las Vegas | 0.470 (0.008) | 1.60 [1.57, 1.63] |
| Distance | per 100 miles | 0.121 (0.002) | 1.13 [1.12, 1.13] |
| CRSElapsedTime | per hour | −0.597 (0.009) | 0.55 [0.54, 0.56] |

- With 6.7 million flights almost every effect is statistically significant; 87 of the 497 coefficients are not (p ≥ 0.05), mostly small airports and Sunday.
- **`Distance` and `CRSElapsedTime` change sign when combined** (alone: 1.015 per 100 miles and 1.066 per hour). They are almost the same variable (correlation 0.983), so the model splits their shared effect into large opposite coefficients; together a trip 500 miles (about an hour) longer has an odds ratio of about 1.0. Dropping either one lowers the 2024 ROC AUC by only 0.0015, so one of the two should be dropped.
- Some effects change when combined: Hawaiian Airlines goes from 1.12 alone to 1.72, because its low-delay Hawaiian airports are now held fixed.

### Final model: the one test on 2025

Tuning on 2023 → 2024 gave almost identical results for all six versions (AUC 0.5967–0.5973). Balanced class weights did not help and made the probabilities much worse (log loss 0.673 vs 0.503), so we kept the unweighted model with C = 0.1 (658 coefficients after refitting on 2023–2024) and a high-risk threshold of 0.168.

| 2025 test (6,879,484 flights) | Final model | Baseline |
|-------------------------------|-------------|----------|
| ROC AUC | **0.574** | 0.500 |
| PR AUC | **0.273** | 0.223 |
| Brier score (lower is better) | **0.1721** | 0.1736 |

At the threshold: precision 0.246, recall 0.736, F1 0.369.

**Interpretation of the final model on 2025:**
- **Calibration:** the riskiest tenth of 2025 flights was late 2.0 times as often as the safest tenth (31.5% vs 15.5%). 2025 was a worse year (22.3% late vs 20.7%), so the probabilities are a little low (largest gap 5.1 percentage points).
- **Where it is worst:** October–December 2025 (December under-predicted by 8.6 points), PSA Airlines and Republic (8.0 points each); Republic is the hardest airline to rank (AUC 0.516).

### What the results mean so far

- The combined model beats every single predictor and the baseline, and still beats the baseline on 2025, a year it never saw.
- The model is **modest** (AUC 0.574 on 2025), which is expected for schedule-only predictors: weather, air-traffic control, and a late incoming aircraft cause many delays and are not known in advance.
- It is most useful for **identifying risky parts of the schedule** (summer and early spring, low-cost and Hawaiian carriers, South Florida, New York, San Francisco and Las Vegas, Fridays) rather than predicting individual flights.
- **The biggest gap is time of day.** The model predicts about 20–22% late at every hour, but actual 2025 late rates rise from 8.9% at 5 am to 32.6% at 7 pm. Scheduled departure hour is known when the schedule is made, so we tested adding it to model 8 (same 2023 fit, 2024 check):

| | Model 8 | Model 8 + departure hour |
|---|---|---|
| Coefficients | 497 | 519 |
| Log-likelihood | −3,309,023 | −3,216,331 |
| McFadden R² | 0.0343 | **0.0613** |
| AIC | 6,619,041 | **6,433,703** |
| ROC AUC (2024) | 0.597 | **0.652** |
| Brier (2024) | 0.1621 | **0.1569** |

  The likelihood-ratio test of the nested models gives χ² = 185,383 with 22 degrees of freedom (p < 0.001), and AIC and BIC both prefer the model with departure hour. With the other 7 predictors held fixed, a 7 pm departure has **3.79 times** the odds of arriving late compared with a 6 am departure (95% CI 3.74–3.84), a 5 pm departure 3.61 times, and a noon departure 2.20 times.

### Next steps

1. Decide whether to add scheduled departure hour as a predictor (likelihood-ratio test p < 0.001; AUC 0.597 → 0.652 on 2024), or report it as the main limitation. It is also the most actionable lever for schedulers.
2. Drop one of `Distance` / `CRSElapsedTime`, which carry the same information.
3. Turn the odds ratios into plain-language scheduling recommendations, and build the dashboard (route, airport, time of day, delay reasons, delay-risk predictor).

---

*Generative AI use (course policy): we used Claude Code (Anthropic) to help write and test parts of the data and modeling code and to draft documentation. Each use is logged in `docs/ai_usage_log.md`.*
