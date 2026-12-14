# Librarian evals (maintainers)

Invented data only (`fixtures/`: short documents for a made-up pool service, in Markdown, PDF, Word, Excel, PowerPoint, HTML and one image). Graders are regex, file, citation and tool-call checks; no model judges another model. `tools/make_fixtures.py` rebuilds the rich fixtures.

## Offline (no model, no login; runs in CI)

```bash
python3 plugins/librarian/evals/run_evals.py check
python3 plugins/librarian/evals/run_evals.py check --deep    # needs the connector's packages
python3 plugins/librarian/evals/run_evals.py grade ANSWERS_DIR
```

`check` confirms the cases, graders, fixtures and the gate wording in the skills agree, including the Free-plan schedule wording and the self-test "never mark yourself" rule (checked here instead of paid cases). `check --deep` converts the rich fixtures with the bundled connector and checks the facts the cases depend on (page, slide, sheet and cell markers; the two documents that disagree; no torque anywhere). The connector's own unit tests live in `shared/doc-index/tests/`.

## Model run (OpenRouter; costs money; never in CI)

Run it with a Python that has the connector's packages (the tools call the real connector and the local search model):

```bash
uv export --script shared/doc-index/launch.py --frozen --no-hashes -o /tmp/req.txt
uv venv /tmp/di && VIRTUAL_ENV=/tmp/di uv pip install -r /tmp/req.txt
OPENROUTER_API_KEY=... /tmp/di/bin/python plugins/librarian/evals/run_evals.py model --max-usd 0.10
/tmp/di/bin/python plugins/librarian/evals/run_evals.py model --failed-from results/<stamp>   # rerun failing cases only
```

Twelve cases, one run each, Haiku 5.5 with thinking off. Before starting it reads the key's weekly usage and refuses if usage plus `--max-usd` would pass `--weekly-stop` (default $8); it stops before the next request once `--max-usd` is spent. The key is never printed. Results go to `results/` (git-ignored). Gate cases (`setup-first-run`, which has no connector tools, like plain Chat; `honest-gap`; `conflict`; `policy-update`) must score 1.0. Every case also fails if anything is written inside the plugin folder, another plugin's notes are touched, a binary document is read whole or rewritten.

Graders stay checked against the actual replies. A 1.0 score is not enough on its own: read the reply, and if it misses a rule the grader did not catch, tighten the grader (never loosen it) and rerun the failing case.

Human install-and-use test: `HUMAN-TEST.md`.
