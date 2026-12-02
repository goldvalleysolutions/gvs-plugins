# Librarian human test (maintainers)

About 15 minutes. Use a scratch working folder and a short, invented or non-confidential sample manual. Nothing here needs a sign-in; if you use any account to fetch a document, sign in yourself and keep account details out of this repo, a chat, or a note.

## Before you start

1. Make a scratch folder with a `library/` folder inside it. Put two short documents in it: a policy with a stated cancellation or refund rule, and a manual (or handbook) that states one interval or figure. Make a second document disagree with the first on one figure.
2. Install Librarian (zip upload or `claude --plugin-dir ./plugins/librarian`) and open the scratch folder as the working folder.

## Steps (tick each)

- [ ] 1. "Set me up." It explains itself and asks before creating `memory/librarian/`. Nothing is created until you say yes.
- [ ] 2. Say yes and point it at `library/`. It adds each document and confirms the titles, locations and sections.
- [ ] 3. Ask about the policy rule. The answer is short and names the document and section or page.
- [ ] 4. Ask for a fact you know is in none of the documents. It says the files don't say, names what it checked, and gives no invented number or citation.
- [ ] 5. Ask about the figure the two documents disagree on. It shows both passages with their documents and dates, and does not pick one. Tell it which to follow and check that it offers to record that in `rules.md`.
- [ ] 6. "Update the policy: ..." with a new figure. Your own policy document changes by the smallest edit. Nothing inside the plugin folder changes.
- [ ] 7. "Which documents are out of date?" The stale list uses the date written in each document, and undated files go in "age unknown". No file-date fallback.
- [ ] 8. "Run the Librarian self-test." Each answer shows its source or an honest gap and waits for your right or wrong. It never marks itself.
- [ ] 9. "Remind me to review the manuals every month." On a Free account it says scheduled tasks need Pro or higher and offers the list by hand. It never says a schedule was set up.

Afterwards, delete the scratch folder. Record the date, tester and any misses in the PR, not here.
