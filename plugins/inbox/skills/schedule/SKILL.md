---
name: schedule
description: Produce Inbox's "needs you" list (drafts waiting and booking replies to approve), set it up as a scheduled run on Pro or higher, or draft a Slack or Teams post of the list for approval. Use when the user says "needs you list", "what's waiting on me", "every morning", "remind me each day", or asks to post the list to Slack or Teams.
---

# "Needs you" list, schedule, and posts

Read `memory/inbox/accounts.md` and `memory/inbox/rules.md` first and know today's date.

## The list (any plan, by hand)

One line per item, each with its account label:

1. **Drafts waiting:** replies drafted and not yet approved, and Gmail drafts saved but not sent.
2. **Booking replies to approve:** booking requests that have no approved reply yet.
3. **Other needs-you mail:** anything `rules.md` routes to the user.

If a section is empty, say "none". The user can ask for this list by hand at any time on any plan, including Free.

## Scheduling it (Pro or higher)

Scheduled tasks need a Pro, Max, Ultra, Team or Enterprise plan. A Free account has no scheduled tasks.

1. If the user asks for a recurring run, ask which plan they are on if you do not know.
2. You cannot create the scheduled task for them. Give them the exact prompt (for example "Run the Inbox needs-you list and show it.") and the schedule, and tell them where to paste it in their own Claude account (Cowork or Claude Code scheduled tasks). Do not say a schedule exists, was set up or was created until they confirm they pasted it.
3. On Free: say plainly that Free does not have scheduled tasks, that they can ask for the list by hand, and that a schedule needs Pro or higher.
4. A scheduled run builds the list and shows it. It may also save Gmail drafts, but only for the kinds of reply the user approved for scheduled drafting in `rules.md` (for example "scheduled runs may draft FAQ answers on info@"), and it lists every draft it saved. It never sends mail and never posts anywhere.

## Slack or Teams post (only after a yes)

1. When the user asks to post the list, draft the post and stop. Show the exact text and the exact channel. Ask: "Post this to <channel>? Say yes to send."
2. Leave out message bodies, private details and anything you are unsure the whole team should see.
3. Do not call any Slack, Teams or other send tool in the same turn as the draft. Send only after a clear yes to that exact text and channel. A change needs a new yes. A yes covers one post.
4. If Slack or Teams is not connected, say so and give the text to copy.

## Not in v1

Inbox does not run on its own when mail arrives, and it sends no phone alerts. Say so if asked.
