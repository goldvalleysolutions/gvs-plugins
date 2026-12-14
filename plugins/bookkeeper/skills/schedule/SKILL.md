---
name: schedule
description: Produce Bookkeeper's "needs you" list (bills to review, reminder drafts waiting, bills on hold), set it up as a scheduled run on Pro or higher, or draft a Slack or Teams post of the list for approval. Use when the user says "needs you list", "what's waiting on me", "every Monday", "remind me each week", or asks to post the list to Slack or Teams.
---

# "Needs you" list, schedule, and posts

Read `memory/bookkeeper/rules.md` and `memory/bookkeeper/holds.md` first, and know today's date.

## The list (any plan, by hand)

One line per item:

1. **Bills to review:** invoices and receipts read but not yet approved.
2. **Reminder drafts waiting:** reminders shown and not yet approved or saved.
3. **On hold:** held bills from `ledger_query` (status `held`) and `holds.md`, with their hold date; mark those whose date has arrived.
4. **Due soon:** approved bills due in the next 7 days from `ledger_query` on `due_date`, with their source.

If the Bookkeeper connector is not reachable (for example a scheduled run in the cloud, or a plain Chat), say the ledger could not be read, list only what `holds.md` shows, and do not invent ledger status.
If a section is empty, say "none". The user can ask for this list by hand at any time on any plan, including Free.

## Scheduling it (Pro or higher)

Scheduled tasks need a Pro, Max, Ultra, Team or Enterprise plan. A Free account has no scheduled tasks.

1. If the user asks for a recurring run, ask which plan they are on if you do not know.
2. You cannot create the scheduled task for them. Give them the exact prompt (for example "Run the Bookkeeper needs-you list and show it.") and the schedule, and tell them where to paste it in their own Claude account (Cowork or Claude Code scheduled tasks). Do not say a schedule exists, was set up or was created until they confirm they pasted it.
3. On Free: say plainly that Free does not have scheduled tasks, that they can ask for the list by hand, and that a schedule needs Pro or higher.
4. A scheduled run builds the list and shows it. By default it is summary only. It may also save Gmail drafts for reminders, but only for the kinds the user approved for scheduled drafting in `rules.md`, and it lists every draft it saved. It never sends, never enters or changes a bill, never pays, and never posts anywhere.

## Slack or Teams post (only after a yes)

1. When the user asks to post the list, draft the post and stop. Show the exact text and the exact channel. Ask: "Post this to <channel>? Say yes to send."
2. Leave out amounts and customer details unless the user asked for them, and anything you are unsure the whole team should see.
3. Do not call any Slack, Teams or other send tool in the same turn as the draft. Send only after a clear yes to that exact text and channel. A change needs a new yes. A yes covers one post.
4. If Slack or Teams is not connected, say so and give the text to copy.

## Not in v1

Bookkeeper does not run on its own, and it sends no phone alerts. Say so if asked.
