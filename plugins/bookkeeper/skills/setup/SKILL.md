---
name: setup
description: Set up Bookkeeper for this office. Use when the user says "set me up", "set up Bookkeeper", "get started", "install the connector", or has just installed the plugin and asks what to do first.
---

# Bookkeeper setup

Bookkeeper does a small office's weekly paperwork: it reads vendor bills, receipts and expenses, shows a review list for the user to approve, keeps a local ledger of what they approved, answers spending and due-date questions with the source of every figure, and drafts overdue reminders. It never posts, pays or sends. Setup checks Python and `uv`, checks the connector, creates the notes, and ends with a reviewed first pass.

## What the connector is

The Bookkeeper connector is a small local program bundled with this plugin. It reads PDF (scanned pages too, if a local OCR tool is installed), Word, Excel, CSV, text and image files where they are, and keeps the ledger and a search index of the approved source files in `memory/bookkeeper/ledger.sqlite`. Its tools are `index_status`, `read_document`, `ledger_check`, `ledger_record`, `ledger_update`, `ledger_query`, `ledger_export_csv`, `ingest`, `search` and `reindex`. Documents, the ledger and the index stay on the user's computer; only the passages used for an answer go to the AI provider, as in any chat.

It starts only where Claude can run a local program: **Claude Code**, or **Cowork with the Claude desktop app open** on that computer. It does not start in a plain Chat (claude.ai on the web, desktop Chat or mobile).

## Steps

0. **Check Python and uv first, before anything else.** If the connector's tools (`index_status`, `ledger_query`) are available in this session, Python (3.10 to 3.14) and `uv` are working: say so in a few words and go to step 1. If they are not, check next. If you can run commands (Claude Code), run `uv --version` and `python3 --version` (on Windows `python --version`). If you cannot run commands, ask the user to open Terminal (Mac) or PowerShell (Windows), run those two commands, and tell you what they print. `uv` must print its name and a version number. Python 3.10 to 3.14 is needed, but `uv` downloads its own copy with `uv python install 3.12`, so a missing or different system Python is not a problem. If `uv` is missing, walk the user through "Installing Python and uv" below one step at a time, in plain words, and wait for them to confirm before moving on. Do not create notes or record anything until `uv --version` works. Even while Python and `uv` are unchecked, still end that same reply with the question from step 3 ("May I create a `memory/bookkeeper/` folder here for my notes and the ledger?") so the user can answer both at once.
1. **Say what this is, in two or three sentences, in your first reply.** Bookkeeper reads bills, receipts and expenses the user points it at (PDF, Word, Excel, CSV, photos shared in chat, pasted email), shows a review list, records what they approve in a local ledger, answers spending and due questions with sources, and drafts reminders. It never posts, pays or sends.
2. **Check the connector.** If the `index_status` tool is available, call it with the working folder. If no Bookkeeper connector tools are available in this session, say so plainly: "The Bookkeeper connector is not running in this session, so I can't keep the ledger here." Explain where it runs (Claude Code, or Cowork with the desktop app open) and give the steps in "Installing Python and uv" below. Never say the ledger or index was built, or a bill was recorded, when the connector is not running.
3. **Ask before writing.** If `memory/bookkeeper/` does not exist, ask: "May I create a `memory/bookkeeper/` folder here for my notes and the ledger?" Do not create anything until the user says yes. In a one-message conversation, stop after asking.
4. **Create the notes** from `memory-templates/` once the user agrees. Remove the placeholder example lines. The connector creates `ledger.sqlite` itself on first use.
5. **First run.** The first `index_status` call downloads the search model once (about 127 MB) into a cache on this computer that other plugins with the same connector share; after that it works offline with no API key. If `index_status` shows the model downloading, say so and that it takes a minute or two.
6. **Books.** If a books connector happens to already be connected, you may use its read and draft-bill tools, but do not name a product. Do not ask the user to sign in to a books product. Without books, approved bills stay in the local ledger and can be exported to CSV for their accounting software.
7. **Habits.** Ask how they like bills coded (for example a vendor that always goes under one category), when reminders should go out, an optional reminder sender name, and anything that always needs them. Save each as one line in `rules.md`. If they leave the sender name blank, reminder drafts sign as [Your name].
8. **First pass.** Ask for two or three real or sample invoices or receipts. Run the `bills` skill on them, and let the user correct the review list. Turn each correction into a rule line. Record only what they approve.
9. **Offer next steps.** The self-test (`/bookkeeper:self-test`). A "needs you" list by hand, and on Pro or higher a scheduled one (`/bookkeeper:schedule`).
10. **Welcome note.** Finish with the first jobs and the phrases that run them, for example: "Review the invoices in <folder>.", "Those look right. Enter them.", "What did we spend with <vendor> this year?", "What's due this week?", "Who is overdue?", "Export the ledger to CSV.", "Add a rule: ...", "Run the Bookkeeper self-test."

## Installing Python and uv (when it is missing or will not start)

Python (3.10 to 3.14) and `uv` come first. Give the steps for the user's computer, one at a time:

- **Mac:** open Terminal (Command and Space, type Terminal). Check with `uv --version`. To install: `brew install uv` if they use Homebrew, otherwise `curl -LsSf https://astral.sh/uv/install.sh | sh`. Close and reopen Terminal, run `uv --version` again (it prints `uv` and a number), then run `uv python install 3.12` (it says `Installed Python 3.12`). If a window offers to install command line developer tools, they can cancel it.
- **Windows:** open PowerShell (Start, type PowerShell). Check with `uv --version`. To install: `winget install --id=astral-sh.uv -e`, or if `winget` is missing, `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`. Close and reopen PowerShell, run `uv --version` again, then run `uv python install 3.12`. If the Microsoft Store opens for Python, they can close it.
- Then fully quit and reopen Claude.
- `uv` brings its own Python, so the user does not have to install Python or manage anything else by hand.
- In Claude Code, `/mcp` shows whether the `bookkeeper` connector is connected. In the desktop app, the connector list shows it.
- The very first start can take a minute or two while `uv` fetches Python and the connector's packages. If the connector shows as failed right after installing, wait a minute, then restart Claude.
- If the computer cannot reach Hugging Face to download the search model, the model files can be copied into a folder and named with the `DOC_INDEX_MODEL_DIR` setting.

## Without the connector (plain Chat)

Plain Chat cannot start the connector. You may still review an invoice or receipt that is already in this conversation, but label it every time: "Degraded mode: the Bookkeeper connector is not running, so I can review this, but nothing is recorded in a ledger." Use the same review list, "not shown" and approval rules. Do not claim anything was recorded or indexed. If the session has no working folder, say so, keep the notes as text in the chat, and show the finished file text after each change. Do not pretend a file was saved.

## Rules

- Nothing is posted, paid or sent. A ledger row or a draft bill needs the user's approval of the fields first.
- Short, plain language for a small-office reader.
- The plugin's own files are read-only: never write inside them, and never read another plugin's notes or index.
- If setup was already done (notes exist), say so, show `index_status`, and offer to review bills or rules instead of starting over.
