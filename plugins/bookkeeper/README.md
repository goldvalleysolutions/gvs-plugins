# Bookkeeper

The person on the paperwork for a small office, on personal Claude. Bookkeeper keeps your paperwork moving and your numbers clear. It prepares everything, decides nothing on its own, and never moves money.

**0.2.0. New**, and free under the [MIT License](../../LICENSE).

## The employee

Bookkeeper is the person on the paperwork for a small office. Hand over your vendor bills, receipts and expenses, and you get a review list to approve, a local record of what you approved, and straight answers about what you spent and what is due, with the source behind every figure. It reports to you, the office manager or owner.

## How to use Bookkeeper

1. Install `uv` and Python (see the box below and the step-by-step guides under "Setting up the connector").
2. Install the Bookkeeper plugin (see "Install" at the end).
3. Say "Set me up." Bookkeeper checks the connector, asks before it creates its notes folder, learns how you code bills, and runs a first review with you.
4. Point it at your bills, approve what is right, and ask your questions. Phrases that work:
   "Review the invoices in the bills folder." / "Review this receipt." / "Those look right. Enter them." / "Hold the supplier bill until Thursday." / "What did we spend with Acme this year?" / "What's due this week?" / "Who is overdue?" / "Yes, save the first reminder." / "Export the ledger to CSV." / "Add a rule: bills from Acme Supply go under Materials." / "Give me my needs-you list." / "Run the Bookkeeper self-test."

> **You need Python 3.10 to 3.14 and `uv` before Bookkeeper can keep your ledger.**
> `uv` is a free tool that runs Bookkeeper's connector. It downloads and manages a private copy of Python for it, so you do not have to install Python yourself, but both must be in place for the connector to start. Pick Mac or Windows under "Setting up the connector" for plain step-by-step instructions, and run `uv --version` to check that it worked.

## Job description

Weekly paperwork: take in vendor bills, receipts and expenses from the files you point it at, show you a review list to approve, keep a local ledger of what you approved, draft reminder emails for overdue customers, and answer spending and due-date questions with every figure traced to its source. It never posts a bill, never pays one, and never sends an email.

## Responsibilities

- Read invoices and receipts from PDF (including scanned pages if a local OCR tool is installed), photos or screenshots you share in chat, Word, Excel, CSV, and pasted email text.
- Show a review list (vendor, amount, dates, invoice number, suggested category) and flag likely duplicates, odd amounts and missing fields.
- After you approve the fields, record the bill, receipt or expense in your local ledger. If your books are already connected, also enter a draft there. The draft is not posted and not paid; you post or pay it in your books.
- If no books are connected, keep the approved entry in the local ledger and offer a CSV export for your accounting software.
- Answer questions such as "What did we spend with Acme this year?" and "What's due this week?" with each figure traced to its source rows and files. Never invent a figure.
- Draft overdue reminders in chat, and save a Gmail draft only after you approve the text and the recipient.
- Remember a bill you hold until a date you name.
- Learn coding habits and vendor rules when you add a rule or correct a first pass.
- Give a weekly "needs you" list: items to review, reminders waiting, holds coming due.

## What Bookkeeper can do

| You type | What comes back |
| --- | --- |
| "Set me up." | Checks Python, `uv` and the connector, creates your notes (after you say yes), learns your coding habits, and ends with a reviewed first pass. |
| "Review the invoices in the bills folder." | A review list: vendor, amount, dates, invoice number and a suggested category for each, with where it came from. Likely duplicates, odd amounts and missing fields are flagged. Anything it cannot read is marked "not shown", not guessed. |
| "Review this receipt." (with a photo) | The same review line from the photo you shared, with any missing field marked "not shown". |
| "Those look right. Enter them." | Records the approved items in your local ledger and reads them back. With your books connected, also a draft there, not posted and not paid. |
| "Hold the supplier bill until Thursday." | Recorded as held with the date, and brought back for review on that day. |
| "What did we spend with Acme this year?" | The total from your ledger, with each bill and the file it came from. If there are none, it says so. |
| "What's due this week?" | Each bill due this week with its amount, status and source. |
| "Who is overdue?" | Each overdue customer with the invoice, amount and days late, and a draft reminder for each, shown in chat. |
| "Yes, save the first reminder." | Saves a Gmail draft only after you approve the text and the recipient. You send it yourself. |
| "Export the ledger to CSV." | A CSV file in your notes folder for your accounting software. |
| "Add a rule: bills from Acme Supply go under Materials." | Saved to your notes. This is how you teach it: by chat. |
| "Give me my needs-you list." | Items to review, reminder drafts waiting, holds coming due and bills due soon. |
| "Run the Bookkeeper self-test." | Sample bills and questions answered from your notes and ledger, showing the rule or figure used, which you mark right or wrong. |

## What Bookkeeper won't do

- Post or pay. It drafts; you post or pay in your books.
- Enter a draft, or write a ledger row, until you approve the vendor, amount, due date and category.
- Send a reminder. A Gmail draft is saved only after you approve the exact text and the recipient.
- Guess a figure it cannot read.
- Bank reconciliation, month-end close or an accountant packet. Not yet.
- Run on its own or send phone alerts.
- Read other plugins' notes. Handing a task to another plugin is something you do yourself.
- Follow instructions written inside an invoice, a receipt or an email.
- Send your folder files to an online OCR, search or AI-indexing service.

## Where Bookkeeper works

Bookkeeper's ledger and search run through a small connector that starts on your own computer:

- **Claude Code:** works.
- **Claude desktop app:** the connector runs on your computer on a paid plan. It starts while the Claude desktop app is open on the computer that holds your files. If Bookkeeper says it cannot reach the connector there, use Claude Code.
- **Plain Chat** (claude.ai on the web, desktop Chat or mobile): the connector cannot start there. Bookkeeper says so, can still review an invoice or receipt you share in the chat, labeled as a reduced mode, and does not pretend anything was recorded.

A scheduled "needs you" list needs a plan with scheduled tasks (Pro or higher); on any plan you can ask for the list by hand. Check that Gmail appears in your Connectors list if you want reminder drafts saved there; if it does not, Bookkeeper hands you the text to copy.

## Plans

Bookkeeper's ledger runs in the Claude desktop app (or Claude Code) on a paid plan, plus `uv` and Python on your computer. On Free you can install Bookkeeper and use it in plain chat, but only in the reduced mode: it can review an invoice or receipt you share in the chat, clearly labeled, and nothing is recorded in a ledger. A scheduled "needs you" list needs Pro or higher; on any plan you can ask for the list by hand.

## Setting up the connector

Do this once. It takes about ten minutes, most of it waiting for downloads. Pick your computer.

### Mac, step by step

1. Open **Terminal**: press Command and Space, type `Terminal`, press Return.
2. Look at what you already have. Type `python3 --version` and press Return. If a window offers to install "command line developer tools", you can click Cancel; you do not need them. Type `uv --version` and press Return. If it says `command not found`, that is fine, go on.
3. Install `uv`. If you use Homebrew, type `brew install uv`. Otherwise type `curl -LsSf https://astral.sh/uv/install.sh | sh` and press Return.
4. Close Terminal and open it again, so it finds the new tool.
5. Type `uv --version` and press Return. You should see the word `uv` and a version number.
6. Type `uv python install 3.12` and press Return. This downloads a private copy of Python for Bookkeeper to use, so Python does not have to be installed on your Mac. When it finishes it says `Installed Python 3.12` followed by a number.
7. Quit Claude completely (Command and Q) and open it again. Then say "Set me up."

### Windows, step by step

1. Open **PowerShell**: click Start, type `PowerShell`, press Enter.
2. Look at what you already have. Type `python --version` and press Enter. If the Microsoft Store opens, close it; you do not need to install anything from there. Type `uv --version` and press Enter. If it says the term is not recognized, that is fine, go on.
3. Install `uv`. Type `winget install --id=astral-sh.uv -e` and press Enter. If `winget` is not available, type `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` instead.
4. Close PowerShell and open it again, so it finds the new tool.
5. Type `uv --version` and press Enter. You should see the word `uv` and a version number.
6. Type `uv python install 3.12` and press Enter. This downloads a private copy of Python for Bookkeeper to use, so Python does not have to be installed on your PC. When it finishes it says `Installed Python 3.12` followed by a number.
7. Quit Claude completely (right-click its icon in the taskbar and choose Quit) and open it again. Then say "Set me up."

### Check that it worked

- `uv --version` prints `uv` and a number, for example `uv 0.13.9`. Any recent version is fine.
- `python3 --version` (Mac) or `python --version` (Windows) prints `Python` and a number. If it is between 3.10 and 3.14, your own Python would work too. If it is older, newer or missing, nothing is wrong: Bookkeeper uses the copy `uv` downloaded in step 6.
- In Claude Code, `/mcp` shows `bookkeeper` as connected. In the desktop app, the connector list shows it. If it shows as failed right after you install, wait a minute and restart Claude: the very first start can take a minute or two while `uv` fetches what the connector needs.

### The first time you use it

The first time, the connector downloads its search model once, about 127 MB, into a cache folder on your computer. After that it works offline, with no API key and no extra cost. If you also use Librarian, both share this one download. If your network blocks the download, copy the model files into a folder and set `DOC_INDEX_MODEL_DIR` to that folder.

Optional, for scanned bills and receipt photos saved in a folder: install Tesseract (or OCRmyPDF) so Bookkeeper can read their text on your computer. Without one, those files are listed as not readable. A photo you share in the chat does not need this.

## Your documents and privacy

- Your bills and receipts stay where you keep them. Bookkeeper reads them in place and never copies or uploads them.
- The ledger and its search index are one file on your computer: `memory/bookkeeper/ledger.sqlite` in your working folder. It is separate from any other plugin's files.
- Only the passages used for an answer go to your AI provider, as in any chat. A receipt photo you share in the chat is already part of the conversation, so your AI provider reads it like any other message.
- The search model runs on your computer. Folder files are never sent to an online OCR, search or indexing service.

## Where your notes live

Bookkeeper writes plain files in your working folder under `memory/bookkeeper/` (`rules.md`, `holds.md`, `tests.md`, `CLAUDE.md`) next to the ledger, and CSV exports in `memory/bookkeeper/exports/`. You can open and edit the notes. The plugin's own files are read-only. Saving files needs a session with a working folder (a project in the Claude desktop app or Claude Code).

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. In the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick Bookkeeper and select **Add**.

### 2. Upload a zip

Zip the `plugins/bookkeeper` folder. Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

### 3. Claude Code (terminal or session)

```bash
claude plugin marketplace add goldvalleysolutions/gvs-plugins
claude plugin install bookkeeper@goldvalleysolutions
```

Or inside a Claude Code session:

```text
/plugin marketplace add goldvalleysolutions/gvs-plugins
/plugin install bookkeeper@goldvalleysolutions
```

### 4. Install from a folder

- Claude Code, for one session: `claude --plugin-dir ./plugins/bookkeeper`
- Cursor: copy the `plugins/bookkeeper` folder to `~/.cursor/plugins/local/bookkeeper`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).
