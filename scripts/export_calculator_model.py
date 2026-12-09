"""Write the final model into the calculator page docs/index.html (Kobi's page) after a rerun.

    python scripts/export_calculator_model.py

Reads models/delay_model.joblib (saved by python -m src.models.run) and replaces the JSON inside
<script type="application/json" id="embedded-model"> ... </script>, in the format the page reads:
one weight per level of each predictor (0 for the reference level, the "infrequent" weight for
rare levels). The 6 weather predictors are included; the page scores a fair day (reference levels)
for any weather it does not ask for.
"""

# Owner: Ron (format from Kobi's page)

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402

from src import config  # noqa: E402

PAGE = ROOT / "docs" / "index.html"


def calculator_model(bundle):
    model = bundle["model"]
    coefs = model.coefficients()
    predictors = {}
    for p in model.categorical:
        rows = coefs[coefs["predictor"] == p]
        own = {r.level: float(r.coef) for r in rows.itertuples() if r.level != "(all infrequent)"}
        infrequent_rows = rows[rows["level"] == "(all infrequent)"]
        fallback = float(infrequent_rows["coef"].iloc[0]) if len(infrequent_rows) else 0.0
        index = model.categorical.index(p)
        rare = model.encoder.infrequent_categories_[index]
        rare = sorted(str(c) for c in rare) if rare is not None else []
        weights = {str(c): own.get(str(c), fallback if str(c) in rare else 0.0)
                   for c in model.encoder.categories_[index]}
        predictors[p] = {"weights": weights, "infrequent": rare, "fallback": fallback}
    return {"intercept": float(coefs.loc[coefs["predictor"] == "Intercept", "coef"].iloc[0]),
            "baseline": float(bundle["info"]["late_rate"]), "training_flights": int(bundle["info"]["n_flights"]),
            "flight_length_starts": config.FLIGHT_LENGTH_BANDS, "flight_length_labels": config.FLIGHT_LENGTH_LABELS,
            "predictors": predictors}


def main():
    bundle = joblib.load(config.MODELS_DIR / "delay_model.joblib")
    text = PAGE.read_text(encoding="utf-8")
    pattern = r'(<script type="application/json" id="embedded-model">)(.*?)(</script>)'
    if not re.search(pattern, text, re.S):
        raise SystemExit(f"No embedded model found in {PAGE}")
    data = json.dumps(calculator_model(bundle), separators=(",", ":"))
    PAGE.write_text(re.sub(pattern, lambda m: m.group(1) + data + m.group(3), text, flags=re.S), encoding="utf-8")
    print(f"Updated {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
