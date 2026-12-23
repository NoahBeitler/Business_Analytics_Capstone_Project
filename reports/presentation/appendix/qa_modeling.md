# Technical Q&A Appendix: Modeling

**Owner:** Nadav · **Draft:** 2026-12-14 · Numbers from the final model (13 predictors with weather, 10% sample, tested on 2025) in `reports/tables/` and `models/`.

Likely questions about the model, each with a short answer to say out loud, the detail behind it, and where to find the evidence.

---

## The model choice

### 1. Why logistic regression and not a more powerful method like random forests or boosting?

**Short answer:** We tested a more flexible method and it was barely better (AUC 0.681 vs 0.676 on 2024). Logistic regression gives us explainable odds ratios, which is what a travel agent needs.

**Detail:** We trained gradient-boosted trees (scikit-learn `HistGradientBoostingClassifier`) on the same 13 predictors and the same flights. Trees learn curves and interactions automatically, so if the regression were missing important structure, the trees would find it. The gap was 0.005 AUC. We also tested 20 interactions directly, and none added 0.002 AUC (question 9). The limit is the information available before the flight, not the method. In return, the regression lets us say "a 7 pm flight has 3.9 times the odds of a 6 am flight", which a black-box model can't.

**Evidence:** `models/tree_comparison.json`, `reports/tables/table5_final_test_2025.csv` (last two rows).

### 2. How did you fit the model?

**Short answer:** Plain maximum likelihood with Newton's method, written by us and checked against `statsmodels`.

**Detail:** `src/models/logit.py` fits the regression on a sparse 0/1 design matrix (344 coefficients and 1.37 million rows in the final fit; a dense matrix would not fit in memory). Each Newton step solves for the update with the gradient and the information matrix. Standard errors come from the inverse of the information matrix. There is no penalty (no ridge or lasso), so the coefficients are the usual maximum-likelihood estimates. A test (`tests/test_models.py`) confirms that our coefficients, standard errors and p-values match `statsmodels` on a smaller sample.

### 3. How do you read an odds ratio from your model?

**Short answer:** It compares one category with the reference category, with all other predictors held equal.

**Detail:** Every predictor is qualitative, so each category gets a 0/1 dummy, and the most common category is the reference. For example, the 7 pm departure hour has an odds ratio of 3.9 against the 6 am reference: with the same airline, airports, month, weekday, flight length and weather, the odds of arriving late are 3.9 times higher. It is a ratio of *odds* (p / (1 − p)), not of probabilities. A rise from 10% to 30% late is an odds ratio of about 3.9, while the probability itself triples.

**Evidence:** `reports/tables/table6_odds_ratios.csv` (with 95% confidence intervals), charts `reports/figures/06_odds_ratios_*.png`.

---

## Predictors and data

### 4. How did you choose the predictors?

**Short answer:** From the EDA on 2023–2024 only, then confirmed by how much each one improves the AUC on the following year.

**Detail:** The EDA (`notebooks/03_eda.ipynb`) ranked every candidate by the spread in late rates between its groups and by Cramér's V. We then fitted one model per predictor (models 1–13), all 13 together (model 14), and every subset of the 8 blocks (255 models, with the 6 weather predictors as one block). Every block raised the 2024 AUC on average when added to the others. The departure hour added the most (+0.061), then the weather (+0.043) and the month (+0.015). The full model also had the lowest BIC.

**Evidence:** `reports/tables/table1_models_1_to_14.csv`, `table2_best_subsets.csv`, `table3_predictor_contribution.csv`.

### 5. Your model uses the weather that actually happened. Isn't that cheating?

**Short answer:** It is not leakage, because a forecast exists before the flight. But it is a best case, and we say so.

**Detail:** Leakage means using information that only exists after the outcome. The day's weather is forecast before departure, so it is a fair predictor. We used the actual weather (Open-Meteo archive) because historical forecasts were not available for free. Real forecasts are less accurate, so the weather gain (2024 AUC 0.645 → 0.676) is an upper bound. For use, this means the model works best for checking a flight a few days ahead, when the forecast is reliable. At booking, weeks ahead, the agent leaves the weather blank, which the dashboard treats as typical weather for the route and month (the no-weather score is 0.639). BTS's own `WeatherDelay` column is excluded, because it is filled in *after* the flight.

### 6. How did you prevent data leakage?

**Short answer:** A list of after-the-fact columns that stops the build if any of them shows up, plus a time-based split.

**Detail:** Actual times, actual delay minutes, `DepDel15`, cancellation and diversion fields, and all delay-cause minutes are listed in `LEAKAGE_COLUMNS` (`src/config.py`). Building the model tables raises an error if any of them is present, and a test checks this. `ArrDelay` is used only to build the response. On the time side, 2025 was never used for any choice: not predictor selection, not the cut-off, and not the late rule.

### 7. Why did you drop Distance?

**Short answer:** It is a near-duplicate of scheduled flight time (correlation 0.98).

**Detail:** Two near-duplicate predictors in the same regression make the coefficients unstable: the model can't tell which one deserves the effect, so the standard errors blow up. We kept flight time, as bands (<1h, 1–2h, … 6h+), because its link with being late is not a straight line. Among the remaining predictors the strongest association is airline with airport (Cramér's V 0.46, because each airline has its hubs). That is high enough to watch but not a near-duplicate.

**Evidence:** `reports/figures/03_distance_vs_flight_time.png`, `models/exploration/predictor_association.csv`, `reports/figures/06_predictor_association.png`.

### 8. What happens with small airports or a new airport the model never saw?

**Short answer:** They share one "infrequent" category.

**Detail:** Any category with fewer than 1,000 fitting flights is pooled into an "infrequent" dummy, because a coefficient estimated from a handful of flights is mostly noise. The same dummy scores categories that first appear in later years, so the model never fails on a new airport. The cost is that a small airport's own risk is not estimated.

### 9. Did you try interactions, for example airline × hour?

**Short answer:** Yes, all 20 pairs of schedule predictors. All were significant, but none was worth keeping.

**Detail:** A term joined the model only if its likelihood-ratio test was significant **and** it raised the 2024 AUC by at least 0.002. The best interaction, airline × departure hour, added 166 coefficients for +0.0017 AUC. With over a million flights almost everything is statistically significant, so we judged terms by how much they help on a new year. Airport busyness and the route's past late rate failed the same test.

**Evidence:** `reports/tables/table4_extra_terms.csv`.

---

## Validation and results

### 10. How do you know the model isn't overfitting?

**Short answer:** It was tested on a year it never saw, and the drop from the training year is small.

**Detail:** We fitted on 2023, compared models on 2024, refitted on 2023–2024 and tested **once** on 2025. The AUC is 0.692 on the fitting year, 0.676 on 2024 and 0.675 on 2025. With 344 coefficients and 1.37 million flights in the final fit, there are about 4,000 flights per coefficient. 5-fold cross-validation on 2023–2024 gives 0.688 ± 0.001 on random folds and 0.670 ± 0.019 on consecutive time blocks. The time-block number is the honest one for forecasting, and it matches the 2025 test.

**Evidence:** `reports/tables/table1_models_1_to_14.csv`, `table9_cross_validation.csv`, `table5_final_test_2025.csv`.

### 11. Why split by year instead of randomly?

**Short answer:** Because that's how the model will be used: fit on the past, predict the future.

**Detail:** A random split lets the model see flights from the same days (same storms, same outages) in training and testing, which inflates the score. Splitting by year also tests whether the patterns hold when the overall delay level changes: 2025 was a worse year (24.5% late vs 23.0%). The random-fold cross-validation score (0.688) is higher than the 2025 test (0.675), which shows the inflation.

### 12. An AUC of 0.675 is not very high. Is the model useful?

**Short answer:** Yes for ranking flights, no for promising an individual flight, and we only claim the first.

**Detail:** The riskiest tenth of 2025 flights was late 51% of the time, against 10% for the safest tenth, a 5-fold difference. When the model flags a flight, it is right 43% of the time, against a 24% base rate. It beats the baseline on every measure (Brier 0.171 vs 0.185, PR AUC 0.409 vs 0.245). The ceiling is low because 76% of delay minutes start inside the airline system (crew, maintenance, a late incoming plane), and none of that is known in advance. The tree model confirms the ceiling (question 1).

### 13. Your McFadden R² is only 0.078. Isn't that weak?

**Short answer:** McFadden R² runs much lower than the linear R². For individual binary outcomes with a lot of noise, it is normal.

**Detail:** McFadden R² compares the log-likelihood with that of a model with no predictors. It is not the share of variance explained, and values of 0.2–0.4 already count as an excellent fit. Ours reflects the same fact as the AUC: late arrivals are largely driven by things the schedule can't see. We use the AUC and the Brier score on a new year as the main measures, because they answer the business question directly.

### 14. Are the predicted probabilities accurate?

**Short answer:** The ranking is accurate, but the probabilities ran 1–3 points low in 2025, because 2025 was a worse year.

**Detail:** We split 2025 flights into tenths by predicted risk. Actual late rates climb steadily from 10% to 51%, so the ordering is right in every tenth. The predictions are a little low across the board (for example, 47% predicted vs 51% actual in the riskiest tenth), and 5–8 points low in October–December. The fix is to refit or recalibrate on the latest year each time. That's in the recommendations.

**Evidence:** `reports/tables/table7_calibration.csv`, `reports/figures/06_calibration.png`.

### 15. Why is the high-risk cut-off 32%? Why F0.5 and not F1 or 50%?

**Short answer:** We chose it on 2024 to maximize F0.5, which values a correct warning twice as much as catching every late flight.

**Detail:** For a travel agency, the worst mistake is telling a customer their flight will be late when it arrives on time, because that destroys trust in the warnings. F0.5 weights precision over recall. The team voted for it on Dec 8. A 50% cut-off would flag almost nothing, since few flights reach that probability. The best F1 (cut-off 0.226) flags 44% of flights and is right only 35% of the time. At 0.320, 21% of 2025 flights are flagged, 43% of those were late, and the warnings catch 37% of all late flights. The cut-off was chosen on 2024 and carried to 2025 unchanged, and the results matched.

**Evidence:** `reports/tables/table11_cutoffs.csv`, `reports/figures/confusion_matrix_2025.png`.

### 16. Only 24% of flights are late. Did you need to balance the classes?

**Short answer:** No. A 24/76 split is not severe, and we deal with it through the cut-off, not by resampling.

**Detail:** Oversampling or undersampling would distort the predicted probabilities, and the dashboard shows those probabilities to agents. We kept the real class balance, so the probabilities stay on the real scale, and chose the warning cut-off to fit the business cost (question 15). The AUC doesn't depend on the class balance.

### 17. Why did you use a 10% sample instead of all 20 million flights?

**Short answer:** Memory. At 1.37 million training flights the estimates are already stable, and we confirmed the leading models on a 50% sample.

**Detail:** With 13 predictors and 344 dummies, fitting on every flight needs more than 8 GB of memory. The standard deviation of the AUC across cross-validation folds is 0.001, so a bigger sample would not change the conclusions. The best subsets were refitted on a separate 50% sample of 2023 and scored on 50% of 2024, and the AUCs matched within 0.002.

**Evidence:** `reports/tables/table2_best_subsets.csv` (last column).

### 18. Where does the model do worst?

**Short answer:** For some airlines and at the quietest hours of the day.

**Detail:** The 2025 AUC within each airline ranges from 0.59 (Hawaiian, mostly short inter-island hops with little to tell them apart) and 0.63 (Alaska) to 0.71 (Southwest). By departure hour, it is about 0.58–0.60 before 10 am and 0.63–0.66 in the evening. Morning flights have the least variation to rank, since almost all of them are low risk. The predictions also ran low in the last quarter of 2025 (question 14).

**Evidence:** `models/results_by_group.csv`, `reports/figures/06_errors_by_dephour.png`, `06_errors_by_month.png`.

---

## Reproducing and extending

### 19. How would someone reproduce your model results?

**Short answer:** Clone the repo, install `requirements.txt`, run the pipeline, then the model modules in order.

**Detail:** `scripts/run_pipeline.sh` runs every step in order:
1. Download, combine and clean the 36 BTS months, and download the weather. The free Open-Meteo archive allows about 128 airports a day, so the weather step must be rerun on later days until all 362 airports are in.
2. Build the model tables and validate them.
3. Run cross-validation, the predictor associations, the subset search, the final model, the weather comparison and the cut-offs.
4. Rebuild every table in `reports/tables/` with `python scripts/make_results_tables.py`.

Our reported numbers use the 10% sample, so run `python -m src.models.run --sample 0.1` (without the flag the command uses every flight; `run_pipeline.sh` already uses the 10% sample). The sample is drawn with a fixed seed (`RANDOM_STATE = 42` in `src/config.py`), so the numbers come out the same. Kobi's fresh-clone test on another machine reproduced the 2025 AUC (0.6754), and the team confirmed the 10% sample as the final run on Dec 21.

### 20. How could the model be improved?

**Short answer:** Better information, not a better algorithm.

**Detail:** In order of expected gain:
1. Real weather *forecasts* instead of the actual weather, and hourly instead of daily.
2. The delay status of the incoming aircraft on the day (BTS tail numbers allow tracking a plane's earlier flights). This is the largest single delay cause.
3. FAA air-traffic programs (ground stops, ground delay programs).
4. A yearly refit and recalibration.

More flexible algorithms were tested and gave at most +0.005 AUC.
