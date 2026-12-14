# Changelog

## 0.2.0

- New: a bundled local connector builds a search index of your documents on your computer. It reads PDF, Word, Excel and CSV, PowerPoint, HTML, images and text or Markdown files where they are, without copying them.
- Answers cite the page, slide, sheet and cell range, or section they came from.
- Search combines exact words (part numbers and error codes such as `HV-2210` or `E47` match exactly) with search by meaning, so a question in different words still finds the right passage. When neither finds a good match, Librarian says the files don't say.
- Re-indexing only reads new or changed files and drops removed ones.
- Scanned pages and images are read with a local OCR tool (Tesseract or OCRmyPDF) if one is installed; otherwise they are listed as not readable, with how to fix it. Librarian never uses an online OCR service.
- The first run downloads the search model once (about 127 MB) into a cache on your computer. It is not part of the plugin.
- Needs Python 3.10 to 3.14 and `uv`. `uv` downloads and manages a private copy of Python, so you do not install Python yourself. The README has step-by-step installs for Mac and Windows with a quick check, and Setup checks for both first and walks you through them.
- Runs in Claude Code, or Cowork with the Claude desktop app open. Plain Chat cannot start the connector; Librarian says so and offers a clearly labeled reduced mode.
- Policy updates edit text and Markdown documents only; for PDF, Word, Excel or slides Librarian shows the change for you to make.
- Your documents and the index stay on your computer. Only the passages used for an answer go to your AI provider.

## 0.1.0

- First release. Skills: setup, library, schedule, self-test.
- Local notes templates (index, rules, tests) under `memory/librarian/`.
- Every answer is cited or says the files don't say. Documents that disagree are shown, not decided.
- The stale list uses the date written in each document, and undated files go in "age unknown". No file-date fallback.
- Works with text and Markdown files; for PDF or Word, save a copy as text.
- Bump the Last updated line and the index date only as part of a policy update the user approved.
