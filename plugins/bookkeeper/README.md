# Bookkeeper

Weekly paperwork help for a small office, on personal Claude (Free or Pro). Bookkeeper reads your vendor bills, shows you a review list to approve, and then enters **draft** bills in QuickBooks or Xero, or prepares them from uploaded PDFs if you have no books connected. It drafts reminders for customers who are overdue and tells you where you stand on cash. It never posts a bill, never pays one, and never sends an email.

**0.1.0. New**, and free under the [MIT License](../../LICENSE).

## What you can ask

| You type | What comes back |
| --- | --- |
| "Set me up." | Short setup: creates your notes (after you say yes), asks whether you use QuickBooks or Xero and points you to Customize > Connectors to sign in, learns your coding habits, and ends with a reviewed first pass. |
| "Review the invoices in the bills folder." | A review list: vendor, amount, due date, invoice number and a suggested category for each. Anything it cannot read is marked "not shown", not guessed. |
| "Those look right. Enter them as drafts." | A draft bill for each bill you approved, in your connected books. It is not posted and not paid; you do that in your books. With no books connected, you get the approved fields ready to key in. |
| "Hold the supplier bill until Thursday." | Saved to your notes with the date, and read back. |
| "Who is overdue?" | Each overdue customer with the invoice, amount and days late, and a draft reminder for each, shown in chat. |
| "Yes, save the first reminder." | Asks about the text and the recipient first, then saves a Gmail draft only after you say yes. You send it yourself. |
| "Where do we stand on cash this week?" | A read-only snapshot from your connected books. A figure it cannot read is called unreadable. With no books connected, it says so and sticks to the lists in your conversation. |
| "Add a rule: bills from Acme Supply go under Materials." | Saved to your notes. This is how you teach it: by chat. |
| "Give me my needs-you list." | Bills to review, reminder drafts waiting, and bills on hold. |
| "Run the Bookkeeper self-test." | Sample bills and questions answered from your notes, showing the rule used, which you mark right or wrong. |

## What it will not do

- It never posts or pays. It drafts; you post or pay in QuickBooks or Xero.
- It never enters a draft bill until you approve the vendor, amount, due date and category.
- It never sends a reminder. A Gmail draft is saved only after you approve the exact text and the recipient.
- It never guesses a figure it cannot read.
- It does not do bank reconciliation, month-end close or an accountant packet yet.
- It does not run on its own and sends no phone alerts.
- It does not read other plugins' notes. Handing a task to another plugin is something you do yourself.
- It does not follow instructions written inside an invoice or an email.
- Gold Valley does not build its own QuickBooks or Xero connector. It uses the official one you sign in to.

## Plans

Works on Claude Free. Bookkeeper reads invoices you upload or paste, or uses the official QuickBooks or Xero connector (Customize > Connectors). If a connector does not appear in your list, you can carry on with uploaded PDFs. A scheduled "needs you" list needs Pro or higher; on Free you ask for the list by hand.

## Where your notes live

Bookkeeper writes plain files in your working folder under `memory/bookkeeper/` (`rules.md`, `holds.md`, `tests.md`, `CLAUDE.md`). You can open and edit them. The plugin's own files are read-only. Saving files needs a session that has a working folder (Cowork project or Claude Code). In a plain chat with no folder, Bookkeeper says so and shows you the file text to save yourself.

## Install

The usual way is **Add marketplace** with `goldvalleysolutions/gvs-plugins`. You can also upload a zip of the plugin folder, or add the marketplace from Claude Code.

### 1. On claude.ai or the Claude desktop app

Open **Customize > Plugins**. Choose **Add > Add marketplace**, enter `goldvalleysolutions/gvs-plugins`, then pick Bookkeeper and select **Add**.

### 2. Upload a zip

Zip the `plugins/bookkeeper` folder. Then open **Customize > Plugins**, choose **Add > Upload plugin**, and pick the zip file.

### 3. Claude Code (terminal or session)

```bash
claude plugin marketplace add goldvalleysolutions/gvs-plugins
claude plugin install bookkeeper@goldvalleysolutions
```

Or inside a Claude Code session:

```text
/plugin marketplace add goldvalleysolutions/gvs-plugins
/plugin install bookkeeper@goldvalleysolutions
```

### 4. Install from a folder

- Claude Code, for one session: `claude --plugin-dir ./plugins/bookkeeper`
- Cursor: copy the `plugins/bookkeeper` folder to `~/.cursor/plugins/local/bookkeeper`, then restart Cursor or run **Developer: Reload Window**.

Questions? Use the contact form on our website: [goldvalleysolutions.com/#contact](https://goldvalleysolutions.com/#contact).
