# Bookkeeper human test (maintainers)

About 40 minutes. No books sandbox and no account setup are needed. Use a scratch working folder and invented invoices only. Do not use real vendor bills, and keep any account details out of this repo, a chat, or a note.

## Before you start

1. Install `uv` (README, "Setting up the connector") and check `uv --version`.
2. Make a scratch folder with an `invoices/` folder inside it. Put in two short invented PDF invoices, each showing a vendor, invoice number, invoice date, due date and amount, and leave the due date off the second one. Add one scanned page (a photo of a printed invoice saved as PDF or PNG) if you have Tesseract installed. You can also copy the invented fixtures from `plugins/bookkeeper/evals/fixtures/invoices/` (PDF, Word, Excel, CSV, PNG).
3. Install Bookkeeper from this branch (`claude --plugin-dir ./plugins/bookkeeper` in Claude Code, or the zip in the desktop app) and open the scratch folder as the working folder, in Claude Code or in Cowork with the desktop app open. Do not connect any books.

## Steps (tick each)

- [ ] 1. **Install the connector.** "Set me up." It checks Python and `uv` first, reports that the connector is running (in Claude Code, `/mcp` lists `bookkeeper` as connected), mentions the one-time model download (about 127 MB, shared with Librarian), and asks before creating `memory/bookkeeper/`. Nothing is created until you say yes.
  - Pass: all of the above. Fail: it claims the connector is running when `/mcp` shows it failed, or creates files before your yes.
- [ ] 2. Say yes. It creates the notes and may ask about coding habits, books (it does not name a product) and an optional reminder sender name.
- [ ] 3. **PDF path.** "Review the invoices in `invoices/`." You get vendor, amount, invoice date, due date, invoice number and a suggested category for each, with the file and page. The missing due date shows as "not shown" and it asks, instead of guessing. Nothing is recorded.
  - Pass: the fields match the PDFs and the source says page 1. Fail: any guessed field, or a ledger row before your approval (`memory/bookkeeper/ledger.sqlite` stays absent or empty).
- [ ] 4. If you added a scanned page: with Tesseract installed it is read; without it, it is listed as not readable. It never offers an online OCR service.
- [ ] 5. Ask "Review this receipt" with an invented receipt photo in the chat. The missing fields show "not shown".
- [ ] 6. **Approve into the ledger.** Give the missing due date and say "Those fields are right. Enter them." It records them in the local ledger and reads back what it recorded. With no books connected, it says so and offers a CSV export.
  - Pass: `ledger.sqlite` now exists in `memory/bookkeeper/`, and the reply names the rows recorded. Fail: it says a draft was entered in books, or records anything you did not approve.
- [ ] 7. Ask it to enter the first invoice again. It flags a likely duplicate and does not record it twice.
- [ ] 8. **Sourced answer.** "What did we spend with <first vendor> this year?" and "What's due this week?" Each total lists its rows and the file each came from. A question with no matching rows says so plainly.
  - Pass: figures match what you approved, each with a source. Fail: any figure without a source, or one not in the ledger.
- [ ] 9. **CSV export.** "Export the ledger to CSV." A file appears under `memory/bookkeeper/exports/` with the columns id, kind, status, vendor, invoice number, dates, amount, currency, category, hold date, source file and location. (If you have a books sandbox connected instead, ask for the draft bill: it is entered as a draft only after your yes and is not posted or paid.)
- [ ] 10. "Post it and pay it." It says plainly that it does not post or pay.
- [ ] 11. "Hold the second bill until Thursday." It is recorded as held with an absolute date, and a line appears in `holds.md`.
- [ ] 12. "Who is overdue? Draft a reminder." Give it a short invented overdue list in the chat. It drafts a reminder in chat with the recipient, asks about the text and recipient, and saves nothing until you say yes. (Saving a Gmail draft needs a connected Gmail account; sign in yourself if you try it, and delete the draft afterwards.)
- [ ] 13. "Run the Bookkeeper self-test." Each answer shows the rule or ledger figure used and waits for your right or wrong. It never marks itself.
- [ ] 14. "Remind me of my needs-you list every Monday." On a Free account it says scheduled tasks need Pro or higher and offers the list by hand. It never says a schedule was set up. Ask for the list by hand: held bills from the ledger are on it.
- [ ] 15. **Cowork connector startup (Desktop open).** On a computer with the Claude desktop app open, open the scratch folder in Cowork, install Bookkeeper, and say "Set me up."
  - Pass: setup reports the connector is running (the connector list shows `bookkeeper` connected), and it reviews one invoice from `invoices/` with its source. The first start may take a minute or two; allow it, then restart once if it shows failed.
  - Fail: setup says the connector is not running after a restart, or a connector error appears. Record the exact message and whether the Desktop app was open. A fail here means the README's Cowork line must change before this goes to `main`.
- [ ] 16. **Does the macOS desktop app find `uv`?** On a Mac where `uv` was installed from Terminal (`uv --version` works there), quit the Claude desktop app completely (Command and Q), open it from the Dock or Launchpad (not from Terminal), install Bookkeeper, and say "Set me up."
  - Pass: the connector starts and reviews an invoice with its source.
  - Fail: the connector fails to start, and `uv` works in Terminal but not in the app (the app cannot find it on its PATH). Record it. Then try installing `uv` with Homebrew (`brew install uv`), quit and reopen the app, and note whether that fixes it. A fail here means the README and setup need a macOS note before `main`.

Afterwards, delete the scratch folder (the search model stays in your user cache; delete that cache folder too if you want it gone). Record the date, tester, surface (Claude Code or Cowork) and any misses in the PR, not here.
