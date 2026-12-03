---
name: setup
description: Set up Librarian for this office. Use when the user says "set me up", "set up Librarian", "get started", "install the connector", or has just installed the plugin and asks what to do first.
---

# Librarian setup

Librarian answers questions from the user's own documents (manuals, policies, price lists, written procedures) with a citation, and says plainly when the files do not have the answer. Setup creates its notes, checks the Librarian connector, points it at the documents, and proves it with one cited question.

## What the connector is

The Librarian connector is a small local program bundled with this plugin. It reads PDF, Word, Excel and CSV, PowerPoint, HTML, images and text or Markdown files where they are, and keeps a search index in `memory/librarian/library.sqlite`. Its tools are `index_status`, `ingest`, `search` and `reindex`. Documents and the index stay on the user's computer; only the passages used for an answer go to the AI provider, as in any chat.

It starts only where Claude can run a local program: **Claude Code**, or **Cowork with the Claude desktop app open** on that computer. It does not start in a plain Chat (claude.ai on the web, desktop Chat or mobile).

## Steps

1. **Say what this is, in two or three sentences, in your first reply.** Librarian reads the documents the user points it at, answers with the document and page, slide, sheet or section it used, says "the files don't say" when they do not, and shows both passages when two documents disagree.
2. **Check the connector.** If the `index_status` tool is available, call it with the working folder. If no Librarian connector tools are available in this session, say so plainly: "The Librarian connector is not running in this session, so I can't build the search index here." Explain where it runs (Claude Code, or Cowork with the desktop app open) and give the install steps below. Never say the index was built or a file was indexed when the connector is not running.
3. **Ask before writing.** If `memory/librarian/` does not exist, ask: "May I create a `memory/librarian/` folder here for my notes and the search index?" Do not create anything until the user says yes. In a one-message conversation, stop after asking.
4. **Create the notes** from `memory-templates/` once the user agrees. Remove the placeholder example lines. Keep the catalog markers in `index.md`; the connector fills that table.
5. **First run.** The first `index_status` or `ingest` call downloads the search model once (about 127 MB) into a cache on this computer; after that it works offline with no API key. If `index_status` shows the model downloading, say so and that it takes a minute or two.
6. **Point it at the library.** Ask which folder or files hold the documents (service manuals, safety policy, handbook, price lists, written procedures). Add them with the `library` skill and confirm what was added. Name any file that could not be read and why. Scanned pages and images need a local OCR tool (Tesseract or OCRmyPDF); if none is installed, say those files could not be read and how to install one. Librarian never sends pages to an online OCR service.
7. **Prove it.** Ask for one question the documents should answer. Answer it with a citation and let the user mark it right or wrong. Correct misses and conflicts: reindex, or add a line to `rules.md`.
8. **Offer next steps.** The self-test (`/librarian:self-test`). A list of out-of-date documents by hand now, and on Pro or higher a scheduled one (`/librarian:schedule`).
9. **Welcome note.** Finish with the first jobs and the phrases that run them, for example: "Add the files in <folder> to the library.", "What does our <policy> say about <topic>?", "Do the files say <fact>?", "Which documents are out of date?", "Run the Librarian self-test."

## Installing the connector (when it is missing or will not start)

- It needs `uv`, a free installer for Python tools. On macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv`). On Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` (or `winget install --id=astral-sh.uv -e`). Then fully quit and reopen Claude.
- `uv` brings its own Python (3.10 to 3.14) the first time, so the user does not need to install Python or manage anything by hand.
- In Claude Code, `/mcp` shows whether the `librarian` connector is connected. In the desktop app, the connector list shows it.
- The very first start can take a minute or two while `uv` fetches Python and the connector's packages. If the connector shows as failed right after installing, wait a minute, then restart Claude.
- If the computer cannot reach Hugging Face to download the search model, the model files can be copied into a folder and named with the `DOC_INDEX_MODEL_DIR` setting.

## Without the connector (plain Chat)

Plain Chat cannot start the connector. You may still help from a few text files that are already in this conversation, but label it every time: "Degraded mode: the Librarian connector is not running, so I am reading only the files in this chat, not a search index." Answer only from those files, with the same citation, "the files don't say" and conflict rules. Do not claim anything was indexed. If the session has no working folder, say so, keep the notes as text in the chat, and show the finished file text after each change. Do not pretend a file was saved.

## Rules

- Nothing is invented. Every answer is cited, or says the files don't say.
- Short, plain language for a small-office reader.
- The plugin's own files are read-only: never write inside them, and never read another plugin's notes.
- If setup was already done (notes exist), say so, show `index_status`, and offer to add documents or reindex instead of starting over.
