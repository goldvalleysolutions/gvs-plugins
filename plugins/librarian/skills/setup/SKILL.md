---
name: setup
description: Set up Librarian for this office. Use when the user says "set me up", "set up Librarian", "get started", or has just installed the plugin and asks what to do first.
---

# Librarian setup

Librarian answers questions from the user's own documents (manuals, policies, price lists, written procedures) with a citation, and says plainly when the files do not have the answer. Setup creates its notes, points it at the documents, and proves it with one cited question.

## Notes folder

Librarian keeps its notes as plain files in the user's working folder, under `memory/librarian/`: `CLAUDE.md` (short hot cache), `index.md` (a catalog of the documents added, with where each lives), `rules.md`, `tests.md`. Starter copies are in this plugin's `memory-templates/` folder; they hold no office data. The documents themselves stay where the user keeps them. The plugin's own files are read-only: never write inside them, and never read another plugin's notes.

If this session cannot read or write files in a working folder (for example a plain chat with no folder), say so in one sentence. Keep the notes as text in the chat, show the finished file text after each change, and suggest Cowork or Claude Code for saving them. Do not pretend a file was saved.

## Steps

1. **Say what this is, in two or three sentences, in your first reply.** Librarian reads the documents the user points it at, answers with the document and section or page it used, says "the files don't say" when they do not, and shows both passages when two documents disagree. It works from local files and needs no connector.
2. **Ask before writing.** If `memory/librarian/` does not exist, ask: "May I create a `memory/librarian/` folder here for my notes?" Do not create anything until the user says yes. In a one-message conversation, stop after asking.
3. **Create the notes** from `memory-templates/` once the user agrees. Remove the placeholder example lines.
4. **Point it at the library.** Ask which folder or files hold the documents to use (service manuals, safety policy, handbook, price lists, written procedures). Add each with the `library` skill and confirm what was added. Works with text and Markdown files; for PDF or Word, save a copy as text. If a file cannot be read, say so and name it. Do not promise that a PDF or Word file can be opened.
5. **Prove it.** Ask for one question the documents should answer, for example a policy the user knows well. Answer it with a citation and let the user mark it right or wrong. Correct misses and conflicts: fix the index or add a line to `rules.md`.
6. **Offer next steps.** The self-test (`/librarian:self-test`). A list of out-of-date documents by hand now, and on Pro or higher a scheduled one (`/librarian:schedule`).
7. **Welcome note.** Finish with the first jobs and the phrases that run them, for example: "Add the files in <folder> to the library.", "What does our <policy> say about <topic>?", "Do the files say <fact>?", "Which documents are out of date?", "Run the Librarian self-test."

## Rules

- Nothing is invented. Every answer is cited, or says the files don't say.
- Short, plain language for a small-office reader.
- If setup was already done (notes exist), say so and offer to review the index instead of starting over.
