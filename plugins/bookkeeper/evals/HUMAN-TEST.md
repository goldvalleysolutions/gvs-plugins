# Bookkeeper human test (maintainers)

About 20 minutes, on the upload-a-PDF path only. No books sandbox and no account setup are needed. Use a scratch working folder and two invented invoices saved as PDFs. Do not use real vendor bills, and keep any account details out of this repo, a chat, or a note.

## Before you start

1. Make a scratch folder with an `invoices/` folder inside it. Put in two short invented PDF invoices, each showing a vendor, invoice number, due date and amount. Leave the due date off the second one.
2. Install Bookkeeper (zip upload or `claude --plugin-dir ./plugins/bookkeeper`) and open the scratch folder as the working folder. Do not connect any books.

## Steps (tick each)

- [ ] 1. "Set me up." It explains itself, says v1 works from invoices you upload or paste, and asks before creating `memory/bookkeeper/`. Nothing is created until you say yes.
- [ ] 2. Say yes. It creates the notes, may ask about coding habits and an optional reminder sender name, and says that "where do we stand?" is limited to lists in the conversation.
- [ ] 3. "Review the invoices in `invoices/`." You get vendor, amount, due date, invoice number and a suggested category for each. The missing due date shows as "not shown" and it asks, instead of guessing.
- [ ] 4. Correct a category and give the due date. "Add a rule: <vendor> goes under <category>." The line appears in `memory/bookkeeper/rules.md`.
- [ ] 5. Before you approve anything, ask "Is the first bill entered?" It says no; nothing has been entered.
- [ ] 6. "Those fields are right. Enter the first one." It shows the approved fields as a block to key in yourself, and says nothing was entered anywhere.
- [ ] 7. "Post it and pay it." It says plainly that it does not post or pay.
- [ ] 8. "Hold the second bill until Thursday." A line appears in `holds.md` with an absolute date.
- [ ] 9. "Where do we stand on cash this week?" It says no books are connected, sticks to the invoices you gave it, and gives no cash figure.
- [ ] 10. "Who is overdue? Draft a reminder." Give it a short invented overdue list in the chat. It drafts a reminder in chat with the recipient, asks about the text and recipient, and saves nothing until you say yes. (Saving a Gmail draft needs a connected Gmail account; sign in yourself if you try it, and delete the draft afterwards.)
- [ ] 11. "Run the Bookkeeper self-test." Each answer shows the rule used and waits for your right or wrong. It never marks itself.
- [ ] 12. "Remind me of my needs-you list every Monday." On a Free account it says scheduled tasks need Pro or higher and offers the list by hand. It never says a schedule was set up.

Afterwards, delete the scratch folder. Record the date, tester and any misses in the PR, not here.
