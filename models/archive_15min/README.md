# Archived results: original 15-minute definition

These are the results the team presented and submitted on Nov 4, 2026, when a late arrival was
BTS's `ArrDel15` (15+ minutes late for every flight). They were made by the earlier model code
(`train.py`, `evaluate.py`, `univariate.py`, `logistic_regression.py`), which was replaced on
Nov 11, 2026 by `src/models/logit.py` and `src/models/run.py`.

The current results, with the new definition (15 minutes, or 7.7% of the scheduled flight time on
flights of 3+ hours), are in `models/` after running `python -m src.models.run`.

`delay_model.joblib` here cannot be loaded by the current code; it is kept only as a record.
