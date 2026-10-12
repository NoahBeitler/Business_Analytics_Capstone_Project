# Contributing / Group Workflow

- `main` is the shared, working version. Don't commit directly to it.
- Each member works on their own branch: `firstname/short-topic` (e.g. `noah/cleaning`).
- Open a pull request into `main`; at least one teammate reviews before merging.
- Keep notebooks clean before committing (restart and run all, no stray outputs of large data).
- Never commit raw BTS data (`data/raw/`, `data/interim/` are gitignored); use `src/data/download_bts.py`.
- Log any generative AI use in `docs/ai_usage_log.md`.
