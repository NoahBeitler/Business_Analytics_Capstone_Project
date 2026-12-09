"""Build the results tables for the report and presentation from the model outputs in models/.

    python scripts/make_results_tables.py

-> reports/tables/model_results.xlsx (one sheet per table, plus a README sheet)
   reports/tables/table<k>_<name>.csv (the same tables as CSV)

Run it after python -m src.models.run (and late_rule_search, subset_search, weather_test, confusion), so the tables
always match the latest results.
"""

# Owner: Noach

import json
import sys
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # repo root, so "src" imports work

from src import config  # noqa: E402

MODELS = config.MODELS_DIR
OUT = config.PROJECT_ROOT / "reports" / "tables"
NAMES = {"Reporting_Airline": "Airline", "Origin": "Origin airport", "Dest": "Destination airport", "Month": "Month",
         "DayOfWeek": "Day of week", "DepHour": "Departure hour", "FlightLength": "Flight length",
         "ScheduledDepartures": "Airport busyness", "Route": "Route's past late rate",
         "OriginRain": "Rain at origin", "OriginSnow": "Snow at origin", "OriginGusts": "Wind at origin",
         "DestRain": "Rain at destination", "DestSnow": "Snow at destination", "DestGusts": "Wind at destination",
         "Weather": "Weather (6 predictors)"}
MONTHS = dict(enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September",
                         "October", "November", "December"], 1))
DAYS = dict(enumerate(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], 1))


def readable(predictors):
    """'Reporting_Airline + DepHour' -> 'Airline + Departure hour'; 'A:B' -> 'A × B'."""
    parts = []
    for p in str(predictors).split(" + "):
        parts.append(" × ".join(NAMES.get(q, q) for q in p.split(":")))
    return " + ".join(parts)


def level_name(predictor, level):
    level = str(level).removesuffix(".0")
    if predictor == "Month" and level.isdigit():
        return MONTHS[int(level)]
    if predictor == "DayOfWeek" and level.isdigit():
        return DAYS[int(level)]
    if predictor == "DepHour" and level.isdigit():
        return f"{int(level)}:00"
    return level


def models_1_to_14():
    s = pd.read_csv(MODELS / "logistic_regression" / "summary.csv")
    s["name"] = [readable(n) if m != "-" else n for m, n in zip(s["model"], s["name"], strict=True)]
    cols = {"model": "Model", "name": "Predictor(s)", "variable_type": "Type", "n_flights": "Flights (fit 2023)",
            "coefficients": "Coefficients", "log_likelihood": "Log-likelihood", "lr_chi2": "LR chi-square",
            "lr_p_value": "LR p-value", "mcfadden_r2": "McFadden R²", "aic": "AIC", "bic": "BIC",
            "auc_fit": "AUC 2023", "auc_check": "AUC 2024", "brier_check": "Brier 2024"}
    return s[list(cols)].rename(columns=cols)


def best_subsets():
    folder = MODELS / "subset_search"
    best = pd.read_csv(folder / "best_by_size.csv")
    out = pd.DataFrame({"Predictors": best["size"], "Best subset": best["predictors"].map(readable),
                        "Coefficients": best["coefficients"], "McFadden R²": best["mcfadden_r2"],
                        "BIC": best["bic"], "AUC 2024": best["auc_check"], "Brier 2024": best["brier_check"]})
    confirmed = folder / "confirmed_all_flights.csv"
    if confirmed.exists():
        c = pd.read_csv(confirmed).set_index("predictors")
        out["AUC 2024, 50% confirmation sample"] = best["predictors"].map(c["auc_check"])
    return out


def predictor_contribution():
    c = pd.read_csv(MODELS / "subset_search" / "predictor_contribution.csv")
    return pd.DataFrame({"Predictor": c["predictor"].map(NAMES), "Subset pairs compared": c["pairs"],
                         "Average AUC gain when added": c["mean_auc_gain"],
                         "Smallest gain": c["min_auc_gain"], "Largest gain": c["max_auc_gain"]})


def cross_validation():
    s = pd.read_csv(MODELS / "cross_validation" / "summary.csv")
    return pd.DataFrame({"Folds": s["scheme"].map({"random": "Random (stratified)", "time": "Time blocks"}),
                         "Model": s["model"], "Predictor(s)": s["name"].map(readable),
                         "AUC mean": s["auc_mean"], "AUC sd": s["auc_sd"], "AUC min": s["auc_min"],
                         "AUC max": s["auc_max"], "Brier mean": s["brier_mean"], "Brier sd": s["brier_sd"],
                         "Log loss mean": s["log_loss_mean"]})


def extra_terms():
    c = pd.read_csv(MODELS / "candidate_tests.csv")
    return pd.DataFrame({"Term added to the combined model": c["candidate"].map(readable), "LR chi-square": c["lr_chi2_alone"],
                         "df": c["lr_df_alone"], "LR p-value": c["lr_p_value_alone"],
                         "AUC gain 2024": c["auc_gain_alone"],
                         "Joins final model": c["joins_final_model"].map({True: "yes", False: "no"})})


def final_test():
    m = json.loads((MODELS / "model_metrics.json").read_text())
    trees = json.loads((MODELS / "tree_comparison.json").read_text())
    model, base = m["test"]["model"], m["test"]["baseline"]
    rows = [("ROC AUC", "roc_auc"), ("PR AUC", "pr_auc"), ("Brier score (lower is better)", "brier"),
            ("Log loss (lower is better)", "log_loss"), ("Precision at threshold", "precision"),
            ("Recall at threshold", "recall"), ("F1 at threshold", "f1"), ("Share of flights flagged", "flagged_share")]
    table = pd.DataFrame({"Measure (2025 test)": [r[0] for r in rows], "Final model": [model[r[1]] for r in rows],
                          "Baseline": [base[r[1]] for r in rows]})
    extra = pd.DataFrame({"Measure (2025 test)": ["Flights tested", "Late rate", "High-risk threshold",
                                                  "AUC 2024, gradient-boosted trees (comparison)",
                                                  "AUC 2024, logistic regression (same predictors)"],
                          "Final model": [m["test"]["flights"], m["test"]["late_rate"], model["threshold"],
                                          trees["gradient_boosted_trees"]["roc_auc"],
                                          trees["logistic_regression"]["roc_auc"]],
                          "Baseline": [None, None, None, None, None]})
    return pd.concat([table, extra], ignore_index=True)


def odds_ratios(min_flights=5000):
    f = pd.read_csv(MODELS / "final_model_coefficients.csv")
    f = f[(f["predictor"] != "Intercept") & ~f["level"].astype(str).str.contains("infrequent")]
    f = f[(f["flights"] >= min_flights) | f["predictor"].isin(["DepHour", "FlightLength", "Month", "DayOfWeek",
                                                               *config.WEATHER_PREDICTORS])]
    return pd.DataFrame({"Predictor": f["predictor"].map(NAMES),
                         "Category": [level_name(p, v) for p, v in zip(f["predictor"], f["level"], strict=True)],
                         "Compared with": [level_name(p, v) for p, v in zip(f["predictor"], f["reference"], strict=True)],
                         "Coefficient": f["coef"], "Std. error": f["std_err"], "p-value": f["p_value"],
                         "Odds ratio": f["odds_ratio"], "95% CI low": f["or_ci_low"], "95% CI high": f["or_ci_high"],
                         "Training flights": f["flights"], "Late rate": f["late_rate"]})


def calibration():
    c = pd.read_csv(MODELS / "calibration.csv")
    return pd.DataFrame({"Risk tenth (1 = safest)": c["risk_tenth"], "Flights": c["flights"],
                         "Predicted late rate": c["mean_predicted"], "Actual late rate": c["actual_late_rate"]})


def late_rule_search():
    r = pd.read_csv(MODELS / "late_rule_search" / "rules.csv")
    return pd.DataFrame({"Rule": r["name"], "Kind": r["kind"], "Late rate": r["late_rate"],
                         "AUC within length bands": r["auc_within_length"], "AUC": r["auc"],
                         "Late-rate gap across lengths (pts)": r["length_gap_pts"], "Brier skill": r["brier_skill"]})


def weather_comparison():
    c = pd.read_csv(MODELS / "weather_test" / "comparison.csv")
    return pd.DataFrame({"Model": c["model"], "Predictors": c["predictors"], "Coefficients": c["coefficients"],
                         "AUC 2024": c["auc_2024"], "Brier 2024": c["brier_2024"],
                         "Precision, riskiest 20% flagged": c["precision_top20_2024"],
                         "Recall, riskiest 20% flagged": c["recall_top20_2024"],
                         "LR chi-square": c.get("lr_chi2"), "LR df": c.get("lr_df"), "LR p-value": c.get("lr_p_value")})


def cutoffs():
    a = pd.read_csv(MODELS / "confusion_matrix" / "cutoffs_2024.csv").assign(year="2024 (choose)")
    b = pd.read_csv(MODELS / "confusion_matrix" / "test_2025.csv").assign(year="2025 (test once)")
    c = pd.concat([a, b], ignore_index=True)
    return pd.DataFrame({"Year": c["year"], "Rule": c["rule"], "Cut-off": c["cutoff"], "Flights": c["flights"],
                         "True positives": c["tp"], "False positives": c["fp"], "False negatives": c["fn"],
                         "True negatives": c["tn"], "Precision": c["precision"], "Recall": c["recall"],
                         "Share flagged": c["flagged_share"], "Accuracy": c["accuracy"]})


TABLES = [("models_1_to_14", "Models 1-14", models_1_to_14),
          ("best_subsets", "Best subsets", best_subsets),
          ("predictor_contribution", "Predictor gains", predictor_contribution),
          ("extra_terms", "Extra terms", extra_terms),
          ("final_test_2025", "Final test 2025", final_test),
          ("odds_ratios", "Odds ratios", odds_ratios),
          ("calibration", "Calibration 2025", calibration),
          ("late_rule_search", "Late rule search", late_rule_search),
          ("cross_validation", "5-fold CV", cross_validation),
          ("weather_comparison", "With vs without weather", weather_comparison),
          ("cutoffs", "Cut-offs", cutoffs)]

README = [
    f"Results of the logistic regression for LateArrival (late = {config.DELAY_THRESHOLD_MIN}+ min late, or "
    f"{config.LATE_SHARE:.0%}+ of the scheduled flight time late, whichever is lower).",
    "Predictors: 7 from the schedule + 6 weather predictors (rain, snow, wind at the departure and arrival airports "
    "that day, Open-Meteo archive; a fair day where an airport has no weather data yet).",
    "Data: BTS On-Time Performance, 10% random sample of flights with an arrival result. "
    "Fit 2023, compared on 2024, final model fitted on 2023-2024 and tested once on 2025.",
    "Built from models/ by scripts/make_results_tables.py; rerun it after the models change.",
    "",
    "Sheets:",
    "Models 1-14: each predictor alone (1-13) and all 13 combined (14), with fit statistics and 2024 scores.",
    "Best subsets: the best model with 1 to 8 blocks (7 schedule predictors + the 6 weather predictors as one block; "
    "255 models tried); last column refitted on a separate 50% sample of flights.",
    "Predictor gains: average 2024 AUC gain when a predictor (or the weather block) is added to a subset without it.",
    "Extra terms: busyness, route history and interactions added to the combined model (joins only if AUC rises 0.002+).",
    "Final test 2025: final model vs baseline, plus the tree-model comparison.",
    "Odds ratios: final model, each category vs its reference, other predictors held fixed "
    "(airports with 5,000+ training flights).",
    "Calibration 2025: predicted vs actual late rate by tenth of predicted risk.",
    "Late rule search: candidate definitions of late, compared at BTS's 15-minute late rate.",
    "5-fold CV: models 1-14 cross-validated on 2023-2024 (random stratified folds and 5 time blocks), mean and sd.",
    "With vs without weather: the 7 schedule predictors alone and with the 6 weather predictors, same flights, 2024.",
    "Cut-offs: confusion matrix at each cut-off rule, chosen on 2024 and tested once on 2025; the team uses best F0.5 "
    "(precision counts twice as much as recall).",
]


def style(ws, df):
    header = PatternFill("solid", fgColor="DCE6F2")
    for cell in ws[1]:
        cell.font, cell.fill = Font(bold=True), header
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for i, col in enumerate(df.columns, start=1):
        values = df[col].dropna()
        numeric = pd.api.types.is_numeric_dtype(df[col])
        if numeric and len(values):
            is_int = (values % 1 == 0).all() and values.abs().max() >= 1
            small = values.abs().max() <= 1
            fmt = "#,##0" if is_int else ("0.0000" if small else "#,##0.00")
            if "p-value" in col:
                fmt = "0.00E+00"
            for cell in ws[get_column_letter(i)][1:]:
                cell.number_format = fmt
        width = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) if len(df) else len(str(col))
        ws.column_dimensions[get_column_letter(i)].width = min(max(10, width + 2), 60)
    ws.freeze_panes = "A2"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT / "model_results.xlsx", engine="openpyxl") as writer:
        pd.DataFrame({"README": README}).to_excel(writer, sheet_name="README", index=False)
        writer.sheets["README"].column_dimensions["A"].width = 120
        for k, (file_name, sheet, build) in enumerate(TABLES, start=1):
            try:
                df = build()
            except FileNotFoundError as missing:
                print(f"Skipped {sheet}: {missing.filename} not found")
                continue
            for c in df.columns[df.dtypes == object]:                 # numbers with gaps, e.g. the baseline column
                numbers = pd.to_numeric(df[c], errors="coerce")
                if numbers.notna().sum() == df[c].notna().sum():
                    df[c] = numbers
            keep = [c for c in df.columns if "p-value" in c]            # tiny p-values must not round to 0
            df = df.round({c: 4 for c in df.select_dtypes("float").columns if c not in keep})
            df.to_csv(OUT / f"table{k}_{file_name}.csv", index=False)
            df.to_excel(writer, sheet_name=sheet, index=False)
            style(writer.sheets[sheet], df)
            print(f"table{k}_{file_name}.csv  ({len(df)} rows)")
    print(f"Wrote {OUT / 'model_results.xlsx'}")


if __name__ == "__main__":
    main()
