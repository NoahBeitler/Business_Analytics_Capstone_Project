# Contributing / Group Workflow

`main` is the shared, working version of the project. **Nobody commits directly to `main`.** Everyone works on their own branch and merges through a reviewed pull request (PR).

## Branches

| Member | Branch |
|--------|--------|
| Nadav Yehuda Ohayon | `nadav/dev` |
| Kobi Luzhanskiy | `kobi/dev` |
| Noach Beitler | `noach/dev` |
| Ron Meir Edery | `ron/dev` |

For larger pieces of work you can also branch off your own branch, e.g. `noach/cleaning`.

## One-time setup

```bash
git clone https://github.com/NoahBeitler/Business_Analytics_Capstone_Project.git
cd Business_Analytics_Capstone_Project
git checkout YOURNAME/dev
pip install -r requirements.txt
```

You need to be added as a collaborator on the GitHub repo before you can push.

## Every work session

1. **Sync with `main`** to pick up teammates' merged work:
   ```bash
   git checkout YOURNAME/dev
   git fetch origin
   git merge origin/main
   ```
2. **Do your work.** Before committing a notebook, use "Restart kernel and run all" so it runs top to bottom.
3. **Commit in small, related pieces** with clear messages that say what and why:
   ```bash
   git status
   git add <files>
   git commit -m "Clean cancelled flights and fix missing delay values"
   ```
4. **Push your branch:**
   ```bash
   git push -u origin YOURNAME/dev     # -u is only needed the first time
   ```
5. **Open a pull request** on GitHub: Pull requests → New pull request, base `main`, compare `YOURNAME/dev`. Describe what changed and request a teammate as reviewer.
6. **Review and merge.** A teammate reviews. If changes are requested, commit and push to the same branch; the PR updates automatically. Once approved, click **Merge pull request**.
7. **Repeat from step 1** so your branch has everyone's merged work.

## Rules of thumb

- Open small PRs often; small, frequent merges cause far fewer conflicts than one big merge at the end.
- Avoid editing the same file or notebook as a teammate at the same time. Agree on who owns which notebook (cleaning, EDA, modeling, dashboard).
- Never commit raw BTS data (`data/raw/` and `data/interim/` are gitignored); use `src/data/download_bts.py` to fetch it.
- Don't commit secrets, large files, or notebook outputs containing big data dumps.
- Log any generative AI use in `docs/ai_usage_log.md`. The course requires it to be cited.

## Resolving merge conflicts

If git reports a conflict when you merge `main` into your branch:

1. Open the files marked `<<<<<<<`, `=======`, `>>>>>>>` and keep the correct lines.
2. `git add <file>` then `git commit`.
3. If you're unsure which version to keep, ask the teammate who changed it before guessing.

## Course deliverables

- Individual updates (2–3 slides, about every two weeks): `docs/individual_updates/<your_name>/`
- Written report with code appendix: `reports/final_report.ipynb`
- Final presentation and technical Q&A appendix: `reports/presentation/`
- Timeline: `docs/project_timeline.md`
