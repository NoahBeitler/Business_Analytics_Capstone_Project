# Contributing / Group Workflow

**Everyone works directly on `main`. Do not create other branches.** Because all four of us push to the same branch, the two habits that keep it working are: **pull before you start and before you push**, and **only edit your own files**.

## One-time setup

```bash
git clone https://github.com/NoahBeitler/Business_Analytics_Capstone_Project.git
cd Business_Analytics_Capstone_Project
git checkout main
pip install -r requirements.txt
```

You need to be added as a collaborator on the GitHub repo before you can push.

## Every work session

1. **Get everyone's latest work** before you change anything:
   ```bash
   git checkout main
   git pull
   ```
2. **Do your work.** Before committing a notebook, use "Restart kernel and run all" so it runs top to bottom.
3. **Commit in small, related pieces** with clear messages that say what and why:
   ```bash
   git status
   git add <files>
   git commit -m "Clean cancelled flights and fix missing delay values"
   ```
4. **Pull again, then push:**
   ```bash
   git pull
   git push
   ```
   If `git push` is rejected, someone pushed while you were working. Run `git pull` again, then `git push`.
5. **Tell the group** what you pushed, so nobody is surprised by the change.

## Rules of thumb

- Pull and push often. Small, frequent pushes cause far fewer conflicts than one big push at the end.
- Only edit the files you own (see the `Owner:` line at the top of each file and `docs/TODO.md`). If you need to change someone else's file, ask them first.
- Never use `git push --force`. It can erase teammates' work on `main`.
- Never commit raw BTS data (`data/raw/` and `data/interim/` are gitignored); use `src/data/download_bts.py` to fetch it.
- Don't commit secrets, large files, or notebook outputs containing big data dumps.
- Run `pytest` before pushing code changes in `src/`.
- Log any generative AI use in `docs/ai_usage_log.md`. The course requires it to be cited.

## Resolving merge conflicts

If `git pull` reports a conflict:

1. Open the files marked `<<<<<<<`, `=======`, `>>>>>>>` and keep the correct lines.
2. `git add <file>` then `git commit`, then `git push`.
3. If you're unsure which version to keep, ask the teammate who changed it before guessing.

## Course deliverables

- Individual updates (2–3 slides, about every two weeks): `docs/individual_updates/<your_name>/`
- Written report with code appendix: `reports/final_report.ipynb`
- Final presentation and technical Q&A appendix: `reports/presentation/`
- Timeline: `PROJECT_PLAN.md`, section 5
