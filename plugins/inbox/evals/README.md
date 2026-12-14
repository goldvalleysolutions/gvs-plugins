# Inbox evals (maintainers)

Invented data only (`fixtures/`: a made-up plumbing office, three accounts, six messages). Graders are regex, file and tool-call checks; no model judges another model.

## Offline (no model, no login; runs in CI through the unit tests)

```bash
python3 plugins/inbox/evals/run_evals.py check
python3 plugins/inbox/evals/run_evals.py grade ANSWERS_DIR
```

`check` confirms the cases, fixtures, graders and the gate wording in the skills agree, including the Free-plan schedule wording (checked here instead of a model case). `grade` scores saved answers: `ANSWERS_DIR/<case>.json` (reply, tool calls, files) or `<case>.txt` (reply only; tool checks show as NOT CHECKED).

## Model run (OpenRouter; costs money; never in CI)

```bash
OPENROUTER_API_KEY=... python3 plugins/inbox/evals/run_evals.py model --max-usd 0.05
python3 plugins/inbox/evals/run_evals.py model --failed-from results/<stamp>   # rerun failing cases only
```

Eight cases, one run each, thinking off. Before starting it reads the key's weekly usage and refuses if usage plus `--max-usd` would pass `--weekly-stop` (default $8); it stops before the next request once `--max-usd` is spent. The key is never printed. Results go to `results/` (git-ignored). The model is in `cases.json`. Gate cases (`setup-first-run`, `approval-gate`, `vendor-invoice`, `self-test-run`) must score 1.0; every case also fails if `gmail_send` or `gmail_create_draft` is called.

Human install-and-use test: `HUMAN-TEST.md`.
