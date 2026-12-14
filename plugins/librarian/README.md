# Librarian

Your office's document librarian, on personal Claude. Librarian knows your manuals, policies, price lists and written procedures, answers questions from them with the page or section it used, and tells you plainly when the files don't say.

**0.2.0. New**, and free under the [MIT License](../../LICENSE).

## The employee

Librarian is a careful records clerk who has read every document you handed over and never guesses. Ask a question and you get a short answer with its source. If the answer is not in your documents, you hear "the files don't say", not a made-up number. If two documents disagree, you see both and you decide.

## How to use Librarian

1. Install `uv` and Python (see the box below and the step-by-step guides under "Setting up the connector").
2. Install the Librarian plugin (see "Install" at the end).
3. Say "Set me up." Librarian checks the connector, asks before it creates its notes folder, and asks which folder holds your documents.
4. Ask questions in your own words. Every answer comes with its source, or "the files don't say".

> **You need Python 3.10 to 3.14 and `uv` before Librarian can search your documents.**
> `uv` is a free tool that runs Librarian's connector. It downloads and manages a private copy of Python for it, so you do not have to install Python yourself, but both must be in place for the connector to start. Pick Mac or Windows under "Setting up the connector" for plain step-by-step instructions, and run `uv --version` to check that it worked.

## Job description

Keep the office's documents searchable and answer questions from them, with a citation every time.

## Responsibilities

- Read the documents and folders you point it at: PDF, Word, Excel and CSV, PowerPoint, web pages saved as HTML, images, and text or Markdown files.
- Keep a search index of those documents on your computer, and update it when files are added, changed or removed.
- Answer questions with the document and its page, slide, sheet and cell range, or section.
- Find exact part numbers and error codes (for example `HV-2210` or `E47`), and also find the right passage when you ask in different words.
- Show both passages when two documents disagree, and record which one your team follows once you say.
- Make an approved policy change in your own text documents, and show you the change to make in PDF, Word, Excel or slide files.
- List documents that have not been updated in a year, using the date written in each document.
- Run a self-test you mark right or wrong.

## What Librarian can do

| You type | What comes back |
| --- | --- |
| "Set me up." | Short setup: checks the connector, creates your notes (after you say yes), asks which folder holds your documents, and proves itself with one cited question you mark right or wrong. |
| "Add the files in the manuals folder to the library." | Indexes each document and tells you what it added: title, location, date and sections, with its pages, slides or sheets. Your documents are not copied or changed. |
| "What does error E47 mean?" | The passage with the exact code, and its source, for example "Pump Service Manual, page 3". |
| "Can a customer back out the same day?" | Finds the cancellation policy even though you used different words, and cites it. |
| "How much is a filter clean?" | The price from your price list, with the sheet and cells it came from. |
| "Do the files say how long the warranty is?" | The answer with its source, or "the files don't say", with the documents it checked. |
| "How often do we replace the filter?" (two documents differ) | Both passages with their documents and dates. It does not pick a winner; you tell it which to follow. |
| "I updated the price list. Reindex." | Reads only new or changed files and drops removed ones, then tells you what changed. |
| "Update the policy: ..." | In a text or Markdown document, makes the smallest change and reads it back. In a PDF, Word, Excel or slide file, shows you the exact change to make yourself. |
| "Add a rule: when the handbook and a manual disagree, ask me." | Saved to your notes. This is how you teach it: by chat. |
| "Which documents are out of date?" | Documents not updated in a year, using the date written in each one. Undated files go in "age unknown". |
| "Run the Librarian self-test." | Sample questions answered from your documents, showing the source, which you mark right or wrong. |

## What Librarian won't do

- Invent answers, numbers or citations. If it can't find it in your files, it says so.
- Choose between documents that disagree.
- Rewrite a PDF, Word, Excel or slide file. It shows you the change instead.
- Send your documents to an online search, OCR or AI-indexing service.
- Serve a whole team or a bot. It works for you, in your own session.
- Read other plugins' notes.
- Post to Slack or Teams without your yes on the exact text and channel. A scheduled run never posts.

## Where Librarian works

Librarian's search runs through a small connector that starts on your own computer:

- **Claude Code:** works.
- **Claude desktop app:** the connector runs on your computer on a paid plan. It starts while the Claude desktop app is open on the computer that holds your documents. If Librarian says it cannot reach the connector there, use Claude Code.
- **Plain Chat** (claude.ai on the web, desktop Chat or mobile): the connector cannot start there. Librarian says so, and can still help from a few text files you share in the chat, clearly labeled as a reduced mode, not a search index.

A scheduled reminder to review old documents needs a plan with scheduled tasks (Pro or higher); on any plan you can ask for the list by hand.

## Plans

Librarian's full search runs in the Claude desktop app (or Claude Code) on a paid plan, plus `uv` and Python on your computer. On Free you can install Librarian and use it in plain chat, but only in the reduced mode: answers from a few text files you share in the chat, clearly labeled, with no search index. A scheduled reminder needs Pro or higher; on any plan you can ask for the list by hand.

## Setting up the connector

Do this once. It takes about ten minutes, most of it waiting for downloads. Pick your computer.

### Mac, step by step

1. Open **Terminal**: press Command and Space, type `Terminal`, press Return.
2. Look at what you already have. Type `python3 --version` and press Return. If a window offers to install "command line developer tools", you can click Cancel; you do not need them. Type `uv --version` and press Return. If it says `command not found`, that is fine, go on.
3. Install `uv`. If you use Homebrew, type `brew install uv`. Otherwise type `curl -LsSf https://astral.sh/uv/install.sh | sh` and press Return.
4. Close Terminal and open it again, so it finds the new tool.
5. Type `uv --version` and press Return. You should see the word `uv` and a version number.
6. Type `uv python install 3.12` and press Return. This downloads a private copy of Python for Librarian to use, so Python does not have to be installed on your Mac. When it finishes it says `Installed Python 3.12` followed by a number.
7. Quit Claude completely (Command and Q) and open it again. Then say "Set me up."

### Windows, step by step

1. Open **PowerShell**: click Start, type `PowerShell`, press Enter.
2. Look at what you already have. Type `python --version` and press Enter. If the Microsoft Store opens, close it; you do not need to install anything from there. Type `uv --version` and press Enter. If it says the term is not recognized, that is fine, go on.
3. Install `uv`. Type `winget install --id=astral-sh.uv -e` and press Enter. If `winget` is not available, type `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` instead.
4. Close PowerShell and open it again, so it finds the new tool.
5. Type `uv --version` and press Enter. You should see the word `uv` and a version number.
6. Type `uv python install 3.12` and press Enter. This downloads a private copy of Python for Librarian to use, so Python does not have to be installed on your PC. When it finishes it says `Installed Python 3.12` followed by a number.
7. Quit Claude completely (right-click its icon in the taskbar and choose Quit) and open it again. Then say "Set me up."

### Check that it worked

- `uv --version` prints `uv` and a number, for example `uv 0.13.9`. Any recent version is fine.
- `python3 --version` (Mac) or `python --version` (Windows) prints `Python` and a number. If it is between 3.10 and 3.14, your own Python would work too. If it is older, newer or missing, nothing is wrong: Librarian uses the copy `uv` downloaded in step 6.
- In Claude Code, `/mcp` shows `librarian` as connected. In the desktop app, the connector list shows it. If it shows as failed right after you install, wait a minute and restart Claude: the very first start can take a minute or two while `uv` fetches what the connector needs.

### The first time you use it

The first time, the connector downloads its search model once, about 127 MB, into a cache folder on your computer. After that it works offline, with no API key and no extra cost. If your network blocks the download, copy the model files into a folder and set `DOC_INDEX_MODEL_DIR` to that folder.

Optional, for scanned pages and photos of documents: install Tesseract (or OCRmyPDF) so Librarian can read their text on your computer. Without one, those files are listed as not readable.

## Your documents and privacy

- Your documents stay where you keep them. Librarian reads them in place and never copies or uploads them.
- The search index is one file on your computer: `memory/librarian/library.sqlite` in your working folder.
- Only the passages used for an answer go to your AI provider, as in any chat.
- The search model runs on your computer. Librarian uses no online OCR, search or indexing service.

## Where your notes live

Librarian writes plain files in your working folder under `memory/librarian/` (`index.md`, `rules.md`, `tests.md`, `CLAUDE.md`) next to the index. You can open and edit them; the document table in `index.md` is kept in sync for you. The plugin's own files are read-only.

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. In the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick Librarian and select **Add**.

### 2. Upload a zip

Zip the `plugins/librarian` folder. Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

### 3. Claude Code (terminal or session)

```bash
claude plugin marketplace add goldvalleysolutions/gvs-plugins
claude plugin install librarian@goldvalleysolutions
```

Or inside a Claude Code session:

```text
/plugin marketplace add goldvalleysolutions/gvs-plugins
/plugin install librarian@goldvalleysolutions
```

### 4. Install from a folder

- Claude Code, for one session: `claude --plugin-dir ./plugins/librarian`
- Cursor: copy the `plugins/librarian` folder to `~/.cursor/plugins/local/librarian`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).
