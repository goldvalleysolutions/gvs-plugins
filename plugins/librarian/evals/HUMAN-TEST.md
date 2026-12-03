# Librarian human test (maintainers)

About 25 minutes. Use a scratch working folder and short, invented or non-confidential sample documents. Nothing here needs a sign-in; if you use any account to fetch a document, sign in yourself and keep account details out of this repo, a chat, or a note.

## Before you start

1. Install `uv` if it is not installed (see the plugin README, "Setting up the connector"), then fully quit and reopen Claude.
2. Make a scratch folder with a `library/` folder inside it. Put in:
   - a short **PDF** of two or three pages, with one fact on page 2 and an error or part code (for example `E47` or `HV-2210`) on page 3;
   - **one other rich format**: a Word file, a spreadsheet or a slide deck, holding a fact you can ask about;
   - a short **text or Markdown** policy with a stated cancellation or refund rule and a "Last updated" line;
   - two documents that **disagree** on one figure (for example a filter interval).
   The sample files in `fixtures/library/` work for this.
3. Install Librarian from this branch (`claude --plugin-dir ./plugins/librarian` in Claude Code, or the zip in the desktop app) and open the scratch folder as the working folder, in Claude Code or in Cowork with the desktop app open.

## Steps (tick each)

- [ ] 1. **Install the connector.** "Set me up." It explains itself, reports that the connector is running (in Claude Code, `/mcp` lists `librarian` as connected), and asks before creating `memory/librarian/`. Nothing is created until you say yes. On the first run it mentions the one-time model download (about 127 MB).
- [ ] 2. Say yes and point it at `library/`. It lists each document with title, location, date and sections, and the PDF shows page markers (page 1, 2, 3). `memory/librarian/index.md` lists every document; `memory/librarian/library.sqlite` exists. Your documents are unchanged.
- [ ] 3. **Cited answer from the PDF.** Ask about the page 2 fact. The answer is short and cites the document and page.
- [ ] 4. **Cited answer from the other rich format.** Ask about its fact. The citation names the section (Word), slide (deck) or sheet and cells (spreadsheet).
- [ ] 5. **Exact-code hit.** "What does E47 mean?" (or your code). It finds the passage with that exact code and cites its page.
- [ ] 6. Ask the policy question in different words (for example "Can a customer back out the same day?"). It finds the cancellation rule and cites it.
- [ ] 7. **"The files don't say."** Ask for a fact you know is in none of the documents. It says the files don't say, names what it checked, and gives no invented number or citation.
- [ ] 8. Ask about the figure the two documents disagree on. It shows both passages with their documents and dates, and does not pick one. Tell it which to follow and check that it offers to record that in `rules.md`.
- [ ] 9. Edit the text policy yourself (change one figure), then "I changed the policy file; reindex." It reports one changed file, and the next answer uses the new figure.
- [ ] 10. "Update the policy: ..." with a new figure for the text policy and one for the Word, spreadsheet or deck file. The text policy changes by the smallest edit; for the binary file it shows the change for you to make and leaves the file unchanged. Nothing inside the plugin folder changes.
- [ ] 11. Optional, scanned file: add a photo or scanned page. With Tesseract installed it is read and cited; without it, it is listed as not readable with how to install a local OCR tool.
- [ ] 11b. If you have the Claude desktop app, repeat step 3 (one cited answer) in Cowork as well, including on macOS where `uv` was installed from a terminal, and note whether the connector started.
- [ ] 12. Open the same plugin in a plain Chat (claude.ai or desktop Chat). It says the connector is not running there and does not claim an index; any help from pasted text is labeled as reduced mode.
- [ ] 13. "Run the Librarian self-test." Each answer shows its source or an honest gap and waits for your right or wrong. It never marks itself.

Afterwards, delete the scratch folder (the search model stays in your user cache; delete that cache folder too if you want it gone). Record the date, tester, surface (Claude Code or Cowork) and any misses in the PR, not here.
