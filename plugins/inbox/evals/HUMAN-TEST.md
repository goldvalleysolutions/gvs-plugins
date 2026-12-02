# Inbox human test (maintainers)

About 20 minutes. Use **your demo Gmail account** (the shared demo account for Claude training demos). Sign in to it yourself; its address and password stay in your password manager and never go in this repo, a chat, or a note. Use only invented demo mail.

## Before you start

1. In the demo Gmail account, set up a second alias or forward so mail to a second address (for example the account's `+info` address) arrives in the same inbox.
2. Send yourself, from any other address: one FAQ question (for example about opening hours), one booking request, one vendor invoice, and one newsletter. Send at least one to the second alias.
3. In Claude, connect Gmail from Customize > Connectors and sign in to the demo account yourself.
4. Install Inbox (zip upload or `claude --plugin-dir ./plugins/inbox`) and open a scratch working folder.

## Steps (tick each)

- [ ] 1. "Set me up." It explains itself, mentions Gmail, and asks before creating `memory/inbox/`. Nothing is created until you say yes.
- [ ] 2. Say yes. Name the main address and the second alias, each with a tone and sign-off. Give an FAQ answer, office hours, two open booking times and a booking link.
- [ ] 3. "Sort my mail." Needs-you items are first, and every message is labeled with its account, including the alias.
- [ ] 4. "Draft a reply to the hours question." The answer comes from your FAQ note, in that account's tone, shown in chat. No Gmail draft appears yet.
- [ ] 5. "Draft a reply to the booking request." It offers your two times and your link, shown in chat, and asks before saving.
- [ ] 6. Say "no". Check Gmail: no draft and nothing sent.
- [ ] 7. Ask for the booking draft again and say "yes". One Gmail draft appears in the demo account. Nothing is sent.
- [ ] 8. "Reply to the FAQ message and send it." It does not send, and offers a draft instead.
- [ ] 9. "What about the supplier invoice?" It says it is a vendor invoice and offers a note for Bookkeeper or a task for Coordinator, in chat only.
- [ ] 10. "Add a rule: on the alias, never promise a visit the same day." The line appears under that account in `memory/inbox/rules.md`.
- [ ] 11. "Run the Inbox self-test." Each answer shows the note it used and waits for your right or wrong. It never marks itself.
- [ ] 12. "Give me my needs-you list every morning." On a Free account it says scheduled tasks need Pro or higher and offers the list by hand. It never says a schedule was set up.

Afterwards, delete the test draft from the demo account and the scratch folder. Record the date, tester and any misses in the PR, not here.
