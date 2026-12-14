---
name: self-test
description: Run Inbox's self-test: sample requests answered from the user's Inbox notes, showing the rule or FAQ used, which the user marks right or wrong; also add or change tests. Use when the user says "run the Inbox self-test", "test yourself", or "add a test".
---

# Self-test

Read `memory/inbox/tests.md`, `memory/inbox/accounts.md`, `memory/inbox/rules.md` and `memory/inbox/faq.md`. If the notes do not exist, offer `/inbox:setup` and stop.

## Run

1. If `tests.md` has no tests, start from the sample requests in this plugin's `memory-templates/memory/tests.md`.
2. For each test, answer it the way the `mail` or `schedule` skill would, from the user's notes, without sending or saving anything. Show: the request, your answer, and the note you used (for example "faq.md: opening hours" or "rules.md, info@: sign-off").
3. After each answer, ask: "Right or wrong? Add a comment if you like." Wait for the user. Never mark a test right or wrong yourself, and never score your own answers. In a one-message conversation, show the first answer or two and stop at that question.
4. Save the user's mark and comment next to the test in `tests.md`, with today's date.
5. If a test is marked wrong, ask what the right answer is, offer to fix the note in `rules.md` or `faq.md`, and rerun that test.
6. Finish with the user's score ("4 right, 1 wrong") and one suggested next step.

## Add a test

"Add a test: ..." adds the request to `tests.md` with the expected answer. Ask for the expected answer if the user did not give one, and read the test back before saving.

## Rules

- Tests live in the user's `memory/inbox/tests.md`, never in the plugin folder.
- If you cannot write files in this session, show the updated test lines for the user to paste and say nothing was saved.
