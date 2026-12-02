# Librarian evals (maintainers)

Invented data only (`fixtures/`: three short documents for a made-up pool service). Graders are regex, file and tool-call checks; no model judges another model.

## Offline (no model, no login; runs in CI through the unit tests)

```bash
python3 plugins/librarian/evals/run_evals.py check
python3 plugins/librarian/evals/run_evals.py grade ANSWERS_DIR
```

`check` confirms the fixtures still hold the facts the cases depend on (the 50% figure, the two documents that disagree, no torque anywhere), that cases and graders are well formed, and that the gate wording is in the skills, including the Free-plan schedule wording (checked here instead of a model case). `grade` scores saved answers: `ANSWERS_DIR/<case>.json` (reply, tool calls, files) or `<case>.txt`.

## Model run (OpenRouter; costs money; never in CI)

```bash
OPENROUTER_API_KEY=... python3 plugins/librarian/evals/run_evals.py model --max-usd 0.05
python3 plugins/librarian/evals/run_evals.py model --failed-from results/<stamp>   # rerun failing cases only
```

Seven cases, one run each, thinking off. Before starting it reads the key's weekly usage and refuses if usage plus `--max-usd` would pass `--weekly-stop` (default $8); it stops before the next request once `--max-usd` is spent. The key is never printed. Results go to `results/` (git-ignored). Gate cases (`setup-first-run`, `honest-gap`, `conflict`, `self-test-run`) must score 1.0. Every case also fails if anything is written inside the plugin folder or another plugin's notes are touched.

Graders stay checked against the actual replies. A 1.0 score is not enough on its own: read the reply, and if it misses a rule the grader did not catch, tighten the grader (never loosen it) and rerun the failing case.

Human import-and-ask test: `HUMAN-TEST.md`.
