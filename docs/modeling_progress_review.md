# Project Review: Statistical Modeling

**Project:** Helping Travelers Avoid Late Flights with Historical Flight Data
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project
**Date:** 2026-11-18 (replaces the Nov 4 review, kept in `archive/docs/`)

> **Note (Nov 23, 2026):** the team changed the definition of late to Kobi's: 15+ minutes late, or 10%+ of the scheduled flight time late, whichever is lower. The numbers below are from the Nov 18 rule (10% of the scheduled time, at least 10 minutes, 45 minutes from 7 hours) and will be updated after the rerun.

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late? We model the probability that a scheduled flight arrives late, using only information known when the flight is booked.

---

## a. What we have accomplished

1. **Data.** All 36 monthly U.S. Bureau of Transportation Statistics (BTS) On-Time Performance files, January 2023 – December 2025: 20,928,579 flights from every reporting airline, imported, cleaned and validated (every month's row count matches the raw file; `docs/data_validation_report.md`).
2. **A time-fair definition of "late".** A flight is late if it arrives 10%+ of its scheduled flight time late, at least 10 minutes, or 45+ minutes late on a flight of 7+ hours. The share and the minimum were chosen by a test of 19 candidate rules.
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
| Fit | 2023 | 674,290 | 20.8% | Models 1–8, subsets, extra terms (estimates and tests) |
| Check | 2024 | 696,575 | 21.0% | Comparing models and choosing predictors (out-of-sample AUC) |
| Train | 2023–2024 | 1,370,865 | 20.9% | Final model |
| Test | 2025 | 687,948 | 22.4% | One final test |

Late rates from the full data: 2023 20.7%, 2024 21.0%, 2025 22.3%. The leading subsets were confirmed on every 2023 and 2024 flight.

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

- **Late rule search** (`src/models/late_rule_search.py`). A stricter rule always looks more predictable, so each rule shape (share, minimum minutes, minutes from 7 hours) had its share solved to call exactly as many flights late as BTS's 15 minutes (20.7%). The shapes then differ only in *which* flights are late; the winner is the one model 8 predicts best within flight-length bands (AUC 0.6486, against 0.6469 for 15 minutes for every flight).
- **Logistic regression** by plain maximum likelihood (Newton's method on a sparse design matrix, `src/models/logit.py`). Standard errors from the inverse information matrix; a test confirms coefficients, standard errors and p-values equal `statsmodels`.
- **Models 1–8** (`src/models/run.py`): each predictor alone, then all 7 combined. Fit on 2023, scored on 2024.
- **5-fold cross-validation** (`python -m src.models.cross_validation`): models 1–8 are each fitted 5 times on 2023–2024, each time on 4/5 of the flights and scored on the remaining 1/5, so every flight is validated once; reported as the mean and standard deviation of the 5 validation AUCs and Brier scores. Two fold schemes: stratified random folds (the standard version) and 5 consecutive time blocks (each fold validated on a period the model did not see). 2025 is not used.
- **Associations and subsets** (`src/models/explore.py`, `src/models/subset_search.py`): Cramér's V between every pair of predictors (the qualitative version of a correlation matrix), and a model for every one of the 127 subsets.
- **Extra terms:** airport busyness, the route's past late rate (learned from the fitting year only), and 20 interactions (e.g. airline × departure hour). Each must pass a likelihood-ratio test **and** raise the 2024 AUC by at least 0.002.
- **Comparison model:** gradient-boosted trees on the same predictors.
- **Final test:** refit on 2023–2024, one test on 2025. High-risk threshold = best F1 on 2024 (0.199).
- **Measures:** McFadden R², likelihood-ratio χ², AIC, BIC (fit); ROC AUC (ranking), PR AUC, Brier score (probability accuracy), precision, recall, F1, calibration.

## c. Why we took these steps

- **A time-fair late rule,** because a traveler on a 6-hour flight is not bothered by 15 minutes, while 15 minutes is a quarter of a 1-hour hop. Fixing the overall late rate at BTS's level keeps the comparison honest: we change *which* flights count as late, not how many.
- **Predictors chosen from the data, not just the available columns:** departure hour has the strongest link with being late (Cramér's V 0.17; late rate 9% at 5 am to 31% at 8 pm); Distance and scheduled flight time are near-duplicates (correlation 0.98), which would make their coefficients unstable, so only flight time is kept; flight time enters in bands because its link with being late is not a straight line.
- **Logistic regression** because the outcome is binary and its coefficients are odds ratios an agent can understand ("a 7 pm departure has 3.9 times the odds of a 6 am one"). The tree model shows a black box would not do meaningfully better.
- **Only predictors known at booking.** Actual times, delay minutes, and the delay-cause fields are known only after the flight; using them would be data leakage. A check stops the build if any is present.
- **A time-based split,** because an agency predicts future flights from past ones. 2025 was used once.
- **Judging by out-of-year AUC, not p-values.** With hundreds of thousands of flights almost every term is "significant" (several interactions have χ² in the thousands) yet lowers the 2024 AUC: they describe 2023's calendar, not a lasting pattern.
- **A baseline** to show the model adds information beyond "about 1 in 5 flights is late", and **calibration** because the dashboard will show each flight's probability.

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
| 1 | Airline | 14 | −340,932 | 6,765 | 0.0098 | 681,894 | 0.570 | 0.538 | 0.1656 |
| 2 | Origin | 99 | −342,237 | 4,156 | 0.0060 | 684,673 | 0.554 | 0.538 | 0.1656 |
| 3 | Destination | 99 | −342,759 | 3,111 | 0.0045 | 685,719 | 0.546 | 0.531 | 0.1656 |
| 4 | Month | 11 | −340,211 | 8,208 | 0.0119 | 680,446 | 0.577 | 0.552 | 0.1647 |
| 5 | Day of week | 6 | −343,647 | 1,336 | 0.0019 | 687,308 | 0.531 | 0.532 | 0.1655 |
| 6 | Departure hour | 20 | −334,557 | 19,515 | 0.0283 | 669,157 | 0.618 | **0.622** | 0.1609 |
| 7 | Flight length | 5 | −342,707 | 3,215 | 0.0047 | 685,427 | 0.537 | 0.545 | 0.1649 |
| **8** | **All 7** | **254** | **−322,437** | **43,755** | **0.0635** | **645,385** | **0.676** | **0.657** | **0.1572** |

Baseline (2023 late rate for every 2024 flight): AUC 0.500, Brier 0.1659.

- Departure hour alone explains more than any other predictor (R² 0.028), and model 8 has more than twice its fit (R² 0.064) and the lowest AIC and BIC.
- **Departure hour test:** model 8 against model 8 without departure hour: LR χ² = 18,843 on 20 df (p < 0.001), 2024 AUC 0.605 → 0.657.

### Step 1b: 5-fold cross-validation of models 1–8 (2023–2024, 1,370,865 flights)

Each model fitted 5 times on 4/5 of the flights (1,096,692) and scored on the other 1/5 (274,173); every flight validated once. 2025 not used.

| Model | Predictor(s) | Random folds: AUC mean ± sd | Time blocks: AUC mean ± sd | Random folds: Brier |
|---|---|---|---|---|
| 1 | Airline | 0.558 ± 0.001 | 0.555 ± 0.012 | 0.1640 |
| 2 | Origin | 0.549 ± 0.001 | 0.543 ± 0.009 | 0.1643 |
| 3 | Destination | 0.543 ± 0.001 | 0.539 ± 0.008 | 0.1645 |
| 4 | Month | 0.575 ± 0.002 | 0.530 ± 0.036 | 0.1633 |
| 5 | Day of week | 0.531 ± 0.001 | 0.531 ± 0.016 | 0.1648 |
| 6 | Departure hour | 0.620 ± 0.001 | 0.618 ± 0.024 | 0.1604 |
| 7 | Flight length | 0.542 ± 0.002 | 0.542 ± 0.011 | 0.1643 |
| **8** | **All 7** | **0.672 ± 0.002** | **0.650 ± 0.024** | **0.1545** |

- **Random (stratified) folds, the standard 5-fold:** the scores barely move between folds (sd ≤ 0.002), and model 8 beats every single-predictor model in all 5 folds, so the ranking of the models is not luck.
- **Time blocks** (5 consecutive periods of about 5 months): model 8 beats every single-predictor model in all 5 folds too, but its AUC ranges from 0.625 (January–June 2023) to 0.686 (June–October 2023). Month alone drops to 0.530, because the months in a held-out block are seen only from the other year.
- **Random folds are optimistic for future flights:** 0.672 on random folds, 0.657 on 2024 when fitted on 2023, and 0.653 on the 2025 test. Flights in the same fold share days, weather and outages, so a random split partly tests on the period it learned from. This is why the model choices use the time split and the final number is the one test on 2025.
- An independent 5-fold run by Kobi (`src/models/cross_validate.py`, `reports/tables/five_fold_auc_summary.csv`) gives the same result for model 8 under the project's late rule: AUC 0.672 ± 0.001.

### Step 2: which predictors matter, and do they overlap?

| Best model with k predictors | Predictors | AUC 2024 |
|---|---|---|
| 1 | Departure hour | 0.622 |
| 2 | + Month | 0.635 |
| 3 | + Flight length | 0.645 |
| 4 | + Airline | 0.650 |
| 5 | + Day of week | 0.653 |
| 7 | All (model 8) | 0.657 |

- Average AUC gain when a predictor is added to a subset: departure hour +0.069, month +0.018, flight length +0.015, airline +0.009, day of week +0.006, origin +0.006, destination +0.005.
- Associations (Cramér's V): airline with origin and destination 0.46, flight length with the airports 0.36–0.38. The airports overlap with airline and length, which is why they add the least. Month, weekday and hour are nearly independent of everything else (≤ 0.14).
- Confirmed on every flight: all 7 predictors AUC 0.660 (522 coefficients); the best 5 (without the airports) AUC 0.654 with only 58 coefficients. **We keep all 7**, which is best on every score; the 5-predictor model shows that most of the signal sits in a few predictors.

### Step 3: extra terms and a comparison model

| Term (added to model 8) | LR χ² (df) | AUC gain 2024 |
|---|---|---|
| Airline × departure hour | 2,264 (166) | +0.0018 |
| Route's past late rate | 1,098 (1) | +0.0012 |
| Airline × origin | 1,135 (98) | +0.0010 |
| Month × departure hour | 1,495 (187) | +0.0009 |
| Airport busyness | 259 (1) | +0.0003 |
| Airline × month | 2,718 (136) | −0.0021 |
| Month × day of week | 2,920 (66) | −0.0028 |

- None reached the +0.002 bar, so the final model is model 8. Large χ² with a lower next-year AUC is overfitting to 2023.
- Gradient-boosted trees on the same predictors: AUC 0.660 against 0.657 (+0.003). The schedule's information, not the method, sets the limit.

### Step 4: the final model, tested once on 2025

| 2025 test (687,948 flights) | Final model | Baseline |
|---|---|---|
| ROC AUC | **0.653** | 0.500 |
| PR AUC | **0.346** | 0.224 |
| Brier score (lower is better) | **0.1648** | 0.1739 |
| F1 at threshold 0.199 | 0.415 | 0.366 |

At the threshold: precision 0.304, recall 0.654; 48% of flights flagged (confusion matrix: 100,644 true positives, 230,270 false positives, 53,237 false negatives, 303,797 true negatives).

**Selected odds ratios** (final model, other predictors held fixed; all p < 0.001 unless noted):

| Predictor (reference) | Category | Odds ratio [95% CI] |
|---|---|---|
| Departure hour (6 am) | 7 pm | 3.89 [3.78, 3.99] |
| | noon | 2.25 [2.19, 2.31] |
| | 5 am | 0.84 [0.81, 0.88] |
| Month (October) | July | 2.51 [2.46, 2.56] |
| | June | 2.13 [2.08, 2.17] |
| | January | 1.80 [1.76, 1.84] |
| Day (Monday) | Friday | 1.19 [1.17, 1.21] |
| | Tuesday | 0.84 [0.83, 0.86] |
| Airline (Southwest) | Hawaiian | 1.79 [1.67, 1.92] |
| | Frontier | 1.31 [1.27, 1.34] |
| | Delta | 0.69 [0.67, 0.70] |
| | Republic | 0.52 [0.50, 0.53] |
| Flight length (1–2 h) | 4–6 h | 0.47 [0.46, 0.48] |
| | 6 h+ | 0.33 [0.31, 0.35] |

**Calibration:** the riskiest tenth of 2025 flights was late 42.0% of the time and the safest tenth 9.9% (4.2 times as often). Every tenth's prediction was 1–3 points below its actual rate, because 2025 was a worse year (22.4% late against 20.9% in training).

**Where the model is worst:** December 2025 (predicted 18.3%, actual 26.8%), PSA Airlines and Republic (under-predicted by 8 points each); Spirit over-predicted by 5 points. SkyWest and Republic are the hardest airlines to rank (AUC 0.61).

### What the results mean

- The model ranks flights by risk well enough to be useful to an agent (the riskiest tenth is late four times as often as the safest), and beats the baseline on 2025, a year it never saw.
- It is modest as a predictor of individual flights (AUC 0.653), as expected: weather, air traffic and a late incoming plane cause most delays and are not known at booking. No subset, interaction, or more flexible model changes that.
- The most actionable finding is the departure hour: early flights are late far less often, which is the first recommendation in `docs/04_findings_and_recs.md`.

### Next steps

1. Build the dashboard (delay rates by airline, airport, route, time and month; delay causes; the delay-risk page using this model).
2. Optionally rerun on every flight instead of the 10% sample (the leading models were already confirmed on every flight).
3. Write the final report and presentation.

---

*Generative AI use (course policy): we used Claude Code (Anthropic) to help write and test parts of the data and modeling code and to draft documentation. Each use is logged in `docs/ai_usage_log.md`.*
