# Predicting Late Flights from the Schedule and the Weather

## Technical White Paper — Expanded Edition

**Project:** Business Analytics Capstone, Fall 2026 (IDS 3000-241)
**Team:** Nadav Yehuda Ohayon (team lead), Kobi Luzhanskiy (data and cleaning rules), Noach Beitler (lead developer), Ron Meir Edery (analysis and visualization)
**Repository:** https://github.com/NoahBeitler/Business_Analytics_Capstone_Project (branch `main`)
**Live dashboard:** https://business-analytics-capstone-project.vercel.app
**Code lookup page:** https://noahbeitler.github.io/Business_Analytics_Capstone_Project/code_lookup.html
**This edition:** December 23, 2026. It expands the December 14 white paper. The numbers are the same published results; what changed is that we explain more of the reasoning, more of the dead ends, and more of the steps a first-time reader would otherwise have to guess at.

---

## How to use this paper

We wrote this for three situations, and they are all real ones we expect to happen.

The first is the presentation. Somebody asks a question we did not prepare for — why is the cut-off 0.32 and not 0.5, what happens if an airport was not in the training data, is the weather cheating — and whoever is presenting needs the answer in about thirty seconds. The table of contents and the FAQ at the end (Section 17) are built for that. Most answers are also repeated, in shorter form, in the section where the decision was made.

The second is a reader who wants to check our work. Maybe the professor, maybe another student team next semester. For that reader we give exact commands, exact file paths, and the exact numbers a correct rebuild should produce, so a mismatch is easy to spot and easy to argue about.

The third is a reader who has never done a project like this and wants to rebuild it from an empty folder. That reader needs more than commands. They need to know what a virtual environment is for, why the data is split by year instead of randomly, what a dummy variable actually does, and why we banned some columns even though they would have made the model look amazing. We try to explain those things in plain words the first time they come up, and we do not assume a statistics degree. Where we do use a technical term, the glossary in Appendix C defines it in one or two sentences.

A few conventions, so nothing later is confusing:

- File paths are relative to the repository root. Every command is run from the repository root unless we say otherwise.
- When we say "the model," we mean the final logistic regression with 13 predictors, unless the sentence says otherwise.
- When we say "late," we mean late by our rule (Section 5), not by the government's 15-minute rule, unless we say "BTS late" or `ArrDel15`.
- Numbers like 0.675 are rounded for reading. The full-precision versions are in the CSV and JSON files in `models/`, and Section 10 tells you which file holds which number.

One honest note before we start. This project changed shape several times. The definition of "late" changed three times. The client changed once. Weather was added in the last two weeks. Some of that shows in the code: there are files in the repository that exist only as a record of an approach we tried and dropped. We point those out as we go, because a reader who finds `late_rule_search.py` and assumes it produced the final model will be confused, and it is our fault if we do not warn them.

---

## Contents

- [1. The project in one page](#1-the-project-in-one-page)
- [2. Setup from zero](#2-setup-from-zero)
- [3. The rebuild recipe, start to finish](#3-the-rebuild-recipe-start-to-finish)
- [4. The data, slowly](#4-the-data-slowly)
- [5. The outcome: what counts as "late"](#5-the-outcome-what-counts-as-late)
- [6. The predictors, and the columns we banned](#6-the-predictors-and-the-columns-we-banned)
- [7. Logistic regression, explained for a beginner](#7-logistic-regression-explained-for-a-beginner)
- [8. How we chose the model without fooling ourselves](#8-how-we-chose-the-model-without-fooling-ourselves)
- [9. Judging the model: AUC, precision, recall, and the cut-off](#9-judging-the-model-auc-precision-recall-and-the-cut-off)
- [10. Results you should get](#10-results-you-should-get)
- [11. Scoring one flight](#11-scoring-one-flight)
- [12. The dashboard and the notebooks](#12-the-dashboard-and-the-notebooks)
- [13. Tests](#13-tests)
- [14. Recipes: how to change things safely](#14-recipes-how-to-change-things-safely)
- [15. Troubleshooting](#15-troubleshooting)
- [16. Limitations, honestly](#16-limitations-honestly)
- [17. FAQ: questions we expect, with answers](#17-faq-questions-we-expect-with-answers)
- [18. Tools we used: statement of generative AI use](#18-tools-we-used-statement-of-generative-ai-use)
- [Appendix A. Settings in `src/config.py`](#appendix-a-settings-in-srcconfigpy)
- [Appendix B. Output files](#appendix-b-output-files)
- [Appendix C. Glossary](#appendix-c-glossary)
- [Appendix D. Code walkthrough, file by file](#appendix-d-code-walkthrough-file-by-file)

---

## 1. The project in one page

**The question.** Can a travel agency use historical flight data to help its customers pick flights that are less likely to arrive late, and warn them about the risky ones?

That framing matters more than it might look. We are not trying to predict delays for an airline operations center, which would have live information about where every plane and crew is right now. We are also not predicting for a passenger standing at the gate, who mostly needs to know whether *this* flight, today, is going to leave. Our user is an agent booking a trip days or weeks ahead, comparing two or three flights that all get the customer there, and asking a simpler question: which of these is the safer bet? That is a ranking problem, not a fortune-telling problem, and it shaped almost every choice below — especially how we judge the model (Section 9).

**The data.** The U.S. Bureau of Transportation Statistics (BTS) publishes the *Reporting Carrier On-Time Performance* files: basically every domestic flight flown by every reporting airline, month by month. We used January 2023 through December 2025. That is 36 monthly files and **20,928,579 flights**. On top of that we added the day's weather at each airport from Open-Meteo's free historical archive, which is built on the ERA5 reanalysis. Section 4 explains both sources slowly, including where to click if the scripts ever break.

**What counts as late.** A flight is late if it arrives **15 or more minutes late, or 10% or more of its scheduled flight time late, whichever bar is lower**. On a 1-hour flight the bar is 6 minutes. On a 2-hour flight it is 12 minutes. On anything scheduled for 2.5 hours or more, the bar is the familiar 15 minutes. About 23% of 2023–2024 flights were late by this rule. We argue about this definition at length in Section 5, because it was genuinely the hardest decision in the project and we changed our minds more than once.

**The model.** A logistic regression. In plain terms: it looks at 13 things we know about a flight before it leaves, adds up a score, and converts that score into a probability of arriving late. The 13 things are:

- 7 from the schedule, all known at booking: airline, origin airport, destination airport, month, day of week, scheduled departure hour, and flight length band;
- 6 from the weather that day: rain, snow, and wind gusts at the departure airport, and the same three at the arrival airport.

Because most of those are categories (there are about 360 airports, 15 airlines, 12 months, and so on), the 13 predictors expand into **344 coefficients** in the final model, plus an intercept. That sounds like a lot. Section 7 explains why it is actually the simple option, and why the fancier option we tested barely helped.

**How it was tested.** We split the data by time, the way the model would really be used. We fit candidate models on 2023 and compared them on 2024. Then we refit the chosen model on 2023–2024 together and tested it **once** on 2025, a year it had never seen. The published results come from a 10% random sample of flights — 1,370,865 training flights and 687,948 test flights — because fitting on all 20 million rows needs more memory than most of our laptops have. The leading models were confirmed on larger samples, and Section 8.7 explains what "confirmed" means and what it does not.

**The headline results (2025 test).**

| Measure | Model | Baseline (every flight gets the average) |
|---|---|---|
| ROC AUC (0.5 = coin flip, 1 = perfect) | **0.675** | 0.500 |
| Late rate, riskiest tenth of flights | 50.6% | 24.5% |
| Late rate, safest tenth of flights | 10.2% | 24.5% |
| Flights flagged "high risk" at the cut-off 0.320 | 21% | — |
| Of the flagged flights, how many were late (precision) | 43.4% | — |
| Of the late flights, how many we flagged (recall) | 37.1% | — |

Without the weather predictors, the 2025 AUC is 0.639. So the schedule alone already ranks flights usefully, and the day's weather adds a real but modest improvement on top.

Here is the sentence we would want a reader to remember if they remember nothing else: **the model ranks flights by risk well, and it cannot promise that any single flight will be on time.** Half of even our riskiest tenth still arrived on time. That is not the model failing. Most of what makes a specific flight late — a late incoming aircraft, a crew timing out, a ground stop two states away — is simply not in the schedule, and no amount of clever modeling puts it there. Section 16 is blunt about this.

**What we delivered.**

1. A reproducible pipeline in `src/`, from downloading raw government files to the final fitted model.
2. Notebooks for cleaning checks, exploratory analysis, delay causes, and modeling (`notebooks/02` through `06`), committed with their outputs so they can be read on GitHub without running anything.
3. A dashboard website with two pages — Check a flight (the delay-risk model, with a safer hour, the other airlines on the route and the route's context) and Travel tips — live at the Vercel link above, with the code in `website/`.
4. An automated test suite in `tests/` — 72 tests (Section 13).

---

## 2. Setup from zero

This section assumes you have a computer, an internet connection, and not much else. If you already have Python and Git set up and you know what a virtual environment is, skip to Section 2.4.

### 2.1 What you need

| Item | Version or size | Why |
|---|---|---|
| Python | 3.12 or newer | The pinned NumPy, SciPy and scikit-learn versions in `requirements.txt` need it. Our checks ran on 3.13. |
| Git | any recent version | To clone the repository. |
| Node.js | 22 or newer | Only if you want to run the website locally. Not needed for the model. |
| Disk space | about 5 GB free | Roughly 1 GB of raw BTS zip files, plus Parquet files at each pipeline stage. |
| Memory | 8 GB for the 10% sample runs; 16 GB or more for runs on every flight | This is the constraint that actually bites. See Section 15. |
| Network access | transtats.bts.gov, and archive-api.open-meteo.com if you re-download weather | The weather file is already in the repo, so most readers never call Open-Meteo. |

To check your Python version, open a terminal (Command Prompt or PowerShell on Windows, Terminal on macOS) and type:

```
python --version
```

On some systems the command is `python3` instead of `python`. If `python` prints something like "Python was not found" on Windows, install Python from python.org and tick the box that says "Add python.exe to PATH" during installation. That checkbox is the difference between a five-minute setup and an afternoon of confusion. We know because at least one of us skipped it.

### 2.2 Get the code

```
git clone https://github.com/NoahBeitler/Business_Analytics_Capstone_Project.git
cd Business_Analytics_Capstone_Project
```

`git clone` copies the repository into a new folder. `cd` moves your terminal into that folder. From here on, every command assumes you are inside it. If a command later complains that a file does not exist, the first thing to check is whether your terminal is still in this folder — `pwd` on macOS/Linux or `cd` with no arguments on Windows will tell you where you are.

### 2.3 Make a virtual environment and install the packages

A virtual environment is a private copy of Python's package folder that belongs to this project only. It sounds like bureaucracy, but it prevents a very common failure: you install a package for this project, it upgrades a library another project depended on, and now the other project breaks for reasons nobody can trace. With a virtual environment, this project's packages live in a `.venv` folder inside the repo and touch nothing else. Deleting the folder deletes the environment. Nothing is permanent.

Windows Command Prompt:

```
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

macOS or Linux:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Git Bash on Windows uses `source .venv/Scripts/activate`.

After activation, your prompt should start with `(.venv)`. That little marker is the single most useful debugging signal in this whole paper. If a command later fails with `ModuleNotFoundError: No module named 'pandas'`, look at the prompt first. Nine times out of ten the environment is not active — usually because you opened a new terminal window, which starts un-activated. Reactivate and rerun. Do not start reinstalling packages; that way lies madness.

`pip install -r requirements.txt` reads the list of packages in `requirements.txt` and installs them into the environment. It takes a few minutes the first time. Here is what each package is for, because "install these thirteen things" is not an explanation:

| Package | What it does in this project |
|---|---|
| `pandas` | The main data tool. Almost every table in the project is a pandas DataFrame — think of it as a spreadsheet you control with code. |
| `numpy` | Fast numeric arrays underneath pandas. The regression math in `logit.py` is mostly numpy. |
| `pyarrow` | Reads and writes Parquet files, the columnar format we use for the big intermediate tables. Parquet is much smaller and faster to load than CSV at this scale. |
| `scikit-learn>=1.3` | Machine-learning utilities. We use its one-hot encoder, target encoder, metrics (AUC, precision–recall curves), cross-validation splitters, and the gradient-boosted trees for comparison. Version 1.3 is the floor because `TargetEncoder` appeared then. The saved model file was written with 1.9.1; loading it with a different version prints a warning but, in our checks, gives the same predictions. |
| `scipy` | Scientific functions, mainly `expit` (the sigmoid function) and the chi-square distribution for likelihood-ratio tests. |
| `matplotlib` | Static charts in the notebooks and report figures. |
| `plotly` | Interactive charts in some notebook figures. |
| `statsmodels` | Only for one test, which checks our logistic regression against it. |
| `joblib` | Saves and loads the fitted model (`models/delay_model.joblib`). |
| `jupyter` | Runs the notebooks. |
| `pytest` | Runs the test suite. |
| `requests` | Downloads files over HTTP — the BTS zips and the Open-Meteo weather. |
| `openpyxl` | Writing Excel files, for the results workbook. |

Two notes about this list. First, every version is **pinned** to the environment that produced the published results (pinned Dec 21, with Python 3.13; Kobi reproduced the results on Python 3.12 with slightly newer versions). A reader installing in a year gets the same packages we used. Second, `statsmodels` is in the list only for one test, which compares our regression against it; without it that test is skipped.

### 2.4 Check the install before going further

```
pytest
```

You should see `72 passed` (the count may grow as tests are added). This takes about a minute. The tests use small made-up tables, so they need no flight data at all — which makes them a perfect smoke test for the installation itself. If `pytest` is not found, your environment is not active. If tests fail on a fresh clone, that is a real problem worth reporting, not something to push through.

### 2.5 The folder map

```
Business_Analytics_Capstone_Project/
├── src/                     All pipeline code (run as python -m src.<folder>.<file>)
│   ├── config.py            Every setting in one place: paths, years, late rule, predictors, cut-off rule
│   ├── utils.py             Logger, folder creation, hhmm -> hour, "file missing" messages
│   ├── data/                Download, combine, clean, validate, weather
│   ├── features/            The late rule, generated predictors, model tables, train/test split
│   ├── analysis/            Late-rate summaries, delay causes, dashboard count tables
│   └── models/              The regression (logit.py) and every modeling step
├── tests/                   pytest tests on small made-up tables (no real data needed)
├── notebooks/               02 cleaning, 03 EDA, 04 delay causes, 06 modeling (the group notebook)
├── models/                  Model outputs: CSV/JSON tables and the saved final model (committed)
├── reports/
│   ├── figures/             PNG charts from the notebooks and scripts
│   ├── tables/              Results tables, EDA tables, dashboard count tables (committed)
│   └── final_report.ipynb   The written report
├── website/                 The dashboard website (React + TypeScript + Vite), deployed on Vercel
├── docs/                    Methodology, data dictionary, findings, validation report, this paper
├── data/
│   ├── raw/                 BTS zips (not in Git — too big)
│   ├── interim/             Combined Parquet (not in Git)
│   ├── processed/           Clean and model tables (not in Git)
│   └── reference/           Airports, delay-cause definitions, daily weather (in Git)
└── scripts/                 run_pipeline.sh, make_results_tables.py
```

Two things in that map deserve a sentence each. The flight data itself is **not in Git**, because 20 million rows do not belong in a code repository and GitHub would reject the files anyway. Everyone rebuilds the data locally with the same scripts, which is why Section 3 exists. The model *outputs* — coefficient tables, metrics, the saved model — **are** in Git, so a reader can check our numbers without rebuilding anything, and so the website can be built from committed files.

Every Python file starts with a docstring explaining what it does and how to run it, plus an `# Owner:` line naming who was responsible for it. That habit paid for itself repeatedly when we came back to a file after two weeks away from it.

### 2.6 One rule that keeps the code consistent: `src/config.py`

Every number the team agreed on lives in `src/config.py`: the years, the late rule, the predictor list, the weather bands, the cut-off rule, the random seed. No other file repeats those values; they all import them. The website's build script even reads the late rule and the flight-length bands out of `config.py` with a regular expression, so the site cannot quietly disagree with the model about what "late" means.

The practical consequence: **to change a project decision, change `config.py` and rerun.** Do not edit the value in the file that happens to use it. We learned this the normal way, by having two files disagree about a threshold and spending an evening figuring out which number the results had actually used. Appendix A lists every setting.

### 2.7 How data flows through the pipeline

```
 BTS website ──download_bts──▶ data/raw/*.zip  (36 files, never changed)
                                   │
                                 load            same 33 columns and types for every month
                                   ▼
                    data/interim/flights_combined.parquet   (20,928,579 rows)
                                   │
                                 clean           dates, duplicates, status labels, DepHour, Route ...
                                   ▼
                    data/processed/flights_clean.parquet ──────────▶ dashboard count tables
                                   │                                 (reports/tables/dashboard/)
 Open-Meteo ──weather──▶ data/reference/weather_daily.csv                       │
                                   │                                             ▼
                          build_features   late rule + predictors + weather   website/ (Vercel)
                                   ▼
            data/processed/model_train.parquet (2023-24)   model_test.parquet (2025)
                                   │
          explore · subset_search · cross_validation · run · weather_test · confusion
                                   ▼
              models/  (tables, metrics, delay_model.joblib)
                    │                              │
        make_results_tables.py                website build
                    ▼                              ▼
            reports/tables/                website home page
```

The design principle is boring on purpose: each step reads the previous step's file and writes a new one, and the raw files are never modified. If a step goes wrong, you rerun that step. You never have to wonder whether the original data got edited somewhere along the way, because it did not.

---

## 3. The rebuild recipe, start to finish

This is the section to follow with your hands on the keyboard. It assumes Section 2 is done: code cloned, environment active, `pytest` green. There are two halves. Rebuilding the data takes about 1 to 1.5 hours, most of it waiting on the BTS server. Rerunning the models on the 10% sample takes about 40 to 60 minutes. You only rebuild the data once; after that you can rerun models as often as you like.

### 3.1 Rebuild the data

Run these five commands in order:

```
python -m src.data.download_bts
python -m src.data.load
python -m src.data.clean
python -m src.features.build_features
python -m src.data.validate
```

The `python -m src.data.load` form means "run the file `src/data/load.py` as a module." We use it everywhere instead of `python src/data/load.py` because the module form makes the imports between our own files work reliably from the repository root. If you run a file by its path and get an import error, this is why.

What each step does, how long it takes, and what to check before moving on:

| Step | Writes | Time | Checkpoint |
|---|---|---|---|
| `download_bts` | `data/raw/bts_ontime_YYYY_MM.zip` (36 files, about 1 GB) and `data/raw/download_log.csv` | 30–60 min; the BTS server is slow | 36 zip files. The script skips files already downloaded, so if it dies halfway, just run it again. |
| `load` | `data/interim/flights_combined.parquet` | a few minutes | The log ends with `Wrote ... (20928579 rows)`. If your row count differs, stop here — everything downstream will differ too. |
| `clean` | `data/processed/flights_clean.parquet` | a few minutes | All flights, including cancelled and diverted ones. Same row count as the combined file; cleaning here means labeling and adding columns, not dropping rows (Section 4.3). |
| `build_features` | `data/processed/model_train.parquet` (2023–2024) and `model_test.parquet` (2025) | a few minutes | The log prints the late rate: about 23.0% for train and 24.4% for test. |
| `validate` | `docs/data_validation_report.md` | a few minutes | Every check reads Pass. |

**You do not need to download the weather.** The exact weather file our results used is committed at `data/reference/weather_daily.csv`: all 362 airports, every day of 2023–2025, 396,752 rows. Running `python -m src.data.weather` skips airports already in the file, so it adds nothing. Section 14.4 explains how to download it again from scratch if you ever need to, and why that takes days at the free rate limit.

### 3.2 Rerun the models

These commands produced the published numbers. Each one draws the same 10% random sample (`random_state = 42` in `config.py`), so a rerun on the same data uses the same flights and should give the same answers. That seed is not a detail. Without it, every run would sample different flights, the numbers would wobble in the third decimal, and nobody could tell a real change from sampling noise.

```
python -m src.models.explore --sample 0.1
python -m src.models.subset_search --confirm-sample 0.5
python -m src.models.cross_validation --sample 0.1
python -m src.models.run --sample 0.1
python -m src.models.weather_test --sample 0.1
python -m src.models.confusion --sample 0.1
python scripts/make_results_tables.py
```

| Command | What it does | Writes to |
|---|---|---|
| `explore` | Measures how strongly the predictors are linked to each other (Cramér's V, Section 8.7) | `models/exploration/` |
| `subset_search` | Fits a model for every combination of predictor blocks; confirms the leaders on a separate 50% sample | `models/subset_search/` |
| `cross_validation` | 5-fold cross-validation of models 1–14 on 2023–2024 | `models/cross_validation/` |
| `run` | The main event: models 1–14, the extra-term tests, the tree comparison, and the final 2025 test. Saves the final model. | `models/` |
| `weather_test` | The same model with and without weather, on identical flights | `models/weather_test/` |
| `confusion` | Confusion matrices at candidate cut-offs, chosen on 2024, tested on 2025 | `models/confusion_matrix/`, `reports/figures/confusion_matrix_2025.png` |
| `make_results_tables.py` | Formats the outputs above into the report's tables | `reports/tables/model_results.xlsx` and `table1`–`table11` CSVs |

Then, if you want the notebooks' outputs to match, execute them from the repository root:

```
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/03_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 notebooks/06_modeling.ipynb
```

(On Windows Command Prompt, use backslashes in the paths, or just open the notebooks in Jupyter and choose Restart & Run All.)

Finally, compare what you got against Section 10. A correct rebuild matches to within about ±0.002 AUC. A bigger gap means something is genuinely different — a changed weather file, a run on every flight instead of the sample, a different late rule — and Section 15 has a row for exactly that symptom.

**About `scripts/run_pipeline.sh`.** It runs the data and modeling steps above in one go, with the models on the same seeded 10% sample as the published results (fixed Dec 21; before that it ran them on every flight). It does not rebuild everything in the repository: the dashboard tables in `reports/tables/dashboard/` are committed as they stand, and their builder (`python -m src.analysis.dashboard_tables`, Appendix D) is run by hand, as are the notebooks and the website build. The data steps still need 16 GB of memory, because `clean` and `validate` load all 20.9 million flights at once.

### 3.3 What "done" looks like

If everything worked, you now have: 36 raw zips; a combined Parquet with 20,928,579 rows; clean and model tables; a validation report with all checks passing; model outputs in `models/` matching Section 10. The dashboard count tables are committed in `reports/tables/dashboard/` and are not rebuilt by the pipeline script (their builder is listed in Appendix D), so the website picks up the new model numbers at its next build without new count tables. At that point you have rebuilt the project, and the rest of this paper is about understanding what you just ran.

---

## 4. The data, slowly

### 4.1 Where the flight data comes from

The Bureau of Transportation Statistics is part of the U.S. Department of Transportation. Airlines above a certain size are required to report their on-time performance, and BTS publishes the result as the *Reporting Carrier On-Time Performance* dataset, going back to 1987. For each flight it records the scheduled and actual departure and arrival times, the delay in minutes, whether the flight was cancelled or diverted, and — for flights that arrive 15 or more minutes late — a breakdown of the delay into causes: carrier, weather, National Air System, security, and late-arriving aircraft.

A few properties of this data shaped the project, and a reader should know them up front:

- **It is a census, not a sample.** For reporting carriers, this is (close to) every domestic flight. That is why we have 20.9 million rows and why statistical significance turns out to be nearly useless as a decision rule (Section 8.1).
- **Times are local.** A departure time is in the origin airport's local time; an arrival time is in the destination's. The scheduled elapsed time, `CRSElapsedTime`, is gate-to-gate minutes and already accounts for time zones. Anyone who tries to compute flight duration by subtracting local times will get nonsense on cross-country routes. We use `CRSElapsedTime` and never subtract clock times.
- **Delay causes only exist for late flights.** The cause columns are filled in only when a flight arrives 15 or more minutes late. So any statement like "weather caused X% of delay" is a statement about those flights, not about all flights. Section 12.4 and the limitations come back to this.
- **Cancelled flights have no arrival.** Obvious once stated, but it means "late" is undefined for them, and they need separate handling everywhere (Section 4.3).

### 4.2 Download (`src/data/download_bts.py`)

BTS offers each month as a pre-zipped file. The URL pattern, from `config.py`, is:

```python
BTS_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present_{year}_{month}.zip"
)
```

Note the month is not zero-padded in the URL (`_2023_1.zip`, not `_2023_01.zip`), while our local filenames are padded (`bts_ontime_2023_01.zip`) so they sort properly. Small thing, but exactly the kind of small thing that wastes an hour if you type the URL by hand.

`download_month` does four things that matter:

1. It skips a month if the file already exists and is a valid zip. Rerunning the script is therefore safe and cheap.
2. It downloads to a temporary `.part` filename and renames to the final name only after the download completes and verifies as a zip. A half-downloaded file can never masquerade as a real one. This sounds paranoid until your connection drops at 90% of a 30 MB file and the next step reads a truncated CSV and fails somewhere unrelated.
3. It retries three times with a growing wait, because the BTS server times out regularly.
4. Four months download in parallel (`workers=4`), because the server is slow per connection but tolerates several at once.

The script also writes `data/raw/download_log.csv`: for each file, its URL, size, MD5 checksum, and CSV row count. The checksum is how two teammates prove they have identical raw data without comparing 1 GB of files. If BTS ever changes the URL layout, the docstring at the top of `download_bts.py` gives the manual download page and the filename each zip must have, so you can fetch them by hand and the rest of the pipeline will not care how they got there.

### 4.3 Combine (`src/data/load.py`)

The raw monthly CSVs have 109 real columns. (Software reports 110, because every line ends with a trailing comma that creates an empty unnamed column. It is empty in all 36 files and we do not load it. This confused us for longer than we would like to admit, which is why it is written down here and in the data dictionary.)

We keep 33 columns, listed in `config.KEEP_COLUMNS`: 10 text columns (date, airline, tail number, origin and destination codes, city and state names, cancellation code) and 23 numeric ones (year/month/day, flight number, scheduled and actual times, delays, cancelled/diverted flags, elapsed times, distance, and the five delay-cause columns). The rest — DOT IDs, airport sequence IDs, taxi times, wheels-off and wheels-on times, diversion details — we judged irrelevant to a booking-time risk model and left out. Keeping the column set small is also a memory decision: 20.9 million rows times 109 columns does not fit comfortably on a student laptop, and 33 columns with narrow types mostly does.

Each month is read straight out of its zip, given one fixed set of data types, and appended to a single Parquet file:

```python
for year in years:
    for month in months:
        header = read_header(raw_path(year, month))
        if expected_header is None:
            expected_header = header
        elif header != expected_header:
            raise ValueError(f"{year}-{month:02d} has different columns from the first month")

        df = load_month(year, month)
        table = pa.Table.from_pandas(df, preserve_index=False)
        if writer is None:
            writer = pq.ParquetWriter(config.COMBINED_FILE, table.schema)
        writer.write_table(table)  # fails if a month's types differ
```

Two safeguards are built in. The import stops if any month's columns differ from the first month's, and the Parquet writer refuses a month whose types differ from the schema it started with. Together they guarantee all three years have identical variables — no silent column drift where, say, 2025 quietly renames a field and half the data becomes missing. Writing month by month also keeps memory low: only one month, about 600,000 rows, is in memory at a time.

The fixed types are worth a look if you are new to this. Times like `CRSDepTime` are stored as small integers in hhmm form (1435 means 2:35 pm). Delays are `Float32`. Flags are `Int8`. These narrow types are a large part of why the combined table fits in memory at all. Numbers are first read as floats because BTS writes values like `"123.00"`, then cast to the narrow type.

### 4.4 Clean (`src/data/clean.py`)

"Cleaning" is a word that can mean anything, so here is exactly what ours does, in order. The rules were Kobi's; the code is Noach's.

1. **Airline and airport codes become categories.** In pandas, a `category` column stores each distinct label once and references it by a small integer code. With 20.9 million rows and only about 360 airport codes, this saves a great deal of memory, and it guarantees the same label set in every year.
2. **`FlightDate` is rebuilt as a real date** from `Year`, `Month`, and `DayofMonth`, replacing the raw text. The validation step confirms zero mismatches against the original text, so this is a format change, not a data change.
3. **Exact duplicate rows are removed.** There turned out to be none — zero exact duplicates, and zero rows sharing date + airline + flight number + origin + destination + scheduled departure time. The rule stays in the code anyway, because "we checked once and it was fine" is not a property of future data.
4. **Each flight gets a `FlightStatus`: Completed, Cancelled, or Diverted. Cancelled and diverted flights are kept.** This is a deliberate choice that surprises people. The dashboard reports cancellation rates, so the clean table must contain cancelled flights. They have no arrival delay, so they drop out of the model tables later — but "later, explicitly" is better than "silently, at cleaning time," because then the dashboard and the model would be counting different universes without anyone noticing. In total: 20,588,136 completed flights, 287,134 cancelled, 53,309 diverted. Two completed flights have no arrival record at all, which we treat as BTS reporting errors; they are excluded from the model.
5. **Cancellation codes become words.** BTS codes A–D become Carrier, Weather, National Air System, and Security in a `CancellationReason` column, and the code column is dropped.
6. **Generated columns are added:** `DepHour` and `ArrHour` (the hour of the scheduled departure and arrival), `IsWeekend`, `Route` (origin–destination pair, directional, so ATL–BOS and BOS–ATL are different routes), and `FlightLength` (the scheduled-time band). Section 6 defines each one.

What cleaning does **not** do is equally important. There is no outlier trimming. There is no imputation — missing values stay missing, because in this dataset missingness carries meaning: actual times are missing for cancelled flights, and delay-cause minutes exist only for flights 15 or more minutes late. Filling those in with zeros or averages would fabricate information. The one exception in the whole pipeline is the weather fair-day fill, explained in Section 6.3, and even there we argued about it.

`src/data/validate.py` checks every one of these rules and writes the counts to `docs/data_validation_report.md`. One warning: that report was generated on October 28, 2026, before the current late rule and the weather predictors existed. Its row totals are still right, but its late counts use the old `ArrDel15` definition. Rerunning `python -m src.data.validate` regenerates it. We left this on the open-issues list rather than quietly regenerating it and pretending it was always current.

### 4.5 Weather (`src/data/weather.py`)

BTS has no weather from before the flight. Its `WeatherDelay` field is filled in after the flight lands, as part of explaining a delay that already happened. Using it as a predictor would be leakage (Section 6.1) — like predicting rain with a wet sidewalk. So we brought in outside weather: Open-Meteo's historical archive, which serves the ERA5 reanalysis. A reanalysis is worth defining, because the word misleads people. It is not a thermometer reading at the airport. It is a model of the atmosphere, run after the fact, that blends historical observations into a consistent grid. For each airport's coordinates and each day, we get total precipitation, snowfall, the strongest wind gust, the minimum temperature, and a weather code. Only the first three become predictors; temperature and the weather code are stored in the file but unused, which we mention so nobody wonders whether they were part of the model. They were not.

The exact request goes to `https://archive-api.open-meteo.com/v1/archive` with the airport's latitude and longitude, the date range 2023-01-01 to 2025-12-31, the daily variables, and `timezone=auto`. That last parameter matters: it makes each "day" a **local day at that airport**, matching BTS's local `FlightDate`. Without it, a flight departing Los Angeles on the evening of July 4 could be matched to July 5 weather in UTC, and the join would be wrong in a way that is hard to notice and impossible to defend.

Coordinates come from `data/reference/airports.csv` (362 airports), which we built by matching the airports in the flight data against OurAirports, a public-domain airport database. City and state come from the BTS data itself; name and coordinates come from OurAirports.

Practical details, because this step is the slowest in the project if you redo it:

- Airports are downloaded busiest-first, so if you stop early you have weather for the airports that matter most.
- The free archive allows about 5,000 "units" per hour, and three years at one airport costs about 80. In practice that is roughly 128 airports a day. On a `429 Too Many Requests` response the script waits and retries, for up to about 70 minutes.
- It saves after every airport and skips airports already in the file, so you run it again on later days and it resumes. Getting all 362 airports took runs on two days, December 8 and 9.
- The final file, `data/reference/weather_daily.csv`, has 396,752 rows: 362 airports times 1,096 days (2023–2025 includes the 2024 leap year), with every airport complete.

### 4.6 Model tables (`src/features/build_features.py`)

The clean table is for humans and dashboards. The model tables are for the regression, and `make_model_table` builds them:

```python
def make_model_table(df, weather=None):
    """Keep flights with an arrival result and only the model columns."""
    df = add_target(df)
    if set(config.WEATHER_PREDICTORS) - set(df.columns):
        df = add_weather(df, weather)
    ...
    df["ScheduledDepartures"] = scheduled_departures(df).to_numpy()  # before cancelled flights go
    ...
    model = df.loc[df[config.TARGET].notna(), ID_COLUMNS + config.PREDICTORS + extra + [config.TARGET]]

    leaked = set(model.columns) & set(config.LEAKAGE_COLUMNS)
    assert not leaked, f"After-the-fact columns must not be predictors: {leaked}"
    ...
```

In order, it adds the outcome `LateArrival` (Section 5), joins the weather (Section 6.3), counts airport busyness *before* cancelled flights are removed (because a cancelled flight was still in the schedule and still contributed to congestion), keeps only flights with an arrival result, drops rows missing any predictor (a handful — `CRSElapsedTime` is missing on only 8 rows in the whole dataset), and splits by year: 2023–2024 for training, 2025 for testing.

The assertion in the middle is the leakage guard, and it is the most important line in the file. If any after-the-fact column is present in the model table, the build **refuses to continue**. Not a warning. A crash. We wanted it to be impossible to accidentally train on the answer, even at 2 a.m., even by a teammate who did not read this paper. A test checks that the guard fires.

---

## 5. The outcome: what counts as "late"

### 5.1 The rule

```python
# src/config.py
DELAY_THRESHOLD_MIN = 15       # minutes late that always count as late (also BTS's ArrDel15 standard)
LATE_SHARE = 0.10              # share of the scheduled time that also counts as late
TARGET = "LateArrival"         # 1 = late by the rule above, 0 = not
```

```python
# src/features/build_features.py
def late_threshold(scheduled_minutes):
    """Minutes of arrival delay that count as late: 15, or 10% of the scheduled time if that is less
    (late if the flight reaches either bar), e.g. 6 on a 1-hour flight, 15 from 2.5 hours on."""
    minutes = pd.Series(scheduled_minutes, dtype="float")
    return (config.LATE_SHARE * minutes).clip(upper=config.DELAY_THRESHOLD_MIN)


def add_target(df):
    """Add LateThresholdMin and the outcome LateArrival (missing when there is no arrival)."""
    df = df.copy()
    df["LateThresholdMin"] = late_threshold(df["CRSElapsedTime"]).to_numpy()
    late = (df["ArrDelay"] >= df["LateThresholdMin"]).astype("float")
    df[config.TARGET] = late.where(df["ArrDelay"].notna())
    return df
```

"15 minutes **or** 10%" means the flight is late if it reaches *either* bar. That is the same as saying the bar is the *lower* of the two, which is why the code uses `clip(upper=15)` — take 10% of the scheduled time, but never let the bar exceed 15.

| Scheduled flight time | 10% of it | Bar used | Arrives 12 minutes late: late? |
|---|---|---|---|
| 60 min | 6 | 6 min | Yes |
| 120 min | 12 | 12 min | Yes |
| 149 min | 14.9 | 14.9 min | No |
| 150 min | 15 | 15 min | No |
| 300 min | 30 | 15 min | No |

### 5.2 Why not just use the government's 15 minutes?

BTS's own flag, `ArrDel15`, calls a flight late at 15 minutes regardless of length. It is the industry standard and we started there. The problem is that 15 minutes means very different things on different flights. On a one-hour hop from New York to Boston, 15 minutes is a quarter of the trip, and it can break a connection. On a six-hour transcontinental flight, 15 minutes is noise that the schedule often absorbs. A travel agent's customer feels the first one much more than the second. Our rule holds short flights to a proportional bar and never asks more than BTS's 15 minutes of any flight.

In 2023–2024 the rule calls 23.0% of flights late, against 20.7% under `ArrDel15`. The two rules disagree only on flights under 2.5 hours that arrived between 10% of their scheduled time and 15 minutes late. So we are not inventing a wildly different outcome; we are reclassifying a specific, defensible slice of short flights.

### 5.3 The rules we tried before this one

We think it is more honest to show the path than to present the final rule as if it descended fully formed. The history, from the config comments and our project notes:

- **Before November 11:** plain BTS `ArrDel15`.
- **November 11–18:** 15 minutes, or 7.7% of scheduled time on flights of 3 hours or more. The 7.7% came from researching how "longer flight" thresholds are defined elsewhere. It worked, but the kink at 3 hours was hard to explain to anyone, including us.
- **November 18–23:** a purely proportional family — a percentage of scheduled time, with a floor, and a fixed 45 minutes for flights over 7 hours. We built a search (`src/models/late_rule_search.py`) that tested rules in this family at the same overall late rate as BTS and recommended the one the schedule predicted best within flight-length bands. It pointed at 10% with a 10-minute floor.
- **November 23 onward:** Kobi's rule, the current one — 15 minutes or 10%, whichever bar is lower. It won not because it scored best in a search but because it is the rule we could explain in one sentence to a customer, and because it never contradicts the industry standard on longer flights.

The earlier rules are still in the code as a record: `proportional_threshold()` in `build_features.py`, the whole `late_rule_search.py`, and Kobi's `cross_validate.py`, which compared cross-validation under three late rules. They are not part of the current model. If we were starting over, we would settle this definition in week one and write down the reasoning, because every number in the project — late rates, coefficients, AUC — is downstream of it, and changing it late meant rerunning everything. Twice.

Two final notes. `ArrDelay` is used **only** to build the outcome; it is never a predictor. And if you want to change the rule yourself, Section 14.1 is the recipe, including the test you must update so the change is deliberate.

---

## 6. The predictors, and the columns we banned

### 6.1 Leakage, explained with examples

Data leakage is using information that would not be available when the prediction is actually made. It is the easiest way to build a model that looks brilliant in testing and is useless in real life, and flight data is full of tempting leaks. Consider what we could have used:

- `DepDelay` — how late the flight *departed*. If a flight leaves 40 minutes late, it very often arrives late. A model using departure delay would score beautifully. It would also be worthless to a travel agent booking three weeks ahead, because at booking time nobody knows the departure delay. The flight has not happened yet.
- `WeatherDelay` — the minutes of delay BTS attributes to weather, recorded after landing. Same problem, plus it is literally a piece of the answer.
- `LateAircraftDelay` — minutes lost because the incoming plane was late. Again, recorded after the fact, and again a piece of the answer.
- `ArrDelay` itself, or `ActualElapsedTime`. Using these is not modeling; it is copying.

The rule we applied to every candidate column was one question: **could a travel agent know this at booking time, or at worst the day before departure?** If not, it is banned. The banned list, `config.LEAKAGE_COLUMNS`, has 14 columns:

```python
["DepTime", "DepDelay", "DepDel15", "ArrTime", "ArrDelay", "ActualElapsedTime",
 "Cancelled", "CancellationCode", "Diverted",
 "CarrierDelay", "WeatherDelay", "NASDelay", "SecurityDelay", "LateAircraftDelay"]
```

As Section 4.6 described, `make_model_table` asserts that none of these is present in the model table and crashes if one is. We did not rely on everyone remembering the rule; we made the code enforce it.

One subtlety: `ArrDel15`, the BTS late flag, is **not** on the banned list. It is kept in the model tables as a comparison column so we can report our rule against the standard. It is never passed to a model as a predictor. A reader auditing the code should check that distinction rather than taking our word for it — the predictor list is `config.PREDICTORS`, and `ArrDel15` is not in it.

The weather predictors sit in a gray area, and we want to be straight about it. The weather columns hold the weather that *really happened* on the day. At booking time, weeks ahead, nobody knows that. The day before departure, a forecast is quite good, and our daily observed weather is a reasonable stand-in for a good forecast — but it is a stand-in, and a perfect one. So there are really two models in this paper and two honest numbers: the schedule-only model (2025 AUC 0.639), which is the booking-time tool, and the schedule-plus-weather model (0.675), which is the check-it-the-day-before tool. Anyone quoting 0.675 for a flight booked a month out is overselling our work, and Section 16 says so again.

### 6.2 The 7 schedule predictors

All seven are known when the flight is booked. All are treated as **categories** — in course terms, qualitative variables. Each value gets its own coefficient. This lets the model learn that July is risky and October is not, without forcing a straight line through the months, which would be wrong: delay risk does not increase steadily from January to December, it peaks in summer and around holidays.

| Predictor | Built from | How |
|---|---|---|
| `Reporting_Airline` | BTS | As is; 15 airlines in 2023–2024, 14 in 2025 (9E, Endeavor, drops out) |
| `Origin`, `Dest` | BTS | As is; about 350 airports a year, 362 distinct across the three years |
| `Month` | BTS | 1–12 |
| `DayOfWeek` | BTS | 1 = Monday … 7 = Sunday |
| `DepHour` | `CRSDepTime` (hhmm) | `hhmm // 100`, with 2400 → 0 |
| `FlightLength` | `CRSElapsedTime` (minutes) | Bands: <1h, 1–2h, 2–3h, 3–4h, 4–6h, 6h+ |

Two construction details. First, BTS writes midnight as 2400, not 0000. There are exactly 5 scheduled times of 2400 in the data, and `hhmm_to_hour` maps them to hour 0 with a modulo:

```python
# src/utils.py
def hhmm_to_hour(hhmm):
    """Convert BTS hhmm times (e.g. 1435) to the hour of day (14).
    BTS writes midnight as 2400, which becomes hour 0. Missing values stay missing."""
    hour = pd.Series(hhmm).astype("Int64") // 100
    return (hour % 24).astype("Int8")
```

Second, flight length is banded rather than used as a raw number of minutes, because its relationship with lateness is not a straight line: the late rate is highest on flights under an hour (28%), lower at 1–2 hours (24%), and then roughly flat at 21–23%. Part of that is our late rule, which holds short flights to a lower bar. Bands let the model fit that shape. Each band includes its lower edge, so exactly 120 minutes is "2–3h", not "1–2h":

```python
# src/features/build_features.py
def flight_length(scheduled_minutes):
    """Scheduled flight time band, e.g. 150 minutes -> "2-3h"."""
    edges = config.FLIGHT_LENGTH_BANDS + [np.inf]
    return pd.cut(pd.Series(scheduled_minutes, dtype="float"), edges,
                  labels=config.FLIGHT_LENGTH_LABELS, right=False)
```

### 6.3 Why these seven and not others

The choice was made in `notebooks/03_eda.ipynb`, using 2023–2024 only. That restriction is important: 2025 is the test year, and looking at it while choosing predictors would contaminate the test. Each candidate was ranked by two measures a beginner can understand:

- **Spread:** the late rate of its worst group minus its best group. If a variable's groups all have about the same late rate, it cannot help separate risky flights from safe ones.
- **Cramér's V:** a standard measure of association between two categorical variables, scaled from 0 (no link) to 1 (perfect link). Think of it as the categorical cousin of a correlation coefficient.

The decisions that came out of that notebook:

| Decision | Evidence |
|---|---|
| Add `DepHour` | The strongest single link with being late (Cramér's V 0.17). About 10% of 5 am departures arrive late; about 33% of 8 pm departures do. Delays accumulate through the day as aircraft and crews fall behind, so the last flight of the day inherits everyone else's problems. This one variable does more work than any other in the model. |
| Band flight length | The relationship bends (falling, then flat), so one straight-line term would miss it. |
| Drop `Distance` | It correlates 0.98 with scheduled flight time — nearly the same variable twice. Keeping both makes coefficients unstable and hard to interpret, for no gain. It stays in the tables as an analysis column. |
| Leave out `ArrHour`, `IsWeekend`, holidays | Duplicates of predictors already in (arrival hour is mostly departure hour plus length; weekend is contained in day of week), or too weak to matter. They remain available for dashboard analysis. |

### 6.4 The 6 weather predictors, and the join explained slowly

The daily weather numbers are cut into bands, and each band is a category, for the same reason flight length is banded: the effect of rain is not linear. A trace of drizzle and a thunderstorm are not the same thing scaled up.

```python
# src/config.py
WEATHER_PREDICTORS = ["OriginRain", "OriginSnow", "OriginGusts",
                      "DestRain", "DestSnow", "DestGusts"]
WEATHER_BANDS = {   # column in WEATHER_FILE -> (band edges, labels)
    "Rain":  ("precipitation_mm", [0, 0.1, 2.5, 10, 25],
              ["none", "light", "moderate", "heavy", "very heavy"]),
    "Snow":  ("snowfall_cm",      [0, 0.01, 2],
              ["none", "some", "heavy"]),
    "Gusts": ("wind_gusts_kmh",   [0, 40, 60],
              ["calm", "windy", "very windy"]),
}
```

So a day with 14 mm of precipitation is "heavy" rain; a day with 0.05 mm is "none"; a day with 65 km/h gusts is "very windy." The edges are judgment calls, informed by looking at how late rates moved across the raw values. They are in `config.py`, so a reader who disagrees can change them in one place and rerun.

Now the join, slowly, because this is the step people most often get wrong in projects like this and the step a professor is most likely to probe.

We have two tables. The flight table has one row per flight, with an origin airport, a destination airport, and a flight date. The weather table has one row per airport per day, with that day's rain, snow, and gusts. To attach weather to a flight, we look up two rows in the weather table: the row for (origin airport, flight date) and the row for (destination airport, flight date). In database language that is a left join on two keys, done twice, once for each end of the flight:

```python
# src/features/build_features.py
def add_weather(df, weather=None):
    ...
    for end in ["Origin", "Dest"]:
        keys = pd.DataFrame({"airport": out[end].astype(str).to_numpy(),
                             "FlightDate": dates.to_numpy()})
        joined = keys.merge(bands, on=["airport", "FlightDate"], how="left")
        for kind in kinds:
            out[f"{end}{kind}"] = joined[kind].fillna(
                config.WEATHER_BANDS[kind][2][0]).to_numpy()
    return out
```

A worked example. Take a Delta flight from Atlanta (ATL) to Boston (BOS) on Friday, July 4, 2025, departing 5:30 pm, scheduled for 144 minutes. The join looks up (ATL, 2025-07-04) in the weather table and (BOS, 2025-07-04). Suppose Atlanta had 18 mm of precipitation that day, no snow, and gusts of 45 km/h. Then `OriginRain` is "heavy" (18 falls in [10, 25)), `OriginSnow` is "none", and `OriginGusts` is "windy" (45 falls in [40, 60)). Suppose Boston was dry with gusts of 25 km/h: `DestRain` "none", `DestSnow` "none", `DestGusts` "calm". Those six labels are what the model sees. It never sees the raw millimeters.

Three properties of this join deserve to be stated plainly:

1. **Both ends use the flight's date.** Destination weather is the arrival airport's weather on the departure calendar date, not adjusted for the arrival date or time zone. For a red-eye landing after midnight, that is slightly off. We accepted it because the weather is daily anyway, so the precision we would gain is smaller than the coarseness already in the data.
2. **The weather is daily, not hourly.** A storm at 6 pm counts the same for a 7 am flight as for a 7 pm flight. This is the single biggest weakness of the weather features, and it is why we describe 0.675 as a best case. Hourly weather matched to the scheduled hour is the first improvement we would make with more time.
3. **A missing airport-day counts as a fair day.** If the weather table has no row for that airport and date, the flight gets none/none/calm. We chose this over a separate "unknown" category for a statistical reason: an "unknown" level would apply to exactly the same flights as certain airport dummies, and the regression could not tell the two effects apart, which makes coefficients unstable. With the fair-day fill, the airport's own coefficient absorbs its average conditions. In the final data this is only a fallback — all 362 airports have complete weather — but it mattered while the download was still partial, and it protects the code if a new airport appears.

### 6.5 Candidates we tested and left out

Three kinds of extra term were tested on top of the 13 predictors (the procedure is Section 8.3):

- **Airport busyness** (`ScheduledDepartures`): how many flights were scheduled to leave the same airport in the same hour of the same day. The idea is sound — congestion causes delay — and it is known in advance from the schedule. It did not clear the bar.
- **The route's past late rate** (`Route`, target-encoded): replace each of the 7,548 routes with its historical late rate. Also a reasonable idea. Also did not clear the bar, which surprised us a little; our reading is that origin, destination, airline, and hour already capture most of what the route rate knows.
- **20 interactions** between pairs of schedule predictors, such as `Month:DepHour` (does the evening penalty get worse in July?). None cleared the bar either. Section 8.3 gives the numbers, including the instructive case where an interaction was wildly "significant" and still made next year's predictions worse.

Leaving these out is a result, not an omission. A model with 13 predictors that a student can explain beats a model with 40 that nobody can, especially when the extra 27 buy nothing measurable out of sample.

---

## 7. Logistic regression, explained for a beginner

This section is for the reader who has seen the phrase "logistic regression" and nodded along without being entirely sure. If you already know it cold, skip to Section 7.5.

### 7.1 The problem it solves

We want to predict a yes/no outcome — late or not — and we want a probability, not just a label. Ordinary linear regression is the wrong tool: it can predict probabilities below 0 or above 1, which are meaningless, and it treats the jump from 0.01 to 0.02 the same as the jump from 0.50 to 0.51, which is not how risk behaves.

Logistic regression fixes this in two steps. First, it computes a score, usually written *z*, as a weighted sum of the predictors — exactly like linear regression:

```
z = intercept + (coefficient for this airline) + (coefficient for this origin)
  + (coefficient for this month) + ... one term per predictor
```

Then it squeezes *z* through the sigmoid function to turn it into a probability between 0 and 1:

```
probability = 1 / (1 + e^(-z))
```

The sigmoid has a shape worth picturing. When *z* is very negative, the probability is near 0. When *z* is 0, the probability is exactly 0.5. When *z* is very positive, the probability approaches 1 but never reaches it. In the middle it rises steeply; at the extremes it flattens. That flattening is realistic: piling more and more risk factors onto an already doomed flight does not make it more than certain to be late, and piling safety onto a 6 am flight in October does not make lateness impossible.

A concrete example, using our actual fitted coefficients. Consider the flight from Section 6.4: Delta, Atlanta to Boston, Friday July 4, departing in the 5 pm hour, scheduled 2–3 hours, fair weather at both ends. Each predictor contributes one coefficient (reference levels, explained next, contribute 0):

| Term | Coefficient |
|---|---|
| Intercept | −2.5289 |
| Airline DL (vs. Southwest, the reference) | −0.3999 |
| Origin ATL (the reference origin) | 0 |
| Destination BOS (vs. ATL) | +0.1135 |
| Month July (vs. October) | +0.7649 |
| Friday (vs. Monday) | +0.1543 |
| Departure hour 17 (vs. 6 am) | +1.3017 |
| Length 2–3h (vs. 1–2h) | −0.2382 |
| All six weather predictors fair (the references) | 0 |
| **Sum, z** | **−0.8325** |

Then probability = 1 / (1 + e^0.8325) = **0.3031**. About a 30% chance of arriving late, against a 23% average. The dashboard would label this Medium risk and would not flag it (the flag starts at 0.320; Section 9). Change one thing at a time and you can feel how the model thinks: heavy rain in Atlanta and wind in Boston push the same flight to 0.451, High risk. Moving the departure to 7 am drops it to 0.132, Low. The departure hour term, +1.30, is doing the most work in that sum, which matches what the exploratory analysis said before any model was fit.

### 7.2 Dummy variables and reference categories

Our predictors are mostly categories, and arithmetic needs numbers. The standard solution is dummy variables: for a category like month, create a 0/1 column for each month, where 1 means "this flight is in that month." A July flight has a 1 in the July column and 0 in the other eleven. The coefficient on the July column is then July's contribution to the score.

One category per predictor is always left out. That left-out category is the **reference category**, and every other coefficient is interpreted *relative to it*. This is not optional decoration; if you include every category plus an intercept, the columns are redundant (the month dummies always sum to 1, just like the intercept) and the math has no unique solution. In our implementation the reference is the **most common category** in the fitting data, which gives stable comparisons against a well-populated baseline:

- Airline is compared against Southwest (WN), the largest carrier in the data.
- Origin and destination are compared against Atlanta (ATL), the busiest airport.
- Month is compared against October, the most common month in the fitting sample — and, conveniently, a relatively calm one.
- Departure hour is compared against 6 am.
- Flight length is compared against 1–2 hours.
- Weather is compared against none/calm.

So when we say July's coefficient is +0.7649, we mean: holding everything else equal, a July flight's score is 0.7649 higher than an otherwise identical October flight's. The intercept, −2.5289, is the score for a flight that is at the reference level of *everything* — Southwest, Atlanta to Atlanta (a flight that does not exist, which is fine; the intercept is an anchor, not a real flight), October, Monday, 6 am, 1–2 hours, fair weather. Its probability, 1/(1+e^2.5289) ≈ 0.074, is the model's floor for a typical safe flight, and it lines up with the safest tenth of real flights being late 10.2% of the time.

Two more encoding rules matter. Categories with fewer than 1,000 flights in the fitting data share a single "infrequent" coefficient instead of getting their own. A tiny airport with 200 flights a year does not provide enough evidence to estimate its own effect reliably; its coefficient would mostly be noise, and it could be wildly wrong. Pooling small airports is a bias–variance trade: we accept a slightly wrong shared number to avoid a very wrong individual one. The same pooled coefficient is used for a category that never appeared in training at all — a brand-new airport in 2025 still gets a prediction instead of an error. The 1,000-flight threshold is `MIN_CATEGORY_FLIGHTS` at the top of `src/models/logit.py`.

### 7.3 Odds ratios: reading a coefficient in plain words

Coefficients live on the score scale, which nobody thinks in naturally. Exponentiating a coefficient gives an **odds ratio**, which is easier: it multiplies the *odds* of being late. Odds are probability divided by one-minus-probability, so a 25% probability is odds of 0.25/0.75 = 1/3, or "1 to 3 against."

July's coefficient of +0.7649 exponentiates to about 2.15. In words: an otherwise identical July flight has a little more than twice the *odds* of arriving late as an October flight. Note "odds," not "probability" — doubling the odds of a 10% flight gives about 18%, not 20%. The distinction is small when probabilities are low and grows as they rise, and it is exactly the kind of thing that gets misstated in presentations, so we are careful with it.

Some odds ratios from the final model, all with p < 0.001:

| Predictor (reference) | Level | Odds ratio |
|---|---|---|
| Origin rain (none) | very heavy | 2.13 |
| Origin snow (none) | heavy | 2.72 |
| Origin gusts (calm) | very windy | 1.25 |
| Destination rain (none) | very heavy | 2.07 |

Heavy snow at the departure airport nearly tripling the odds of a late arrival will surprise nobody who has flown out of Chicago in January, and that is reassuring: the model is learning things that are true about the world, in roughly the right sizes. The full table of all 344 coefficients, with standard errors, confidence intervals, and the flight count behind each one, is in `models/final_model_coefficients.csv`.

### 7.4 How the coefficients are actually fit

Fitting means choosing the 344 coefficients that make the observed outcomes most probable under the model. That criterion is called maximum likelihood, and the quantity being maximized, in log form, is the log-likelihood. There is no closed-form solution for logistic regression — you cannot solve for the coefficients with one formula the way you can for linear regression — so the computer searches iteratively. Our implementation uses Newton's method:

```python
beta = np.zeros(X.shape[1])
beta[0] = np.log(y.mean() / (1 - y.mean()))  # start at the intercept-only model
for self.iterations in range(1, max_iter + 1):
    p = expit(X @ beta)
    info = (X.T @ X.multiply((p * (1 - p))[:, None])).toarray()  # information matrix X'WX
    step = np.linalg.solve(info, X.T @ (y - p))
    beta += step
    if np.max(np.abs(step)) < tol:
        break
```

In words: start from a model that predicts the overall late rate for everyone. Compute how wrong the current coefficients are, in a specific weighted sense. Take a step in the direction that reduces the error, sized by the curvature of the likelihood surface. Repeat until the steps get tiny. In practice this converges in 5 or 6 iterations. There is no penalty or regularization — plain maximum likelihood, as in a statistics course — because with 1.37 million training flights and 344 coefficients, we have roughly 4,000 flights per coefficient and overfitting the coefficients themselves is not the binding problem. (Overfitting through *model selection* is a different matter, and Section 8 is largely about defending against it.)

### 7.5 Why we wrote our own regression (`src/models/logit.py`)

A fair question: scikit-learn and statsmodels both fit logistic regression, so why write our own `Logit` class? Two reasons.

**Size.** The design matrix — one row per flight, one column per dummy — would be 1.37 million rows by 345 columns. Stored densely, as ordinary numbers, that is hundreds of millions of entries, almost all of them zeros, because each flight activates exactly one dummy per predictor. Our implementation builds a **sparse** matrix, which stores only the 1s. The one dense object it needs, the information matrix X'WX, is only about 345 × 345, which fits easily. This is what makes fitting on millions of flights possible on a laptop at all.

**Course-style output.** We wanted the output a statistics course teaches: coefficients with standard errors, z-statistics, p-values, 95% confidence intervals, odds ratios with intervals, log-likelihood, the likelihood-ratio test against the intercept-only model, McFadden's R², AIC, and BIC. scikit-learn's logistic regression is built for prediction and does not report standard errors or p-values. statsmodels reports all of it but is not built for sparse matrices at this scale. So we wrote the estimator and then verified it: a test (`test_logit_matches_statsmodels`) fits the same data with statsmodels and checks that coefficients, standard errors, and p-values match. It runs when statsmodels is installed and is skipped otherwise. Writing your own estimator and not checking it against a known implementation would be hubris; checking it is what makes it defensible.

Using it looks like this:

```python
from src.models.logit import Logit

model = Logit(["Reporting_Airline", "Month", "DepHour"]).fit(fit_flights)
model.coefficients()            # one row per coefficient
model.stats()                   # N, log-likelihood, LR test, McFadden R², AIC, BIC
p = model.predict_proba(other)  # probability of LateArrival = 1 for each row
```

`coefficients()` returns one row per term with the coefficient, standard error, z, p-value, confidence interval, odds ratio with its interval, and — importantly — the number of flights and the raw late rate behind each dummy, so a reader can see how much data supports each number. `stats()` returns the model-level measures. For reference, the final model's training statistics: 1,370,865 flights, 344 coefficients, log-likelihood −683,635, likelihood-ratio chi-square 111,340, McFadden R² 0.075. That R² looks small if you are used to linear regression, but McFadden's R² is a different scale; values between 0.05 and 0.10 are normal for individual-level yes/no outcomes where most of the variation is genuinely unpredictable. It does not mean the model explains 7.5% of anything in the linear-regression sense, and we would rather say that here than have it misread in a Q&A.

Two features of `logit.py` exist only to support the extra-term tests in Section 8.3. An interaction written `"A:B"` adds a dummy for each combination of a level of A and a level of B with at least 1,000 fitting flights. And `Route` can enter as a single number — the route's past late rate — learned with scikit-learn's `TargetEncoder`, which is cross-fitted so a flight's own outcome never feeds its own value. That cross-fitting detail matters: encoding a route by a rate that includes the flight being predicted would leak the answer into the predictor.

One failure mode to know: if you fit on a tiny sample, you may get `ValueError: Too few flights to fit... Use a larger sample.` It means even the most common category of some predictor has under 1,000 flights, so the reference category itself gets pooled and the encoder cannot drop it. Use `--sample 0.1` or larger. It never happens at our published sample size.

### 7.6 Why not a fancier model?

Because we tested one and it barely helped. Gradient-boosted trees (scikit-learn's `HistGradientBoostingClassifier`, 300 trees) on the same 13 predictors scored AUC 0.681 on 2024 against the regression's 0.676 — a gain of 0.005. Trees learn curves and interactions automatically, so they are a good probe for "how much signal is the simple model leaving on the table?" The answer is: very little. The limit is the information in the schedule and daily weather, not the flexibility of the method.

Given that, logistic regression wins on every other criterion that matters for this project. Its coefficients can be explained to a customer ("evening departures in July are the risky ones, and here is by how much"). It runs in the browser as a sum of 13 numbers, which is how the website works with no server. It is stable across years in a way tree ensembles often are not. And each of us can derive it on a whiteboard if asked, which, given the presentation format, is not a trivial consideration. If the trees had won by 0.03 AUC we would have had a harder conversation. They won by 0.005, so we did not.

---

## 8. How we chose the model without fooling ourselves

### 8.1 The time split, and why random splitting would be wrong

The most common way to evaluate a model is to shuffle all the data, hold out a random 20%, train on the rest, and test on the held-out part. For flight delays that would be a mistake, and it is worth understanding why, because it is the kind of mistake that produces great-looking numbers.

Flights are not independent of each other. All the flights on a stormy Tuesday in Chicago share that storm. If you split randomly, some of Tuesday's Chicago flights land in training and others in testing, and the model effectively gets to peek at the test day's conditions through its training flights. The test then measures something easier than the real task. In real use, the model predicts *future* flights on days it has never seen, in a year it has never seen.

So we split by time:

```
      2023            2024            2025
   ┌────────┐     ┌────────┐     ┌────────┐
   │  fit   │ ──▶ │ check  │     │        │   Steps 1-3: choose predictors and terms
   └────────┘     └────────┘     │  test  │
   ┌────────────────────────┐    │ (once) │
   │   train (fit + check)  │ ──▶│        │   Step 4: final model, one test
   └────────────────────────┘    └────────┘
```

Candidate models are fit on 2023 and judged on 2024. The winning specification is refit on 2023–2024 together — more data, including the most recent year — and tested once on 2025. "Once" is a discipline, not a figure of speech. Every time you look at the test set and adjust something, the test set becomes part of training, and its numbers stop meaning what you claim they mean. We made our choices on 2024 and let 2025 say whatever it was going to say.

A second discipline: every model choice is judged by **out-of-year AUC on 2024**, never by p-values. With hundreds of thousands of flights, almost every term is statistically significant, including terms that make next year's predictions worse. Section 8.3 has a concrete example where an interaction had a chi-square statistic in the thousands — p effectively zero — and still lowered the 2024 AUC. Significance tells you an effect existed in the fitting data. It does not tell you the effect will be there next year, in the same size, helping you rank flights. Only the held-out year tells you that.

### 8.2 Step 1: models 1–14, one predictor at a time and then all together

`compare_models` in `src/models/run.py` fits 14 models on 2023 and scores each on 2024. Models 1–13 use one predictor each. Model 14 uses all 13. The point of the one-at-a-time models is not that anyone would ship them; it is to see what each predictor contributes on its own, so the combined model is not a black box whose ingredients nobody has examined. It also produces the `alone_vs_combined.csv` table, which puts each odds ratio side by side alone and in the full model. When an effect shrinks a lot in the full model, something else was explaining it. When it grows, something was masking it. Both are worth knowing before presenting coefficients as findings.

The results are in Section 10.2. The short version: departure hour alone reaches AUC 0.618, far ahead of any other single predictor. Origin rain alone reaches 0.567. Airline alone, 0.538. All 13 together reach 0.676 on 2024. No single predictor is the story; the combination is, with departure hour carrying the most weight.

### 8.3 Step 2: testing extra terms, with a bar they had to clear

Each candidate from Section 6.5 — airport busyness, route past late rate, and 20 interactions — was first added to model 14 on its own. Then, best first, each was added to the growing model and kept only if **both** conditions held:

- the likelihood-ratio test against the current model has p < 0.05, **and**
- the 2024 AUC rises by at least `MIN_AUC_GAIN = 0.002`.

```python
if lr_test(current, bigger)["lr_p_value"] < 0.05 and gain >= config.MIN_AUC_GAIN:
    predictors.append(r["candidate"])
```

The 0.002 threshold is a judgment call, and we will defend it as one. It says: an extra term must buy a visible improvement in ranking next year's flights, not just a statistically detectable one, before we accept the extra complexity, the extra explanation burden, and the extra ways it can break. **None of the candidates cleared the bar.** The best, airline × departure hour, added 0.0017 AUC with a chi-square of 2,366 on 166 degrees of freedom. Several interactions had chi-squares in the thousands but *lowered* the 2024 AUC — airline × month had chi-square 2,350 and AUC change −0.0025. Those terms describe 2023's specific calendar: which airline had a bad March, which hub melted down in a particular month. That is real in the fitting data and useless for next year. This is the cleanest illustration in the project of why we judge on a held-out year, and if the professor asks why we did not include interactions, this paragraph is the answer.

The final predictor list is saved in `models/candidate_tests.json`, and the full test results in `models/candidate_tests.csv`, so the decision is auditable rather than anecdotal.

### 8.4 Step 3: the tree comparison

Covered in Section 7.6. Gradient-boosted trees, same predictors, fit on 2023, scored on 2024: AUC 0.681 versus 0.676 for the regression. We kept the regression. The comparison exists so that "maybe a better algorithm would fix this" is a question we answered with an experiment instead of an opinion.

### 8.5 Step 4: the final model and the one 2025 test

`final_test` refits the 13-predictor model on all of 2023–2024 (the 10% sample: 1,370,865 flights) and scores it once on 2025 (687,948 flights), against a baseline that assigns every flight the training late rate. The baseline matters: a model should have to beat "just guess the average," and reporting both numbers keeps us honest about how much the model adds.

It writes `models/model_metrics.json` (training statistics and 2025 scores for model and baseline), `models/final_model_coefficients.csv` (every coefficient with odds ratio and interval), `models/calibration.csv` (2025 flights in tenths by predicted risk: average prediction versus actual late rate), `models/results_by_group.csv` (actual versus predicted and AUC within each airline, month, weekday, hour, and length band — this is where you look for a group the model serves badly), and `models/delay_model.joblib`, the saved model used by `predict.py` and the dashboard. The saved file is a dictionary holding the fitted `Logit`, the high-risk cut-off, and the training info, so the cut-off travels with the model instead of living in somebody's memory.

### 8.6 Cross-validation, two ways

Separately from the year split, `src/models/cross_validation.py` runs 5-fold cross-validation of models 1–14 on 2023–2024: fit on four-fifths of the flights, score on the remaining fifth, rotate so every flight is validated exactly once. We did it two ways, because they answer different questions.

**Random stratified folds** are the textbook version. Flights are shuffled into folds with the same late rate in each. This measures how well the model does on new flights from the same period — but "same period" means training and validation flights share days, storms, and outages, so it is the optimistic number.

**Time folds** split 2023–2024 into five consecutive calendar blocks of about five months, and validate on each block in turn. This is closer to the real task of predicting a future period, and it is the pessimistic, more honest number.

For the full model, random folds give AUC 0.688 ± 0.001 and time folds give 0.670 ± 0.019. Two things to notice. The random-fold number is higher, exactly as the shared-days argument predicts. And the time-fold standard deviation is twenty times larger, because *which* five months you validate on matters enormously — a fold containing a brutal winter is a different test from a fold containing a calm autumn. Anyone reporting only the random-fold number would be flattering the model. Kobi also wrote an independent cross-validation implementation (`src/models/cross_validate.py`, originally built to compare late-rule definitions), and when both were checked on the seven schedule predictors they agreed to the third decimal. Two implementations agreeing is worth more than one implementation being asserted correct.

### 8.7 Which predictors matter: associations and subset search

Two more analyses support the predictor choice. `explore.py` computes Cramér's V between every pair of predictors — the categorical version of a correlation matrix — so we could see redundancy directly. This is where the distance/flight-time duplication (0.98) shows up, and where we confirmed the weather predictors are not secretly proxies for month or airport.

`subset_search.py`, which Ron wrote, fits a model for every combination of eight blocks: the seven schedule predictors plus weather as a single block. That is 2⁸ − 1 = 255 models. It reports the best group of each size and each predictor's average AUC gain across all the groups it appears in — a fair way to credit a predictor that only helps in combination. The leading groups were then **confirmed on a separate 50% sample**, because picking the best of 255 models on one sample and reporting that sample's score would overstate it. The confirmation gave AUC 0.678 against 0.676 for the full model on the 10% sample. In other words, the 10% sample is not distorting the conclusions; it is a memory convenience, not a results convenience. That sentence is the answer to "why did you only use 10% of the data," and we would rather have the experiment than the argument.

### 8.8 With and without weather

`weather_test.py` fits the seven schedule predictors with and without the six weather predictors, on exactly the same flights, so the comparison is clean. On 2024, AUC rose from 0.645 to 0.676, with a likelihood-ratio chi-square of 13,901 on 16 degrees of freedom. On the 2025 test, the schedule-only variant — the same final specification minus the six weather predictors, scored on the same 2025 test set as the full model — scores 0.639, against 0.675 for the full model. One provenance note so nobody hunts for 0.639 in the wrong file: the committed comparison table (`models/weather_test/comparison.csv`, and `reports/tables/table10_weather_comparison.csv` in the report) covers the 2024 comparison only (0.645 rising to 0.676); the 2025 schedule-only figure is reported in the text here and in the report, not in that table. The weather block is worth about 0.03 AUC — real, consistent across both years, and modest. Both halves of that sentence matter. It is not noise, and it is not magic.

---

## 9. Judging the model: AUC, precision, recall, and the cut-off

### 9.1 AUC, in plain words

ROC AUC is our main measure, so it needs a plain definition. **AUC is the probability that a randomly chosen late flight received a higher predicted risk than a randomly chosen on-time flight.** Pick one late flight and one on-time flight from 2025 at random. Our model ranks the late one riskier 67.5% of the time. A coin flip would manage 50%. A perfect model would manage 100%.

Why is this the right measure for a travel agent? Because the agent's task is comparison: given two flights, pick the safer one. AUC measures exactly that ranking ability, across every possible threshold, without committing to one cut-off. A measure like accuracy would be actively misleading here. Since 75.5% of 2025 flights were on time, a "model" that predicts *on time* for every flight is 75.5% accurate and completely useless. Accuracy rewards guessing the majority. AUC does not.

Is 0.675 good? It depends on the problem, and we would rather give the reader anchors than an adjective. It is well above chance. It is in the range typical for predicting individual flight delays from schedule information. And the tree experiment (Section 7.6) shows it is close to what this information supports: a flexible black box got 0.681 on 2024. If someone claims AUC 0.90 on this task from booking-time information, they are almost certainly leaking — using departure delay or delay-cause minutes — and Section 6.1 explains how.

### 9.2 The deciles: what the ranking buys in practice

AUC is abstract. The decile table is not. Sort all 687,948 test flights by predicted risk and split them into ten equal groups. Then look at how many in each group actually arrived late:

| Risk tenth (1 = safest) | Average prediction | Actual late rate |
|---|---|---|
| 1 | 7.1% | 10.2% |
| 2 | 10.9% | 13.1% |
| 3 | 13.8% | 15.2% |
| 4 | 16.5% | 17.8% |
| 5 | 19.4% | 20.4% |
| 6 | 22.4% | 23.1% |
| 7 | 25.8% | 26.5% |
| 8 | 30.0% | 31.0% |
| 9 | 35.7% | 37.1% |
| 10 (riskiest) | 47.4% | 50.6% |

Read the two ends. A customer put on a flight from the safest tenth had about a 1-in-10 chance of a late arrival. A customer put on a flight from the riskiest tenth had about a coin flip. The overall late rate was 24.5%, so choosing from the safest tenth instead of at random cuts the late risk by well more than half, and avoiding the riskiest tenth avoids a doubling. That spread — 10.2% to 50.6% — is the product. It is what the agency is selling when it says "take the morning flight, not the evening one."

The middle columns also show **calibration**: whether flights predicted at 30% are late about 30% of the time. Ours run 0.7 to 3 points low across the tenths — predictions slightly understate the risk. The reason is not a modeling bug. 2025 was a worse year than the training years (24.5% late against 23.0%), so a model calibrated to 2023–2024 underpredicts 2025 across the board. The ranking survived the year change; the level drifted. That is an argument for refitting each year, and it is in the limitations.

Two more scores for completeness, both comparing the model against the guess-the-average baseline on 2025. The Brier score — the average squared gap between predicted probability and the 0/1 outcome, lower is better — is 0.1710 for the model against 0.1851 for the baseline. Log loss is 0.5209 against 0.5573. PR AUC, the area under the precision–recall curve, is 0.409 against a baseline of 0.245 (note the PR baseline is the late rate, not 0.5, which trips people up). All of them say the same thing as AUC: the probabilities themselves, not just the ranking, carry real information.

### 9.3 From a probability to a warning: choosing the cut-off

A probability is the right output for comparing flights. But a dashboard also needs a label, and an agent needs to know when to warn the customer. So we need a cut-off: predicted probability at or above which a flight is flagged **high risk**.

The naive cut-off is 0.5 — flag flights more likely late than not. That would be wrong here. Almost no flight has a predicted probability above 0.5 (even the riskiest tenth averages 47%), so a 0.5 cut-off would flag nearly nothing and warn nobody. The cut-off has to reflect the costs of the two errors, not a symmetry that does not exist.

The two errors:

- **False alarm:** we flag a flight that arrives on time. The agent steered the customer to a worse schedule, or scared them, for nothing. Repeated false alarms destroy trust in the tool.
- **Miss:** we do not flag a flight that arrives late. The customer is annoyed, but delays happen and everyone knows it.

The team voted on December 8 that a false alarm costs more trust than a miss, and chose the cut-off that maximizes **F0.5** on 2024. F0.5 is a combined score of precision and recall that weights precision twice as much as recall. (F1 weights them equally; F2 weights recall twice as much. The number is the dial, and we set it deliberately.) In code:

```python
# src/models/run.py
def best_fbeta_threshold(y, p, beta=None):
    beta = config.THRESHOLD_BETA if beta is None else beta          # 0.5
    precision, recall, thresholds = precision_recall_curve(y, p)
    score = (1 + beta ** 2) * precision * recall / np.clip(
        beta ** 2 * precision + recall, 1e-12, None)
    return float(thresholds[int(np.nanargmax(score[:-1]))])
```

The cut-off is chosen on 2024 and applied unchanged to 2025. Choosing it on 2025 would be tuning on the test set. The result is **0.320** (0.3196 at full precision). Here is the trade-off at several candidate rules, all chosen on 2024 and evaluated on 2025, from `src/models/confusion.py`:

| Rule (chosen on 2024) | Cut-off | 2025: flagged | Precision | Recall |
|---|---|---|---|---|
| **Best F0.5 (the team's choice)** | **0.320** | **21%** | **43.4%** | **37.1%** |
| Best F1 | 0.226 | 44% | 35.1% | 63.4% |
| Riskiest 10% | 0.394 | 10% | 50.4% | 20.9% |
| Riskiest 30% | 0.273 | 31% | 39.2% | 49.6% |

Definitions, because these two words get swapped constantly. **Precision** is: of the flights we flagged, what share were actually late? **Recall** is: of the flights that were actually late, what share did we flag? At our cut-off, we flag 21% of flights; 43.4% of those flagged flights were late (against a 24.5% base rate, so a flagged flight was about 1.8 times as likely as average to be late); and we catch 37.1% of all late flights. The raw counts on the 2025 sample: 62,510 true positives, 81,636 false positives, 105,972 false negatives, 437,830 true negatives.

Is that good? It is the honest shape of this problem. We cannot flag most late flights without flagging an enormous number of on-time ones — the F1 row shows the cost: catching 63% of late flights means warning about 44% of all flights, at which point the warning means nothing. A tool that cries wolf on nearly half of all bookings will be ignored within a month. We chose the point where the warning still means something. A different agency with different costs could choose a different row of that table, and the code makes that a one-line change (`THRESHOLD_BETA` in `config.py`; Section 14.5). What would not be defensible is choosing the cut-off on the test year, or not being able to say why it is where it is.

The dashboard's three risk labels are tied to the same cut-off, by team decision on December 14, so that a "High" label and a late warning always agree:

```python
RISK_LABELS = [(0.15, "Low"), (0.3196, "Medium"), (1.01, "High")]
```

Below 0.15 is Low, 0.15 to 0.3196 is Medium, and at or above the cut-off is High. The 0.3196 is typed in by hand in `src/models/predict.py`, which is a small wart; a test fails if it no longer matches the cut-off saved in the model, which forces whoever reruns the model to update it. We would rather have a test catch it than a customer.

---

## 10. Results you should get

These are the published numbers, from the 10% sample and the committed weather file covering all 362 airports. A rebuild with the same data and the commands in Section 3 should match to within about ±0.002 AUC. Larger differences mean something is different: a changed weather file, a run on every flight, or a different late rule. Section 15 tells you how to check each.

### 10.1 The data

| | 2023 | 2024 | 2025 |
|---|---|---|---|
| Scheduled flights | 6,847,899 | 7,079,061 | 7,001,619 |
| With an arrival result | 6,743,403 | 6,965,247 | 6,879,484 |
| Late (team rule) | 22.9% | 23.0% | 24.4% |
| Late (BTS 15 minutes) | 20.6% | 20.8% | 22.3% |
| Cancelled | 87,943 | 96,315 | 102,876 |
| Diverted | 16,552 | 17,499 | 19,258 |

Total scheduled: 20,928,579. The 10% sample gives: fit (2023) 674,290 flights; check (2024) 696,575; train (2023–2024) 1,370,865; test (2025) 687,948. Note that 2025 was a worse year for delays by either definition, which is why the calibration in Section 9.2 runs low. A model is not responsible for the year getting worse; it is responsible for ranking within the year, and it did.

### 10.2 Models 1–14 (fit on 2023, scored on 2024)

| Model | Predictor | Coefficients | McFadden R² | AUC 2024 |
|---|---|---|---|---|
| 1 | Airline | 14 | 0.011 | 0.538 |
| 2 | Origin | 99 | 0.006 | 0.533 |
| 3 | Destination | 99 | 0.005 | 0.527 |
| 4 | Month | 11 | 0.012 | 0.551 |
| 5 | Day of week | 6 | 0.002 | 0.532 |
| 6 | Departure hour | 20 | 0.027 | **0.618** |
| 7 | Flight length | 5 | 0.001 | 0.520 |
| 8 | Origin rain | 4 | 0.012 | 0.567 |
| 9 | Origin snow | 2 | 0.003 | 0.512 |
| 10 | Origin gusts | 2 | 0.002 | 0.524 |
| 11 | Destination rain | 4 | 0.010 | 0.562 |
| 12 | Destination snow | 2 | 0.001 | 0.506 |
| 13 | Destination gusts | 2 | 0.003 | 0.528 |
| **14** | **All 13** | **270** | **0.078** | **0.676** |

Baseline AUC is 0.500 and baseline Brier score is 0.1773; model 14's Brier score is 0.1644.

A note on coefficient counts, because two numbers appear in this paper and a careful reader will ask. Model 14, fit on 2023 alone, has 270 coefficients. The final model, refit on 2023–2024, has 344. The difference is the infrequent-category pooling: with two years of data, more small airports clear the 1,000-flight threshold and earn their own coefficient instead of sharing the pooled one. Same specification, more evidence, more individually estimated airports. Both numbers are correct for the fit they describe.

Also worth noticing in the table: origin and destination each spend about 99 coefficients to buy AUC 0.533 and 0.527 alone, while departure hour spends 20 coefficients to buy 0.618. Airport identity matters, but mostly in combination with everything else. And destination snow alone is 0.506, barely above chance — snow at the arrival airport is rare and often means the flight never left, in which case it is cancelled and out of the model entirely. The combined model still keeps it, because in combination it contributes and the extra-term procedure, not intuition, is our rule for dropping things.

### 10.3 Cross-validation (2023–2024)

| | Random folds: AUC mean ± sd | Time folds: AUC mean ± sd |
|---|---|---|
| Best single predictor (departure hour) | 0.616 ± 0.001 | 0.614 ± 0.024 |
| All 13 (model 14) | **0.688 ± 0.001** | 0.670 ± 0.019 |

Section 8.6 explains why the time-fold number is lower and much more variable, and why it is the one closer to the real task.

### 10.4 Final model on 2025

| | Model | Baseline |
|---|---|---|
| ROC AUC | 0.675 | 0.500 |
| PR AUC | 0.409 | 0.245 |
| Brier score | 0.1710 | 0.1851 |
| Log loss | 0.5209 | 0.5573 |
| At cut-off 0.320: precision / recall / flagged | 0.434 / 0.371 / 21.0% | — |

Schedule-only, for the booking-time use case: AUC 0.639 on the same 2025 test set (the committed weather-comparison table covers 2024 only; Section 8.8). With weather on 2024 the comparison was 0.645 rising to 0.676. Calibration by tenth is the table in Section 9.2, and the underlying file is `models/calibration.csv`.

### 10.5 What we found, in words

For a reader who wants the findings without the machinery, these are the patterns the data supports, in roughly descending order of strength:

- **Time of day dominates.** Early-morning departures are late about 10% of the time; evening departures about 33%. Delays accumulate through the day. If an agent can move a customer from an evening flight to a morning flight, that is the single most effective change available, and it requires no model to justify — the model just quantifies it.
- **Weather at both ends matters, departure slightly more.** Very heavy rain at the origin roughly doubles the odds of a late arrival (odds ratio 2.13); heavy origin snow nearly triples them (2.72). Destination rain is similar (2.07). Wind gusts matter less (1.25 for very windy at origin).
- **Season matters.** Summer months and the holiday period are riskier; October is among the calmest, which is part of why it makes a sensible reference month.
- **Airline and airport matter, but less than people expect.** Alone, airline gives AUC 0.538 and origin 0.533. The differences are real, but a good airline at 8 pm in July is still a risky flight, and a mediocre airline at 6 am in October is still a safe one.
- **Short hops are late most often.** Flights under an hour are late 28% of the time, against 21–23% for flights of two hours or more, mostly because our rule counts a 6-minute delay on a 1-hour flight.

The delay-cause analysis (notebook 04, summarized in Section 12.4) adds the operational picture: among flights arriving 15 or more minutes late, the largest share of delay minutes comes from late-arriving aircraft — delay propagating through the network — followed by carrier-caused delay, with weather and National Air System shares varying strongly by hour and month. That is consistent with everything above. The system falls behind during the day and the delay is carried from flight to flight, which is precisely why departure hour predicts so well and why a booking-time model has a ceiling.

---

## 11. Scoring one flight

### 11.1 In Python (`src/models/predict.py`)

```python
from src.models.predict import FAIR_WEATHER, predict_one

predict_one("DL", "ATL", "BOS", "2025-07-04", dep_time=1730, crs_elapsed_time=144, weather=FAIR_WEATHER)
```

```
{'delay_probability': 0.3031, 'risk_label': 'Medium', 'flagged_late': False,
 'average_late_rate': 0.2300, 'rarely_seen_in_training': {}, 'typical_weather_days': 0}
```

The arguments: `airline`, `origin`, and `dest` are BTS codes, and case and spaces do not matter. `flight_date` is any date text pandas can read; month and weekday are derived from it. `dep_time` is the scheduled departure in hhmm form, so 1730 is 5:30 pm, and it is validated as a real time — passing 2599 raises an error instead of silently scoring nonsense. `crs_elapsed_time` is scheduled gate-to-gate minutes and must be positive. `weather` is optional, for example `{"OriginRain": "heavy", "DestGusts": "windy"}`. Weather not given is the **typical weather for that route and month**: the chance is averaged over every past day of that month (2023–2025) with that day's real weather at both airports, and `typical_weather_days` says how many days were averaged. We first defaulted to a fair day, but that made booking-time chances too low: on 2025 flights the fair-day average was 17% against 24% actually late, and only 5.8% of flights were flagged. With the typical weather the average is 23% and about 20% are flagged, close to the 21% of the test results. Without the `weather` argument the example flight above scores 0.421 (High, flagged), because July afternoons in Atlanta often bring storms.

The same flight with heavy rain at Atlanta and wind in Boston (the rest fair) scores 0.451, High, flagged. Leaving at 7:00 am instead, on a fair day, scores 0.132, Low. Those three numbers — 0.303, 0.451, 0.132 — are a good sanity check for any rebuild: if your fitted model reproduces them, your pipeline matches ours.

`rarely_seen_in_training` lists any airline or airport that was scored with the pooled infrequent coefficient. For such a flight the prediction leans on the other predictors, and the honest thing is to say so rather than present the number with the same confidence as an Atlanta departure.

### 11.2 By hand

Section 7.1 already did this arithmetic: add the intercept and one coefficient per predictor (0 for reference levels), then apply 1 / (1 + e^(−z)). For the example flight the sum is −0.8325 and the probability is 0.3031, matching `predict_one` exactly. We belabor this because it is the property that makes the whole delivery work. The website does the same sum in JavaScript, in the customer's browser, with no server, no API, and no database. A logistic regression is, at prediction time, a lookup table and an addition. That is a genuine engineering advantage over a tree ensemble, which would need the full forest shipped to the browser or a server to score on, and it is part of why we kept the regression.

---

## 12. The dashboard and the notebooks

### 12.1 The website (`website/`)

The live dashboard is a static React and TypeScript site, built with Vite, with two pages. It has **no server and no database**. A build script converts the project's committed CSV tables into small JSON files, and the browser loads those.

- **Check a flight** (the home page, `/`): the model's chance that one planned flight arrives late, a safer departure hour, the other airlines on the route (each at its departure closest to the customer's), and the route's context: its past late rate, its worst months, its cancellation rate, and a warning when either airport is late clearly more often than average.
- **Travel tips** (`/tips`): the three patterns that hold on every route: late share by departure hour, by airline, and cancellations by month.

Until Dec 21 the site had five pages (Routes, Airports, Time of day, Delay reasons, Delay risk) with year and airline filters. The professor asked us to keep only what helps the customer, so the model became the home page, the useful parts of the other four pages were folded into it or into Travel tips, and the rest (rankings, the airport map, the route table, the heatmap and the delay-cause breakdowns) was removed; the analysis itself is in the notebooks and the report. Old links to `/risk` still open the home page.

To run it locally (Node.js 22 or newer):

```
cd website
npm install      # first time only
npm run dev      # http://localhost:5173
npm run build    # production files in website/dist/
```

Both `npm run dev` and `npm run build` first run `scripts/build-data.mjs`. It reads the dashboard count tables in `reports/tables/dashboard/` (built by `python -m src.analysis.dashboard_tables`), airport names and cities from `data/reference/airports.csv`, the model from `models/final_model_coefficients.csv` and `models/model_metrics.json`, and — as mentioned in Section 2.6 — it parses the late rule, flight-length bands, minimum group size, and risk labels directly out of the Python source, so the site cannot drift from the model. It writes JSON into `website/public/data/`, which is not committed because it is rebuilt every time.

One design decision is worth explaining because it looks like an oversight and is not. The dashboard tables store **counts, not rates** — scheduled, cancelled, completed, late — because rates cannot be added up across years, airlines or hours. If a page shows "average of the monthly late rates," months with few flights count as much as months with many, and the number is wrong. Counts can always be summed over whatever a page needs, and divided at the end. Every rate on the site is computed that way, in the browser, from counts. The minimum group size (1,000 flights, from `src/analysis/metrics.py`) keeps tiny airlines and airports out of the airline ranking and the airport warnings, where a handful of flights would produce absurd 0% or 60% late rates.

Check a flight scores a flight with the same sum as Section 11.2:

```ts
// website/src/data.ts
export function chanceLate(model: Model, f: Flight): number {
  let z = model.intercept;
  ...
    z += t.levels[value] ?? t.infrequent ?? 0;   // reference level = 0; unseen level = "infrequent"
  ...
  return 1 / (1 + Math.exp(-z));
}
```

**Deployment.** The site is hosted on Vercel, with the project root directory set to `website`. Every push to `main` redeploys it automatically. So after rerunning the models and pushing `models/` and `reports/tables/`, the live site picks up the new numbers on its own. The flip side: pushing broken tables breaks the live site, which is an argument for running the tests and a local build first (Section 14.7).

### 12.2 The old calculator link (`docs/index.html`)

Before the website existed, `docs/index.html` was a one-page calculator, Kobi's design, with the model embedded in it. The website replaced it. The file is now only a redirect, so the old GitHub Pages link still brings people to the live dashboard. It holds no model and never needs refreshing.

### 12.3 The Streamlit prototype (removed)

The first dashboard was a five-page Streamlit app, built before the website existed. The website replaced it, and its code was removed so that the repository describes only the system we ship; it is still in the Git history (last in commit `b3c9133`). The website's Check a flight page follows the prototype's rules for a safer hour and a better airline. New work goes in `website/`.

### 12.4 The notebooks

Notebooks are committed with their outputs, so they can be read on GitHub without running anything. Open them from the repository root and use Restart & Run All, so relative paths resolve.

| Notebook | What it shows | Owner |
|---|---|---|
| `notebooks/02_cleaning.ipynb` | Cleaning rules with before-and-after counts and sanity checks. Executed Dec 16 (19 cells, all assertions pass). The same counts are in `docs/data_validation_report.md` (whose committed copy is the October 28, pre-weather version; see Section 4.4). | Kobi |
| `notebooks/03_eda.ipynb` | Late rates by every candidate predictor, hour-by-weekday patterns, worst routes and airports, distance versus flight time, and the evidence table behind the predictor decisions in Section 6.3. Uses 2023–2024 only. | Noach, Ron |
| `notebooks/04_delay_causes.ipynb` | Which delay causes airlines control, cause mix overall and by hour, airline, airport, and month, plus cancellations. Remember the caveat: cause minutes exist only for flights 15 or more minutes late, so shares describe those flights. | Ron |
| `notebooks/06_modeling.ipynb` | The group modeling notebook: every model and test in Section 8, with charts. This is the notebook to open if you want to see the modeling happen rather than read about it. | Whole team |

---

## 13. Tests

```
pytest                       # everything, about a minute
pytest tests/test_models.py  # one file
pytest -k late_threshold     # tests whose name matches
```

`pytest.ini` sets `pythonpath = .` so tests import `src` directly. The fixtures in `tests/conftest.py` are small made-up flight tables — no real data needed — built to include the edge cases that actually occur: a 2400 midnight time, a cancelled flight, a diverted flight, an exact duplicate.

| File | Tests | What it protects |
|---|---|---|
| `test_clean.py` | 4 | Dates, duplicates, status labels, cancellation reasons |
| `test_features.py` | 9 | Generated predictors, flight-length bands, the leakage guard, the time split, busyness counted before cancellations are removed, older clean files |
| `test_models.py` | 34 | The late rule at its edges (scheduled times [60, 120, 149, 150, 300, 600] minutes give bars [6, 12, 14.9, 15, 15, 15]); `Logit` against statsmodels; reference categories; unseen airports; interactions; target encoding; models 1–14, extra-term selection, trees, and the final test on made-up data; `predict_one` with and without weather and its input checks; cross-validation folds (each flight validated once, stratified, in time order); the High risk label matching the saved cut-off |
| `test_metrics.py` | 5 | Late-rate summaries and the 1,000-flight minimum group size |
| `test_delay_causes.py` | 8 | Delay-cause shares and cancellations |
| `test_subset_search.py` | 2 | Subset search and predictor contributions |
| `test_confusion.py` | 4 | Confusion-matrix counts and cut-offs |
| `test_dashboard_tables.py` | 6 | Dashboard count tables |

That is 72 tests, all passing with everything in `requirements.txt` installed; without `statsmodels`, the one test that compares against it is skipped (checked Dec 23; earlier documents quote higher counts from when the Streamlit prototype and its 6 tests were still in the repository). The tests are not decoration. Several of them pin decisions: if you change the late rule in `config.py`, `test_late_threshold` fails until you update the expected bars, which forces the change to be deliberate and visible in the diff. The rule we followed, and recommend: run `pytest` before pushing any change in `src/`, and when a test fails because you changed a rule on purpose, update the test in the same commit and say so in the message.

---

## 14. Recipes: how to change things safely

Each recipe lists every file to touch, in order. After any of them: run `pytest`, and commit the regenerated `models/`, `reports/`, and notebooks so GitHub and the website show the new results. A change that lives only on your laptop is a change nobody else can check.

### 14.1 Change the definition of "late"

1. Edit `DELAY_THRESHOLD_MIN` and/or `LATE_SHARE` in `src/config.py`. For a different *shape* of rule, edit `late_threshold()` in `src/features/build_features.py`.
2. Update `test_late_threshold` in `tests/test_models.py` to the new expected bars, and run `pytest`. The failing test is the point: it makes you state the new rule explicitly.
3. Rebuild the outcome and everything downstream:
   ```
   python -m src.features.build_features
   python -m src.analysis.dashboard_tables
   ```
   then all of Section 3.2.
4. Update the rule's wording in the README, `docs/03_methodology.md`, `docs/02_data_dictionary.md`, and the first markdown cell of notebooks 03 and 06. The website reads the rule from `config.py` by itself, and Check a flight warns if the saved model was trained under a different rule than the site is displaying. That warning exists because we changed the rule three times and got tired of wondering which numbers were current.

### 14.2 Add or remove a predictor

1. If it is a new column, build it in `add_predictors()` (from the schedule) or in `make_model_table()` in `src/features/build_features.py`. First ask the leakage question from Section 6.1: is it known before the flight? If not, it belongs in `LEAKAGE_COLUMNS`, not in the model.
2. Add or remove it in `CATEGORICAL_PREDICTORS` in `src/config.py`. For a numeric predictor, add it to `NUMERIC_PREDICTORS` and give it a unit in `NUMERIC_UNITS` in `src/models/logit.py` — for example `(10.0, "per 10 departures")` — so its coefficient is reported per meaningful increment instead of per single unit.
3. Rebuild the model tables and rerun Section 3.2. The model numbers (1–14) shift automatically because they are generated from `config.PREDICTORS`.
4. The website takes its predictors from the coefficient table, but a *new* predictor also needs an input control: `website/src/pages/CheckFlightPage.tsx` and `predictors()` in `website/src/data.ts`, plus `model_input()` in `src/models/predict.py`. Forgetting this step gives you a model the website cannot actually score, which fails loudly at build time rather than silently, by design.

### 14.3 Add a new year of data (for example 2026)

1. Add the year to `YEARS` in `src/config.py` and decide the new split — for example `TRAIN_YEARS = [2024, 2025]` and `TEST_YEARS = [2026]`. Note that `run.py` fits on `TRAIN_YEARS[0]` and checks on `TRAIN_YEARS[-1]`, so the split semantics follow the list.
2. Run Section 3.1. `download_bts` fetches only the new months.
3. Extend the weather. `src/data/weather.py` downloads for airports *not yet in the file*, over the range `YEARS[0]` to `YEARS[-1]`. So to add a year for existing airports, move `data/reference/weather_daily.csv` aside (or filter it) and download again, which takes several days at the free limit. Plan for this; it is the long pole in any refresh.
4. Update `JAN_2025_DICTIONARY` in `src/data/validate.py` if you want the dictionary cross-check to cover a month of the new year.
5. Rerun Section 3.2 and the dashboard tables, then check calibration. If the new year is calmer or worse than the training years, the level will drift as it did in 2025, and refitting is the fix.

### 14.4 Download the weather again

```
python -m src.data.weather --top 400
```

The script only adds airports not already in `data/reference/weather_daily.csv`. For a fresh copy, move the file away first. Run it once a day until it stops adding airports — about 128 a day at the free limit, so all 362 take roughly three days. Then rebuild the model tables and rerun Section 3.2. Note that Open-Meteo's archive is a reanalysis that is occasionally revised, so a fresh copy can move results slightly. That is another reason the exact file we used is committed: our numbers are reproducible against *that* file, not against whatever the archive serves next year.

### 14.5 Change the high-risk cut-off rule

Set `THRESHOLD_BETA` in `src/config.py`: 0.5 weights precision first (current), 1 is F1, 2 weights recall first. Rerun `python -m src.models.run --sample 0.1` and `python -m src.models.confusion --sample 0.1`. Then set the Medium limit in `RISK_LABELS` in `src/models/predict.py` to the new cut-off (`models/model_metrics.json`, under `test.model.threshold`, rounded to four decimals). `pytest` fails until you do, on purpose. To flag a fixed share of flights instead — say the riskiest 20% — replace the `best_fbeta_threshold` call in `candidate_tests()` in `run.py` with `float(np.quantile(p_final, 0.8))`, and be ready to explain why a fixed share is the right policy.

### 14.6 Run on every flight instead of the 10% sample

Leave out `--sample`. You need 16 GB of memory or more; a fit on every 2023–2024 flight with 13 predictors needs more than 8 GB, and on a 6 GB machine the clean and validate steps can be killed outright by the operating system. Keep `subset_search` at `--confirm-sample 0.5` unless you have 32 GB. Expect AUCs within about 0.003 of the sample's. If your full-data number differs from ours by more than that, something else changed.

### 14.7 Update the website after a rerun

Commit and push `models/` and `reports/tables/`. Vercel rebuilds from `main` automatically. To check locally first: `cd website`, `npm run build`, then `npm run preview`.

---

## 15. Troubleshooting

The failures below are ones we actually hit, in roughly the order a new reader will hit them.

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'pandas'` (or `sklearn`, `scipy`) | The virtual environment is not active. Usually a new terminal window. | Activate it (Section 2.3). The prompt must show `(.venv)`. Do not reinstall packages. |
| `Missing file: data/processed/model_train.parquet` | The model tables are not built on this computer. The data is not in Git. | Run Section 3.1. |
| `The model tables have no ['OriginRain', ...]: rebuild them` | The model tables predate the weather predictors. | `python -m src.features.build_features` |
| `ValueError: Too few flights to fit ... Use a larger sample.` | The sample is so small that a reference category has under 1,000 flights. | Use `--sample 0.1` or larger. |
| `MemoryError`, the process is killed, or the computer freezes during `clean`, `validate`, `run`, `subset_search`, or `confusion` | A full-data run on a machine without the memory for it. On a 6 GB machine even the data steps can be killed by the OS. | Add `--sample 0.1` to model steps; use `--confirm-sample 0.5` for subset search. For data steps, close other applications, and know that only `load` works month by month: `clean` and `validate` read every flight at once and need 16 GB. |
| `InconsistentVersionWarning: Trying to unpickle estimator OneHotEncoder from version 1.9.1` | Your scikit-learn differs from the one that saved `delay_model.joblib`. | Usually harmless; we checked predictions match. To silence it, `pip install scikit-learn==1.9.1`, or refit with `python -m src.models.run --sample 0.1`. |
| Weather download prints `rate limited` and stalls | The free Open-Meteo limit (Section 4.5). | Leave it running, or stop and rerun tomorrow. It resumes where it stopped and never re-downloads an airport. |
| `RuntimeError: Could not download 2025-07` | The BTS server timed out three times. | Run `download_bts` again; finished months are skipped. |
| `... has different columns from the first month` | BTS changed its file layout. | Compare the headers. Update `config.KEEP_COLUMNS` and `DTYPES` in `load.py`, and think about whether the change affects any definition you rely on. |
| Your AUC differs from Section 10 by more than 0.002 | A different weather file, a run on every flight, a different late rule, or different raw data. | `git diff data/reference/weather_daily.csv src/config.py`; compare `download_log.csv` checksums with a teammate's; confirm you passed `--sample 0.1`. |
| A notebook chart fails on "(all infrequent)" | That pooled level has no single value to plot. | The notebooks already skip it. If you add a chart, skip levels containing "infrequent". |
| `git push` rejected (`fetch first`) | A teammate pushed first. | `git pull --rebase`, then `git push`. On a notebook conflict during the rebase, `git checkout --theirs <notebook>` keeps *your* version (during a rebase "theirs" is your commit — counterintuitive, but true), then `git add` it and `git -c core.editor=true rebase --continue`. |
| Website: `npm run dev` fails with `quoted fields are not supported` | A dashboard CSV contains a quoted field, such as a city name with a comma. | Remove the comma at the source, or extend the small `csv()` reader in `website/scripts/build-data.mjs`. |
| The live website shows old numbers | The new outputs were not pushed, or the Vercel build failed. | Push `models/` and `reports/tables/`; check the Vercel build log. |

---

## 16. Limitations, honestly

We would rather state these ourselves than have them discovered. They are also, not coincidentally, the answers to the hardest questions we expect.

**Modeling limitations.**

1. **The weather is observed, not forecast.** The 0.675 AUC assumes a perfect forecast of the day's weather, which is a fair stand-in for a check a day or two before departure and a fantasy at booking time. For booking weeks ahead, the honest number is the schedule-only AUC, 0.639 on 2025. Any use of this model should say which of the two situations it is in.
2. **The weather is coarse.** One value per airport per day — daily precipitation total, daily snowfall, the day's strongest gust — from a reanalysis grid cell, not the airport's own hourly observations. A 6 pm thunderstorm counts against a 7 am flight. Hourly weather matched to the scheduled hour is the first improvement we would make.
3. **A schedule cannot see most causes of delay.** Late incoming aircraft, crew problems, air-traffic restrictions, and the day's knock-on effects are not known in advance. The delay-cause data underlines this: among flights 15 or more minutes late, about 40.2% of delay minutes come from the late-arriving aircraft and 35.4% from the carrier itself — three quarters of delay minutes originate inside the airline system, much of it propagating from earlier flights. The tree model's small gain (+0.005 AUC) shows a more flexible method does not change this. The information is not there.
4. **The probabilities drift with the year's delay level.** 2025 was worse than 2023–2024, so predictions ran 0.7 to 3 points low. Ranking held up; calibration drifted. Refit each year, and do not present the probabilities as timeless.
5. **Small airports share one coefficient.** Airports with fewer than 1,000 fitting flights are pooled, so their individual risk is not estimated. For a customer flying out of a small airport, the prediction leans on airline, month, hour, and weather. `predict_one` says when this happens; the website should be read with it in mind.
6. **Cancellations are not predicted.** The model predicts late arrival among flights that arrive. A cancelled flight is arguably the worst outcome for a customer, and weather — which is only 5.6% of delay minutes — accounts for 55.1% of cancellations. A complete product would model cancellation risk separately. We report cancellation rates on the dashboard but do not predict them, and that is a real gap relative to the business question.
7. **Delay-cause shares describe late flights only.** Cause minutes exist only for flights arriving 15 or more minutes late, so every cause statement is conditional on that. We try to say so each time; a reader quoting us should too.
8. **The 10% sample.** Published numbers come from a tenth of the flights. We confirmed the leading models on a 50% sample (AUC 0.678 versus 0.676) and the sample is seeded and identical across runs, but a full-data fit remains the cleaner thing to publish, memory permitting.

**Code and housekeeping issues, open as of this writing.**

| Issue | Where | What to do |
|---|---|---|
| `clean` and `validate` load all 20.9 million flights at once and need 16 GB of memory | `src/data/clean.py`, `src/data/validate.py` | Process month by month, as Kobi's fresh-clone test did (identical results). |
| Dashboard count tables are not rebuilt by the pipeline script | `src/analysis/dashboard_tables.py` | Run it by hand after a late-rule change, or add it to the pipeline. |
| The validation report is dated October 28 and uses the old late definition | `docs/data_validation_report.md` | Rerun `python -m src.data.validate`. |
| The cleaning notebook was a template until Dec 16 | `notebooks/02_cleaning.ipynb` | Done: executed Dec 16, 19 cells, assertions pass. |
| Earlier late rules remain in the code | `late_rule_search.py`, `proportional_threshold()`, `cross_validate.py` | Kept on purpose as a record; not used by the current model. |
| The Medium/High boundary in `RISK_LABELS` is typed by hand | `src/models/predict.py` | A test guards it; reading it from the saved model would be cleaner. |

**What we would do differently.** Settle the late definition in week one. Add weather earlier, hourly, instead of daily in the final fortnight. Pin package versions from the start. Model cancellations alongside delays. And keep the validation report regenerated at each milestone, because a stale report that looks current is worse than no report.

---

## 17. FAQ: questions we expect, with answers

**Why is AUC only 0.675? Is that good?**
It means the model ranks a randomly chosen late flight above a randomly chosen on-time flight 67.5% of the time, against 50% for chance. For booking-time information it is a respectable result, and we know it is close to the ceiling for this information because gradient-boosted trees on the same predictors got 0.681 on 2024. The practical meaning is in the deciles: safest tenth 10.2% late, riskiest tenth 50.6% late. A much higher AUC on this task would make us suspect leakage.

**Is the weather cheating?**
It depends on when you use the model, and we report both numbers so nobody has to guess. The weather columns are the weather that actually happened that day. Used the day before departure, they stand in for a good forecast, and AUC 0.675 is the right number. Used at booking, weeks ahead, they are not available, and the schedule-only AUC of 0.639 is the right number. What would be cheating is quoting 0.675 for the booking case. We do not.

**Why not just use the FAA/BTS 15-minute definition of late?**
Because 15 minutes is a quarter of a one-hour flight and a rounding error on a six-hour flight, and our user is a customer who feels that difference. Our rule — 15 minutes or 10% of scheduled time, whichever bar is lower — reclassifies only short flights arriving between 10% of their time and 15 minutes late. It moves the late rate from 20.7% to 23.0% in the training years. Section 5.3 gives the full history, including the definitions we tried and dropped.

**Why logistic regression and not a neural network / random forest / XGBoost?**
We tested gradient-boosted trees: +0.005 AUC on 2024. In exchange for that, we would lose coefficients we can explain to a customer, the ability to score in the browser with 13 additions and no server, and the ability of every team member to derive the model if asked. The bottleneck is the information in the schedule, not the algorithm. If a future version adds hourly weather and same-day operational data, the calculus may change.

**Why is the cut-off 0.32 and not 0.5?**
Because almost no flight has a predicted probability above 0.5 — even the riskiest tenth averages 47% — so a 0.5 cut-off would flag nearly nothing. The cut-off was chosen on 2024 to maximize F0.5, which weights precision twice as much as recall, because the team judged a false alarm more damaging to trust than a miss. At 0.320 we flag 21% of flights, 43.4% of flagged flights are late, and we catch 37.1% of late flights. Section 9.3 shows the alternatives we rejected and their costs.

**Why split by year instead of randomly?**
Because the model will be used on future flights. A random split lets training and test flights share the same stormy days, which flatters the model. Fitting on 2023, choosing on 2024, and testing once on 2025 mimics real use. Our cross-validation makes the same point numerically: random folds give 0.688, time folds give 0.670.

**Why only 10% of the data?**
Memory. A full fit with 13 predictors needs more than 8 GB, and on smaller machines the data steps themselves get killed. The sample is seeded (`random_state = 42`) so every run uses the same flights, and we confirmed the leading models on a separate 50% sample: AUC 0.678 versus 0.676. The sample is a hardware convenience, not a results convenience, and we have the experiment to show it.

**What happens with an airport or airline the model never saw?**
It gets the pooled "infrequent" coefficient shared by categories with under 1,000 training flights, and `predict_one` reports that this happened in `rarely_seen_in_training`. The prediction leans on the other predictors. This actually occurred: 2025 had seven origin airports not seen in training, covering 0.03% of flights, and one airline (9E) present in training was absent in 2025.

**Why are there 344 coefficients for 13 predictors?**
Because most predictors are categories, and each category level gets its own coefficient: about 100 origin airports with enough flights, similarly for destinations, 14 airlines, 11 months, 20 departure hours, and so on, minus one reference level per predictor, plus pooling of small categories. Model 14 fit on 2023 alone has 270; the final model fit on two years has 344 because more small airports clear the 1,000-flight threshold.

**Does the model know about holidays, aircraft type, or the specific plane?**
No. Holidays were tested in the EDA and were too weak or too entangled with month and weekday to add. Tail number is in the kept columns but is not a predictor: at booking time you generally do not know which physical aircraft will operate the flight, and using its history would risk leakage through the day's rotations. Aircraft age and type are not in the BTS on-time file.

**What about cancelled flights?**
They are kept in the clean data and reported on the dashboard, but the model predicts late arrival among flights that arrive, so cancelled and diverted flights are excluded from the model tables. That is a limitation, stated in Section 16: weather causes most cancellations, and a complete product would model cancellation risk too.

**How do we know the code is correct?**
Several independent checks. The suite is 72 tests, covering the late rule at its edges, the leakage guard, encoding, folds, and prediction input validation. Our hand-written regression is tested against statsmodels. Two independent cross-validation implementations agree to the third decimal. The hand-computed probability for the example flight matches `predict_one` exactly. And the whole pipeline rebuilds from raw government files with row-count checkpoints at each stage, including MD5 checksums of the raw downloads.

**What would improve this most with another month?**
Hourly weather matched to the scheduled hour instead of daily totals. A separate cancellation model. Same-day features for a day-of-departure version — the inbound aircraft's status is the single most informative thing we are not allowed to use at booking time, and a two-mode product (booking mode, day-before mode) is the natural evolution. And refitting on every flight with pinned package versions, for cleanliness.

---

## 18. Tools we used: statement of generative AI use

The course allows generative AI if every use is cited, so here is the full picture; it matches the statement in the final report. We used two tools.

**Claude Code (Anthropic, 2026)** was used throughout the project by Nadav, Noach, and Ron: to help write and debug the data pipeline, weather download, logistic regression engine, model comparisons, cross-validation, and late-rule search, with their tests (`src/`, `tests/`, `scripts/`); the EDA, delay-cause, and modeling notebooks; the dashboard website and the earlier Streamlit prototype; and drafts of the documentation, this white paper's first edition, and parts of the final report. That includes Ron's December 22 fix to the dashboard's blank-weather default (typical route-and-month weather instead of a fair day, with the Open-Meteo credit; commit `a672f21`).

**Muse (Meta, 2026)** was used by Kobi: for the code lookup page (`docs/code_lookup.html`, December 14, updated December 22–23); the cleaning audit notebook, the Data and Data cleaning sections of the final report, the data Q&A answers, and his individual update (December 16); the business pitch deck (December 19, rebuilt simpler on December 22); the expanded edition of this white paper (December 21); the dashboard review and demo runbook (December 21); the teammates' individual update drafts (December 22); and the final documentation consistency fixes across this paper, the report, and the AI log (December 22–23).

Each use is logged by date, team member, task, and the files it affected in `docs/ai_usage_log.md`. The decisions in this paper were ours: the business question and client, the definition of "late," which predictors to keep, how to judge the model, where to set the cut-off (a team vote), and what to leave out. We reviewed and ran all AI-written code, checked the numbers against the model outputs, and rewrote or rejected plenty of what the tools suggested. The point of this paper is that any of us can explain and defend the work without them.

**References (APA 7)**

Anthropic. (2026). *Claude Code* [Large language model coding assistant]. https://claude.com/claude-code

Meta. (2026). *Muse* [Large language model assistant]. https://muse.ai

## Appendix A. Settings in `src/config.py`

| Setting | Value | Used by |
|---|---|---|
| `YEARS` | 2023, 2024, 2025 | Download, load, weather |
| `TRAIN_YEARS`, `TEST_YEARS` | [2023, 2024], [2025] | The split; `run.py` fits on the first train year and checks on the last |
| `KEEP_COLUMNS` | 33 of the 109 raw columns | `load.py` |
| `DELAY_THRESHOLD_MIN`, `LATE_SHARE` | 15, 0.10 | The late rule |
| `TARGET`, `BTS_LATE` | `LateArrival`, `ArrDel15` | Everywhere |
| `CATEGORICAL_PREDICTORS` | The 7 schedule predictors | Models |
| `WEATHER_PREDICTORS`, `WEATHER_BANDS`, `WEATHER_FILE` | 6 predictors, their bands, the daily file | Features, models, `predict.py` |
| `FLIGHT_LENGTH_BANDS`, `FLIGHT_LENGTH_LABELS` | 0, 60, 120, 180, 240, 360 minutes | Features, website |
| `CANDIDATE_PREDICTORS`, `INTERACTIONS`, `MIN_AUC_GAIN` | Busyness and route, 20 pairs, 0.002 | Step 2 of `run.py` |
| `THRESHOLD_BETA` | 0.5 | The high-risk cut-off |
| `LEAKAGE_COLUMNS` | 14 after-the-fact columns | The leakage guard |
| `RANDOM_STATE` | 42 | Every sample, fold, and tree |

Other constants worth knowing:

| Constant | Value | File | Meaning |
|---|---|---|---|
| `MIN_CATEGORY_FLIGHTS` | 1,000 | `src/models/logit.py` | Fewer fitting flights means the pooled "infrequent" dummy |
| `MIN_FLIGHTS` | 1,000 | `src/analysis/metrics.py` | Smallest group shown in rankings |
| `RISK_LABELS` | 0.15 / 0.3196 | `src/models/predict.py` | Low / Medium / High boundaries; High starts at the cut-off |

## Appendix B. Output files

| File | Written by | Contents |
|---|---|---|
| `models/logistic_regression/summary.csv` | `run` | Models 1–14: fit statistics and 2024 AUC/Brier |
| `models/logistic_regression/model_<k>_<name>.csv` | `run` | Each model's coefficient table |
| `models/logistic_regression/alone_vs_combined.csv` | `run` | Each odds ratio alone and in model 14 |
| `models/candidate_tests.csv`, `.json` | `run` | Extra terms tested; the final predictors and cut-off |
| `models/tree_comparison.json` | `run` | Trees versus regression on 2024 |
| `models/model_metrics.json` | `run` | Final model: training statistics, 2025 scores, baseline, confusion counts |
| `models/final_model_coefficients.csv` | `run` | All 344 final coefficients and odds ratios |
| `models/calibration.csv`, `results_by_group.csv` | `run` | 2025 calibration by tenth; errors by group |
| `models/delay_model.joblib` | `run` | The saved final model, cut-off, and training info |
| `models/cross_validation/folds.csv`, `summary.csv` | `cross_validation` | Every fold; mean ± sd |
| `models/subset_search/*.csv` | `subset_search` | All 255 groups, best by size, contributions, confirmation |
| `models/exploration/predictor_association.csv` | `explore` | Cramér's V between predictors |
| `models/weather_test/*.csv` | `weather_test` | With versus without weather; weather coefficients |
| `models/confusion_matrix/*.csv` | `confusion` | Counts and scores at each cut-off, 2024 and 2025 |
| `reports/tables/model_results.xlsx`, `table1`–`table11` | `make_results_tables.py` | The report's tables |
| `reports/tables/eda/`, `reports/tables/delay_causes/` | Notebooks 03 and 04 | EDA and delay-cause tables |
| `reports/tables/dashboard/` | `src.analysis.dashboard_tables` | Website count tables and typical flight times |
| `docs/data_validation_report.md` | `validate` | Data checks. Note: the committed copy is dated October 28, 2026, before the weather predictors and the current late rule, so its late counts are superseded (Section 4.4); rerun `validate` to regenerate it |

## Appendix C. Glossary

| Term | Meaning |
|---|---|
| **AUC (ROC AUC)** | The chance that a randomly chosen late flight gets a higher predicted risk than a randomly chosen on-time flight. 0.5 is a coin flip, 1 is perfect. Our main measure, because an agent compares flights. |
| **PR AUC** | Area under the precision–recall curve. Its baseline is the late rate (0.245), not 0.5. |
| **Brier score** | The average squared gap between predicted probability and outcome. Lower is better; it checks whether the probabilities themselves are right, not just their order. |
| **Calibration** | Whether flights predicted at 30% are really late about 30% of the time. |
| **Precision / recall** | Of the flights we flag, the share really late / of the late flights, the share we flag. |
| **F0.5, F1, F2** | Scores combining precision and recall. F0.5 weights precision twice as much as recall; F1 weights them equally; F2 weights recall twice as much. |
| **Cut-off (threshold)** | The predicted probability at or above which a flight is flagged high risk. Ours is 0.320, chosen on 2024. |
| **Dummy variable** | A 0/1 column standing for one category level, e.g. "is July." How categories enter arithmetic. |
| **Reference category** | The level left out of a categorical predictor; every coefficient and odds ratio for that predictor compares against it. Ours is the most common level. |
| **Odds / odds ratio** | Odds are p/(1−p). An odds ratio of 2.0 means twice the odds of arriving late compared with the reference, other predictors held equal. It is not quite "twice the probability." |
| **Sigmoid (expit)** | The function 1/(1+e^(−z)) that turns a score into a probability between 0 and 1. |
| **Maximum likelihood** | Choosing coefficients that make the observed outcomes most probable under the model. How logistic regression is fit. |
| **Newton's method** | The iterative algorithm that finds those coefficients, stepping by the error and the curvature until the steps get tiny. Ours converges in 5–6 iterations. |
| **Sparse matrix** | A matrix stored by its nonzero entries only. Our design matrix is almost all zeros, so this is what makes millions of flights fit in memory. |
| **McFadden R²** | 1 − LL/LL₀, comparing the model's log-likelihood with an intercept-only model. Values of 0.05–0.10 are normal for individual yes/no outcomes; it is not the linear-regression R². |
| **Likelihood-ratio test** | Compares two nested models: twice the gain in log-likelihood, chi-square with the added coefficients as degrees of freedom. |
| **Cramér's V** | Strength of association between two categorical variables, 0 to 1. The categorical cousin of correlation. |
| **Leakage** | Using information only known after the outcome. It makes a model look better than it can ever be in use. Section 6.1. |
| **Target encoding** | Replacing a category by its past outcome rate, learned without the row's own outcome. Used only when testing the route predictor. |
| **Infrequent (pooled) category** | The shared dummy for levels with fewer than 1,000 fitting flights, also used for levels never seen in training. |
| **Reanalysis (ERA5)** | A model of past weather blending historical observations into a consistent grid. What Open-Meteo's archive serves. Not a direct airport measurement. |
| **Parquet** | A columnar file format, much smaller and faster to load than CSV at scale. Our intermediate tables use it. |
| **Virtual environment** | A project-private folder of Python packages, so projects do not break each other. Section 2.3. |

## Appendix D. Code walkthrough, file by file

Every line of code is in the repository on `main`. This appendix lists each file, what it does, how to run it, who owns it, and its main functions, so a reader can go from this paper to the exact place in the code. Each file also opens with a docstring explaining it in more detail.

### D.1 Pipeline and data

| File | What it does | Run with | Owner |
|---|---|---|---|
| `src/config.py` | Every project setting (Appendix A). No functions, constants only. | Imported | Noach |
| `src/utils.py` | `get_logger`, `ensure_dir`, `hhmm_to_hour`, `require_file` (a clear "file missing, run X first" error instead of a traceback). | Imported | Noach |
| `src/data/download_bts.py` | `raw_path` (local zip path), `download_month` (skip/retry/verify one month), `count_rows`, `md5`, `download_range` (four parallel workers, writes the checksum log). | `python -m src.data.download_bts` | Noach |
| `src/data/load.py` | `read_header`, `load_month` (keep 33 columns, fixed types), `load_all` (header check plus month-by-month Parquet streaming). | `python -m src.data.load` | Noach |
| `src/data/clean.py` | `clean` (the rules in Section 4.4, then `add_predictors`), `main` (combined → clean Parquet). | `python -m src.data.clean` | Noach (rules: Kobi) |
| `src/data/weather.py` | `busiest` (top airports by scheduled departures), `fetch` (one airport's daily weather with rate-limit retries), `main` (`--top` argument, incremental download). | `python -m src.data.weather --top 400` | Ron |
| `src/data/validate.py` | `check_import`, `check_dates`, `check_missing`, `check_response`, `check_duplicates`, `check_transformations`, `check_categories`, `check_split`, `check_jan_2025`; writes the validation report. Deletes large tables between stages to save memory. | `python -m src.data.validate` | Kobi (code: Noach) |
| `src/features/build_features.py` | `late_threshold`, `proportional_threshold` (retired rule, kept as record), `add_target`, `flight_length`, `scheduled_departures`, `add_predictors`, `weather_bands`, `add_weather`, `make_model_table` (with the leakage assertion), `split_train_test`, `build_model_tables`. | `python -m src.features.build_features` | Noach |

### D.2 Analysis

| File | What it does | Run with | Owner |
|---|---|---|---|
| `src/analysis/metrics.py` | Late-rate summaries used by the EDA; holds the 1,000-flight minimum group size. | Imported | Noach |
| `src/analysis/delay_causes.py` | Delay-cause shares and cancellations. | Imported by notebook 04 | Ron |
| `src/analysis/dashboard_tables.py` | Count tables for the website and the typical flight time per route and airline (`route_minutes.csv`); also builds `airports.csv` from OurAirports when given `--airports`. | `python -m src.analysis.dashboard_tables` | Ron, Nadav |

### D.3 Models

| File | What it does | Run with | Owner |
|---|---|---|---|
| `src/models/logit.py` | The logistic regression: sparse one-hot encoding with reference and infrequent pooling, Newton's method, `coefficients()`, `stats()`, `predict_proba`, interactions, target encoding. Section 7. | Imported | Noach |
| `src/models/run.py` | The main workflow: `compare_models` (models 1–14), `candidate_tests` (extra terms with the keep/drop bar), `tree_comparison`, `final_test`, `best_fbeta_threshold`. | `python -m src.models.run --sample 0.1` | Noach |
| `src/models/cross_validation.py` | 5-fold cross-validation, random stratified and time-block folds. | `python -m src.models.cross_validation --sample 0.1` | Noach |
| `src/models/cross_validate.py` | Kobi's independent 5-fold check under three late rules. A record and a cross-check, not part of the final model. | `python -m src.models.cross_validate --sample 0.1` | Kobi |
| `src/models/explore.py` | Cramér's V between every pair of predictors. | `python -m src.models.explore --sample 0.1` | Noach |
| `src/models/subset_search.py` | A model for every group of predictor blocks (255), best by size, average contributions, confirmation on a larger sample. | `python -m src.models.subset_search --confirm-sample 0.5` | Ron |
| `src/models/weather_test.py` | With versus without weather, identical flights. | `python -m src.models.weather_test --sample 0.1` | Ron |
| `src/models/confusion.py` | Confusion matrices and precision/recall at candidate cut-offs. | `python -m src.models.confusion --sample 0.1` | Ron |
| `src/models/late_rule_search.py` | The earlier search over proportional late rules. Record only. | `python -m src.models.late_rule_search --sample 0.1` | Noach |
| `src/models/predict.py` | `predict_one` and `model_input`: scores one planned flight, validates inputs, reports pooled categories. | Imported (Section 11) | Noach |
| `scripts/make_results_tables.py` | The report's results tables and workbook. | `python scripts/make_results_tables.py` | Noach |
| `scripts/run_pipeline.sh` | The data and modeling steps in order, models on the 10% sample (Section 3.2); not the dashboard tables, notebooks, or website build. | `bash scripts/run_pipeline.sh` | Noach |

### D.4 Notebooks, website, tests

Notebooks are listed in Section 12.4. The website (`website/`, TypeScript and React, owner Nadav) consists of `scripts/build-data.mjs` (committed CSVs and coefficients → JSON, Section 12.1), `src/main.tsx` (page frame and navigation), `src/data.ts` (loading JSON, summing counts, `chanceLate`), the two page components in `src/pages/` (`CheckFlightPage.tsx`, `TipsPage.tsx`), and shared charts in `src/components/`. Tests are listed in Section 13.

---


*Data sources: U.S. Bureau of Transportation Statistics, Reporting Carrier On-Time Performance (transtats.bts.gov); Open-Meteo Historical Weather API, ERA5 reanalysis (open-meteo.com, CC BY 4.0); OurAirports (ourairports.com, public domain) for airport names and coordinates.*
