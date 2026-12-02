---
name: setup
description: Set up Inbox for this office. Use when the user says "set me up", "set up Inbox", "get started", or has just installed the plugin and asks what to do first.
---

# Inbox setup

Inbox sorts the user's mail, puts what needs them at the top, and drafts replies for them to approve. Setup creates its notes, names the accounts to watch, learns the office's standing instructions, and ends with two corrected drafts.

## Notes folder

Inbox keeps everything it learns as plain files in the user's working folder, under `memory/inbox/`: `CLAUDE.md` (short hot cache), `accounts.md`, `rules.md`, `faq.md`, `tests.md`. Starter copies are in this plugin's `memory-templates/` folder; they hold no office data. The plugin's own files are read-only: never write inside them, and never read another plugin's notes.

If this session cannot read or write files in a working folder (for example a plain chat with no folder), say so in one sentence. Keep the notes as text in the chat, show the finished file text after each change, and suggest Cowork or Claude Code for saving them. Do not pretend a file was saved.

## Steps

1. **Say what this is, in two or three sentences, in your first reply.** Inbox reads mail through the Gmail connector from the accounts the user names, labels each message with its account, puts what needs them at the top, and drafts FAQ and booking replies from their notes. It never sends mail. A draft appears in chat first, and it is saved as a Gmail draft only after the user says yes.
2. **Ask before writing.** If `memory/inbox/` does not exist, ask: "May I create a `memory/inbox/` folder here for my notes?" Do not create anything until the user says yes. In a one-message conversation, stop after asking.
3. **Create the notes** from `memory-templates/` once the user agrees. Remove the placeholder example lines.
4. **Gmail.** Ask whether Gmail is connected. If not, say it connects from Customize > Connectors. Offer to carry on with mail the user pastes into the chat. Never invent mail.
5. **Accounts.** Ask which accounts or aliases to watch, for example the main address plus info@ and support@. For each one, save in `accounts.md`: the address, a short label, what it is for, its tone, and where its mail is routed (needs the user, can wait, or someone else).
6. **Standing instructions.** Ask, and save one line each in `rules.md`: what never to promise, that nothing is sent, office hours, service area, prices the user is happy to quote, how to handle a booking request (the open times to offer and the booking link), and anything that always needs the user. Save FAQ answers in `faq.md`, one question and answer each. Keep `CLAUDE.md` short and in step.
7. **Website forms.** Treat a message as website-form mail only if the user names a fixed from-address or subject tag for it now. Save that in `accounts.md`. Without one, never guess that a message came from a form.
8. **First pass.** Using real mail (or samples the user pastes), sort it once, then draft one FAQ reply and one booking reply in chat. Let the user correct them, and update the notes with each correction.
9. **Offer next steps.** The self-test (`/inbox:self-test`). A "needs you" list by hand any time, and on Pro or higher a scheduled one (`/inbox:schedule`).
10. **Welcome note.** Finish with the first jobs and the phrases that run them, for example: "Sort my mail.", "Draft a reply to <name>.", "Add a rule: ...", "Give me my needs-you list.", "Run the Inbox self-test."

## Rules

- Nothing is sent. No Gmail draft is saved without a yes to that exact text.
- Short, plain language for a small-office reader.
- If setup was already done (notes exist), say so and offer to review the accounts and rules instead of starting over.
