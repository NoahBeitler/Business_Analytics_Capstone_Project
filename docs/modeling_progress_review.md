# Project Review: Statistical Modeling

**Project:** Helping Travelers Avoid Late Flights with Historical Flight Data
**Team:** Nadav Yehuda Ohayon, Kobi Luzhanskiy, Noach Beitler, Ron Meir Edery
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project
**Date:** 2026-12-08 (replaces the Nov 4 review, kept in the Git history (last in commit `b3c9133`); updated for the Nov 23 late rule and, on Dec 8, for the weather predictors and the F0.5 cut-off)

**Question:** Can a travel agency use historical flight data to help its customers choose flights that are less likely to arrive late? We model the probability that a scheduled flight arrives late, using the schedule (known at booking) and the day's weather at both airports (known from the forecast shortly before the flight).

---

## a. What we have accomplished

1. **Data.** All 36 monthly U.S. Bureau of Transportation Statistics (BTS) On-Time Performance files, January 2023 – December 2025: 20,928,579 flights from every reporting airline, imported, cleaned and validated (every month's row count matches the raw file; `docs/data_validation_report.md`).
2. **A definition of "late" that is fair to short flights** (Kobi's, adopted Nov 23): a flight is late if it arrives 15+ minutes late, or 10%+ of its scheduled flight time late, whichever bar is lower (6 minutes on a 1-hour flight, 15 minutes from 2.5 hours on).
3. **Exploratory analysis** (`notebooks/03_eda.ipynb`) of the late rate by every candidate predictor, which chose the predictors: departure hour added, Distance dropped, flight time entered in bands.
4. **Delay causes** (`notebooks/04_delay_causes.ipynb`): 76% of delay minutes start inside the airline system.
5. **Models 1–14:** one logistic regression per predictor and all 13 combined (7 schedule + 6 weather predictors), with full statistical output, plus a **5-fold cross-validation** of all fourteen on 2023–2024.
5b. **Weather** (Dec 8): daily rain, snow and wind at each airport from the Open-Meteo archive, joined to every flight at both ends; tested with and without (`src/models/weather_test.py`).
6. **Model improvement tests:** every subset of 8 predictor blocks (255 models; the 6 weather predictors are one block), predictor associations, airport busyness, route history, 20 interactions, and a tree-based comparison model.
7. **Final model,** tested once on 2025 against a baseline, saved for the dashboard's delay-risk page; its "high risk" cut-off is the best F0.5 on 2024 (team vote, Dec 8), with the confusion matrix at that and other cut-offs (`src/models/confusion.py`).
8. **Reproducible workflow:** every step is a script plus a group notebook with its outputs on GitHub; 72 automated tests check the data rules, the late rule, the regressions (against `statsmodels`) and the model steps.

## b. How we did it

**Data used** (10% random sample of flights with an arrival result; cancelled and diverted flights have no arrival delay and are excluded from the model):

| Table | Years | Flights | Late rate | Used for |
|---|---|---|---|---|
| Fit | 2023 | 674,290 | 23.0% | Models 1–14, subsets, extra terms (estimates and tests) |
| Check | 2024 | 696,575 | 23.0% | Comparing models and choosing predictors (out-of-sample AUC) |
| Train | 2023–2024 | 1,370,865 | 23.0% | Final model and 5-fold cross-validation |
| Test | 2025 | 687,948 | 24.5% | One final test |

Late rates from the full data: 2023 22.9%, 2024 23.0%, 2025 24.4% (BTS's 15-minute flag: 20.6%, 20.8%, 22.3%). The leading subsets were confirmed on a separate 50% sample of 2023 and 2024 flights.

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
| `OriginRain`, `DestRain` | Predictors (weather) | Qualitative | Precipitation that day at the departure / arrival airport: none, light (<2.5 mm), moderate (<10), heavy (<25), very heavy; reference = none |
| `OriginSnow`, `DestSnow` | Predictors (weather) | Qualitative | Snowfall that day: none, some (<2 cm), heavy; reference = none |
| `OriginGusts`, `DestGusts` | Predictors (weather) | Qualitative | Strongest gust that day: calm (<40 km/h), windy (40–60), very windy; reference = calm |

**Method**

- **Late rule.** BTS's flat 15 minutes treats a 15-minute delay the same on a 45-minute hop and a 6-hour flight. Kobi's rule adds a proportional bar for short flights (10% of the scheduled time) and keeps 15 minutes as the most any flight needs. Kobi's 5-fold comparison showed the model scores about the same under this rule, a flat 15 minutes and our earlier rule (AUC 0.688, 0.692 and 0.698 with the weather predictors), so the choice rests on what the agency's customers would call late. The earlier rule search (`src/models/late_rule_search.py`) is kept as a record.
- **Logistic regression** by plain maximum likelihood (Newton's method on a sparse design matrix, `src/models/logit.py`). Standard errors from the inverse information matrix; a test confirms coefficients, standard errors and p-values equal `statsmodels`.
- **Weather** (`src/data/weather.py`): Open-Meteo's historical archive (ERA5) at each airport's coordinates, one row per airport and day, cut into bands and joined on airport and flight date at both ends. It is the weather that really happened, like a perfect forecast. The free archive allows about 128 airports a day, so it was downloaded busiest airports first over two days; all 362 airports now have weather (an airport missing from the file would count as a fair day). BTS's `WeatherDelay` is never used (it is filled in after the flight).
- **Models 1–14** (`src/models/run.py`): each predictor alone, then all 13 combined. Fit on 2023, scored on 2024.
- **5-fold cross-validation** (`python -m src.models.cross_validation`): models 1–14 are each fitted 5 times on 2023–2024, each time on 4/5 of the flights and scored on the remaining 1/5, so every flight is validated once; reported as the mean and standard deviation of the 5 validation AUCs and Brier scores. Two fold schemes: stratified random folds (the standard version) and 5 consecutive time blocks (each fold validated on a period the model did not see). 2025 is not used.
- **Associations and subsets** (`src/models/explore.py`, `src/models/subset_search.py`): Cramér's V between every pair of predictors (the qualitative version of a correlation matrix), and a model for every one of the 255 subsets of 8 blocks (7 schedule predictors + the weather block).
- **Extra terms:** airport busyness, the route's past late rate (learned from the fitting year only), and 20 interactions between schedule predictors (e.g. airline × departure hour). Each must pass a likelihood-ratio test **and** raise the 2024 AUC by at least 0.002.
- **Comparison model:** gradient-boosted trees on the same predictors.
- **Final test:** refit on 2023–2024, one test on 2025. High-risk cut-off = best **F0.5** on 2024 (0.320; team vote Dec 8: a right warning counts twice as much as catching every late flight; before, best F1).
- **Measures:** McFadden R², likelihood-ratio χ², AIC, BIC (fit); ROC AUC (ranking), PR AUC, Brier score (probability accuracy), precision, recall, F1, calibration.

## c. Why we took these steps

- **A late rule fair to short flights,** because 15 minutes is a quarter of a 1-hour hop: a customer on a short flight notices a smaller delay. No flight needs more than BTS's 15 minutes, so long flights are judged exactly as BTS judges them.
- **Predictors chosen from the data, not just the available columns:** departure hour has the strongest link with being late (Cramér's V 0.17; late rate 10% at 5 am to 33% at 8 pm); Distance and scheduled flight time are near-duplicates (correlation 0.98), which would make their coefficients unstable, so only flight time is kept; flight time enters in bands because its link with being late is not a straight line.
- **Logistic regression** because the outcome is binary and its coefficients are odds ratios an agent can understand ("a 7 pm departure has 3.9 times the odds of a 6 am one"). The tree model shows a black box would not do meaningfully better.
- **Only predictors known before the flight.** Actual times, delay minutes, and the delay-cause fields (including BTS's `WeatherDelay`) are known only after the flight; using them would be data leakage. A check stops the build if any is present. The weather predictors come from a separate archive and describe the day's weather, which a forecast gives in advance.
- **Weather added** because the schedule alone could not see what causes many delays; with the weather, the 2024 AUC rose from 0.645 to 0.676, the largest gain of anything we tested.
- **F0.5 for the cut-off** because a false "late" warning (the customer comes later and the flight arrives on time) is worse for the agency than a missed delay.
- **A time-based split,** because an agency predicts future flights from past ones. 2025 was used once.
- **Judging by out-of-year AUC, not p-values.** With hundreds of thousands of flights almost every term is "significant" (several interactions have χ² in the thousands) yet lowers the 2024 AUC: they describe 2023's calendar, not a lasting pattern.
- **A baseline** to show the model adds information beyond "about 1 in 4 flights is late", and **calibration** because the dashboard will show each flight's probability.

## d. Code and summary of output

### Code (all in the repository)

| File | What it does |
|---|---|
| `src/data/download_bts.py`, `load.py`, `clean.py`, `validate.py` | Download, combine, clean, and validate the 36 monthly files |
| `src/features/build_features.py` | The late rule, generated predictors, model tables, time-based split |
| `src/config.py` | Late rule, predictors, weather bands, cut-off rule, years, leakage list, in one place |
| `src/data/weather.py` | Daily weather at each airport (Open-Meteo archive) |
| `src/models/logit.py` | The logistic regression with full statistical output (and interaction terms) |
| `src/models/late_rule_search.py` | Test of candidate late rules |
| `src/models/explore.py`, `subset_search.py` | Predictor associations; every subset of the predictors |
| `src/models/run.py` | Models 1–14, extra terms, tree comparison, final 2025 test |
| `src/models/weather_test.py`, `confusion.py` | With vs without weather; confusion matrix and cut-offs |
| `notebooks/03_eda.ipynb`, `04_delay_causes.ipynb`, `06_modeling.ipynb` | Analysis and the group modeling notebook, with outputs |
| `tests/` | 72 automated tests |

Results tables: `reports/tables/model_results.xlsx` (and one CSV per table).

### Step 1: models 1–14 (fit 2023, N = 674,290; AUC and Brier on 2024)

Every likelihood-ratio test against the intercept-only model has p < 0.001.

| Model | Predictor(s) | Coef. | Log-likelihood | LR χ² | McFadden R² | AIC | AUC 2023 | AUC 2024 | Brier 2024 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Airline | 14 | −359,253 | 8,144 | 0.0112 | 718,536 | 0.572 | 0.538 | 0.1772 |
| 2 | Origin | 99 | −361,060 | 4,531 | 0.0062 | 722,320 | 0.555 | 0.533 | 0.1772 |
| 3 | Destination | 99 | −361,557 | 3,538 | 0.0049 | 723,313 | 0.547 | 0.527 | 0.1773 |
| 4 | Month | 11 | −359,098 | 8,455 | 0.0116 | 718,219 | 0.576 | 0.551 | 0.1761 |
| 5 | Day of week | 6 | −362,629 | 1,394 | 0.0019 | 725,271 | 0.530 | 0.531 | 0.1769 |
| 6 | Departure hour | 20 | −353,491 | 19,668 | 0.0271 | 707,024 | 0.614 | **0.618** | 0.1720 |
| 7 | Flight length | 5 | −362,988 | 675 | 0.0009 | 725,988 | 0.515 | 0.520 | 0.1772 |
| 8 | Rain at origin | 4 | −359,056 | 8,539 | 0.0118 | 718,122 | 0.569 | 0.567 | 0.1750 |
| 9 | Snow at origin | 2 | −362,341 | 1,968 | 0.0027 | 724,689 | 0.511 | 0.512 | 0.1766 |
| 10 | Wind at origin | 2 | −362,544 | 1,563 | 0.0022 | 725,094 | 0.526 | 0.524 | 0.1769 |
| 11 | Rain at destination | 4 | −359,888 | 6,874 | 0.0095 | 719,787 | 0.562 | 0.562 | 0.1754 |
| 12 | Snow at destination | 2 | −363,106 | 439 | 0.0006 | 726,218 | 0.505 | 0.506 | 0.1771 |
| 13 | Wind at destination | 2 | −362,401 | 1,848 | 0.0025 | 724,809 | 0.529 | 0.528 | 0.1768 |
| **14** | **All 13** | **270** | **−335,089** | **56,473** | **0.0777** | **670,719** | **0.692** | **0.676** | **0.1644** |

Baseline (2023 late rate for every 2024 flight): AUC 0.500, Brier 0.1773.

- Departure hour alone still explains more than any other predictor (R² 0.027); rain at the departure airport is next (R² 0.012, AUC 0.567), about as strong as the month or the airline. Model 14 has almost three times the fit of departure hour alone (R² 0.078) and the lowest AIC and BIC.
- **With vs without weather** (same flights, `models/weather_test/comparison.csv`): the 7 schedule predictors give 2024 AUC 0.645 and Brier 0.1690; adding the 6 weather predictors gives **0.676** and 0.1644 (LR χ² = 13,901 on 16 df, p < 0.001). Flagging the riskiest 20% of 2024 flights, the share that were really late rises from 37.9% to 41.8%.
- **Departure hour test:** model 14 against model 14 without departure hour: LR χ² = 19,608 on 20 df (p < 0.001), 2024 AUC 0.632 → 0.676.

### Step 1b: 5-fold cross-validation of models 1–14 (2023–2024, 1,370,865 flights)

Each model fitted 5 times on 4/5 of the flights (1,096,692) and scored on the other 1/5 (274,173); every flight validated once. 2025 not used.

| Model | Predictor(s) | Random folds: AUC mean ± sd | Time blocks: AUC mean ± sd | Random folds: Brier |
|---|---|---|---|---|
| 1 | Airline | 0.559 ± 0.001 | 0.555 ± 0.015 | 0.1757 |
| 2 | Origin | 0.546 ± 0.001 | 0.539 ± 0.009 | 0.1763 |
| 3 | Destination | 0.540 ± 0.001 | 0.535 ± 0.009 | 0.1765 |
| 4 | Month | 0.572 ± 0.001 | 0.529 ± 0.035 | 0.1750 |
| 5 | Day of week | 0.531 ± 0.001 | 0.530 ± 0.015 | 0.1767 |
| 6 | Departure hour | 0.616 ± 0.001 | 0.614 ± 0.024 | 0.1719 |
| 7 | Flight length | 0.518 ± 0.001 | 0.518 ± 0.008 | 0.1769 |
| 8 | Rain at origin | 0.568 ± 0.001 | 0.564 ± 0.011 | 0.1748 |
| 9 | Snow at origin | 0.512 ± 0.000 | 0.514 ± 0.014 | 0.1765 |
| 10 | Wind at origin | 0.525 ± 0.001 | 0.523 ± 0.013 | 0.1767 |
| 11 | Rain at destination | 0.562 ± 0.002 | 0.558 ± 0.011 | 0.1752 |
| 12 | Snow at destination | 0.505 ± 0.001 | 0.507 ± 0.008 | 0.1770 |
| 13 | Wind at destination | 0.528 ± 0.001 | 0.526 ± 0.015 | 0.1766 |
| **14** | **All 13** | **0.688 ± 0.001** | **0.670 ± 0.019** | **0.1621** |

- **Random (stratified) folds, the standard 5-fold:** the scores barely move between folds (sd ≤ 0.002), and model 14 beats every single-predictor model in all 5 folds, so the ranking of the models is not luck.
- **Time blocks** (5 consecutive periods of about 5 months): model 14 beats every single-predictor model in all 5 folds too; its AUC ranges from 0.649 (August–December 2024) to 0.696 (June–October 2023). Month alone drops to 0.529, because the months in a held-out block are seen only from the other year.
- **Random folds are optimistic for future flights:** 0.688 on random folds, 0.676 on 2024 when fitted on 2023, and 0.675 on the 2025 test. Flights in the same fold share days and outages, so a random split partly tests on the period it learned from. This is why the model choices use the time split and the final number is the one test on 2025.
- Kobi's 5-fold run (`src/models/cross_validate.py`, `reports/tables/five_fold_auc_summary.csv`), rerun with the weather predictors, gives the same AUC for the current late rule (0.688 ± 0.001) and compares it with two other late rules (flat 15 minutes 0.692, the earlier proportional rule 0.698).

### Step 2: which predictors matter, and do they overlap?

The subset search treats the 6 weather predictors as one block, "Weather", so it compares 8 blocks (255 subsets).

| Best model with k blocks | Blocks | Coefficients | AUC 2024 |
|---|---|---|---|
| 1 | Departure hour | 20 | 0.618 |
| 2 | + Weather | 36 | 0.655 |
| 3 | + Month | 47 | 0.663 |
| 4 | + Airline | 61 | 0.667 |
| 5 | + Day of week | 67 | 0.671 |
| 6 | + Destination | 166 | 0.672 |
| 7 | + Flight length | 171 | 0.674 |
| 8 | All (model 14) | 270 | 0.676 |

- Average AUC gain when a block is added to a subset without it: departure hour +0.061, **weather +0.043**, month +0.015, airline +0.008, day of week +0.005, origin +0.004, destination +0.004, flight length +0.003. The weather is the second most useful information after the departure hour.
- Associations (Cramér's V): airline with origin and destination 0.46, flight length with the airports 0.36–0.38. The weather predictors are linked to the airports (0.16–0.22: some airports are rainier or snowier) and to the month (snow and wind 0.15–0.19), and barely to anything else (≤ 0.07). Rain, snow and wind at the same airport are related only weakly (0.05–0.21), so each adds its own information.
- Confirmed on a separate 50% sample (3.37 million 2023 flights, 3.48 million 2024 flights): all 13 predictors AUC 0.678 (449 coefficients); 5 blocks (departure hour, weather, month, airline, day of week) AUC 0.671 with only 68 coefficients. **We keep all 13 predictors**, which is best on every score; the 5-block model shows that most of the signal sits in the departure hour, the weather and the season.

### Step 3: extra terms and a comparison model

| Term (added to model 14) | LR χ² (df) | AUC gain 2024 |
|---|---|---|
| Airline × departure hour | 2,366 (166) | +0.0017 |
| Airline × origin | 1,249 (98) | +0.0009 |
| Route's past late rate | 1,172 (1) | +0.0008 |
| Month × departure hour | 1,564 (187) | +0.0006 |
| Airport busyness | 346 (1) | +0.0004 |
| Month × day of week | 2,301 (66) | −0.0015 |
| Airline × month | 2,350 (136) | −0.0025 |

- None reached the +0.002 bar, so the final model is model 14. Large χ² with a lower next-year AUC is overfitting to 2023.
- Gradient-boosted trees on the same 13 predictors: AUC 0.681 against 0.676 (+0.005). The information available before the flight, not the method, sets the limit.

### Step 4: the final model, tested once on 2025

| 2025 test (687,948 flights) | Final model | Baseline |
|---|---|---|
| ROC AUC | **0.675** (0.639 without weather) | 0.500 |
| PR AUC | **0.409** | 0.245 |
| Brier score (lower is better) | **0.1710** | 0.1851 |
| Precision / recall at the cut-off 0.320 (best F0.5 on 2024) | 0.434 / 0.371 | — |

At the cut-off: 21% of 2025 flights flagged; confusion matrix: 62,510 true positives, 81,636 false positives, 105,972 false negatives, 437,830 true negatives. Other cut-offs (all chosen on 2024, `models/confusion_matrix/test_2025.csv`): best F1 (0.226) catches 63% of late flights but only 35% of its warnings are right; flagging the riskiest 10% (0.394) makes 50% of warnings right but catches 21%.

**Selected odds ratios** (final model, other predictors held fixed; all p < 0.001):

| Predictor (reference) | Category | Odds ratio [95% CI] |
|---|---|---|
| Departure hour (6 am) | 7 pm | 3.86 [3.76, 3.97] |
| | noon | 2.26 [2.20, 2.32] |
| | 5 am | 0.83 [0.80, 0.86] |
| Month (October) | July | 2.15 [2.11, 2.19] |
| | June | 1.84 [1.81, 1.88] |
| | January | 1.32 [1.29, 1.35] |
| Day (Monday) | Friday | 1.17 [1.15, 1.18] |
| | Tuesday | 0.84 [0.82, 0.85] |
| Airline (Southwest) | Hawaiian | 2.08 [1.96, 2.21] |
| | Frontier | 1.28 [1.24, 1.31] |
| | Delta | 0.67 [0.66, 0.68] |
| | Republic | 0.50 [0.48, 0.51] |
| Flight length (1–2 h) | under 1 h | 1.14 [1.11, 1.18] |
| | 4–6 h | 0.78 [0.76, 0.79] |
| | 6 h+ | 0.67 [0.64, 0.70] |
| Rain at origin (none) | heavy | 1.75 [1.72, 1.77] |
| | very heavy | 2.13 [2.08, 2.19] |
| Snow at origin (none) | heavy | 2.72 [2.62, 2.83] |
| Wind at origin (calm) | very windy | 1.25 [1.23, 1.28] |
| Rain at destination (none) | heavy | 1.68 [1.65, 1.71] |
| Snow at destination (none) | heavy | 1.50 [1.44, 1.56] |

The month effects are smaller than before the weather was added (July 2.43 → 2.15, January 1.76 → 1.32): part of what "July" and "January" stood for was their storms and snow, which the weather predictors now measure directly.

**Calibration:** the riskiest tenth of 2025 flights was late 50.6% of the time and the safest tenth 10.2% (about 5 times as often). Predictions ran 0.7–3.2 points below the actual rate in every tenth, because 2025 was a worse year (24.5% late against 23.0% in training).

**Where the model is worst:** October–December 2025 (under-predicted by 5–8 points; December predicted 21.0%, actual 29.3%), Republic and PSA Airlines (under-predicted by 8 points each); Spirit over-predicted by 5 points. Hawaiian is the hardest airline to rank (AUC 0.59), then Alaska (0.63).

### What the results mean

- The model ranks flights by risk well enough to be useful to an agent (the riskiest tenth is late 5 times as often as the safest), and beats the baseline on 2025, a year it never saw.
- The day's weather was the one addition that clearly helped: 2025 AUC 0.639 → 0.675. Because it is the weather that really happened (like a perfect forecast), this is a best case; the model is meant for checking a flight close to departure, when the forecast is known.
- It is still modest as a predictor of individual flights: air traffic, crews and a late incoming plane cause many delays and are not known in advance. No subset, interaction, or more flexible model changes that.
- The most actionable finding is still the departure hour: early flights are late far less often, which is the first recommendation in `docs/04_findings_and_recs.md`.

### Next steps

1. Optionally rerun on every flight instead of the 10% sample.
2. Write the final report and presentation.

---

*Generative AI use (course policy): we used Claude Code (Anthropic) to help write and test parts of the data and modeling code and to draft documentation. Each use is logged in `docs/ai_usage_log.md`.*
