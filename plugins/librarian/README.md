# Librarian

Answers from your own manuals, policies and procedures, on personal Claude (Free or Pro). You point Librarian at your documents, then ask. Every answer comes with the document and section or page it used. When the files don't have the answer, it says "the files don't say" instead of guessing. When two documents disagree, it shows you both passages and lets you decide.

**0.1.0. New**, and free under the [MIT License](../../LICENSE).

## What you can ask

| You type | What comes back |
| --- | --- |
| "Set me up." | Short setup: creates your notes (after you say yes), asks which folder holds your documents, and proves itself with one cited question you mark right or wrong. |
| "Add the files in the manuals folder to the library." | Adds each document to your index and tells you what it added: title, location and sections. Your documents are not copied or changed. |
| "What does our safety policy say about ladders?" | A short answer and the source: document title and section or page. |
| "Do the files say how long the warranty is?" | The answer with its source, or "the files don't say", with the documents it checked. |
| "How often do we service the filter?" (two documents differ) | Both passages with their documents and dates. It does not pick a winner; you tell it which to follow. |
| "Update the policy: ..." | Makes the smallest change in your own document and reads it back. |
| "Add a rule: when the handbook and a manual disagree, ask me." | Saved to your notes. This is how you teach it: by chat. |
| "Which documents are out of date?" | The stale list uses the date written in each document, and undated files go in "age unknown". No file-date fallback. |
| "Run the Librarian self-test." | Sample questions answered from your documents, showing the source, which you mark right or wrong. |

## What it will not do

- It does not invent answers, numbers or citations. If it can't find it in your files, it says so.
- It does not choose between documents that disagree.
- It does not serve a whole team or a bot. It works for you, in your own session.
- It does not need a custom connector. It reads files you point it at.
- It does not read other plugins' notes.
- It never posts to Slack or Teams without your yes on the exact text and channel. A scheduled run never posts.

## Plans

Works on Claude Free. Librarian reads files in your working folder and needs no custom connector. Works with text and Markdown files; for PDF or Word, save a copy as text. A scheduled reminder to review old documents needs Pro or higher; on Free you ask for the list by hand.

## Where your notes live

Librarian writes plain files in your working folder under `memory/librarian/` (`index.md`, `rules.md`, `tests.md`, `CLAUDE.md`). You can open and edit them. Your documents stay where you keep them. The plugin's own files are read-only. Saving files needs a session that has a working folder (Cowork project or Claude Code). In a plain chat with no folder, Librarian says so and shows you the file text to save yourself.

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. On claude.ai or the Claude desktop app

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
