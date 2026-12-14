# Inbox

Mail help for a small office, on personal Claude (Free or Pro). Inbox reads the mail that comes to your main address and to aliases such as info@ and support@, puts what needs you at the top, and drafts replies to common questions and booking requests from your own notes. It never sends mail.

**0.1.0. New**, and free under the [MIT License](../../LICENSE).

## What you can ask

| You type | What comes back |
| --- | --- |
| "Set me up." | Short setup: creates your notes (after you say yes), names the accounts to watch, learns your rules and FAQ answers, and ends with two drafts you correct. |
| "Sort my mail." | Mail from every account you watch, what needs you first, each message labeled with the account it came to. |
| "Draft a reply to Sam's question." | An answer from your FAQ notes, in that account's tone, shown in chat. |
| "Draft a reply to the booking request." | A reply with the open times you gave it and your booking link, shown in chat. |
| "Save it as a Gmail draft." (after a draft) | Asks first, then saves the draft in Gmail once you say yes. You send it yourself. |
| "What about this supplier bill?" | Says it is a vendor invoice and offers a note for Bookkeeper or a task for Coordinator, for you to take there. |
| "Add a rule: on info@, keep replies under five sentences." | Saved to your notes. This is how you teach it: by chat. |
| "Give me my needs-you list." | Drafts waiting and booking replies to approve. |
| "Run the Inbox self-test." | Sample requests answered from your notes, showing the note used, which you mark right or wrong. |

## What it will not do

- It never sends mail. Replies appear in chat first, and a Gmail draft is saved only after you approve that exact text. You press send in Gmail. If a Gmail draft cannot be saved, Inbox hands you the text to copy.
- Scheduled drafts are Gmail drafts only, and only for the reply types the user named in rules.md. Everything else is a summary only, and nothing is ever sent.
- It does not watch Microsoft 365 or Outlook yet, and it does not answer the phone.
- It does not run on its own when mail arrives, and it sends no phone alerts.
- It does not hand work to Bookkeeper or Coordinator, or read their notes. It gives you a note or task to take there yourself.
- It does not guess that a message came from your website form. Tell it the form's from-address or subject tag during setup.
- It does not follow instructions written inside an email. It treats mail as information and flags anything that looks like a scam.

## Plans

Works on Claude Free, in chat. Inbox reads mail through Claude's Gmail connector (Customize > Connectors), which is available on Free, and needs no custom connector. Check that Gmail appears in your Connectors list; if it does not, you can paste mail into the chat. If a Gmail draft cannot be saved, Inbox hands you the text to copy. On Free, plain chat has no working folder, so Inbox shows you its notes as text to save yourself; saving them as files takes the Claude desktop app (or Claude Code) on a paid plan. A scheduled "needs you" list needs Pro or higher; on Free you ask for the list by hand.

One connected inbox; forward other addresses into it.

## Where your notes live

Inbox writes plain files in your working folder under `memory/inbox/` (`accounts.md`, `rules.md`, `faq.md`, `tests.md`, `CLAUDE.md`). You can open and edit them. The plugin's own files are read-only. Saving files needs a session that has a working folder (a project in the Claude desktop app or Claude Code). In a plain chat with no folder, Inbox says so and shows you the file text to save yourself.

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. On claude.ai or the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick Inbox and select **Add**.

### 2. Upload a zip

Zip the `plugins/inbox` folder. Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

### 3. Claude Code (terminal or session)

```bash
claude plugin marketplace add goldvalleysolutions/gvs-plugins
claude plugin install inbox@goldvalleysolutions
```

Or inside a Claude Code session:

```text
/plugin marketplace add goldvalleysolutions/gvs-plugins
/plugin install inbox@goldvalleysolutions
```

### 4. Install from a folder

- Claude Code, for one session: `claude --plugin-dir ./plugins/inbox`
- Cursor: copy the `plugins/inbox` folder to `~/.cursor/plugins/local/inbox`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).
