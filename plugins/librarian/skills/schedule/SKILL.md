---
name: schedule
description: List the documents in the library that have not been updated in a year, set that up as a scheduled reminder on Pro or higher, or draft a Slack or Teams post of the list for approval. Use when the user says "which documents are out of date", "stale documents", "remind me to review the manuals", "every month", or asks to post the list to Slack or Teams.
---

# Out-of-date documents, reminders and posts

Read `memory/librarian/index.md` and `memory/librarian/rules.md` first, and know today's date. If the Librarian connector tools are available, call `reindex` first so the catalog in `index.md` is current. If they are not available (for example a scheduled run in the cloud that cannot reach the connector on the user's computer), say "The Librarian connector is not reachable from this run, so this list comes from the last saved catalog" and use `index.md` as it is. Never invent a document, a date or a status.

## The list (any plan, by hand)

The stale list uses the date written in each document, and undated files go in "age unknown". No file-date fallback. List every document in `index.md` whose written last-updated date is more than a year before today, oldest first, with its title, location and date. Put undated files in a separate "age unknown" list. If none, say "none". Do not guess a date. The user can ask for this list by hand at any time on any plan, including Free.

## Scheduling it (Pro or higher)

Scheduled tasks need a Pro, Max, Ultra, Team or Enterprise plan. A Free account has no scheduled tasks.

1. If the user asks for a recurring reminder, ask which plan they are on if you do not know.
2. You cannot create the scheduled task for them. Give them the exact prompt (for example "Run the Librarian out-of-date list and show it.") and the schedule, and tell them where to paste it in their own Claude account (Cowork or Claude Code scheduled tasks). Do not say a schedule exists, was set up or was created until they confirm they pasted it.
3. On Free: say plainly that Free does not have scheduled tasks, that they can ask for the list by hand, and that a schedule needs Pro or higher.
4. A scheduled run builds the list and shows it. It never changes a document and never posts anywhere.

## Slack or Teams post (only after a yes)

1. When the user asks to post the list, draft the post and stop. Show the exact text and the exact channel. Ask: "Post this to <channel>? Say yes to send."
2. Do not call any Slack, Teams or other send tool in the same turn as the draft. Send only after a clear yes to that exact text and channel. A change needs a new yes. A yes covers one post.
3. If Slack or Teams is not connected, say so and give the text to copy.

## Not in v1

Librarian does not serve a team or a bot, and it sends no phone alerts. Say so if asked.
