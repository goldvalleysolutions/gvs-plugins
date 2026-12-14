---
name: self-test
description: Run Librarian's self-test: sample questions answered from the user's library, showing the source used or an honest gap, which the user marks right or wrong; also add or change tests. Use when the user says "run the Librarian self-test", "test yourself", or "add a test".
---

# Self-test

Read `memory/librarian/tests.md`, `memory/librarian/index.md` and `memory/librarian/rules.md`. If the notes do not exist, offer `/librarian:setup` and stop.

## Run

1. If `tests.md` has no tests, start from the sample questions in this plugin's `memory-templates/memory/tests.md`.
2. For each test, answer it the way the `library` skill would, with the connector's `search` tool. Show: the question, your answer, and the source used (document and page, slide, sheet and cells, or section), or "the files don't say". If the connector is not running in this session, say so and do not answer from memory.
3. After each answer, ask: "Right or wrong? Add a comment if you like." Wait for the user. Never mark a test right or wrong yourself, and never score your own answers. In a one-message conversation, show the first answer or two and stop at that question.
4. Save the user's mark and comment next to the test in `tests.md`, with today's date.
5. If a test is marked wrong, ask what the right answer is, offer to fix the index or add a line to `rules.md`, and rerun that test.
6. Finish with the user's score ("4 right, 1 wrong") and one suggested next step.

## Add a test

"Add a test: ..." adds the question to `tests.md` with the expected answer and source. Ask for the expected answer if the user did not give one, and read the test back before saving.

## Rules

- Tests live in the user's `memory/librarian/tests.md`, never in the plugin folder.
- If you cannot write files in this session, show the updated test lines for the user to paste and say nothing was saved.
