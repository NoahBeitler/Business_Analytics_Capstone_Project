# How we chose the cut-off (0.32)

**Written by:** Ron, December 16, 2026 · **For:** Nadav, to use in the white paper (section 9, "Turning a probability into a warning: the cut-off")

All numbers come from the model on `main` (weather for all 362 airports, 10% sample) and from the files listed at the end. Precision and recall in the 2024 table are rounded to 3 digits.

---

## 1. What the cut-off is

Our logistic regression gives every flight a **probability of arriving late**, for example 12% or 45%. A travel agent needs a yes/no answer, so we draw a line on that probability:

- probability **at or above** the cut-off → the model says **"late"** (the flight gets a warning, and its risk label is "High")
- probability **below** the cut-off → the model says **"on time"** (no warning)

**Our cut-off is 0.32 (exactly 0.3196).**

Why not 0.5? Only about 1 flight in 4 is late (24.5% in the 2025 model sample; 24.4% across all 2025 flights), so a 32% probability is already well above average risk. With a 0.5 cut-off the model would warn on only a few percent of flights: even the riskiest tenth of 2025 flights averages a 47% predicted chance of arriving late (`reports/tables/table7_calibration.csv`).

## 2. The four results of a cut-off (the confusion matrix)

Once the cut-off is set, every flight lands in one of four boxes:

| | Really late | Really on time |
|---|---|---|
| **Warned "late"** | True positive (TP): correct warning | False positive (FP): false alarm |
| **Not warned** | False negative (FN): missed late flight | True negative (TN): correctly left alone |

From the boxes we compute two scores:

- **Precision = TP ÷ (TP + FP)**: of the flights we warned about, how many were really late
- **Recall = TP ÷ (TP + FN)**: of all the late flights, how many we warned about

## 3. Why we cannot simply pick the cut-off with the best precision

Raising the cut-off makes the warnings more accurate (precision goes up), but the model warns about fewer flights, so it catches fewer late flights (recall goes down). On 2024:

| Cut-off | Precision (warnings right) | Recall (late flights caught) |
|---|---|---|
| 0.150 | 28.0% | 83.9% |
| 0.200 | 31.7% | 70.5% |
| 0.226 | 33.8% | 62.8% |
| 0.250 | 35.7% | 55.7% |
| 0.300 | 40.0% | 41.7% |
| 0.320 | 41.7% | 36.6% |
| 0.350 | 44.1% | 29.5% |
| 0.400 | 48.1% | 19.5% |
| 0.450 | 52.0% | 12.2% |

- If we chose the cut-off by **precision alone**, we would keep raising it until the model almost never warns anyone. That is useless to a travel agent.
- If we chose by **recall alone**, we would lower it until the model warns almost every flight. Also useless.

So we need **one score that looks at precision and recall together** and tells us where the best balance is.

## 4. The F-score: one grade per cut-off

The F-score combines precision (P) and recall (R) into one number:

**F-beta = (1 + β²) × P × R ÷ (β² × P + R)**

The number β decides which of the two counts more:

| Rule | β | Formula | Meaning |
|---|---|---|---|
| **F1** | 1 | 2 × P × R ÷ (P + R) | precision and recall count the same |
| **F0.5** | 0.5 | 1.25 × P × R ÷ (0.25 × P + R) | **precision counts twice as much as recall** |
| F2 | 2 | 5 × P × R ÷ (4 × P + R) | recall counts twice as much (not what we want) |

The F-score is only the **tool for choosing** the cut-off. It is not the cut-off itself, and its value (for example 0.406) has no meaning on its own: it is only used to compare cut-offs with each other. The highest score wins.

## 5. Why F0.5: the business reason

The choice between F1, F0.5 and F2 comes from a business question: **which mistake costs the travel agency more?**

- **A false alarm:** the agent warns that a flight is likely to arrive late, and it arrives on time. The agent may have steered the customer away from a good flight, onto one that costs more or fits worse. And if warnings are often wrong, agents and customers soon stop trusting them. This is the worse mistake.
- **A missed delay:** we say nothing and the flight is late. Annoying, but it is what happens today without our model.

(The model predicts a late **arrival**. It never tells a customer to come to the airport later: the departure time is not what it predicts.)

False alarms are worse, so precision should count more than recall. That is F0.5, the standard choice in data science when precision matters more. **The team voted for it on December 8, 2026.** Before that, the code used F1.

## 6. How the cut-off is found, step by step

1. **Fit the model on 2023 flights.**
2. **Score every 2024 flight** (696,575 flights in our 10% sample): each gets a probability of being late.
3. **Try every possible cut-off.** For each one, count the four boxes and compute precision, recall and the F0.5 score.
4. **Keep the cut-off with the highest F0.5.**

The F0.5 score rises, reaches a top and falls again, so there is exactly one best cut-off:

| Cut-off | 0.200 | 0.226 | 0.250 | 0.300 | **0.320** | 0.350 | 0.400 | 0.450 |
|---|---|---|---|---|---|---|---|---|
| F1 | 0.437 | **0.439** | 0.435 | 0.408 | 0.390 | 0.354 | 0.278 | 0.197 |
| F0.5 | 0.356 | 0.372 | 0.385 | 0.403 | **0.406** | 0.402 | 0.372 | 0.314 |

- **F1** peaks at **0.226** (the old cut-off).
- **F0.5** peaks at **0.32** (the team's cut-off). F0.5 rewards precision more, so it keeps rising to a higher cut-off before falling.

**Worked example (exact cut-off 0.3196 on 2024):**

- TP = 58,866, FP = 82,440, FN = 101,622
- Precision = 58,866 ÷ (58,866 + 82,440) = **41.7%**
- Recall = 58,866 ÷ (58,866 + 101,622) = **36.7%**
- F0.5 = 1.25 × 0.4166 × 0.3668 ÷ (0.25 × 0.4166 + 0.3668) = **0.406**

For the old cut-off (exact 0.2263 on 2024): precision 33.8%, recall 62.8%, F1 = 2 × 0.3381 × 0.6276 ÷ (0.3381 + 0.6276) = **0.439**.

## 7. Why 2024 and not 2025

2025 is the final exam. Choosing the cut-off on 2025 would mean tuning on the test, and the result would look better than it really is. So the cut-off is chosen on 2024 and then applied **unchanged** to 2025, once.

## 8. Did it work? The 2025 test

Same model, same 687,948 flights in 2025, old cut-off against the team's cut-off:

| | Old cut-off (best F1, 0.226) | **Team's cut-off (best F0.5, 0.32)** | Change |
|---|---|---|---|
| True positives (warned, really late) | 106,841 | **62,510** | fewer warnings, but more of them right |
| False alarms (warned, on time) | 197,279 | **81,636** | 115,643 fewer |
| Missed (not warned, late) | 61,641 | **105,972** | 44,331 more (the price we pay) |
| True negatives (not warned, on time) | 322,187 | **437,830** | 115,643 more |
| **Precision (warnings that were right)** | 35.1% | **43.4%** | **+8.2 points** (35.13% → 43.37%) |
| Recall (late flights caught) | 63.4% | 37.1% | −26.3 points |
| Flights warned | 44% | 21% | |

**In one sentence for the white paper:** we chose the cut-off with the best F0.5 on 2024 because, for a travel agency, a wrong "your flight will be late" is worse than a missed delay; on 2025 this raised the share of correct warnings from 35% to 43% and cut false alarms by 115,643, at the cost of catching 37% of late flights instead of 63%.

## 9. How to say it to the professor

- **"What is your cut-off?"** 0.32.
- **"How did you choose it?"** We tried every cut-off on 2024 flights and kept the one with the best F0.5 score, which counts precision twice as much as recall.
- **"Why precision?"** A false "late" warning steers a customer away from a good flight, and warnings that are often wrong soon get ignored; for a travel agency that is the worse mistake.
- **"Why not choose on 2025?"** 2025 is the test year; choosing there would be tuning on the test.
- **"Is the F0.5 value 0.406 good?"** It has no meaning on its own; it is only used to compare cut-offs. The model's quality is shown by the AUC (0.675 on 2025) and by the 2025 results above.

## Where to find everything

| What | Where |
|---|---|
| The rule (β = 0.5) | `src/config.py`, `THRESHOLD_BETA` |
| The code that tries every cut-off and keeps the best F-score | `src/models/run.py`, `best_fbeta_threshold()` |
| The confusion matrix at each cut-off, 2024 and 2025 | `src/models/confusion.py` → `models/confusion_matrix/cutoffs_2024.csv`, `models/confusion_matrix/test_2025.csv` |
| Both years in one table | `reports/tables/table11_cutoffs.csv` (sheet "Cut-offs" in `reports/tables/model_results.xlsx`) |
| Picture: the team's cut-off | `reports/figures/confusion_matrix_2025.png` |
| Picture: old vs team cut-off side by side | `reports/figures/confusion_matrix_2025_old_vs_new.png` |
| The "High risk" label starts at the cut-off | `src/models/predict.py`, `RISK_LABELS` |
