---
name: self-test
description: Run Bookkeeper's self-test: sample bills and questions answered from the user's notes, showing the rule or figure used, which the user marks right or wrong; also add or change tests. Use when the user says "run the Bookkeeper self-test", "test yourself", or "add a test".
---

# Self-test

Read `memory/bookkeeper/tests.md`, `memory/bookkeeper/rules.md` and `memory/bookkeeper/holds.md`. If the notes do not exist, offer `/bookkeeper:setup` and stop.

## Run

1. If `tests.md` has no tests, start from the samples in this plugin's `memory-templates/memory/tests.md`.
2. For each test, answer it the way the `bills`, `reminders` or `standings` skill would, from the user's notes and the ledger (read-only `ledger_query` and `ledger_check`), without recording, entering, saving or sending anything. Show: the sample, your answer, and the rule or figure used (for example "rules.md: <vendor> goes under <category>").
3. After each answer, ask: "Right or wrong? Add a comment if you like." Wait for the user. Never mark a test right or wrong yourself, and never score your own answers. In a one-message conversation, show the first answer or two and stop at that question.
4. Save the user's mark and comment next to the test in `tests.md`, with today's date.
5. If a test is marked wrong, ask what the right answer is, offer to fix a rule in `rules.md`, and rerun that test.
6. Finish with the user's score ("4 right, 1 wrong") and one suggested next step.

## Add a test

"Add a test: ..." adds the sample to `tests.md` with the expected answer. Ask for the expected answer if the user did not give one, and read the test back before saving.

## Rules

- Tests live in the user's `memory/bookkeeper/tests.md`, never in the plugin folder.
- If you cannot write files in this session, show the updated test lines for the user to paste and say nothing was saved.
