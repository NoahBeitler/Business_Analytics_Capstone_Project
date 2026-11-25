# Project Review: Statistical Modeling

**Project:** Helping Travelers Avoid Late Flights with Historical Flight Data
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project
**Date:** 2026-11-25 (replaces the Nov 4 review, kept in `archive/docs/`; updated for the Nov 23 late rule)

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late? We model the probability that a scheduled flight arrives late, using only information known when the flight is booked.

---

## a. What we have accomplished

1. **Data.** All 36 monthly U.S. Bureau of Transportation Statistics (BTS) On-Time Performance files, January 2023 – December 2025: 20,928,579 flights from every reporting airline, imported, cleaned and validated (every month's row count matches the raw file; `docs/data_validation_report.md`).
2. **A definition of "late" that is fair to short flights** (Kobi's, adopted Nov 23): a flight is late if it arrives 15+ minutes late, or 10%+ of its scheduled flight time late, whichever bar is lower (6 minutes on a 1-hour flight, 15 minutes from 2.5 hours on).
3. **Exploratory analysis** (`notebooks/03_eda.ipynb`) of the late rate by every candidate predictor, which chose the predictors: departure hour added, Distance dropped, flight time entered in bands.
4. **Delay causes** (`notebooks/04_delay_causes.ipynb`): 76% of delay minutes start inside the airline system.
5. **Models 1–8:** one logistic regression per predictor and all 7 combined, with full statistical output, plus a **5-fold cross-validation** of all eight on 2023–2024.
6. **Model improvement tests:** every subset of the predictors (127 models), predictor associations, airport busyness, route history, 20 interactions, and a tree-based comparison model.
7. **Final model,** tested once on 2025 against a baseline, saved for the dashboard's delay-risk page.
8. **Reproducible workflow:** every step is a script plus a group notebook with its outputs on GitHub; 59 automated tests check the data rules, the late rule, the regressions (against `statsmodels`) and the model steps.

## b. How we did it

**Data used** (10% random sample of flights with an arrival result; cancelled and diverted flights have no arrival delay and are excluded from the model):

| Table | Years | Flights | Late rate | Used for |
|---|---|---|---|---|
| Fit | 2023 | 674,290 | 23.0% | Models 1–8, subsets, extra terms (estimates and tests) |
| Check | 2024 | 696,575 | 23.0% | Comparing models and choosing predictors (out-of-sample AUC) |
| Train | 2023–2024 | 1,370,865 | 23.0% | Final model and 5-fold cross-validation |
| Test | 2025 | 687,948 | 24.5% | One final test |

Late rates from the full data: 2023 22.9%, 2024 23.0%, 2025 24.4% (BTS's 15-minute flag: 20.6%, 20.8%, 22.3%). The leading subsets were confirmed on every 2023 and 2024 flight.

**Variables**

| Variable | Role | Type | How it enters the regression |
|---|---|---|---|
| `LateArrival` | Dependent (Y) | Qualitative, binary | 1 = late by the rule above |
| `Reporting_Airline` | Predictor | Qualitative | Dummies; reference = Southwest (most flights) |
| `Origin`, `Dest` | Predictors | Qualitative | Dummies; reference = Atlanta; airports with < 1,000 fitting flights share one "infrequent" dummy |
| `Month` | Predictor | Qualitative | Dummies; reference = October |
| `DayOfWeek` | Predictor | Qualitative | Dummies; reference = Monday |
| `DepHour` | Predictor | Qualitative | Scheduled departure hour, dummies; reference = 6 am |
| `FlightLength` | Predictor | Qualitative | Scheduled flight time in bands (<1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+); reference = 1–2h |

**Method**

- **Late rule.** BTS's flat 15 minutes treats a 15-minute delay the same on a 45-minute hop and a 6-hour flight. Kobi's rule adds a proportional bar for short flights (10% of the scheduled time) and keeps 15 minutes as the most any flight needs. Kobi's 5-fold comparison showed the model scores about the same under this rule, a flat 15 minutes and our earlier rule (AUC 0.663, 0.665 and 0.672), so the choice rests on what the agency's customers would call late. The earlier rule search (`src/models/late_rule_search.py`) is kept as a record.
- **Logistic regression** by plain maximum likelihood (Newton's method on a sparse design matrix, `src/models/logit.py`). Standard errors from the inverse information matrix; a test confirms coefficients, standard errors and p-values equal `statsmodels`.
- **Models 1–8** (`src/models/run.py`): each predictor alone, then all 7 combined. Fit on 2023, scored on 2024.
- **5-fold cross-validation** (`python -m src.models.cross_validation`): models 1–8 are each fitted 5 times on 2023–2024, each time on 4/5 of the flights and scored on the remaining 1/5, so every flight is validated once; reported as the mean and standard deviation of the 5 validation AUCs and Brier scores. Two fold schemes: stratified random folds (the standard version) and 5 consecutive time blocks (each fold validated on a period the model did not see). 2025 is not used.
- **Associations and subsets** (`src/models/explore.py`, `src/models/subset_search.py`): Cramér's V between every pair of predictors (the qualitative version of a correlation matrix), and a model for every one of the 127 subsets.
- **Extra terms:** airport busyness, the route's past late rate (learned from the fitting year only), and 20 interactions (e.g. airline × departure hour). Each must pass a likelihood-ratio test **and** raise the 2024 AUC by at least 0.002.
- **Comparison model:** gradient-boosted trees on the same predictors.
- **Final test:** refit on 2023–2024, one test on 2025. High-risk threshold = best F1 on 2024 (0.214).
- **Measures:** McFadden R², likelihood-ratio χ², AIC, BIC (fit); ROC AUC (ranking), PR AUC, Brier score (probability accuracy), precision, recall, F1, calibration.

## c. Why we took these steps

- **A late rule fair to short flights,** because 15 minutes is a quarter of a 1-hour hop: a customer on a short flight notices a smaller delay. No flight needs more than BTS's 15 minutes, so long flights are judged exactly as BTS judges them.
- **Predictors chosen from the data, not just the available columns:** departure hour has the strongest link with being late (Cramér's V 0.17; late rate 10% at 5 am to 33% at 8 pm); Distance and scheduled flight time are near-duplicates (correlation 0.98), which would make their coefficients unstable, so only flight time is kept; flight time enters in bands because its link with being late is not a straight line.
- **Logistic regression** because the outcome is binary and its coefficients are odds ratios an agent can understand ("a 7 pm departure has 3.7 times the odds of a 6 am one"). The tree model shows a black box would not do meaningfully better.
- **Only predictors known at booking.** Actual times, delay minutes, and the delay-cause fields are known only after the flight; using them would be data leakage. A check stops the build if any is present.
- **A time-based split,** because an agency predicts future flights from past ones. 2025 was used once.
- **Judging by out-of-year AUC, not p-values.** With hundreds of thousands of flights almost every term is "significant" (several interactions have χ² in the thousands) yet lowers the 2024 AUC: they describe 2023's calendar, not a lasting pattern.
- **A baseline** to show the model adds information beyond "about 1 in 4 flights is late", and **calibration** because the dashboard will show each flight's probability.

## d. Code and summary of output

### Code (all in the repository)

| File | What it does |
|---|---|
| `src/data/download_bts.py`, `load.py`, `clean.py`, `validate.py` | Download, combine, clean, and validate the 36 monthly files |
| `src/features/build_features.py` | The late rule, generated predictors, model tables, time-based split |
| `src/config.py` | Late rule, predictors, years, leakage list, in one place |
| `src/models/logit.py` | The logistic regression with full statistical output (and interaction terms) |
| `src/models/late_rule_search.py` | Test of candidate late rules |
| `src/models/explore.py`, `subset_search.py` | Predictor associations; every subset of the predictors |
| `src/models/run.py` | Models 1–8, extra terms, tree comparison, final 2025 test |
| `notebooks/03_eda.ipynb`, `04_delay_causes.ipynb`, `06_modeling.ipynb` | Analysis and the group modeling notebook, with outputs |
| `tests/` | 59 automated tests |

Results tables: `reports/tables/model_results.xlsx` (and one CSV per table).

### Step 1: models 1–8 (fit 2023, N = 674,290; AUC and Brier on 2024)

Every likelihood-ratio test against the intercept-only model has p < 0.001.

| Model | Predictor(s) | Coef. | Log-likelihood | LR χ² | McFadden R² | AIC | AUC 2023 | AUC 2024 | Brier 2024 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Airline | 14 | −359,253 | 8,144 | 0.0112 | 718,536 | 0.572 | 0.538 | 0.1772 |
| 2 | Origin | 99 | −361,060 | 4,531 | 0.0062 | 722,320 | 0.555 | 0.533 | 0.1772 |
| 3 | Destination | 99 | −361,557 | 3,538 | 0.0049 | 723,313 | 0.547 | 0.527 | 0.1773 |
| 4 | Month | 11 | −359,098 | 8,455 | 0.0116 | 718,219 | 0.576 | 0.551 | 0.1761 |
| 5 | Day of week | 6 | −362,629 | 1,394 | 0.0019 | 725,271 | 0.530 | 0.532 | 0.1769 |
| 6 | Departure hour | 20 | −353,491 | 19,668 | 0.0271 | 707,024 | 0.614 | **0.618** | 0.1720 |
| 7 | Flight length | 5 | −362,988 | 675 | 0.0009 | 725,988 | 0.515 | 0.520 | 0.1772 |
| **8** | **All 7** | **254** | **−342,039** | **42,573** | **0.0586** | **684,588** | **0.668** | **0.645** | **0.1690** |

Baseline (2023 late rate for every 2024 flight): AUC 0.500, Brier 0.1773.

- Departure hour alone explains more than any other predictor (R² 0.027), and model 8 has more than twice its fit (R² 0.059) and the lowest AIC and BIC.
- **Departure hour test:** model 8 against model 8 without departure hour: LR χ² = 19,071 on 20 df (p < 0.001), 2024 AUC 0.590 → 0.645.

### Step 1b: 5-fold cross-validation of models 1–8 (2023–2024, 1,370,865 flights)

Each model fitted 5 times on 4/5 of the flights (1,096,692) and scored on the other 1/5 (274,173); every flight validated once. 2025 not used.

| Model | Predictor(s) | Random folds: AUC mean ± sd | Time blocks: AUC mean ± sd | Random folds: Brier |
|---|---|---|---|---|
| 1 | Airline | 0.559 ± 0.001 | 0.555 ± 0.015 | 0.1757 |
| 2 | Origin | 0.546 ± 0.001 | 0.539 ± 0.009 | 0.1763 |
| 3 | Destination | 0.540 ± 0.001 | 0.535 ± 0.009 | 0.1765 |
| 4 | Month | 0.573 ± 0.001 | 0.529 ± 0.035 | 0.1750 |
| 5 | Day of week | 0.531 ± 0.001 | 0.530 ± 0.015 | 0.1767 |
| 6 | Departure hour | 0.616 ± 0.001 | 0.614 ± 0.024 | 0.1719 |
| 7 | Flight length | 0.518 ± 0.001 | 0.518 ± 0.008 | 0.1769 |
| **8** | **All 7** | **0.663 ± 0.001** | **0.639 ± 0.025** | **0.1664** |

- **Random (stratified) folds, the standard 5-fold:** the scores barely move between folds (sd ≤ 0.001), and model 8 beats every single-predictor model in all 5 folds, so the ranking of the models is not luck.
- **Time blocks** (5 consecutive periods of about 5 months): model 8 beats every single-predictor model in all 5 folds too, but its AUC ranges from 0.616 (January–June 2023) to 0.678 (June–October 2023). Month alone drops to 0.529, because the months in a held-out block are seen only from the other year.
- **Random folds are optimistic for future flights:** 0.663 on random folds, 0.645 on 2024 when fitted on 2023, and 0.639 on the 2025 test. Flights in the same fold share days, weather and outages, so a random split partly tests on the period it learned from. This is why the model choices use the time split and the final number is the one test on 2025.
- **Kobi's independent 5-fold run** (`src/models/cross_validate.py`, `reports/tables/five_fold_auc_summary.csv`) under the same rule agrees to the third decimal: airline 0.559, departure hour 0.616, all 7 predictors 0.663 ± 0.001.

### Step 2: which predictors matter, and do they overlap?

| Best model with k predictors | Predictors | AUC 2024 |
|---|---|---|
| 1 | Departure hour | 0.618 |
| 2 | + Month | 0.632 |
| 3 | + Day of week | 0.636 |
| 4 | + Airline | 0.639 |
| 5 | + Destination | 0.641 |
| 6 | + Flight length | 0.643 |
| 7 | All (model 8) | 0.645 |

- Average AUC gain when a predictor is added to a subset: departure hour +0.071, month +0.019, airline +0.010, day of week +0.006, origin +0.005, destination +0.004, flight length +0.004.
- Associations (Cramér's V): airline with origin and destination 0.46, flight length with the airports 0.36–0.38. The airports overlap with airline and length, which is why they add the least. Month, weekday and hour are nearly independent of everything else (≤ 0.14).
- Confirmed on every flight: all 7 predictors AUC 0.648 (522 coefficients); 4 predictors (departure hour, month, day of week, airline) AUC 0.641 with only 53 coefficients. **We keep all 7**, which is best on every score; the 4-predictor model shows that most of the signal sits in a few predictors.

### Step 3: extra terms and a comparison model

| Term (added to model 8) | LR χ² (df) | AUC gain 2024 |
|---|---|---|
| Airline × departure hour | 2,335 (166) | +0.0019 |
| Route's past late rate | 1,178 (1) | +0.0011 |
| Airline × origin | 1,221 (98) | +0.0011 |
| Month × departure hour | 1,585 (187) | +0.0010 |
| Airport busyness | 327 (1) | +0.0004 |
| Airline × month | 2,736 (136) | −0.0022 |
| Month × day of week | 2,866 (66) | −0.0028 |

- None reached the +0.002 bar, so the final model is model 8. Large χ² with a lower next-year AUC is overfitting to 2023.
- Gradient-boosted trees on the same predictors: AUC 0.649 against 0.645 (+0.004). The schedule's information, not the method, sets the limit.

### Step 4: the final model, tested once on 2025

| 2025 test (687,948 flights) | Final model | Baseline |
|---|---|---|
| ROC AUC | **0.639** | 0.500 |
| PR AUC | **0.358** | 0.245 |
| Brier score (lower is better) | **0.1768** | 0.1851 |
| F1 at threshold 0.214 | 0.429 | 0.393 |

At the threshold: precision 0.318, recall 0.662; 51% of flights flagged (confusion matrix: 111,607 true positives, 239,733 false positives, 56,875 false negatives, 279,733 true negatives).

**Selected odds ratios** (final model, other predictors held fixed; all p < 0.001):

| Predictor (reference) | Category | Odds ratio [95% CI] |
|---|---|---|
| Departure hour (6 am) | 7 pm | 3.73 [3.64, 3.83] |
| | noon | 2.21 [2.16, 2.27] |
| | 5 am | 0.83 [0.80, 0.87] |
| Month (October) | July | 2.43 [2.38, 2.48] |
| | June | 2.08 [2.04, 2.12] |
| | January | 1.76 [1.72, 1.79] |
| Day (Monday) | Friday | 1.19 [1.17, 1.20] |
| | Tuesday | 0.85 [0.83, 0.86] |
| Airline (Southwest) | Hawaiian | 2.06 [1.94, 2.18] |
| | Frontier | 1.27 [1.24, 1.30] |
| | Delta | 0.68 [0.67, 0.69] |
| | Republic | 0.51 [0.49, 0.52] |
| Flight length (1–2 h) | under 1 h | 1.16 [1.12, 1.19] |
| | 4–6 h | 0.77 [0.76, 0.79] |
| | 6 h+ | 0.68 [0.65, 0.70] |

Flight length now matters less than under the earlier rule (the 6 h+ odds ratio was 0.33): long flights are judged by BTS's 15 minutes, and short flights by 10% of their time, so the late rate is nearly flat by length (21–24% from 1 hour on, 28% under 1 hour).

**Calibration:** the riskiest tenth of 2025 flights was late 43.1% of the time and the safest tenth 12.3% (3.5 times as often). Predictions ran 0.3–4 points below the actual rate in every tenth, most at the safe end, because 2025 was a worse year (24.5% late against 23.0% in training).

**Where the model is worst:** October–December 2025 (under-predicted by 6–9 points; December predicted 20.4%, actual 29.3%), Republic and PSA Airlines (under-predicted by 8 points each); Spirit over-predicted by 6 points and January by 5. SkyWest, Alaska and Republic are the hardest airlines to rank (AUC 0.61).

### What the results mean

- The model ranks flights by risk well enough to be useful to an agent (the riskiest tenth is late 3.5 times as often as the safest), and beats the baseline on 2025, a year it never saw.
- It is modest as a predictor of individual flights (AUC 0.639), as expected: weather, air traffic and a late incoming plane cause most delays and are not known at booking. No subset, interaction, or more flexible model changes that.
- The AUC is about 0.01 lower than under our earlier rule, because the new rule counts small delays on short flights as late, and small delays are harder to predict from a schedule than large ones. The predictors and their ranking are unchanged.
- The most actionable finding is the departure hour: early flights are late far less often, which is the first recommendation in `docs/04_findings_and_recs.md`.

### Next steps

1. Build the dashboard (delay rates by airline, airport, route, time and month; delay causes; the delay-risk page using this model).
2. Optionally rerun on every flight instead of the 10% sample (the leading models were already confirmed on every flight).
3. Write the final report and presentation.

---

*Generative AI use (course policy): we used Claude Code (Anthropic) to help write and test parts of the data and modeling code and to draft documentation. Each use is logged in `docs/ai_usage_log.md`.*
