"""Preprocessing helpers that are saved inside the trained model.

They live in their own module, which is never run as a script. If a helper were
defined in train.py, running `python -m src.models.train` would save it as part
of "__main__", and evaluate.py, predict.py, or the dashboard could not load the
model afterwards ("Can't get attribute 'as_categories'").
"""

# Owner: Noach

import pandas as pd


def as_categories(X):
    """Turn every categorical predictor into a category column with text labels.

    Numbers such as Month (1) and DayOfWeek (5) become the labels "1" and "5", so
    training data, test data, and dashboard inputs all use the same labels.
    Category columns keep memory low on millions of rows.
    """
    X = pd.DataFrame(X).copy()
    for col in X.columns:
        values = X[col]
        if pd.api.types.is_numeric_dtype(values) and not isinstance(values.dtype, pd.CategoricalDtype):
            values = values.astype("Int64")
        values = values.astype("category")
        X[col] = values.cat.rename_categories([str(c) for c in values.cat.categories])
    return X
