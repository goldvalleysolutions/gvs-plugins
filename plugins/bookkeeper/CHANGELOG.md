# Changelog

## 0.2.0

- New: a bundled local connector (the same one Librarian uses) reads bills, receipts and expenses from PDF (scanned pages too, with a local OCR tool), Word, Excel and CSV files where they are. Receipt photos shared in chat and pasted email text work as before.
- New: a local ledger. After you approve the vendor, amount, due date and category, each bill, receipt or expense is recorded in `memory/bookkeeper/ledger.sqlite` with its source file and page, sheet and cells, or section. Statuses: approved, held, or drafted in books.
- Review lists flag likely duplicates (same vendor and invoice number, or same vendor, amount and date), odd amounts and missing fields. A missing field is "not shown", never filled in. A likely duplicate is not recorded twice.
- "What did we spend with Acme this year?" and "What's due this week?" are answered from the ledger, with each figure traced to its rows and files. No matching rows means it says so.
- No books connected: approved entries stay in the local ledger, and you can export them to CSV for your accounting software. With books connected, a draft is entered there after approval, never posted or paid.
- Needs Python 3.10 to 3.14 and `uv`. `uv` downloads and manages a private copy of Python, so you do not install Python yourself. The README has step-by-step installs for Mac and Windows with a quick check, and Setup checks for both first.
- Runs in Claude Code, or Cowork with the Claude desktop app open. Plain Chat cannot start the connector; Bookkeeper says so and offers a clearly labeled reduced mode.
- The first run downloads the search model once (about 127 MB) into a cache on your computer, shared with Librarian if you use both. It is not part of the plugin.
- Your documents, the ledger and the index stay on your computer. Only the passages used for an answer go to your AI provider.
- README rewritten as a job description.

## 0.1.0

- First release. Skills: setup, bills, reminders, standings, schedule, self-test.
- Local notes templates (rules, holds, tests) under `memory/bookkeeper/`.
- Never posts, pays or sends. A draft bill needs approval of its fields first; reminders become Gmail drafts only after a yes on the text and recipient.
- Works from invoices you upload or paste. A ready-to-enter draft is prepared after you approve the fields.
- Reminder drafts sign with the optional sender name in rules.md, or [Your name] if that line is blank.
