# Librarian

Your office's document librarian, on personal Claude. Librarian knows your manuals, policies, price lists and written procedures, answers questions from them with the page or section it used, and tells you plainly when the files don't say.

**0.2.0. New**, and free under the [MIT License](../../LICENSE).

## The employee

Librarian is a careful records clerk who has read every document you handed over and never guesses. Ask a question and you get a short answer with its source. If the answer is not in your documents, you hear "the files don't say", not a made-up number. If two documents disagree, you see both and you decide.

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
- **Cowork:** the connector starts while the Claude desktop app is open on the computer that holds your documents. If Librarian says it cannot reach the connector there, use Claude Code.
- **Plain Chat** (claude.ai on the web, desktop Chat or mobile): the connector cannot start there. Librarian says so, and can still help from a few text files you share in the chat, clearly labeled as a reduced mode, not a search index.

A scheduled reminder to review old documents needs a plan with scheduled tasks (Pro or higher); on any plan you can ask for the list by hand.

## Setting up the connector

1. Install `uv`, a free tool that runs the connector and brings its own Python (3.10 to 3.14), so there is nothing else to install or manage.
   - macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv`)
   - Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` (or `winget install --id=astral-sh.uv -e`)
2. Quit and reopen Claude, then say "Set me up." Librarian checks that the connector is running. The very first start can take a minute or two while `uv` fetches what the connector needs; if it shows as failed, wait a minute and restart Claude.
3. The first time, the connector downloads its search model once, about 127 MB, into a cache folder on your computer. After that it works offline, with no API key and no extra cost.
4. Optional, for scanned pages and photos of documents: install Tesseract (or OCRmyPDF) so Librarian can read their text on your computer. Without one, those files are listed as not readable.

If your network blocks the model download, copy the model files into a folder and set `DOC_INDEX_MODEL_DIR` to that folder.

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
