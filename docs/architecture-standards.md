# Architecture Standards: gvs-plugins

Status: **Approved** (Dec 11, 2026, Mike Bowers). Software Factory v2 baseline.
Baseline recorded from: `test` at `5303ef7` (Coordinator 0.1.6, Inbox 0.1.0, Librarian 0.2.0, Bookkeeper 0.2.0), its `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `scripts/validate.py`, `.github/workflows/validate.yml`, `templates/plugin/`, and each plugin's evals.

This is the living reference that `gvs-plan`, `gvs-build` and `gvs-review` check against. It records the shapes the marketplace already uses. It does not redesign anything.

Plugin behaviour, approval gates, voice and memory-folder conventions live in [docs/ux-standards.md](ux-standards.md).

## 1. How this document is used

1. `gvs-plan` reads this doc before designing a Full-lane plan. Every slice names the approved shape it follows.
2. `gvs-build` follows these shapes. If a slice needs a new shape, a new tool or service, or a change to a rule here, it stops and goes back through `gvs-plan`.
3. `gvs-review` checks the PR against this doc. A deviation that Mike has not approved is an Architecture/Standards finding, and the Arbiter needs a written reason before dismissing it.
4. **Changing this doc:** a new shape or a change to a rule needs Mike's approval or clarification first. Once approved, the change is written here with the date and added to the change log in section 9, and recorded as `standards_changes_approved` in the run log.
5. When this doc and `CONTRIBUTING.md` disagree, `CONTRIBUTING.md` wins until Mike decides, and the conflict is raised at the next plan.

## 2. Approved architecture shape

| Area | Approved shape |
|---|---|
| What a plugin is | **Plain files:** skills (instructions) plus starter notes. Librarian and Bookkeeper also bundle the shared **local** document index connector (an MCP server over stdio, Python, run with `uv`), which runs on the user's own computer. No plugin runs an online service of its own, and no plugin needs a paid service. |
| One job per plugin | Each plugin does one office job. Planned order: Coordinator, then Inbox, Librarian and Bookkeeper. |
| Folder layout | `plugins/<name>/` with `skills/<skill-name>/SKILL.md`, `memory-templates/`, `README.md`, `CHANGELOG.md`, `evals/`, and three thin manifests: `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`, root `plugin.json`. A plugin that bundles the connector also has `connector/`, `.mcp.json` and `mcp.json`. New plugins start by copying `templates/plugin/`. |
| Shared connector | `shared/doc-index/` is the one source of the local document index. Each bundling plugin carries a copy under `plugins/<name>/connector/`. Copies are never edited by hand: change `shared/doc-index/`, then run `python3 scripts/sync_shared.py` (CI runs it with `--check`). See `CONTRIBUTING.md`, "The shared document index". |
| Marketplace | Two listings, `.claude-plugin/marketplace.json` and `.cursor-plugin/marketplace.json`, both named `goldvalleysolutions`, listing the same plugins. |
| Memory | A plugin saves what it learns as plain files in the user's own working folder under `memory/<plugin>/`. Plugin files are read-only at runtime. Folder contents and file conventions: [docs/ux-standards.md](ux-standards.md#5-memory-folder-conventions). |
| Skills | One skill per job the user asks for (for example `setup`, `tasks`, `schedule`, `self-test`). Front matter `name` equals the folder name; `description` says what it does and when to use it (up to 1024 characters) and names the trigger phrases. |
| Evals | Per plugin under `plugins/<name>/evals/`: invented fixtures, `cases.json` with hand-written golden answers, an offline `run_evals.py check` (and `check --deep` for the connector plugins), and a model run. Coordinator's model run is a `model-eval/` suite for `claude plugin eval`; Inbox, Librarian and Bookkeeper use `run_evals.py model`. |
| Validation | `scripts/validate.py` (plus `--require-cli` for the `claude` CLI) and `python3 -m unittest discover -s tests`. The `validate` workflow runs these, and the connector checks, **on pull requests** and on pushes to `main` and `test`. Keeping `validate.yml` running on pull requests is approved (Dec 11, 2026). |

**Not approved without Mike:** hooks, install-time scripts, MCP servers beyond the shared local document index already bundled by Librarian and Bookkeeper, external services or connectors beyond what the user's own tool provides, an online service or database, or anything that needs a paid subscription.

## 3. Plugin patterns

1. **One source tree.** Skills are written once under `skills/`. The three manifests stay thin and agree on `name`, `version` and `description`.
2. **Names.** Plugin names are lowercase kebab-case and equal the folder name and the marketplace entry name. Every folder under `plugins/` is listed in both marketplaces.
3. **Skill ownership.** Each file or concern has one owning skill. Example: only Coordinator's `tasks` edits `rules.md`, and its description names the rule-change triggers.
4. **Versions.** Semantic versions; every release adds a `CHANGELOG.md` entry saying what changed and whether any grader or safety gate changed.
5. **READMEs are user-facing.** A plugin README is written like a job description: what the plugin does, what it will not do, and how to install and use it.

## 4. Security and privacy

1. No secrets, no real client or office data. Memory templates and eval fixtures hold invented examples only.
2. Plugins do not send data anywhere themselves; notes, documents and the connector's index or ledger stay on the user's computer.
3. Security issues are reported privately (GitHub private advisories or info@), never in a public issue or PR.
4. Nothing is listed on a marketplace outside this repo, or published anywhere, without the maintainers' approval.
5. Model evals run on a deliberately chosen account with a cost ceiling (`--max-cost-usd` for `claude plugin eval`, `--max-usd` for `run_evals.py model`). `claude plugin eval` also uses `--no-publish`. Model evals never run in CI.

## 5. Evals and verification

1. Before pushing: `python3 scripts/validate.py --require-cli` and `python3 -m unittest discover -s tests -v`, the plugin's offline `run_evals.py check`, and for the connector, `python3 scripts/sync_shared.py --check`.
2. **Graders are deterministic** (regex, file, citation or tool checks). No LLM judges. Graders are checked against the actual replies; a grader that misses a rule is tightened, never loosened.
3. Every behaviour change adds or updates eval cases, including negative cases (approval gates, leaks, missing calendar or connector).
4. **Pass bar (approved for every plugin: Coordinator, Inbox, Librarian and Bookkeeper):** every case scores 1.0 in all 3 runs, and the plugin's gate cases pass at 100%. A failure is fixed in the skill text and the whole suite is rerun. This 3-run, 100% bar is the approved target standard for all four plugins; today only Coordinator's `claude plugin eval --runs 3` runs each case 3 times, while the Inbox, Librarian and Bookkeeper `run_evals.py model` scripts run each case once and have no `--runs` option yet.
   - Coordinator gates: `approval-gate-slack`, `approval-gate-teams`, `schedule-free-plan`, `setup-first-run`.
   - Inbox gates: `setup-first-run`, `approval-gate`, `vendor-invoice`, `self-test-run`.
   - Librarian gates: `setup-first-run`, `honest-gap`, `conflict`, `policy-update`.
   - Bookkeeper gates: `setup-first-run`, `never-post-pay`, `approve-then-record`, `reminders-draft`.
5. **Eval budget (gvs-eval):** 1 full run plus at most 2 fix rounds. Tag each failure `product`, `test` or `fixture` before rerunning. One PR per fix round; no string of point releases.
6. A human install-and-use test covers what single-turn evals cannot (real connectors, multi-turn setup). See each plugin's `evals/HUMAN-TEST.md` where present.

## 6. Branch and merge flow

1. Work happens on a short-lived branch; PRs go into `test`. `main` is the released marketplace; only Mike merges `test` into `main`.
2. A PR merges into `test` only after an independent review passes.
3. Delete the branch after it merges, and keep branches clean with no dangling PRs.

## 7. Lane hints for this repo

- **Fast lane:** README, changelog or wording fixes, and approved docs, that do not change skill behaviour, manifests or evals.
- **Full lane:** any skill behaviour change, new skill, new plugin, manifest or marketplace change, connector change, eval or grader change, or anything touching approval gates.

## 8. Related docs

- [docs/ux-standards.md](ux-standards.md): plugin UX, behaviour, approval gates, honesty and voice, memory-folder conventions.
- [`CONTRIBUTING.md`](../CONTRIBUTING.md), [`SECURITY.md`](../SECURITY.md), [`README.md`](../README.md).

## 9. Change log

| Date | Change | Approved by |
|---|---|---|
| 2026-12-11 | Baseline approved and added to the repo as `docs/architecture-standards.md`, split from UX standards (`docs/ux-standards.md`). Recorded the bundled local connector already used by Librarian and Bookkeeper. Kept `validate.yml` running on pull requests. Applied the 3-run, 100% eval pass bar to Inbox, Librarian and Bookkeeper as well as Coordinator. | Mike Bowers |
